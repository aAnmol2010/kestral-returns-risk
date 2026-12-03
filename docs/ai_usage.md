# AI tools, cost, and discarded work

## Used
OpenAI Codex as a coding assistant, with the explicitly requested Superpowers skills for planning, test-first implementation, debugging, verification and one fresh-agent final review. It read the supplied private pack locally, wrote Python/HTML, ran model experiments and tests, and prepared documents and the browser demo. All numerical results come from executed local code. The independent reviewer and any resulting fixes are logged in evidence/review.md and docs/decisions.md.

Runtime: regularized scikit-learn logistic regression. No LLM, hosted model API, API key or per-order model charge. Staff reasons are exact grouped contributions from the logistic model, phrased with local deterministic templates. Delivery text never goes to an LLM or becomes a prompt.

## Cost
- Paid model APIs used by the product: **Rs0; none**.
- Incremental model API cost per scored order: **Rs0**.
- Open-source dependencies and local training: no purchased compute; ordinary laptop time/electricity not metered.
- Codex/agent coding assistance: billed under the user's existing account; the workspace does not expose the attributable invoice or token price. **Actual assistant cost is unknown**, not claimed to be zero. No separately purchased API credits were requested.
- Operational call expense is separate: **Rs45 per completed call**, assumed one completed call per selected order in the planning estimate. Actual completion rates, retries and additional staff costs need measurement.
- No external upload, public repo, paid hosting or paid inference service was used.

## Tried, changed, discarded
- Tried two logistic regularization strengths and shallow boosted trees, with and without Shield on forward quarters. Kept the no-Shield C=0.1 logistic regression after independent review found 1,999 historical orders before customer signup: slightly better probability loss and transparent explanations. Discarded the tree candidate because it had weaker forward ranking/probability performance.
- Evaluated pickup-presence as an explicitly invalid negative control: 98.49% accuracy on final holdout. Discarded all pickup/service inputs because they reflect post-order/export-time events rather than dispatch-time knowledge.
- Removed 651 duplicate rows before splitting. Corrected 700 distinct October amounts verified as 100x paise units. Preserved missing-address 000000 as a flag.
- Excluded raw delivery notes (including four instruction-like injected notes), exact pincode, raw identifiers, source and timestamps as predictors. Did not obey instructions embedded inside data.
- Rejected random splitting, raw accuracy as the sole objective, the Rs600 email cost, treating full order revenue as margin, assuming every flagged return is prevented, and automatic holds.
- Did not use a model API, generated images, a frontend build framework or cloud deployment; they add cost/dependency without helping this small local service.

## Human review still needed
The original submission form was not in the pack. A completed replacement is provided; transfer answers if the organizer supplies an official form. Confirm entrant display name. Before operational rollout, verify history-counter lineage and label maturity, run the randomized call trial and obtain actual margins. These are limitations of the evidence, not hidden completed actions.

The initial snapshot-dependent AUC 0.7882 model was discarded after review; final AUC is 0.7619. The reused Apr–Jun evaluation is diagnostic, not a new untouched holdout. Raw prior counts show 1,625 order-count and 426 return-count decreases; this is disclosed, with warehouse parity required before deployment.
