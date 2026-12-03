"""Real browser checks; start uvicorn separately, then run this module."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def main():
    errors=[];checks=[]
    with sync_playwright() as p:
        browser=p.chromium.launch(headless=True)
        page=browser.new_page(viewport={'width':1440,'height':1100})
        page.on('pageerror',lambda err:errors.append(str(err)))
        page.goto('http://127.0.0.1:8000')
        page.wait_for_function("document.getElementById('status').textContent==='Local model ready'")
        with page.expect_response(lambda r:r.url.endswith('/predict')) as response:
            page.get_by_role('button',name='Assess return risk').click()
        assert response.value.status==200
        body=response.value.json()
        assert page.locator('#score').inner_text()==f"{body['score']*100:.1f}%"
        assert page.locator('#actionTitle').inner_text()=='Offer a confirmation call'
        assert '₹1,619.19' in page.locator('#reasons').inner_text()
        checks.append('Desktop live API score and human-readable currency reasons')
        page.screenshot(path=str(ROOT/'evidence/screen-desktop.png'),full_page=True)
        page.get_by_role('button',name='Routine order',exact=True).click()
        assert page.locator('#result').is_hidden()
        page.get_by_role('button',name='Assess return risk').click()
        page.wait_for_selector('#result:not(.hidden)')
        assert page.locator('#actionTitle').inner_text()=='Dispatch on schedule'
        checks.append('Routine order dispatches; changing example clears stale results')
        page.get_by_text('Paste an export record (JSON)',exact=True).click()
        page.locator('#jsonInput').fill('{bad json')
        page.get_by_role('button',name='Score this JSON').click()
        assert 'Invalid JSON' in page.locator('#error').inner_text()
        checks.append('Invalid JSON produces visible actionable error')
        record=json.loads((ROOT/'artifacts/examples.json').read_text())[1]['record']
        record['sku']='UNKNOWN'
        page.locator('#jsonInput').fill(json.dumps(record))
        page.get_by_role('button',name='Score this JSON').click()
        page.wait_for_function("document.getElementById('error').textContent.includes('Unknown SKU')")
        assert page.locator('#result').is_hidden()
        checks.append('Unknown SKU rejected without a stale displayed score')
        page.get_by_role('button',name='Confirmation call',exact=True).click()
        page.get_by_role('button',name='Assess return risk').click()
        page.wait_for_selector('#result:not(.hidden)')
        page.get_by_text('Read the validation and discarded approaches',exact=True).click()
        assert '98.5%' in page.locator('#evidenceText').inner_text()
        page.screenshot(path=str(ROOT/'evidence/screen-evidence.png'),full_page=True)
        mobile=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,device_scale_factor=1)
        mobile.goto('http://127.0.0.1:8000')
        mobile.wait_for_function("document.getElementById('status').textContent==='Local model ready'")
        mobile.get_by_role('button',name='Assess return risk').click()
        mobile.wait_for_selector('#result:not(.hidden)')
        assert mobile.evaluate('document.documentElement.scrollWidth<=window.innerWidth')
        mobile.screenshot(path=str(ROOT/'evidence/screen-mobile.png'),full_page=True)
        checks.append('390px mobile layout, no horizontal overflow, working prediction')
        # A delayed response must not attach the previous order's action to new inputs.
        page.evaluate('window.scrollTo(0,0)')
        page.get_by_role('button',name='Confirmation call',exact=True).click()
        pending=[]
        page.route('**/predict',lambda route:pending.append(route))
        page.get_by_role('button',name='Assess return risk').click()
        page.wait_for_timeout(200)
        page.get_by_role('button',name='Routine order',exact=True).click()
        pending[0].fulfill(response=pending[0].fetch())
        page.wait_for_timeout(300)
        assert page.locator('#result').is_hidden()
        page.unroute('**/predict')
        checks.append('Delayed previous-order response discarded after example change')
        # Valid JSON becomes the visible structured order; editing invalidates result.
        good=json.loads((ROOT/'artifacts/examples.json').read_text())[1]['record']
        page.locator('#jsonInput').fill(json.dumps(good))
        page.get_by_role('button',name='Score this JSON').click()
        page.wait_for_selector('#result:not(.hidden)')
        assert page.locator('#order_id').input_value()==good['order_id']
        page.locator('#jsonInput').fill('{bad')
        assert page.locator('#result').is_hidden()
        checks.append('Pasted JSON synchronizes form; subsequent JSON edit clears score')
        assert not errors,errors
        browser.close()
    output={'checks':checks,'javascript_errors':errors,'status':'passed'}
    (ROOT/'evidence/browser-checks.json').write_text(json.dumps(output,indent=2))
    print(json.dumps(output,indent=2))
if __name__=='__main__':main()
