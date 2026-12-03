# Decisions and progress

- Ruling: proceed without interview/approval gates because the brief explicitly delegates ambiguity and requires completion. Use inline implementation with one fresh final reviewer; tighter shared model/API state makes repeated implementer handoffs unnecessary.
- Ruling: this folder has no git repository or existing code. Initialize a private local feature branch in place; no additional worktree needed for a new isolated project. No remote/publishing.
- Ruling: official submission form not supplied (8 original files inspected); provide a completed replacement, flag missing original, never pretend to submit externally.
- Ruling: keep raw inputs out of version control, include inference artifacts and minimal references locally; retraining requires original private pack. predictions.csv explicitly tracked.
- Ruling: no automatic hold, because return probability does not identify hold benefit. Recommend cost-positive confirmation calls, dispatch on schedule.
- Pre-flight: training and API consume identical prepare_features and Predictor contracts; economics centralized in recommend. Final artifact and reported holdout estimator are distinct, explicitly versioned.
- Task 1: implemented shared features, deduplication, monetary repair and policy; 8 initial tests passed. Two development quarters selected C=0.1 logistic regression; boosted trees were weaker. Frozen Apr-Jun holdout AUC 0.7882, AP 0.4179. Forecast written and hashed before predictions generation (see evidence/prediction_manifest.json).
- Task 2: implemented FastAPI endpoint, strict request validation and employee screen. Initial combined suite: 21 passed. Tests cover malformed JSON, unknown references, excluded-field invariance, policy and full CSV/batch parity.
- Ruling: call economics use policy pilot effect as scenario only. Final model refits all 10,504 distinct historical orders; its training metrics are not reported as validation. Customer-cluster bootstrap holds repeated customers together; it does not quantify causal-effect or future-drift uncertainty.
