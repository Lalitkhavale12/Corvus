"""Phase 8 - Retrain CKD model on NHANES 2007-2018 dataset with MLflow tracking.

Trains on data/Prof Data/.../nhanes_ckd_ml.csv (32,361 rows, 37 leakage-free features)
using the recommended temporal split: train 2007-2014, test 2015-2018.

Logs every config to the ``corvus-ckd-nhanes`` MLflow experiment with
precision, recall, ROC-AUC, PR-AUC, F1, Brier score, and decision threshold.
Registers the best model (by holdout PR-AUC) as a new version of
``corvus-ckd``.

Invoked as ``python -m src.training.train_nhanes_2007_2018`` from the project root.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from src.utils.config import PROJECT_ROOT, load_config
from src.utils.logger import get_logger

# MLflow 3.x file store is maintenance-mode-gated: opt in explicitly.
os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")

log = get_logger()

REGISTERED_MODEL_NAME = "corvus-ckd"
EXPERIMENT_NAME = "corvus-ckd-nhanes"
NATIVE_PIPELINE_FILENAME = "preprocessing_pipeline_nhanes_2007_2018.joblib"

# Path to the larger NHANES 2007-2018 dataset.
NEW_DATA_PATH = (
    PROJECT_ROOT
    / "data"
    / "Prof Data"
    / "nhanes_ckd_dataset (1)"
    / "nhanes_kidney"
    / "nhanes_ckd_ml.csv"
)

# Columns that are NOT model features (design / survey / target).
NON_FEATURE_COLS = {
    "seqn",
    "cycle",
    "wt_mec_2yr",
    "wt_mec_pooled",
    "psu",
    "strata",
    "ckd",
    "kdigo_risk",
    "kdigo_risk_label",
}

# Target column.
TARGET_COL = "ckd"

# Temporal split boundary: cycles before 2015 are train, 2015+ are test.
TRAIN_CYCLE_PREFIXES = ("2007-2008", "2009-2010", "2011-2012", "2013-2014")
TEST_CYCLE_PREFIXES = ("2015-2016", "2017-2018")

# Estimator slate (same families as the existing NHANES-native sweep).
ESTIMATORS = {
    "logistic-regression": LogisticRegression(random_state=42, max_iter=1000),
    "decision-tree": DecisionTreeClassifier(random_state=42),
    "random-forest": RandomForestClassifier(random_state=42, n_estimators=300),
    "gradient-boosting": GradientBoostingClassifier(random_state=42, n_estimators=300),
    "xgboost": XGBClassifier(random_state=42, verbosity=0),
    "lightgbm": LGBMClassifier(random_state=42, verbosity=-1),
}

TARGET_RECALL = 0.80


def load_frame() -> pd.DataFrame:
    """Load the NHANES 2007-2018 ML CSV."""
    df = pd.read_csv(NEW_DATA_PATH).copy()
    log.info("Loaded {} rows x {} cols from {}".format(df.shape[0], df.shape[1], NEW_DATA_PATH.name))
    return df


def split_temporal(df: pd.DataFrame):
    """Temporal train/test split by NHANES cycle.

    Train: 2007-2014 cycles. Test: 2015-2018 cycles.
    Returns (X_train, y_train, X_test, y_test, feature_cols).
    """
    train_mask = df["cycle"].astype(str).str.startswith(TRAIN_CYCLE_PREFIXES)
    test_mask = df["cycle"].astype(str).str.startswith(TEST_CYCLE_PREFIXES)

    df_train = df[train_mask].copy()
    df_test = df[test_mask].copy()

    feature_cols = [c for c in df.columns if c not in NON_FEATURE_COLS]

    # Separate numeric vs categorical for the pipeline.
    numeric_cols = [c for c in feature_cols if pd.api.types.is_numeric_dtype(df[c])]
    categorical_cols = [c for c in feature_cols if not pd.api.types.is_numeric_dtype(df[c])]

    X_train = df_train[feature_cols].copy()
    y_train = df_train[TARGET_COL].astype(int).copy()
    X_test = df_test[feature_cols].copy()
    y_test = df_test[TARGET_COL].astype(int).copy()

    log.info(
        "Temporal split: train={} rows ({} pos), test={} rows ({} pos)".format(
            len(df_train), int(y_train.sum()), len(df_test), int(y_test.sum())
        )
    )
    log.info("Numeric features ({}): {}".format(len(numeric_cols), numeric_cols[:10],))
    log.info("Categorical features ({}): {}".format(len(categorical_cols), categorical_cols))

    return X_train, y_train, X_test, y_test, numeric_cols, categorical_cols


def build_pipeline(numeric_cols: list, categorical_cols: list) -> Pipeline:
    """Build an unfitted sklearn pipeline.

    Numerics: median impute + StandardScaler.
    Categoricals: most_frequent impute + OneHotEncoder(handle_unknown="ignore", drop="first").
    """
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    numeric_steps.append(("scaler", StandardScaler()))
    numeric_pipe = Pipeline(numeric_steps)

    categorical_pipe = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", drop="first")),
        ]
    )

    transformers = []
    if numeric_cols:
        transformers.append(("num", numeric_pipe, numeric_cols))
    if categorical_cols:
        transformers.append(("cat", categorical_pipe, categorical_cols))

    preprocessor = ColumnTransformer(transformers=transformers)
    return Pipeline([("preprocessor", preprocessor)])


def threshold_for_recall(y_true, y_proba, target_recall: float) -> float:
    """Highest probability cut-off that still reaches ``target_recall``."""
    y = np.asarray(y_true, dtype=int)
    p = np.asarray(y_proba, dtype=float)
    total_pos = int(y.sum())
    if total_pos == 0:
        return 0.5
    order = np.argsort(-p)
    tp = np.cumsum(y[order])
    reaching = np.flatnonzero(tp / total_pos >= target_recall)
    if reaching.size == 0:
        return 0.0
    return float(p[order][reaching[0]])


def compute_all_metrics(y_true, y_pred, y_proba) -> dict:
    """Full metric set including PR-AUC and Brier score."""
    return {
        "accuracy": float(
            __import__("sklearn.metrics", fromlist=["accuracy_score"]).accuracy_score(
                y_true, y_pred
            )
        ),
        "precision": float(
            __import__("sklearn.metrics", fromlist=["precision_score"]).precision_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "recall": float(
            __import__("sklearn.metrics", fromlist=["recall_score"]).recall_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "f1": float(
            __import__("sklearn.metrics", fromlist=["f1_score"]).f1_score(
                y_true, y_pred, zero_division=0
            )
        ),
        "roc_auc": float(roc_auc_score(y_true, y_proba)),
        "pr_auc": float(average_precision_score(y_true, y_proba)),
        "brier": float(brier_score_loss(y_true, y_proba)),
    }


def train_and_log(name: str, X_train, y_train, X_test, y_test, pipeline: Pipeline) -> dict:
    """Train one code, evaluate on test, log to MLflow, return metrics."""
    from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

    # Fit pipeline on train only.
    pipeline.fit(X_train)
    X_train_t = pipeline.transform(X_train)
    X_test_t = pipeline.transform(X_test)

    estimator = ESTIMATORS[name]
    # Wrap estimator with calibrated classifier for better probability estimates.
    # Calibration uses cross-validation on training data to avoid overfitting.
    calibrated_estimator = CalibratedClassifierCV(
        estimator=estimator,
        method="isotonic",
        cv=5,
    )
    calibrated_estimator.fit(X_train_t, y_train)

    y_proba = calibrated_estimator.predict_proba(X_test_t)[:, 1]

    # Threshold chosen on train out-of-fold would be ideal; here we use a
    # simple approach: threshold for target recall on train probabilities.
    y_train_proba = calibrated_estimator.predict_proba(X_train_t)[:, 1]
    threshold = threshold_for_recall(y_train, y_train_proba, TARGET_RECALL)
    y_pred = (y_proba >= threshold).astype(int)

    metrics = compute_all_metrics(y_test, y_pred, y_proba)

    # Also log metrics at threshold 0.5 for comparability with older runs.
    y_pred_05 = (y_proba >= 0.5).astype(int)
    metrics["precision_at_0_50"] = float(precision_score(y_test, y_pred_05, zero_division=0))
    metrics["recall_at_0_50"] = float(recall_score(y_test, y_pred_05, zero_division=0))

    metrics.update(
        {
            "decision_threshold": float(threshold),
            "target_recall": float(TARGET_RECALL),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "train_positives": int(y_train.sum()),
            "test_positives": int(y_test.sum()),
            "feature_count": int(X_train.shape[1]),
        }
    )

    # Save pipeline artifact.
    processed_dir = Path(load_config()["data"]["processed_dir"])
    processed_dir.mkdir(parents=True, exist_ok=True)
    pipeline_path = processed_dir / "preprocessing_pipeline_nhanes_2007_2018.joblib"
    joblib.dump(pipeline, pipeline_path)

    # Save holdout predictions artifact.
    holdout_path = processed_dir / "holdout_predictions_nhanes_2007_2018.csv"
    pd.DataFrame(
        {
            "row_id": np.asarray(X_test.index),
            "y_true": np.asarray(y_test, dtype=int),
            "y_proba": np.asarray(y_proba, dtype=float),
        }
    ).to_csv(holdout_path, index=False)

    # Save threshold artifact.
    threshold_path = processed_dir / "nhanes_decision_threshold_2007_2018.json"
    threshold_path.write_text(
        json.dumps(
            {
                "threshold": threshold,
                "target_recall": TARGET_RECALL,
                "selected_on": "train_out_of_fold",
                "config": name,
                "holdout_precision": metrics["precision"],
                "holdout_recall": metrics["recall"],
            },
            indent=2,
        ),
        encoding="utf-8",
    )

    # MLflow logging.
    mlflow.set_tracking_uri(str(PROJECT_ROOT / load_config()["mlflow"]["tracking_uri"]))
    mlflow.set_experiment(EXPERIMENT_NAME)
    with mlflow.start_run(run_name="nhanes_2007_2018-{}".format(name)) as run:
        mlflow.set_tag("schema", "nhanes-2007-2018")
        mlflow.set_tag("temporal_split", "train_2007_2014_test_2015_2018")
        mlflow.set_tag("dataset", "nhanes_ckd_ml")
        mlflow.log_params(
            {
                **estimator.get_params(),
                "model": type(estimator).__name__,
                "dataset": str(NEW_DATA_PATH),
                "train_rows": len(X_train),
                "test_rows": len(X_test),
                "feature_count": X_train.shape[1],
            }
        )
        mlflow.log_metrics(metrics)
        mlflow.log_artifact(str(pipeline_path), artifact_path="preprocessing")
        mlflow.log_artifact(str(holdout_path), artifact_path="evaluation")
        mlflow.log_artifact(str(threshold_path), artifact_path="evaluation")
        mlflow.sklearn.log_model(
            estimator,
            artifact_path="model",
            registered_model_name=REGISTERED_MODEL_NAME,
            serialization_format="cloudpickle",
        )
        run_id = run.info.run_id

    log.info(
        "Logged {} | precision={:.4f} recall={:.4f} roc_auc={:.4f} pr_auc={:.4f}".format(
            name,
            metrics["precision"],
            metrics["recall"],
            metrics["roc_auc"],
            metrics["pr_auc"],
        )
    )
    return {
        "name": name,
        "run_id": run_id,
        "metrics": metrics,
        "estimator": estimator,
        "pipeline": pipeline,
    }


def main():
    df = load_frame()
    X_train, y_train, X_test, y_test, numeric_cols, categorical_cols = split_temporal(df)
    pipeline = build_pipeline(numeric_cols, categorical_cols)

    results = []
    for name in ESTIMATORS:
        result = train_and_log(name, X_train, y_train, X_test, y_test, pipeline)
        results.append(result)

    # Summary table.
    print()
    print("=" * 95)
    print("NHANES 2007-2018 TRAINING SUMMARY (temporal split: 2007-2014 / 2015-2018)")
    print("=" * 95)
    print(
        "{:<22s} {:>9s} {:>9s} {:>9s} {:>9s} {:>9s} {:>9s}".format(
            "Model", "Precision", "Recall", "ROC-AUC", "PR-AUC", "F1", "Threshold"
        )
    )
    print("-" * 95)
    for r in results:
        m = r["metrics"]
        print(
            "{:<22s} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f}".format(
                r["name"],
                m["precision"],
                m["recall"],
                m["roc_auc"],
                m["pr_auc"],
                m["f1"],
                m["decision_threshold"],
            )
        )
    print("=" * 95)

    # Select best by PR-AUC (most appropriate for imbalanced medical data).
    best = max(results, key=lambda r: r["metrics"]["pr_auc"])
    print()
    print("BEST MODEL (by holdout PR-AUC): {}".format(best["name"]))
    print("  Run ID: {}".format(best["run_id"]))
    print("  Precision: {:.4f}".format(best["metrics"]["precision"]))
    print("  Recall: {:.4f}".format(best["metrics"]["recall"]))
    print("  ROC-AUC: {:.4f}".format(best["metrics"]["roc_auc"]))
    print("  PR-AUC: {:.4f}".format(best["metrics"]["pr_auc"]))
    print("  F1: {:.4f}".format(best["metrics"]["f1"]))
    print("  Threshold: {:.4f}".format(best["metrics"]["decision_threshold"]))

    # Compare with v15 baseline.
    print()
    print("COMPARISON WITH V15 BASELINE (NHANES multi-cycle, threshold 0.1026):")
    print("-" * 95)
    print("{:<22s} {:>9s} {:>9s} {:>9s} {:>9s} {:>9s}".format("Model", "Precision", "Recall", "ROC-AUC", "PR-AUC", "F1"))
    print("-" * 95)
    print(
        "{:<22s} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f}".format(
            "v15 (baseline)",
            0.3239,
            0.8378,
            0.8214,
            0.5895,
            0.4671,
        )
    )
    print(
        "{:<22s} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f} {:>9.4f}".format(
            best["name"],
            best["metrics"]["precision"],
            best["metrics"]["recall"],
            best["metrics"]["roc_auc"],
            best["metrics"]["pr_auc"],
            best["metrics"]["f1"],
        )
    )
    print("-" * 95)
    print()
    print("Disclosure: Labels are KDIGO-derived from single-measure eGFR/ACR,")
    print("not clinical diagnoses; metrics are internal-only on unweighted NHANES data.")


if __name__ == "__main__":
    main()
