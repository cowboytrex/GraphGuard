import pandas as pd
import pytest
from sklearn.metrics import confusion_matrix

from balance_features import calculate_full_balance_attempt
from preauth_baseline import (
    DATA_PATH,
    FEATURES,
    TRAIN_END_STEP,
    VAL_END_STEP,
    train_and_score_validation,
)


# ---- Fast checks: no dataset needed ----

def test_features_exclude_post_transaction_balances():
    assert "newbalanceOrig" not in FEATURES
    assert "newbalanceDest" not in FEATURES


def test_full_balance_attempt_definition():
    rows = pd.DataFrame({
        "type":          ["TRANSFER", "CASH_OUT", "CASH_OUT", "PAYMENT", "TRANSFER"],
        "amount":        [100.0,      100.0,      99.0,       100.0,     0.0],
        "oldbalanceOrg": [100.0,      100.005,    100.0,      100.0,     0.0],
    })
    result = calculate_full_balance_attempt(rows).tolist()
    # exact match, within 1 cent, not full, wrong type, zero balance
    assert result == [1, 1, 0, 0, 0]


# ---- Slow regression check: needs data/transactions.csv ----

@pytest.fixture(scope="module")
def validation():
    if not DATA_PATH.exists():
        pytest.skip("data/transactions.csv not available")
    return train_and_score_validation()


def test_validation_window_excludes_training_and_test_periods(validation):
    assert validation["step"].min() == TRAIN_END_STEP + 1
    assert validation["step"].max() == VAL_END_STEP


def test_baseline_reproduces_established_validation_results(validation):
    tn, fp, fn, tp = confusion_matrix(
        validation["isFraud"], validation["prediction"], labels=[0, 1]
    ).ravel()
    assert (tp, fp, tn, fn) == (391, 195, 1_025_866, 171)