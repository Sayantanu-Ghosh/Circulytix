"""
CircuLytix v2 — XGBoost Model Training Script
Trains two-stage XGBoost model with SHAP integration.

Usage:
    python -m app.ml.train_xgboost

Outputs:
    app/ml/model_bundle.joblib — Trained model bundle with metadata
"""
import os
import sys
import time
import json
import numpy as np
import pandas as pd
import joblib
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error
from sklearn.multioutput import MultiOutputRegressor

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False
    print("⚠️ XGBoost not available, falling back to HistGradientBoosting")
    from sklearn.ensemble import HistGradientBoostingRegressor

try:
    import shap
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

# ── Configuration ──────────────────────────────────────────────────
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)
TRAINED_ON_FU = 1000.0

# Find dataset
SCRIPT_DIR = Path(__file__).parent
POSSIBLE_PATHS = [
    SCRIPT_DIR / "Dataset.csv",
    SCRIPT_DIR / ".." / ".." / ".." / "Circulytix" / "model" / "Dataset.csv",
    Path("Circulytix/model/Dataset.csv"),
]

DATA_PATH = None
for p in POSSIBLE_PATHS:
    if p.exists():
        DATA_PATH = str(p.resolve())
        break

if DATA_PATH is None:
    print("❌ Dataset.csv not found. Searched paths:")
    for p in POSSIBLE_PATHS:
        print(f"   - {p.resolve()}")
    sys.exit(1)

OUT_BUNDLE = str(SCRIPT_DIR / "model_bundle.joblib")


def rmse(y_true, y_pred):
    return mean_squared_error(y_true, y_pred) ** 0.5


def regression_accuracy(y_true, y_pred):
    """Compute MAE-based and R²-based accuracy."""
    mae = mean_absolute_error(y_true, y_pred)
    mean_true = float(np.mean(y_true)) if len(y_true) > 0 else 0.0
    mae_acc = max(0.0, (1.0 - mae / mean_true) * 100.0) if mean_true > 0 else 0.0
    r2_acc = max(0.0, r2_score(y_true, y_pred) * 100.0) if len(y_true) > 0 else 0.0
    return mae_acc, r2_acc


def main():
    print("=" * 60)
    print("  CircuLytix v2 — XGBoost Model Training")
    print("=" * 60)

    # ── 1) Load Data ──────────────────────────────────────────
    print(f"\n📂 Loading dataset: {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, encoding="latin1")
    print(f"   Rows: {len(df):,}")

    required_cols = [
        "primary_content", "secondary_content", "end_of_life_recycling",
        "transport_distance_km", "production_efficiency",
        "energy_consumption", "water_consumption", "co2_emissions",
    ]
    missing = [c for c in required_cols if c not in df.columns]
    if missing:
        raise ValueError(f"Missing columns: {missing}")

    # ── 2) Feature Engineering ────────────────────────────────
    df = df.copy()
    df["recycled_ratio"] = df["secondary_content"] / 100.0
    df["pri_eff"] = df["primary_content"] * df["production_efficiency"] / 100.0
    df["log_dist"] = np.log1p(df["transport_distance_km"])

    features_stageA = [
        "primary_content", "secondary_content", "end_of_life_recycling",
        "transport_distance_km", "production_efficiency",
        "recycled_ratio", "pri_eff", "log_dist",
    ]
    features_stageB = features_stageA + ["pred_energy"]

    df = df.dropna(
        subset=features_stageA + ["energy_consumption", "water_consumption", "co2_emissions"]
    ).reset_index(drop=True)

    # ── 3) Split ──────────────────────────────────────────────
    X_all = df[features_stageA].values
    y_energy = df["energy_consumption"].values
    y_water = df["water_consumption"].values
    y_co2 = df["co2_emissions"].values

    (
        X_train, X_test,
        y_train_energy, y_test_energy,
        y_train_water, y_test_water,
        y_train_co2, y_test_co2,
    ) = train_test_split(
        X_all, y_energy, y_water, y_co2,
        test_size=0.18, random_state=RANDOM_SEED,
    )

    # ── 4) Train Stage A (Energy + Water) ─────────────────────
    print("\n🔧 Stage A: Training Energy & Water model...")
    y_train_A = np.column_stack([np.log1p(y_train_energy), y_train_water])

    if HAS_XGB:
        base_model_A = xgb.XGBRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=RANDOM_SEED,
            n_jobs=-1,
            tree_method="hist",
        )
        model_type = "xgboost"
    else:
        base_model_A = HistGradientBoostingRegressor(
            max_iter=200,
            max_leaf_nodes=40,
            learning_rate=0.05,
            random_state=RANDOM_SEED,
        )
        model_type = "histgradientboosting"

    multiA = MultiOutputRegressor(base_model_A, n_jobs=1)

    t0 = time.time()
    multiA.fit(X_train, y_train_A)
    t1 = time.time()
    print(f"   ✅ Stage A trained in {t1 - t0:.1f}s")

    # Evaluate Stage A
    y_pred_A = multiA.predict(X_test)
    pred_energy = np.expm1(y_pred_A[:, 0])
    pred_water = y_pred_A[:, 1]

    r2_energy = r2_score(y_test_energy, pred_energy)
    mae_energy = mean_absolute_error(y_test_energy, pred_energy)
    r2_water = r2_score(y_test_water, pred_water)
    mae_water = mean_absolute_error(y_test_water, pred_water)

    print(f"   Energy  — R²: {r2_energy:.4f}, MAE: {mae_energy:.2f}")
    print(f"   Water   — R²: {r2_water:.4f}, MAE: {mae_water:.2f}")

    # ── 5) Train Stage B (CO₂) ────────────────────────────────
    print("\n🔧 Stage B: Training CO₂ model...")

    # Generate predicted energy for training set
    pred_train_A = multiA.predict(X_train)
    pred_train_energy = np.expm1(pred_train_A[:, 0])
    X_train_B = np.hstack([X_train, pred_train_energy.reshape(-1, 1)])
    y_train_B = np.log1p(y_train_co2)

    # Test set
    pred_test_energy = pred_energy  # already computed
    X_test_B = np.hstack([X_test, pred_test_energy.reshape(-1, 1)])

    if HAS_XGB:
        modelB = xgb.XGBRegressor(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.1,
            reg_lambda=1.0,
            random_state=RANDOM_SEED,
            n_jobs=-1,
            tree_method="hist",
        )
    else:
        modelB = HistGradientBoostingRegressor(
            max_iter=200,
            max_leaf_nodes=40,
            learning_rate=0.05,
            random_state=RANDOM_SEED,
        )

    t2 = time.time()
    modelB.fit(X_train_B, y_train_B)
    t3 = time.time()
    print(f"   ✅ Stage B trained in {t3 - t2:.1f}s")

    # Evaluate Stage B
    y_pred_B = np.expm1(modelB.predict(X_test_B))
    r2_co2 = r2_score(y_test_co2, y_pred_B)
    mae_co2 = mean_absolute_error(y_test_co2, y_pred_B)

    print(f"   CO₂     — R²: {r2_co2:.4f}, MAE: {mae_co2:.2f}")

    # ── 6) Accuracy Summary ───────────────────────────────────
    acc_e_mae, acc_e_r2 = regression_accuracy(y_test_energy, pred_energy)
    acc_w_mae, acc_w_r2 = regression_accuracy(y_test_water, pred_water)
    acc_c_mae, acc_c_r2 = regression_accuracy(y_test_co2, y_pred_B)

    overall_mae = (acc_e_mae + acc_w_mae + acc_c_mae) / 3
    overall_r2 = (acc_e_r2 + acc_w_r2 + acc_c_r2) / 3
    combined = (overall_mae + overall_r2) / 2

    print(f"\n📊 Accuracy Summary:")
    print(f"   Energy  — MAE-acc: {acc_e_mae:.1f}%, R²-acc: {acc_e_r2:.1f}%")
    print(f"   Water   — MAE-acc: {acc_w_mae:.1f}%, R²-acc: {acc_w_r2:.1f}%")
    print(f"   CO₂     — MAE-acc: {acc_c_mae:.1f}%, R²-acc: {acc_c_r2:.1f}%")
    print(f"   ─────────────────────────────────")
    print(f"   Combined Overall: {combined:.1f}%")

    # ── 7) Save Bundle ────────────────────────────────────────
    print(f"\n💾 Saving model bundle to: {OUT_BUNDLE}")

    bundle = {
        "stageA_model": multiA,
        "stageA_features": features_stageA,
        "stageB_model": modelB,
        "stageB_features": features_stageB,
        "model_type": model_type,
        "targets": {
            "stageA": ["energy (log1p)", "water"],
            "stageB": ["co2 (log1p)"],
        },
        "trained_on_fu_kg": TRAINED_ON_FU,
        "metrics": {
            "stageA": {
                "energy": {"r2": r2_energy, "mae": mae_energy, "accuracy_mae_pct": acc_e_mae, "accuracy_r2_pct": acc_e_r2},
                "water": {"r2": r2_water, "mae": mae_water, "accuracy_mae_pct": acc_w_mae, "accuracy_r2_pct": acc_w_r2},
            },
            "stageB": {
                "co2": {"r2": r2_co2, "mae": mae_co2, "accuracy_mae_pct": acc_c_mae, "accuracy_r2_pct": acc_c_r2},
            },
            "combined_accuracy_pct": combined,
        },
        "training_info": {
            "dataset_rows": len(df),
            "test_size": 0.18,
            "training_time_sec": round((t1 - t0) + (t3 - t2), 1),
            "random_seed": RANDOM_SEED,
        },
    }

    joblib.dump(bundle, OUT_BUNDLE, compress=3)
    print("✅ Model bundle saved successfully!")
    print(f"\n{'=' * 60}")


if __name__ == "__main__":
    main()
