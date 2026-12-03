"""Generate the final report and memo from measured evidence (no fixed result totals)."""
import json
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];E=ROOT/'evidence'

def table(frame,cols):
    lines=['| '+' | '.join(cols)+' |','|'+'|'.join(['---']*len(cols))+'|']
    for _,r in frame.iterrows():
        lines.append('| '+' | '.join(f'{r[c]:.4f}' if isinstance(r[c],float) else str(r[c]) for c in cols)+' |')
    return '\n'.join(lines)

def main():
    m=json.loads((E/'metrics.json').read_text());audit=json.loads((E/'data_audit.json').read_text());selection=json.loads((E/'selection.json').read_text())
    sg=pd.read_csv(E/'subgroups.csv');h=pd.read_csv(E/'holdout_predictions.csv');dev=pd.read_csv(E/'development.csv')
    n,selected,tp,fp,fn,tn=(m[k] for k in ['n','selected','tp','fp','fn','tn'])
    expense=selected*45;avoided=tp*.35;saving=avoided*1150;net=saving-expense
    all_net=m['returns']*402.5-n*45;random_net=selected/n*m['returns']*402.5-selected*45
    breakeven=expense/(tp*1150);net15=tp*.15*1150-expense
    ci=m['cluster_bootstrap_95pct'];shield=sg[sg.group=='shield_member'].set_index('value')
    ygroup,ngroup=shield.loc['Y'],shield.loc['N']
    out=f'''# Final model: validation, failures and decision evidence

## Result and validation honesty
The shipped **no-Shield** model gives ROC-AUC **{m['roc_auc']:.4f}**, average precision **{m['average_precision']:.4f}**, Brier score **{m['brier']:.4f}** and accuracy at 0.5 **{m['accuracy_at_0_5']:.2%}** on {n:,} April–June 2026 orders ({m['returns']} returns, {m['prevalence']:.2%}). Predicting “no return” always is already {1-m['prevalence']:.2%} accurate and catches zero returns. A 95% accuracy promise is unsupported.

**This is a chronological diagnostic evaluation, not a newly untouched final test.** The first model used snapshot Shield status and was tested on this quarter. An independent audit then found 1,999 historical orders predated customer signup. We removed Shield for information-availability reasons, chose regularization using only the two earlier development quarters, and re-evaluated on the already-inspected quarter. Disclosing that reuse matters. A new prospective cohort is needed for independent confirmation; no hidden outcomes were available.

The original snapshot-dependent model's 0.7882 AUC and Rs37,515 cost scenario are **discarded benchmarks**, not the final submission result. They are retained in discarded_snapshot_metrics.json, original_development.csv, original_selection.json and original_forecast.md to make the change auditable. The shipped model is {selection['selected']}; trained state explicitly excludes Shield and a regression test proves changing membership cannot change its score.

## Split and selection
- Dedupe 11,155 source rows to 10,504 orders before splitting, remove 651 re-imports, prefer CRM and fail on conflicting labels/dispatch data.
- Fold 1 trains April–September 2025, validates October–December. Fold 2 trains April–December 2025, validates January–March 2026. Fit preprocessing separately within each training fold.
- Compare C=1 and C=0.1 logistic models and shallow boosted trees. The availability correction makes only no-Shield variants eligible. Select the logistic candidate by mean development log loss; the no-Shield tree does not meet the predeclared material-gain test. No final-quarter threshold or calibration optimization is performed. No class rebalancing is used, so probabilities target observed prevalence.
- Fit 8,378 pre-April orders for the diagnostic evaluation. Refit the chosen model on all 10,504 historical orders for the 2,096 July–September scores. The shipped estimator and evaluation estimator are distinct.
- Write the revised forecast in submission_form.md before overwriting predictions.csv; manifest records the form/model/prediction hashes. Expected hidden AUC about {m['roc_auc']:.2f} (judgment range {m['roc_auc']-.06:.2f}–{m['roc_auc']+.06:.2f}); AP about {m['average_precision']:.2f} ({m['average_precision']-.07:.2f}–{m['average_precision']+.07:.2f}). These are planning estimates, not guaranteed confidence bounds.

Repeated customers may cross time boundaries because this task scores subsequent orders of an existing customer base. IDs are never predictors and no aggregates are calculated using future orders. A customer-disjoint split would instead test new-customer generalization.

{table(dev,['candidate','start','end','roc_auc','average_precision','brier','log_loss'])}

## How often it fails
Call cutoff is fixed from policy: 45 / (0.35 × 1150) = **11.18%**. This is distinct from the 50% cutoff used for accuracy.

| Actual outcome | Recommend call | Dispatch without model call |
|---|---:|---:|
| Returned | {tp} | {fn} |
| Did not return | {fp} | {tn:,} |

Recommend **{selected}/{n} calls ({selected/n:.2%})**, precision **{m['precision']:.2%}**, recall **{m['recall']:.2%}**. **{fp/selected:.2%} of calls concern non-returns** and **{fn/m['returns']:.2%} of returns are missed**. These are outcomes before any new intervention, not outcomes caused by making calls. The service never automatically holds an order or changes return rights.

600 deterministic customer-cluster bootstrap resamples give 95% intervals: AUC **{ci['roc_auc'][0]:.3f}–{ci['roc_auc'][1]:.3f}**, AP **{ci['average_precision'][0]:.3f}–{ci['average_precision'][1]:.3f}**, Brier **{ci['brier'][0]:.3f}–{ci['brier'][1]:.3f}**, precision **{ci['precision'][0]:.2%}–{ci['precision'][1]:.2%}**, recall **{ci['recall'][0]:.2%}–{ci['recall'][1]:.2%}**. They preserve repeated-customer clusters but condition on this fitted model and quarter. They do not cover model selection, reused holdout, feature lineage, label maturity, future drift or call-effect uncertainty.

Calibration.csv reports ten equal-count bins of mean prediction vs actual return rate. Brier is {m['brier']:.4f}, compared with {m['never_return_baseline']['brier']:.4f} for a constant training-prevalence prediction. Raw logistic probabilities are retained; extreme individual estimates remain uncertain.

{table(pd.read_csv(E/'monthly.csv'),['month','n','returns','roc_auc','average_precision','brier','precision','recall'])}

## Shield and segment impact
Shield is excluded from scoring but the available snapshot is used to audit segment impact; these group labels themselves may be historically inaccurate.

{table(sg[sg.group=='shield_member'],['value','n','returns','selected','precision','recall','fp','fn','brier'])}

Snapshot Shield orders are {ygroup['n']/n:.2%} of evaluation orders and {ygroup['selected']/selected:.2%} of calls. Call rates: {ygroup['selected']/ygroup['n']:.2%} Shield vs {ngroup['selected']/ngroup['n']:.2%} non-Shield. False-positive rates among non-returns: {ygroup['fp']/(ygroup['n']-ygroup['returns']):.2%} vs {ngroup['fp']/(ngroup['n']-ngroup['returns']):.2%}. Model blindness to membership does not guarantee equal impact. Free-return use is not misconduct. Preserve Shield/warranty benefits and monitor contact burden, complaints and repeat purchases. Full channel/payment/product results are in subgroups.csv; small groups have unstable estimates.

## Rupees and alternatives
Policy v4.1 §4/§7 controls: **Rs1,150 per return**, **Rs45 per completed call**, pilot prevention **35%**. The email's Rs600 is superseded. Incremental call saving is `p × 0.35 × 1150 - 45`. Planning assumes one completed call for every selected order; actual reachability, retries and staffing need measurement.

For this evaluation list, {selected} calls cost **Rs{expense:,.0f}**. Under a transferable 35% effect, {tp} × 35% = **{avoided:.1f} returns avoided**, saving **Rs{saving:,.0f}**, net **Rs{net:,.0f}**, or **Rs{net/n:.2f} per incoming order**. This is observational policy simulation, not realized or causal savings. Cluster bootstrap range **Rs{ci['estimated_call_net_inr'][0]:,.0f}–{ci['estimated_call_net_inr'][1]:,.0f}** is conditional on the fixed 35% effect and varying bootstrapped cohort size.

Calling everyone implies **Rs{all_net:,.2f} net**, calling nobody gives zero incremental cost/saving, and calling the same number uniformly at random implies **Rs{random_net:,.2f} net**, under the same assumptions.

{table(pd.DataFrame(m['call_effect_sensitivity']),['call_effect','fixed_selected_orders','net_inr'])}

This selected list breaks even at **{breakeven:.2%} prevention**. At 15% effect, net is **Rs{net15:,.0f}**. Long holds on the same list imply **{selected*.12:.2f} cancellations** at the 12% policy rate. Actual contribution margins and hold effectiveness are unknown. At an illustrative Rs1,000 margin per cancellation, lost margin is Rs{selected*.12*1000:,.0f}. If cancellations alone avert 12% of selected returns, return cost avoided is Rs{tp*.12*1150:,.0f} and net is Rs{tp*.12*1150-selected*.12*1000:,.0f}. These are explicit scenarios, not a hold-effect estimate. Do not substitute full revenue/refunds for margin. Further Rs500/1,000/2,000 margin scenarios are in metrics.json.

## Data quality and rejected shortcuts
- {audit['paise_corrections']} distinct October orders have values exactly 100 times catalogue × quantity × (1-discount). Correct only catalogue-confirmed ratios, warn on other mismatches. Original source bytes are unchanged.
- {audit['missing_address_orders']} distinct history orders use 000000. It is a missing-address/walk-in flag, not geography; no automatic rejection.
- Signup follows order date in {audit['signup_after_order']['history']} history rows ({audit['signup_after_order']['history_shield_y']} marked Shield), {audit['signup_after_order']['holdout']} evaluation rows, and {audit['signup_after_order']['test']} test rows. Signup is not a membership-start date. Shield is therefore excluded; no as-of guarantee is invented.
- Prior counts are supplied dispatch fields, but the audit finds {audit['decreasing_prior_counters']['order_count_decreases']} prior-order and {audit['decreasing_prior_counters']['return_count_decreases']} prior-return decreases across {audit['decreasing_prior_counters']['repeat_transitions']} successive customer transitions. Resets/scope/lineage are unresolved. Retain the pack's declared prior-field semantics for this task, explicitly require warehouse parity before rollout; this is not proof of target leakage.
- Pickup is written after return approval, sometimes later cancelled. Service state is an export-day snapshot. The invalid pickup-presence rule attains **{m['invalid_pickup_rule']['accuracy']:.2%} accuracy / {m['invalid_pickup_rule']['roc_auc']:.4f} AUC**. Discard all service/pickup columns, including INSTALL_BOOKED, because availability differs by snapshot.
- Four distinct delivery notes contain instructions aimed at automated tools. They are untrusted data, not authority. Raw notes are excluded from model, explanations and request logs; no LLM receives them. UI uses textContent.
- IDs, source, exact pincode and timestamps are not predictors. Order dates are IST for splitting only. Policy §9's legacy-source meaning conflicts with observed CRM/partner-feed rows and the email: use source only to prefer CRM in duplicate records. Excluding resolution/service fields avoids relying on unconverted legacy UTC timestamps.
- Input checksums are in data_audit.json. Zero order-ID overlap between history and test. Shared features prevent train/serve skew; full CSV/batch parity and excluded-field invariance tests verify this. Raw pack is ignored by Git; references and row-level scores remain private engagement materials.

## Concrete failure examples
Highest-score false positives (no inference of customer wrongdoing):
{table(h[(h.recommended_call)&(h.returned==0)].nlargest(5,'score'),['order_id','payment_mode','shield_member','score','returned'])}

Lowest-score missed returns:
{table(h[(~h.recommended_call)&(h.returned==1)].nsmallest(5,'score'),['order_id','payment_mode','shield_member','score','returned'])}

## Next week and remaining uncertainty
Return maturity/cutoff is undefined; assume supplied historical outcomes are final, then confirm a consistent window and late-return handling. There is no order-level pilot treatment, contact completion, margin or lifetime-value data. No prospective test exists. History counter semantics and delivery snapshot parity require checking; signup inconsistencies are a further reason to keep this in shadow mode first.

Run shadow scoring and manually audit 20 orders across risk bands. Validate fields/currency/join coverage and counter lineage. If parity is acceptable, randomize eligible orders to a call or normal dispatch, stratified by risk and verified Shield status. Keep dispatch timing and customer rights identical. Log assignment, call completion/expense, dispatch delay, cancellations, complaints, repeat orders, mature returns and contribution margin. Review operational issues in one week, but judge benefit only after returns mature; do not claim significance from one week's small trial. Size expansion based on reachable volume and observed effect. Stop or revise if service burden or net value deteriorates.

Reproduce using README.md. Final regression, browser, clean-start, memo and recording checks are in verification.md. Independent initial-review findings and final disposition are in review.md and docs/decisions.md.
'''
    (E/'report.md').write_text(out)
    memo=f'''# Ritu — use the score to call, not hold

**Kestrel Home | Decision note | 3 December 2026**

**The decision.** Keep dispatch on schedule. Offer a helpful confirmation call above 11.18% estimated return risk, after checking the warehouse inputs in shadow mode. Never automatically hold orders or restrict Shield benefits. Risk alone does not show that a hold will prevent a return.

**The number.** On {n:,} later-quarter orders with {m['returns']} returns, the final model ranks risk at {m['roc_auc']:.3f} ROC-AUC ({ci['roc_auc'][0]:.3f}–{ci['roc_auc'][1]:.3f} uncertainty range). Accuracy is {m['accuracy_at_0_5']:.1%}, versus {1-m['prevalence']:.1%} for predicting no returns. We cannot support the promised 95%. A pickup-based shortcut reaches {m['invalid_pickup_rule']['accuracy']:.1%} only because pickup is booked after return approval; we discarded it.

The proposed list makes {selected} calls and finds {tp} of {m['returns']} returns ({m['recall']:.0%}); {fn} returns are missed, while {fp} called orders would not have returned. Confirm the appliance, address and expectations. Do not accuse customers or threaten their return rights.

**The rupees.** Finance's policy cost is ₹1,150 per return, not ₹600; a completed call costs ₹45. If the pilot's 35% prevention transfers, the call list avoids about {avoided:.0f} returns: ₹{saving:,.0f} avoided cost minus ₹{expense:,.0f} calling expense = **₹{net:,.0f} net**, or ₹{net/n:.2f} per incoming order. This is a scenario, not money already saved. At 15% prevention, it loses ₹{-net15:,.0f}; break-even is about {breakeven:.1%}. Calling every order yields only about ₹{all_net:,.0f} net on the same assumptions.

Long holds on this list risk about {selected*.12:.0f} cancellations. At an illustrative ₹1,000 contribution margin each, that means ₹{selected*.12*1000:,.0f} lost margin before any hold benefit. Actual margins and hold effectiveness are missing, so there is no defensible case for automatic holds.

**What changed.** We removed Shield status after finding historical orders dated before customer signup. The evaluation quarter had already been inspected before that correction, so it is not a fresh independent test. Supplied prior-order counts also have inconsistent histories. These limitations must be checked in the warehouse. Preserve free returns and monitor Shield contact burden, complaints and repeat purchases.

**Next week.** Shadow-score incoming orders and audit 20 across risk bands. Confirm counter definitions and label maturity. Then randomize eligible orders to a confirmation call or normal dispatch, balancing risk and verified Shield membership. Keep timing identical; log costs, call completion, cancellations, complaints and mature returns. Finance supplies actual margins. Review operations after one week; expand only after mature outcomes demonstrate net benefit.
'''
    (ROOT/'memo.md').write_text(memo)
    print('Wrote evidence/report.md and memo.md from final metrics')
if __name__=='__main__':main()
