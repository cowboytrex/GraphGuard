import argparse
import sys

import pandas as pd
from sklearn.metrics import average_precision_score, confusion_matrix

from balance_features import calculate_full_balance_attempt
from preauth_baseline import (
    FEATURES,
    TRAIN_END_STEP,
    VAL_END_STEP,
    build_training_sample,
    fit_model,
    load_transactions,
    score,
)

TEST_END_STEP = 743
FULL_BALANCE = "full_balance_attempt"

# Frozen validation results (docs/evaluation-protocol.md).
# The test period is only scored if these reproduce exactly.
EXPECTED_VALIDATION = {
    "baseline": (391, 195, 1_025_866, 171),
    "full_balance_model": (562, 0, 1_026_061, 0),
    "full_balance_rule": (556, 0, 1_026_061, 6),
}
EXPECTED_TEST_ROWS = 1_293_523
EXPECTED_TEST_FRAUD = 4_258

TITLES = {
    "baseline": "PRIMARY: PREAUTHORIZATION BASELINE",
    "full_balance_model": "SECONDARY: FULL-BALANCE MODEL (PaySim artifact)",
    "full_balance_rule": "SECONDARY: STANDALONE FULL-BALANCE RULE (PaySim artifact)",
}


def counts(data, predictions):
    tn, fp, fn, tp = confusion_matrix(
        data["isFraud"], predictions, labels=[0, 1]
    ).ravel()
    return int(tp), int(fp), int(tn), int(fn)


def metrics(tp, fp, fn):
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0.0
    )
    return precision, recall, f1


def report(title, data, predictions, probabilities=None):
    print(f"\n{title}")
    print("-" * 60)
    groups = [
        ("ALL", data),
        ("TRANSFER", data[data["type"] == "TRANSFER"]),
        ("CASH_OUT", data[data["type"] == "CASH_OUT"]),
    ]
    for label, subset in groups:
        tp, fp, tn, fn = counts(subset, predictions.loc[subset.index])
        p, r, f1 = metrics(tp, fp, fn)
        print(
            f"{label:<9} TP {tp:>5,} | FP {fp:>5,} | TN {tn:>9,} | "
            f"FN {fn:>5,} | P {p:.4f} | R {r:.4f} | F1 {f1:.4f}"
        )
    if probabilities is not None:
        ap = average_precision_score(data["isFraud"], probabilities)
        print(f"Average precision (AP): {ap:.4f}")


def main():
    parser = argparse.ArgumentParser(
        description="One-time held-out evaluation (steps 355-743)."
    )
    parser.add_argument(
        "--final-run",
        action="store_true",
        help="Confirm the one-time held-out evaluation.",
    )
    if not parser.parse_args().final_run:
        sys.exit(
            "Refusing to run: pass --final-run to confirm the "
            "one-time held-out evaluation."
        )

    print("GRAPHGUARD - FINAL HELD-OUT EVALUATION")
    print("-" * 60)

    df = load_transactions(TEST_END_STEP)
    df[FULL_BALANCE] = calculate_full_balance_attempt(df)

    # Both models are trained on steps 1-299 only.
    sample = build_training_sample(df)
    baseline, baseline_cols = fit_model(sample)
    fb_features = FEATURES + [FULL_BALANCE]
    fb_model, fb_cols = fit_model(sample, fb_features)

    def evaluate_period(data):
        b = score(baseline, baseline_cols, data)
        f = score(fb_model, fb_cols, data, fb_features)
        return {
            "baseline": (b["prediction"], b["probability"]),
            "full_balance_model": (f["prediction"], f["probability"]),
            "full_balance_rule": (data[FULL_BALANCE].astype(int), None),
        }

    # Gate 1: the models must reproduce the frozen validation results.
    validation = df[
        (df["step"] > TRAIN_END_STEP) & (df["step"] <= VAL_END_STEP)
    ]
    val_results = evaluate_period(validation)

    print("\nVALIDATION REPRODUCTION CHECK (TP, FP, TN, FN)")
    for key, expected in EXPECTED_VALIDATION.items():
        actual = counts(validation, val_results[key][0])
        status = "OK" if actual == expected else "MISMATCH"
        print(f"{key:<20} {actual}  expected {expected}  {status}")
        if actual != expected:
            sys.exit("Validation did not reproduce. Test period NOT evaluated.")

    # Gate 2: the test window must be the documented one.
    test = df[df["step"] > VAL_END_STEP]
    if (len(test) != EXPECTED_TEST_ROWS
            or int(test["isFraud"].sum()) != EXPECTED_TEST_FRAUD):
        sys.exit("Unexpected test window size. Test period NOT evaluated.")

    test_results = evaluate_period(test)

    for key, title in TITLES.items():
        predictions, probabilities = test_results[key]
        report(f"TEST - {title}", test, predictions, probabilities)

    print("\nVALIDATION VS TEST (all transactions)")
    print("-" * 60)
    rows = []
    for key in TITLES:
        for period, data, results in [
            ("validation", validation, val_results),
            ("test", test, test_results),
        ]:
            tp, fp, tn, fn = counts(data, results[key][0])
            p, r, f1 = metrics(tp, fp, fn)
            rows.append({
                "method": key, "period": period,
                "precision": round(p, 4), "recall": round(r, 4),
                "f1": round(f1, 4),
            })
    print(pd.DataFrame(rows).to_string(index=False))

    print("\nHeld-out evaluation complete. Do not tune on these results.")


if __name__ == "__main__":
    main()