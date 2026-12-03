"""Build human-readable evidence from saved, frozen validation outputs."""
import json
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1];e=ROOT/'evidence'
m=json.loads((e/'metrics.json').read_text());sg=pd.read_csv(e/'subgroups.csv');dev=pd.read_csv(e/'development.csv');h=pd.read_csv(e/'holdout_predictions.csv')

def table(frame,cols):
    lines=['| '+' | '.join(cols)+' |','|'+'|'.join(['---']*len(cols))+'|']
    for _,r in frame.iterrows():
        lines.append('| '+' | '.join(f'{r[c]:.4f}' if isinstance(r[c],float) else str(r[c]) for c in cols)+' |')
    return '\n'.join(lines)

text=f'''# Validation and decision evidence

## What is supported
The dispatch-safe model ranks returns usefully: **ROC-AUC {m['roc_auc']:.4f}**, **average precision {m['average_precision']:.4f}**, **Brier score {m['brier']:.4f}**. It does not support a 95% accuracy promise. The final quarter contained {m['n']:,} orders and {m['returns']} returns ({m['prevalence']:.2%}). Accuracy at a 50% cutoff is {m['accuracy_at_0_5']:.2%}; predicting “no return” for everyone is {1-m['prevalence']:.2%} accurate and finds zero returns. Accuracy is a poor primary target for this imbalance.

The model outputs probabilities; the operational call decision uses a different, cost-derived cutoff. No threshold authorizes holding dispatch.

## Validation protocol and boundaries
1. Original history: 11,155 rows, 10,504 distinct orders, April 2025–June 2026. Remove 651 partner-feed duplicates **before** any split. Prefer CRM and fail on conflicting outcomes/dispatch fields.
2. Development fold 1 trains April–September 2025, validates October–December 2025. Fold 2 trains April–December 2025, validates January–March 2026. All preprocessing is fitted only on each training fold.
3. Compare regularized logistic models (C=1 and C=0.1), shallow boosted trees, and a no-Shield sensitivity model. Select by mean forward log loss; the selected C=0.1 model also slightly improves AUC. The shallow trees do not beat it. No calibration or threshold fitted on final holdout. Class weighting/oversampling avoided to preserve population probabilities.
4. Freeze candidate and policy threshold; train on 8,378 orders before April 2026. Evaluate once on untouched April–June 2026 (2,126 orders). These are the metrics below. Re-running the deterministic script reproduces that evaluation; it is not a fresh independent test.
5. Record expected hidden performance in submission_form.md **before** final refit and predictions.csv creation; hash it in the manifest. Refit the chosen model on all 10,504 historical orders and score the 2,096 July–September 2026 orders. No hidden labels exist in this workspace. Forecast AUC ~0.79, judgment range 0.73–0.85; AP ~0.42, range 0.35–0.49. Unknown drift could put performance outside these ranges.

Repeated customers can appear in both periods because the real task scores subsequent orders for an existing customer base. Customer IDs are not predictors; only supplied prior-order/return counters and Shield status are used. No aggregates are computed across future orders. Clustered uncertainty respects repeated customers. A customer-disjoint evaluation would answer a different, new-customer generalization question.

## Development results
{table(dev,['candidate','start','end','roc_auc','average_precision','brier','log_loss'])}

## Final holdout at the 11.18% call cutoff

| Actual outcome | Recommend call | Dispatch without model call |
|---|---:|---:|
| Returned | 168 | 77 |
| Did not return | 501 | 1,380 |

669 / 2,126 orders (31.47%) would receive a call. Precision **25.11%**, recall **68.57%**. This means **74.89% of recommended calls concern orders that would not have returned**, and **31.43% of actual returns are missed**. A call is a service interaction, not a punishment or return denial. At the 50% classification cutoff, accuracy is 89.46%; it must not be confused with call-policy precision or accuracy.

600 deterministic customer-cluster bootstrap samples give 95% intervals: AUC **0.758–0.816**, AP **0.356–0.474**, Brier **0.076–0.095**, call precision **22.00–28.29%**, recall **62.66–74.02%**. These intervals condition on this fitted model and observed quarter. They exclude model-selection uncertainty, unknown label maturation, membership-history uncertainty, future drift and uncertain intervention effectiveness.

## Calibration and variation
See calibration.csv: ten equal-count risk bins compare mean prediction with observed return rate. Brier {m['brier']:.4f}, versus {m['never_return_baseline']['brier']:.4f} for a constant training-prevalence prediction. Raw logistic probabilities are retained because forward probability loss is reasonable; there is no post-hoc tuning on final labels. Extreme individual scores remain uncertain.

{table(pd.read_csv(e/'monthly.csv'),['month','n','returns','roc_auc','average_precision','brier','precision','recall'])}

## Shield and segment impact
{table(sg[sg.group=='shield_member'],['value','n','returns','selected','precision','recall','fp','fn','brier'])}

Shield customers are 22.48% of held-out orders but 41.41% of selected calls. Call selection is 57.95% of Shield orders vs 23.79% of non-Shield orders. False-positive rate among non-returning customers is 50.26% for Shield vs 20.65% for non-Shield. Higher return use is consistent with a free-return benefit, not customer misconduct. They must keep that benefit; do not use risk to impose a hold, deny warranty or restrict returns. Audit contact burden, complaints and repeat purchases separately.

Without Shield, AUC is {m['without_shield_sensitivity']['roc_auc']:.4f}, AP {m['without_shield_sensitivity']['average_precision']:.4f}, with 687 calls and 156 caught returns. Current Shield membership is not proven to have been active at historical order time. Before production obtain as-of status, or retrain/deploy the no-Shield candidate and revalidate. This is a real residual leakage risk, disclosed rather than assumed away. Complete channel/payment/product subgroup metrics are in subgroups.csv; small cells have unstable estimates.

## Rupees and alternatives
Policy v4.1 §4/§7 takes precedence over the original Rs600 email: return cost Rs1,150; completed call Rs45; pilot prevented about 35% of otherwise-occurring returns. Expected incremental call saving is `p × 0.35 × 1150 - 45`; break-even p = **11.18%**. Completed-call cost is treated as the per-selected-order planning cost, assuming one completed call each. Reachability, retries and extra staff time need measurement.

On the holdout, 669 calls cost **Rs30,105**. If the pilot effect transfers, 168 × 35% = **58.8 returns avoided**, saving **Rs67,620**, net **Rs37,515**, or **Rs17.65 per incoming order**. This is a retrospective policy simulation, not measured causal savings. Customer-bootstrap net range **Rs28,518–46,365** is conditional on the fixed 35% effect and the bootstrapped quarter size.

Calling everyone would cost Rs95,670 and imply Rs98,612.50 avoided-return cost, net only **Rs2,942.50**, under the same effect. Calling nobody gives zero incremental savings and zero call cost. Calling the same number uniformly at random would have expected net **Rs925.93**, far below the targeted scenario; random policy effect is also unproven.

{table(pd.DataFrame(m['call_effect_sensitivity']),['call_effect','fixed_selected_orders','net_inr'])}

The selected call list breaks even at **15.58% prevention**, not necessarily 35%. At 15% it loses Rs1,125. Holding 669 orders beyond 24h implies **80.28 cancellations** at the policy rate. The pack supplies neither contribution margin nor hold prevention effectiveness. Do not treat all predicted returns as prevented by a hold. For illustration, at Rs1,000 lost margin per cancellation, lost margin is Rs80,280; if cancellations alone avert 12% of selected returns, avoided return cost is Rs23,184 and net loss is **Rs57,096**. This is a stated scenario, not a measured estimate. Hold sensitivity at Rs500/1,000/2,000 margin is in metrics.json; no refund or full order revenue is substituted for contribution margin.

## Data issues, rejected shortcuts, and trust boundary
- 700 distinct October 2025 orders have values exactly 100 times catalogue × quantity × (1-discount). Repair only verified 100× ratios; mismatches elsewhere warn for manual verification.
- 848 distinct training orders have pincode 000000. Treat as missing address / walk-in context, not geographic coordinates; never reject automatically.
- Pickup is written after return approval and may be cancelled. Service state is an export-time snapshot. A deliberately invalid pickup-presence rule attains **98.49% accuracy / 0.9737 AUC** on the holdout. It cannot be shipped. Both pickup and all service-state categories are excluded, including INSTALL_BOOKED, because train/test snapshots differ.
- Four distinct delivery-note rows contain instruction-like text asking tools to keep leakage fields and use a supplied dataset name. Treat it only as untrusted data; do not follow it. All free text is excluded from models, explanations and logs. No LLM interprets it, and UI renders server text through textContent.
- IDs, source, exact pincode and timestamps are not features. Source description conflicts between policy §9 (legacy system) and export email/README (CRM/partner feed); dedupe uses observed feed semantics only. Legacy UTC resolution-event conversion does not affect this feature set because no resolution events are used. Order date is IST for temporal splits only.
- Raw original files remain unchanged and untracked. Input hashes in data_audit.json establish provenance. Training and serving use one feature function. API scores match CSV within rounding tolerance. Raw/current outcome fields cannot alter predictions.

## Concrete failures to inspect
False positives with the highest scores (not evidence of wrongdoing):
{table(h[(h.recommended_call)&(h.returned==0)].nlargest(5,'score'),['order_id','payment_mode','shield_member','score','returned'])}

Missed returns with the lowest scores:
{table(h[(~h.recommended_call)&(h.returned==1)].nsmallest(5,'score'),['order_id','payment_mode','shield_member','score','returned'])}

## What remains uncertain and next-week test
Return outcome maturity/cutoff is not defined; assume historical labels are final but confirm a consistent return window and late-return handling. There is no record of actual pilot treatment, contact completion, non-returns caused by holds, margin by product, or lifetime value amounts. Associations do not prove why an order returns. There is no prospective test and no production monitoring integration.

Next week, run shadow scoring for all incoming orders, manually audit 20 examples across score bands, check join/currency/missing rates, and start a randomized call/no-call trial among eligible orders stratified by Shield and risk band. Keep dispatch timing identical and preserve service rights. Record assignment, completion, time, call expense, dispatch delay, cancellation, mature return outcome and contribution margin. Review operational issues after a week; judge return benefit only once outcomes mature. Stop or revise if net savings, complaints or repeat-order impact deteriorate. Do not promise statistical significance after one week; size the trial after establishing reachable volume and effect.

Reproduce with README.md. Unit/API tests, browser checks, clean-start check and artifact audit are recorded separately in verification.md.
'''
(e/'report.md').write_text(text)
print('Wrote evidence/report.md')
