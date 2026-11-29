# GraphGuard — Frozen Evaluation Protocol

Frozen before any machine-learning evaluation on the held-out period.
No model, feature, threshold or procedure changes are permitted after
this file is committed, except to fix a confirmed bug. Any such fix
must be documented here, with its reason, before the final evaluation.

## Data partitions
| Partition | Steps | Use |
|---|---|---|
| Training | 1–299 | Model fitting |
| Validation | 300–354 | Exploratory development (used repeatedly) |
| Held-out test | 355–743 | Final evaluation, run exactly once |

## Primary model: preauthorization Random Forest
- Implementation: `ml/preauth_baseline.py`
- Features: type (one-hot), amount, oldbalanceOrg, oldbalanceDest
- Excluded: newbalanceOrig, newbalanceDest (unknown before authorization)
- Training sample: all training-period fraud + 100,000 legitimate
  training transactions sampled with random_state=42
- RandomForestClassifier(n_estimators=50, max_depth=12,
  min_samples_leaf=5, random_state=42, n_jobs=2)
- Decision threshold: 0.80
- The model is trained on steps 1–299 only; it is not retrained on
  validation data before testing.

## Secondary results (reported, clearly labelled)
- Full-balance model: primary features + `full_balance_attempt`
  (`ml/balance_features.py`; TRANSFER/CASH_OUT with
  |amount − oldbalanceOrg| ≤ 0.01 and oldbalanceOrg > 0).
- Standalone full-balance rule (no model).
- These are reported as evidence of a PaySim simulation artifact,
  not as realistic fraud-detection performance.

## Metrics
- Confusion matrix (TP, FP, TN, FN), precision, recall, F1
- Average precision (threshold-independent)
- Per-type results for TRANSFER and CASH_OUT
- Validation and test results reported side by side

## Procedure
1. Run the held-out evaluation script once.
2. Record the full console output in `docs/` and commit it.
3. Do not change the model, features or threshold in response to
   test results. Any later experiment must be reported as post-test
   and exploratory.

## Known limitations of the held-out period
- Steps 355–743 were not used to train or tune the machine-learning
  models. However, earlier Java rule-based work used steps 1–500 for
  development and 501–743 for evaluation (`docs/evaluation-baseline.md`),
  including inspection of missed fraud. The test period is therefore
  not fully unseen by the developer.
- The 0.80 threshold and feature choices were made using the
  validation period, which was used for many experiments.
- PaySim is synthetic; results do not establish real-world performance.