"""External validation on Indian CKD data (ICKD).

This module provides evaluation of the Corvus CKD prediction model on
Indian Chronic Kidney Disease (ICKD) data, which represents a different
population than the NHANES 2007-2018 training data.

Usage:
    python -m src.evaluation.indian_eval [ickd_data.csv]
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score

from src.utils.config import PROJECT_ROOT, load_config


def load_indian_data(csv_path: str) -> tuple:
    """Load Indian CKD data from CSV file."""
    df = pd.read_csv(csv_path)
    
    # Expect columns: age, gender, hypertension, diabetes, etc. + CKD label
    # Map Indian dataset column names to model feature names
    column_mapping = {
        # Add column mappings based on actual ICKD dataset columns
        # Example:
        # 'age_years': 'age',
        # 'serum_creatinine_mg_dl': 'scr',
        # ...
    }
    
    # For now, return the dataframe with original columns
    return df


def evaluate_indian_model(csv_path: str, model_version: str = "21") -> dict:
    """Evaluate the Corvus CKD model on Indian CKD data.
    
    Args:
        csv_path: Path to Indian CKD data CSV file
        model_version: Model version to evaluate (default: latest)
    
    Returns:
        Dictionary with evaluation metrics
    """
    # Load the trained model pipeline
    model_path = PROJECT_ROOT / "data" / "processed" / "preprocessing_pipeline_nhanes_2007_2018.joblib"
    
    try:
        pipeline = joblib.load(model_path)
    except FileNotFoundError:
        return {"error": "Model pipeline not found. Please train the model first."}
    
    # Load Indian data
    df = load_indian_data(csv_path)
    
    # Map columns if needed
    # For now, assume the CSV has the same column names as the training data
    
    # Separate features and target
    feature_cols = [c for c in df.columns if c not in ['ckd', 'classification', 'target', 'label']]
    X = df[feature_cols]
    y = df['ckd'] if 'ckd' in df.columns else df.get('classification', None)
    
    if y is None:
        return {"error": "No target column found in data"}
    
    # Transform and predict
    X_t = pipeline.transform(X)
    y_proba = pipeline.predict_proba(X_t)[:, 1]
    y_pred = (y_proba >= 0.5).astype(int)
    
    # Calculate metrics
    metrics = {
        "accuracy": float(accuracy_score(y, y_pred)),
        "precision": float(precision_score(y, y_pred, zero_division=0)),
        "recall": float(recall_score(y, y_pred, zero_division=0)),
        "f1": float(f1_score(y, y_pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, y_proba)),
    }
    
    return {
        "dataset": "Indian CKD (ICKD)",
        "n_samples": len(df),
        "n_positive": int(y.sum()),
        "metrics": metrics,
    }


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python -m src.evaluation.indian_eval <csv_path>")
        sys.exit(1)
    
    csv_path = sys.argv[1]
    result = evaluate_indian_model(csv_path)
    
    if "error" in result:
        print(f"Error: {result['error']}")
    else:
        print(f"Indian CKD Evaluation Results:")
        print(f"  Dataset: {result['dataset']}")
        print(f"  Samples: {result['n_samples']}")
        print(f"  Positive cases: {result['n_positive']}")
        print(f"  Metrics:")
        for metric, value in result['metrics'].items():
            print(f"    {metric}: {value:.4f}")