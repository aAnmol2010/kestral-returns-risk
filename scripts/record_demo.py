"""Captioned recording of the real local UI, not slides. About two minutes."""
from pathlib import Path
import json
import shutil
import tempfile
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def main():
    with tempfile.TemporaryDirectory(prefix='kestrel-video-') as temp:
        with sync_playwright() as p:
            browser=p.chromium.launch(headless=True)
            context=browser.new_context(viewport={'width':1440,'height':1080},record_video_dir=temp,
                                        record_video_size={'width':1440,'height':1080})
            page=context.new_page();page.goto('http://127.0.0.1:8000')
            page.wait_for_function("document.getElementById('status').textContent==='Local model ready'")
            page.evaluate('''() => {const c=document.createElement('div');c.id='demoCaption';c.setAttribute('role','status');Object.assign(c.style,{position:'fixed',bottom:'18px',left:'50%',transform:'translateX(-50%)',width:'min(1100px,90vw)',padding:'17px 24px',background:'#102c29',color:'#fff',fontSize:'20px',lineHeight:'1.45',borderRadius:'12px',zIndex:9999,boxShadow:'0 4px 30px #0004',border:'1px solid #63816c',textAlign:'center'});document.body.append(c)}''')
            def caption(text,seconds=9):
                page.evaluate('(text)=>document.getElementById("demoCaption").textContent=text',text)
                page.wait_for_timeout(seconds*1000)
            caption('Kestrel Returns Risk — a working local service. No API key, no per-order model bill. This is the actual employee screen.',8)
            page.get_by_role('button',name='Assess return risk').click();page.wait_for_selector('#result:not(.hidden)')
            caption('This button calls POST /predict. The response gives a return probability, model-based reasons, and a recommendation — without blocking dispatch.',10)
            page.locator('#reasons').scroll_into_view_if_needed()
            caption('At 32.1% risk, a ₹45 confirmation call has about ₹84 expected net value, using the policy’s 35% prevention assumption. This is a scenario, not realized savings.',11)
            page.evaluate('window.scrollTo(0,0)');page.get_by_role('button',name='Routine order',exact=True).click();page.get_by_role('button',name='Assess return risk').click();page.wait_for_selector('#result:not(.hidden)')
            caption('A routine order is dispatched on schedule. Higher risk earns a helpful call, never a penalty or loss of Shield benefits.',9)
            page.get_by_text('Paste an export record (JSON)',exact=True).click()
            page.locator('#jsonInput').scroll_into_view_if_needed();page.locator('#jsonInput').fill('{ invalid JSON }');page.get_by_role('button',name='Score this JSON').click()
            caption('The endpoint also takes one export-shaped JSON record. Malformed inputs fail clearly; unknown products are rejected for catalogue verification.',9)
            page.get_by_text('Read the validation and discarded approaches',exact=True).click();page.locator('.validation').scroll_into_view_if_needed()
            caption('What I tried: regularized logistic models and shallow boosted trees, using two forward validation quarters. The no-Shield logistic model won on earlier development data.',11)
            caption('What I changed: removed 651 duplicates and repaired 700 paise amounts. Review found inconsistent customer dates, so I also removed Shield membership from scoring.',10)
            page.locator('#evidenceText').scroll_into_view_if_needed()
            caption('What I threw away: pickup/service fields, raw notes, snapshot Shield and holds. Pickup gives 98.5% accuracy through leakage. The revised model reuses an inspected holdout.',12)
            caption('Final diagnostic quarter: AUC 0.762; 156 of 245 returns found. 531 calls concern non-returns, 89 returns are missed. The 95% promise is unsupported.',12)
            caption('At the 35% pilot effect, the call list implies ₹31,875 net savings. At 15% it loses money. Next: randomized calls, on-time dispatch, then mature-outcome review.',11)
            page.evaluate('window.scrollTo(0,0)');page.get_by_role('button',name='Confirmation call',exact=True).click();page.get_by_role('button',name='Assess return risk').click();page.wait_for_selector('#result:not(.hidden)')
            caption('Included: runnable README, tests, evidence, 2,096 root-level predictions, one-page memo and completed replacement form. The original form was absent from the pack.',10)
            video=page.video
            context.close();source=video.path();shutil.copyfile(source,ROOT/'demo.webm');browser.close()
    print('Saved demo.webm: captioned browser recording; target duration ~125 seconds.')
if __name__=='__main__':main()
