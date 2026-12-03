# Kestrel Home · Returns Risk

A local return-risk scorer and employee dispatch screen. **No API keys, model API, paid service or Node build required.** A pretrained model is included. Higher scores mean greater estimated return probability; scores do not automatically hold orders.

Final no-Shield model, chronological diagnostic evaluation: **ROC-AUC 0.7619 · AP 0.3769 · Brier 0.0876**. Accuracy at 0.5 is **89.18%**, not 95%. The policy recommends confirmation calls above **11.18%** risk while keeping dispatch on time. [Read the evidence](evidence/report.md) and [one-page memo](memo.pdf).

## Start on a clean machine

Requirements: **Python 3.12**, internet access for the initial open-source package install, approximately 500 MB free disk space. The repository and artifacts must stay private under the supplied policy. Clone/copy this private submission into a local directory, then:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn kestrel.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Windows PowerShell: use `py -3.12 -m venv .venv`, then `.venv\Scripts\Activate.ps1`; the remaining `python` commands are the same. If activation is restricted, run `.venv\Scripts\python.exe` directly.

Open **http://127.0.0.1:8000**. Choose an example and click **Assess return risk**. The screen makes a real request to `POST /predict`. API schema: http://127.0.0.1:8000/docs. Health check: http://127.0.0.1:8000/health. On the first launch, allow up to two minutes for fresh scientific-library imports; subsequent starts are faster. After dependencies are installed, startup and scoring work offline without the original data pack or any key. Stop with Ctrl+C. Port in use: choose `--port 8001` and open that port.

The local service has no authentication and deliberately binds only to localhost. It is a runnable evaluation/pilot, not a public deployment. Do not expose it publicly or load untrusted `.joblib` files. Default access logging is disabled; request records are not persisted. Missing model artifacts produce a readable 503 response with restoration instructions.

## Score a single order

The endpoint accepts one export-shaped JSON object. `artifacts/examples.json` has three copyable records. For example:

```bash
curl -s http://127.0.0.1:8000/predict \
  -H 'Content-Type: application/json' \
  -d '{"order_id":"DEMO-NEW","order_placed_at":"2026-07-10 10:00","customer_id":"NEW-CUSTOMER","sku":"KH-AF-01","sales_channel":"web","payment_mode":"cod","discount_pct":10,"qty":1,"order_value_inr":4679.10,"promised_delivery_days":5,"delivery_pincode":"411001","is_gift":"N","customer_prior_orders":2,"customer_prior_returns":0}'
```

Response fields: `order_id`, `score` (0–1 probability), `model_version`, `reasons` (grouped logistic contributions with staff-readable text), `recommendation` (action, no automatic hold, cost assumptions), `warnings`, and `limitations`. Reasons describe fitted associations, not causal explanations. Unknown customers warn; Shield is excluded, so reference membership does not affect the score; unknown SKUs are rejected for catalogue verification. Missing/invalid required values yield HTTP 422. Outcomes, notes, source, pickup and service fields are ignored. Pincodes must be six-character strings; `"000000"` is retained as a missing-address indicator. Order dates use `YYYY-MM-DD HH:MM` IST. History counters must represent only prior orders.

## Submission contents

| Deliverable | Location |
|---|---|
| All 2,096 test scores, exact sample shape | **predictions.csv** (tracked at repository root) |
| Working service and screen | kestrel/ and web/index.html |
| Validation, failures, uncertainty, costs | evidence/report.md and CSV/JSON files |
| One-page note to Ritu | memo.pdf and memo.md |
| Under-three-minute browser walkthrough | demo.webm (captioned, no slides) |
| Completed submission form replacement | submission_form.md |
| AI/tool cost and discarded approaches | docs/ai_usage.md |
| Decisions and implementation plan | docs/decisions.md, docs/superpowers/ |
| Reproduction and verification evidence | evidence/verification.md |

**The supplied pack did not include an official form or link.** `submission_form.md` is a completed replacement covering the brief, including the expected hidden score written before generating predictions. No external submission was made. If the organizer has a separate required form, transfer these answers there. The entrant name is inferred from the local account and should be checked at submission time.

## Reproduce training and predictions

Raw client files are deliberately not in Git. Copy the eight original files into the repository root; the provided UUID-prefixed names are accepted, as are canonical names `train.csv`, `test_unlabelled.csv`, `customers.csv`, `products.csv`, `sample_submission.csv`, `ops-policy.pdf`, `email-thread.txt`, `README.txt`. Input checksums are in `evidence/data_audit.json`.

```bash
source .venv/bin/activate
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m scripts.train
python -m scripts.write_report
```

Windows: set `OPENBLAS_NUM_THREADS=1` and `OMP_NUM_THREADS=1` in your environment before running `python -m scripts.train`.

Training takes a few minutes on a laptop. It deduplicates before splitting, corrects catalogue-verified 100× values, compares six candidates across two earlier temporal quarters, selects using earlier development quarters, records the forecast, refits on all history and writes predictions. It overwrites generated artifacts, evidence and the generated submission form; review those together after changing the model. The recording and memo describe the delivered v1 and must be updated if results change.

The final model uses 13 explicitly selected dispatch fields and catalogue attributes: payment, channel, product family, gift flag, discount, quantity, promised delivery days, prior order count, prior return count, smoothed prior return rate, normalized log order value, missing-address flag and warranty. Service events, pickup dates, notes and raw IDs are excluded. Product and customer joins use a minimal private reference artifact; it excludes city, address, signup date and free text. Shield is an inconsistent current snapshot and is excluded from the shipped model. An initial Shield-enabled model was evaluated before independent review found the issue. The revised Apr–Jun evaluation therefore reuses an inspected holdout and is diagnostic, not a fresh untouched test. Prior counters also have inconsistent histories; verify warehouse feature lineage before rollout.

## Tests and browser evidence

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m playwright install chromium
# With the local server running in another terminal:
python -m scripts.browser_verify
python -m scripts.record_demo
```

`browser_verify` checks the real browser/API flow at desktop and mobile sizes. `record_demo` saves an actual browser recording with timed explanatory captions, requiring roughly two minutes. No cloud browser or external model is used. Tests that compare the original private test file with predictions skip when the pack is absent; API/batch and schema checks still run. A separate clean-install test starts with only tracked files and no source pack.

## Operational boundary

At policy values, expected call saving is `score × 0.35 × ₹1,150 − ₹45`. The final holdout implies ₹31,875 net for 687 calls **if** the pilot effect transfers; this is not realized savings. A hold over 24 hours causes about 12% cancellations, while margin and hold effectiveness are unknown. Next week: shadow scoring and a randomized call trial, preserving dispatch timing and Shield rights; wait for mature return outcomes before claiming benefit. Complete risks and subgroup impact are in the evidence report.

No remote repository or deployment is configured. Keep predictions, inference references, validation records and the raw pack within the engagement team. All six deliverables are local artifacts; publishing or sending them is a separate action.
