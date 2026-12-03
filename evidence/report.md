# Final model: validation, failures and decision evidence

## Result and validation honesty
The shipped **no-Shield** model gives ROC-AUC **0.7619**, average precision **0.3769**, Brier score **0.0876** and accuracy at 0.5 **89.18%** on 2,126 April–June 2026 orders (245 returns, 11.52%). Predicting “no return” always is already 88.48% accurate and catches zero returns. A 95% accuracy promise is unsupported.

**This is a chronological diagnostic evaluation, not a newly untouched final test.** The first model used snapshot Shield status and was tested on this quarter. An independent audit then found 1,999 historical orders predated customer signup. We removed Shield for information-availability reasons, chose regularization using only the two earlier development quarters, and re-evaluated on the already-inspected quarter. Disclosing that reuse matters. A new prospective cohort is needed for independent confirmation; no hidden outcomes were available.

The original snapshot-dependent model's 0.7882 AUC and Rs37,515 cost scenario are **discarded benchmarks**, not the final submission result. They are retained in discarded_snapshot_metrics.json, original_development.csv, original_selection.json and original_forecast.md to make the change auditable. The shipped model is logistic_strong_no_shield; trained state explicitly excludes Shield and a regression test proves changing membership cannot change its score.

## Split and selection
- Dedupe 11,155 source rows to 10,504 orders before splitting, remove 651 re-imports, prefer CRM and fail on conflicting labels/dispatch data.
- Fold 1 trains April–September 2025, validates October–December. Fold 2 trains April–December 2025, validates January–March 2026. Fit preprocessing separately within each training fold.
- Compare C=1 and C=0.1 logistic models and shallow boosted trees. The availability correction makes only no-Shield variants eligible. Select the logistic candidate by mean development log loss; the no-Shield tree does not meet the predeclared material-gain test. No final-quarter threshold or calibration optimization is performed. No class rebalancing is used, so probabilities target observed prevalence.
- Fit 8,378 pre-April orders for the diagnostic evaluation. Refit the chosen model on all 10,504 historical orders for the 2,096 July–September scores. The shipped estimator and evaluation estimator are distinct.
- Write the revised forecast in submission_form.md before overwriting predictions.csv; manifest records the form/model/prediction hashes. Expected hidden AUC about 0.76 (judgment range 0.70–0.82); AP about 0.38 (0.31–0.45). These are planning estimates, not guaranteed confidence bounds.

Repeated customers may cross time boundaries because this task scores subsequent orders of an existing customer base. IDs are never predictors and no aggregates are calculated using future orders. A customer-disjoint split would instead test new-customer generalization.

| candidate | start | end | roc_auc | average_precision | brier | log_loss |
|---|---|---|---|---|---|---|
| logistic | 2025-10-01 | 2026-01-01 | 0.7684 | 0.3426 | 0.0846 | 0.2929 |
| logistic_strong | 2025-10-01 | 2026-01-01 | 0.7695 | 0.3438 | 0.0845 | 0.2924 |
| boosted | 2025-10-01 | 2026-01-01 | 0.7623 | 0.3216 | 0.0849 | 0.2948 |
| logistic_no_shield | 2025-10-01 | 2026-01-01 | 0.7466 | 0.3063 | 0.0875 | 0.3024 |
| logistic_strong_no_shield | 2025-10-01 | 2026-01-01 | 0.7474 | 0.3079 | 0.0872 | 0.3016 |
| boosted_no_shield | 2025-10-01 | 2026-01-01 | 0.7386 | 0.2861 | 0.0878 | 0.3048 |
| logistic | 2026-01-01 | 2026-04-01 | 0.7749 | 0.3945 | 0.0867 | 0.3001 |
| logistic_strong | 2026-01-01 | 2026-04-01 | 0.7747 | 0.3932 | 0.0868 | 0.3001 |
| boosted | 2026-01-01 | 2026-04-01 | 0.7735 | 0.3688 | 0.0883 | 0.3031 |
| logistic_no_shield | 2026-01-01 | 2026-04-01 | 0.7602 | 0.3702 | 0.0885 | 0.3068 |
| logistic_strong_no_shield | 2026-01-01 | 2026-04-01 | 0.7602 | 0.3686 | 0.0885 | 0.3069 |
| boosted_no_shield | 2026-01-01 | 2026-04-01 | 0.7641 | 0.3628 | 0.0889 | 0.3068 |

## How often it fails
Call cutoff is fixed from policy: 45 / (0.35 × 1150) = **11.18%**. This is distinct from the 50% cutoff used for accuracy.

| Actual outcome | Recommend call | Dispatch without model call |
|---|---:|---:|
| Returned | 156 | 89 |
| Did not return | 531 | 1,350 |

Recommend **687/2126 calls (32.31%)**, precision **22.71%**, recall **63.67%**. **77.29% of calls concern non-returns** and **36.33% of returns are missed**. These are outcomes before any new intervention, not outcomes caused by making calls. The service never automatically holds an order or changes return rights.

600 deterministic customer-cluster bootstrap resamples give 95% intervals: AUC **0.731–0.790**, AP **0.317–0.429**, Brier **0.079–0.098**, precision **19.65%–25.57%**, recall **57.62%–69.17%**. They preserve repeated-customer clusters but condition on this fitted model and quarter. They do not cover model selection, reused holdout, feature lineage, label maturity, future drift or call-effect uncertainty.

Calibration.csv reports ten equal-count bins of mean prediction vs actual return rate. Brier is 0.0876, compared with 0.1020 for a constant training-prevalence prediction. Raw logistic probabilities are retained; extreme individual estimates remain uncertain.

| month | n | returns | roc_auc | average_precision | brier | precision | recall |
|---|---|---|---|---|---|---|---|
| 2026-04 | 705 | 85 | 0.7719 | 0.4121 | 0.0896 | 0.2422 | 0.6353 |
| 2026-05 | 722 | 83 | 0.7642 | 0.3558 | 0.0894 | 0.2199 | 0.6386 |
| 2026-06 | 699 | 77 | 0.7471 | 0.3838 | 0.0838 | 0.2197 | 0.6364 |

## Shield and segment impact
Shield is excluded from scoring but the available snapshot is used to audit segment impact; these group labels themselves may be historically inaccurate.

| value | n | returns | selected | precision | recall | fp | fn | brier |
|---|---|---|---|---|---|---|---|---|
| N | 1648 | 147 | 531 | 0.1864 | 0.6735 | 432 | 48 | 0.0705 |
| Y | 478 | 98 | 156 | 0.3654 | 0.5816 | 99 | 41 | 0.1465 |

Snapshot Shield orders are 22.48% of evaluation orders and 22.71% of calls. Call rates: 32.64% Shield vs 32.22% non-Shield. False-positive rates among non-returns: 26.05% vs 28.78%. Model blindness to membership does not guarantee equal impact. Free-return use is not misconduct. Preserve Shield/warranty benefits and monitor contact burden, complaints and repeat purchases. Full channel/payment/product results are in subgroups.csv; small groups have unstable estimates.

## Rupees and alternatives
Policy v4.1 §4/§7 controls: **Rs1,150 per return**, **Rs45 per completed call**, pilot prevention **35%**. The email's Rs600 is superseded. Incremental call saving is `p × 0.35 × 1150 - 45`. Planning assumes one completed call for every selected order; actual reachability, retries and staffing need measurement.

For this evaluation list, 687 calls cost **Rs30,915**. Under a transferable 35% effect, 156 × 35% = **54.6 returns avoided**, saving **Rs62,790**, net **Rs31,875**, or **Rs14.99 per incoming order**. This is observational policy simulation, not realized or causal savings. Cluster bootstrap range **Rs23,104–40,598** is conditional on the fixed 35% effect and varying bootstrapped cohort size.

Calling everyone implies **Rs2,942.50 net**, calling nobody gives zero incremental cost/saving, and calling the same number uniformly at random implies **Rs950.85 net**, under the same assumptions.

| call_effect | fixed_selected_orders | net_inr |
|---|---|---|
| 0.0000 | 687.0000 | -30915.0000 |
| 0.1500 | 687.0000 | -4005.0000 |
| 0.2500 | 687.0000 | 13935.0000 |
| 0.3500 | 687.0000 | 31875.0000 |
| 0.5000 | 687.0000 | 58785.0000 |

This selected list breaks even at **17.23% prevention**. At 15% effect, net is **Rs-4,005**. Long holds on the same list imply **82.44 cancellations** at the 12% policy rate. Actual contribution margins and hold effectiveness are unknown. At an illustrative Rs1,000 margin per cancellation, lost margin is Rs82,440. If cancellations alone avert 12% of selected returns, return cost avoided is Rs21,528 and net is Rs-60,912. These are explicit scenarios, not a hold-effect estimate. Do not substitute full revenue/refunds for margin. Further Rs500/1,000/2,000 margin scenarios are in metrics.json.

## Data quality and rejected shortcuts
- 700 distinct October orders have values exactly 100 times catalogue × quantity × (1-discount). Correct only catalogue-confirmed ratios, warn on other mismatches. Original source bytes are unchanged.
- 848 distinct history orders use 000000. It is a missing-address/walk-in flag, not geography; no automatic rejection.
- Signup follows order date in 1999 history rows (455 marked Shield), 131 evaluation rows, and 18 test rows. Signup is not a membership-start date. Shield is therefore excluded; no as-of guarantee is invented.
- Prior counts are supplied dispatch fields, but the audit finds 1625 prior-order and 426 prior-return decreases across 4373 successive customer transitions. Resets/scope/lineage are unresolved. Retain the pack's declared prior-field semantics for this task, explicitly require warehouse parity before rollout; this is not proof of target leakage.
- Pickup is written after return approval, sometimes later cancelled. Service state is an export-day snapshot. The invalid pickup-presence rule attains **98.49% accuracy / 0.9737 AUC**. Discard all service/pickup columns, including INSTALL_BOOKED, because availability differs by snapshot.
- Four distinct delivery notes contain instructions aimed at automated tools. They are untrusted data, not authority. Raw notes are excluded from model, explanations and request logs; no LLM receives them. UI uses textContent.
- IDs, source, exact pincode and timestamps are not predictors. Order dates are IST for splitting only. Policy §9's legacy-source meaning conflicts with observed CRM/partner-feed rows and the email: use source only to prefer CRM in duplicate records. Excluding resolution/service fields avoids relying on unconverted legacy UTC timestamps.
- Input checksums are in data_audit.json. Zero order-ID overlap between history and test. Shared features prevent train/serve skew; full CSV/batch parity and excluded-field invariance tests verify this. Raw pack is ignored by Git; references and row-level scores remain private engagement materials.

## Concrete failure examples
Highest-score false positives (no inference of customer wrongdoing):
| order_id | payment_mode | shield_member | score | returned |
|---|---|---|---|---|
| KO2609200 | prepaid_upi | N | 0.7609 | 0 |
| KO2609532 | cod | N | 0.7522 | 0 |
| KO2610247 | cod | N | 0.6097 | 0 |
| KO2609665 | prepaid_upi | N | 0.5791 | 0 |
| KO2609020 | cod | N | 0.5718 | 0 |

Lowest-score missed returns:
| order_id | payment_mode | shield_member | score | returned |
|---|---|---|---|---|
| KO2608658 | emi | N | 0.0175 | 1 |
| KO2609858 | emi | N | 0.0263 | 1 |
| KO2609374 | prepaid_upi | Y | 0.0287 | 1 |
| KO2609808 | prepaid_card | Y | 0.0309 | 1 |
| KO2610213 | emi | Y | 0.0317 | 1 |

## Next week and remaining uncertainty
Return maturity/cutoff is undefined; assume supplied historical outcomes are final, then confirm a consistent window and late-return handling. There is no order-level pilot treatment, contact completion, margin or lifetime-value data. No prospective test exists. History counter semantics and delivery snapshot parity require checking; signup inconsistencies are a further reason to keep this in shadow mode first.

Run shadow scoring and manually audit 20 orders across risk bands. Validate fields/currency/join coverage and counter lineage. If parity is acceptable, randomize eligible orders to a call or normal dispatch, stratified by risk and verified Shield status. Keep dispatch timing and customer rights identical. Log assignment, call completion/expense, dispatch delay, cancellations, complaints, repeat orders, mature returns and contribution margin. Review operational issues in one week, but judge benefit only after returns mature; do not claim significance from one week's small trial. Size expansion based on reachable volume and observed effect. Stop or revise if service burden or net value deteriorates.

Reproduce using README.md. Final regression, browser, clean-start, memo and recording checks are in verification.md. Independent initial-review findings and final disposition are in review.md and docs/decisions.md.
