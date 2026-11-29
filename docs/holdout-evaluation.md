# GraphGuard — Held-Out Evaluation (Steps 355–743)

Run once under the frozen protocol (`docs/evaluation-protocol.md`,
commit 68c5b25) using `ml/evaluate_holdout.py` (commit 6abe7b8).
Raw output: `docs/holdout-results.txt`. No tuning was performed after
this run.

## Reproduction gates
Before scoring the test period, the script confirmed that all three
methods reproduced their frozen validation confusion matrices exactly,
and that the test window contained 1,293,523 transactions and 4,258 frauds.

## Primary model: preauthorization Random Forest

| Metric | Validation (300–354) | Test (355–743) |
|---|---:|---:|
| TP / FP / FN | 391 / 195 / 171 | 3,052 / 363 / 1,206 |
| Precision | 0.667 | 0.894 |
| Recall | 0.696 | 0.717 |
| F1 | 0.681 | 0.796 |
| Average precision | 0.706 | 0.827 |
| Fraud rate | 0.055% | 0.329% |
| False positives per 10k legitimate | 1.90 | 2.82 |

| Type | Validation recall | Test recall | Test false positives |
|---|---:|---:|---:|
| TRANSFER | 98.9% | 98.6% | 354 |
| CASH_OUT | 40.2% | 44.8% | 9 |

## Secondary results (PaySim artifact)

| Method | Validation F1 | Test F1 | Test false positives |
|---|---:|---:|---:|
| Full-balance Random Forest | 1.000 | 0.998 | 0 |
| Standalone full-balance rule | 0.995 | 0.986 | 0 |

## Interpretation
- Recall was stable (0.70 → 0.72), which is the clearest evidence of
  generalization because recall does not depend on class prevalence.
- The higher test precision and F1 are mainly a prevalence effect: the
  test period has about six times the fraud rate of validation. The
  false-positive rate actually increased (1.90 → 2.82 per 10,000).
  Average precision is also prevalence-dependent.
- The CASH_OUT weakness identified during validation reproduced on the
  test period (44.8% recall). Almost all false positives remain TRANSFERs.
- The full-balance shortcut remained near-perfect on unseen data, so it
  is a stable property of the PaySim generator rather than validation
  overfitting. It is not evidence of real-world performance.

## Limitations
- Steps 355–743 were seen during earlier Java rule-based work (see the
  evaluation protocol), so the test period was not fully unseen.
- PaySim is synthetic and its fraud behaviour is unusually regular.