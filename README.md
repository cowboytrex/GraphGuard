# GraphGuard

Fraud detection on financial transaction networks, combining **Java graph
algorithms** with a **Python / scikit-learn** machine-learning pipeline and
a leakage-aware, chronological evaluation.

GraphGuard asks two questions:
1. Do relationships between accounts (fan-in, multi-hop flows, rapid fund
   movement) help identify fraudulent transactions?
2. Does a fraud model stay reliable on later, unseen time periods?

## Results at a glance

Preauthorization Random Forest (features known *before* a transaction is
approved), trained on steps 1–299 and evaluated once on a held-out period:

| | Validation (steps 300–354) | Held-out test (steps 355–743) |
|---|---:|---:|
| Precision | 0.667 | 0.894 |
| Recall | 0.696 | 0.717 |
| F1 | 0.681 | 0.796 |

- **Recall generalized** to the held-out period. The higher test precision
  is mostly explained by a ~6× higher fraud rate in that period; the
  false-positive rate actually rose.
- **TRANSFER fraud is detected well (~99% recall); CASH_OUT fraud is not
  (~45%).** Missed CASH_OUT frauds drain the full balance at typical
  amounts, a relationship between two features that axis-aligned tree
  splits represent poorly.
- **Dataset caveat:** a single rule, "the transaction moves the sender's
  entire balance", scores near-perfectly in PaySim (test F1 0.986, zero
  false positives). This is treated as a simulator artifact, not as
  real-world performance.

Details: [held-out evaluation](docs/holdout-evaluation.md) ·
[evaluation protocol](docs/evaluation-protocol.md) ·
[temporal stability](docs/temporal-stability.md)

## Architecture

```mermaid
flowchart LR
    CSV[PaySim CSV<br/>6.36M transactions] --> J[Java engine]
    CSV --> P[Python ML pipeline]
    J --> L[TransactionDataLoader<br/>+ order validation]
    L --> G[TransactionGraph<br/>incoming / outgoing adjacency]
    G --> D[Graph & rule detectors]
    D --> E[Evaluation vs fraud labels]
    D --> S[GraphGuardServer<br/>REST API + web UI]
    P --> B[preauth_baseline.py<br/>chronological split, Random Forest]
    B --> A[Analyses & regression tests]
    B --> H[evaluate_holdout.py<br/>one-time test run]
```

## Technology

| Area | Tools |
|---|---|
| Graph engine & API | Java 17, Maven, JDK `HttpServer`, JUnit 5 |
| Machine learning | Python, pandas, scikit-learn, pytest |
| Front end | HTML / JavaScript investigation dashboard (`web/`) |
| Data | [PaySim](https://www.kaggle.com/datasets/ealaxi/paysim1) synthetic mobile-money transactions |

## Graph and rule detectors (Java)

All time windows are 24 simulation steps (≈ one simulated day).

| Detector | Pattern | Key data structures |
|---|---|---|
| `TimeAwareFanInAnalyzer` | ≥ 3 **distinct** senders to one receiver within the window | `HashMap<receiver, ArrayDeque>` for expiry, `HashSet` for distinct senders |
| `TemporalFanInOutDetector` | Many distinct senders into, or receivers out of, an account | Graph adjacency lists |
| `RapidFundMovementDetector` | TRANSFER into an account, then CASH_OUT of 80–100% of it within the window | Per-account `ArrayDeque` |
| `TimeAwareMultiHopDetector`, `MultiHopTracer` | A → B → C TRANSFER chains; depth-limited DFS with a visited set and increasing time steps | Adjacency lists, `HashSet` |
| `BalanceDepletionDetector` | Moves ≥ 95% of the sender's balance | — |
| `FraudDetectionService` | Weighted rule score (type, amount, account draining) → LOW / MEDIUM / HIGH | — |

**Finding:** in PaySim, graph patterns were rare among fraud and did not
improve the ML model. For example, a historical sender-count feature
added 4 true positives but 25 false positives on validation. The rule
scorer's HIGH RISK level is effectively the full-balance rule and uses a
post-transaction balance, so its strong earlier result
([rule baseline](docs/evaluation-baseline.md)) reflects the same artifact.

## Machine-learning model (Python)

- **Model:** `RandomForestClassifier(n_estimators=50, max_depth=12,
  min_samples_leaf=5, random_state=42)`, decision threshold 0.80.
- **Features:** transaction type, amount, sender balance before, receiver
  balance before. Post-transaction balances are **excluded** because they
  are not known when a payment is authorized.
- **Training data:** all fraud from steps 1–299 plus 100,000 sampled
  legitimate transactions (reproducible seed).

## Evaluation methodology

- **Chronological split:** train 1–299, validate 300–354, test 355–743,
  so the model never learns from the future.
- **Frozen protocol:** model, features, threshold and metrics were
  committed *before* the held-out run; the test period was evaluated
  exactly once, with automatic gates that refuse to score it unless the
  frozen validation results reproduce exactly.
- **Beyond a single score:** per-type metrics, false positives per 10,000
  legitimate transactions, and segment-level analysis to separate
  prevalence effects from model drift.

## Limitations

- PaySim is synthetic; its fraud follows a near-deterministic pattern, so
  scores are optimistic compared with real fraud.
- The validation period was used for many experiments; conclusions drawn
  there are exploratory.
- The held-out period was seen during earlier Java rule development, so
  it is not fully unseen by the developer.
- Twelve older detector checks in `src/test/java` are `main()` programs
  rather than JUnit tests and are run manually.

## Running the project

**Prerequisites:** Java 17+, Maven, Python 3, and the PaySim CSV saved
as `data/transactions.csv` (not committed; ~470 MB).

```bash
# Java: build and run unit tests
mvn test

# Java: start the investigation dashboard at http://127.0.0.1:8080
mvn -q compile
java -cp target/classes GraphGuardServer

# Python: set up and run tests
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install pandas scikit-learn pytest
python -m pytest ml -v

# Python: baseline and analyses
python ml/train_preauthorization.py
python ml/analyze_temporal_stability.py
```

`ml/evaluate_holdout.py` performed the one-time final evaluation and
requires `--final-run`; it is not intended to be re-run.

## Key engineering decisions

- **Shared training module** (`ml/preauth_baseline.py`) so every analysis
  uses the identical model; refactors were verified by reproducing the
  exact confusion matrix.
- **Regression tests** pin the frozen baseline results and check that the
  validation window never overlaps the training or test periods.
- **Distinct-sender counting** in fan-in, so repeated payments from one
  account aren't mistaken for many counterparties.
- **Honest reporting** of a dataset shortcut instead of presenting a
  perfect score.

## Repository layout

```
src/main/java   Java graph engine, detectors, evaluations, API server
src/test/java   JUnit tests (plus legacy main()-based checks)
ml/             Python training, analyses, held-out evaluation, tests
docs/           Evaluation protocol, experiment write-ups, results
web/            Investigation dashboard
```