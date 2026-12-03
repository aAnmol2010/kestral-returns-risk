# Submission form — completed replacement

The supplied folder contains eight source files and no official submission form or form URL. This file covers the requested fields; no external form has been submitted.

## Entrant and task
Entrant: Anmol Narayan (workspace account name; confirm name when submitting). Task: Kestrel Home Returns Risk, Variant A. Implementation: local Python/sklearn/FastAPI service.

## Pre-submission forecast (recorded before predictions.csv generation)
Expected hidden ROC-AUC: approximately 0.76, planning range 0.70–0.82. Expected average precision: approximately 0.38, planning range 0.31–0.45. Expected Brier score: approximately 0.088. Expected accuracy at 0.5: about 89%; 95% is not supported. These ranges are judgments about future-month drift, not guaranteed statistical intervals.

Why: deduplicated, dispatch-safe chronological validation; model selection on Oct–Dec 2025 and Jan–Mar 2026, Apr–Jun 2026 diagnostic holdout (previously inspected before availability correction). Holdout AUC 0.7619, AP 0.3769; returns 11.52%. Customer-cluster bootstrap intervals are in evidence/metrics.json. Test labels are unavailable and were never inferred from service data. The scoring metric was not specified, so ranking, calibration and threshold metrics are all supplied.

## Deliverables
Predictions: predictions.csv, exactly order_id,score; one row per supplied test order. Service: README.md; POST /predict and employee screen at /. Evidence: evidence/report.md plus CSV/JSON outputs. Memo: memo.pdf (one page) and memo.md. Recording: demo.webm (captioned actual browser walkthrough, under three minutes).

## Decision and economics
Recommend on-time dispatch, with optional confirmation calls above 11.18% risk. No automatic holds. Use Rs1,150 per return, Rs45 per call and 35% assumed prevention. Shield benefits remain intact. Trial the call policy before claiming savings; margin and hold effectiveness are missing.

## AI, cost and discarded work
Used OpenAI Codex with the user-invoked Superpowers workflow for analysis, code, documentation, tests and a final independent code review. No model API inside the service, no paid API keys, zero per-order API cost. Coding-assistant subscription/token charges are not exposed to this workspace; actual attributable cost is unknown, not claimed to be zero. Open-source local training has no purchased compute. Discarded future-service signals, raw delivery notes, random splits, duplicate rows, and unproven automatic holds. Candidate results and the tree decision are in evidence/development.csv and evidence/selection.json.

## Assumptions, privacy and limitations
Official form missing; replacement supplied. Labels assumed mature; exact return-window and finalization dates absent. Shield status is an inconsistent current snapshot and is excluded from the shipped model. An availability-audit revision followed initial holdout inspection; updated holdout metrics are diagnostic, not a fresh untouched test. Prior counters also show inconsistent longitudinal histories; warehouse lineage must be checked. Policy/source terminology is inconsistent; neither source nor legacy resolution timestamps are model inputs. Raw input pack excluded from Git; private inference references, predictions and evaluation records must remain within the engagement team. This is a local pilot, not a warehouse integration. No external submission, public hosting, or remote upload was performed.
