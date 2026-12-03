# Decisions and progress

- Ruling: proceed without interview/approval gates because the brief explicitly delegates ambiguity and requires completion. Use inline implementation with one fresh final reviewer; tighter shared model/API state makes repeated implementer handoffs unnecessary.
- Ruling: this folder has no git repository or existing code. Initialize a private local feature branch in place; no additional worktree needed for a new isolated project. No remote/publishing.
- Ruling: official submission form not supplied (8 original files inspected); provide a completed replacement, flag missing original, never pretend to submit externally.
- Ruling: keep raw inputs out of version control, include inference artifacts and minimal references locally; retraining requires original private pack. predictions.csv explicitly tracked.
- Ruling: no automatic hold, because return probability does not identify hold benefit. Recommend cost-positive confirmation calls, dispatch on schedule.
- Pre-flight: training and API consume identical prepare_features and Predictor contracts; economics centralized in recommend. Final artifact and reported holdout estimator are distinct, explicitly versioned.
