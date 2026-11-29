from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "transactions.csv"

# Only information available before the transaction is authorized.
FEATURES = ["type", "amount", "oldbalanceOrg", "oldbalanceDest"]

TRAIN_END_STEP = 299
VAL_END_STEP = 354  # Steps after this are the held-out test period.
LEGITIMATE_SAMPLE_SIZE = 100_000
RANDOM_STATE = 42
THRESHOLD = 0.80


def encode_features(data, reference_columns=None, feature_columns=FEATURES):
    X = pd.get_dummies(data[feature_columns], columns=["type"], dtype="int8")
    if reference_columns is not None:
        X = X.reindex(columns=reference_columns, fill_value=0)
    return X


def load_transactions(max_step):
    """Load transactions up to and including max_step."""
    df = pd.read_csv(DATA_PATH, usecols=["step", "isFraud"] + FEATURES)
    return df[df["step"] <= max_step].copy()


def build_training_sample(df):
    """All training-period fraud plus a fixed sample of legitimate rows."""
    train = df[df["step"] <= TRAIN_END_STEP]
    fraud = train[train["isFraud"] == 1]
    legitimate = train[train["isFraud"] == 0].sample(
        n=LEGITIMATE_SAMPLE_SIZE, random_state=RANDOM_STATE
    )
    return pd.concat([fraud, legitimate], ignore_index=True)


def fit_model(training_sample, feature_columns=FEATURES):
    X_train = encode_features(training_sample, feature_columns=feature_columns)
    model = RandomForestClassifier(
        n_estimators=50,
        max_depth=12,
        min_samples_leaf=5,
        random_state=RANDOM_STATE,
        n_jobs=2,
    )
    model.fit(X_train, training_sample["isFraud"])
    return model, X_train.columns


def score(model, train_columns, data, feature_columns=FEATURES):
    """Return a copy of data with 'probability' and 'prediction' columns."""
    scored = data.copy()
    X = encode_features(scored, train_columns, feature_columns)
    scored["probability"] = model.predict_proba(X)[:, 1]
    scored["prediction"] = (scored["probability"] >= THRESHOLD).astype(int)
    return scored


def train_and_score_validation():
    """Train the preauthorization baseline and score the validation period."""
    # Drop the held-out test period before anything else touches the data.
    df = load_transactions(VAL_END_STEP)
    model, train_columns = fit_model(build_training_sample(df))
    validation = df[df["step"] > TRAIN_END_STEP]
    return score(model, train_columns, validation)