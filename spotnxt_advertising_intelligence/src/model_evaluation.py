"""
Model explainability: SHAP values, permutation importance, and directional feature effects
evaluated strictly on the temporal holdout set.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.inspection import permutation_importance
from sklearn.pipeline import Pipeline

from .feature_engineering import (
    PRE_LAUNCH_CATEGORICAL_FEATURES,
    PRE_LAUNCH_NUMERIC_FEATURES,
)


def compute_explainability(
    best_pipe: Pipeline,
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
    results_dir: Path,
    figures_dir: Path,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute permutation importance and SHAP feature attributions on temporal holdout."""
    feature_cols = PRE_LAUNCH_NUMERIC_FEATURES + PRE_LAUNCH_CATEGORICAL_FEATURES
    X_train = train_df[feature_cols]
    X_test = test_df[feature_cols]
    y_test = test_df["log_roas"].values

    results_dir.mkdir(parents=True, exist_ok=True)
    figures_dir.mkdir(parents=True, exist_ok=True)

    # 1. Permutation importance on raw input columns (leakage-free, model-agnostic)
    perm = permutation_importance(
        best_pipe,
        X_test,
        y_test,
        n_repeats=15,
        random_state=seed,
        scoring="neg_root_mean_squared_error",
    )
    perm_df = (
        pd.DataFrame(
            {
                "feature": feature_cols,
                "importance_mean": perm.importances_mean,
                "importance_std": perm.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )
    perm_df.to_csv(results_dir / "permutation_importance.csv", index=False)

    # 2. SHAP values on transformed feature space
    prep = best_pipe.named_steps["prep"]
    model = best_pipe.named_steps["model"]
    X_train_t = prep.transform(X_train)
    X_test_t = prep.transform(X_test)
    feature_names = prep.get_feature_names_out()

    model_type = type(model).__name__
    if model_type in {"RandomForestRegressor", "GradientBoostingRegressor", "XGBRegressor"}:
        explainer = shap.TreeExplainer(model)
        shap_vals = explainer.shap_values(X_test_t)
    elif model_type in {"LinearRegression", "Ridge"}:
        explainer = shap.LinearExplainer(model, X_train_t)
        shap_vals = explainer.shap_values(X_test_t)
    else:
        bg = shap.sample(X_train_t, min(100, len(X_train_t)), random_state=seed)
        explainer = shap.KernelExplainer(model.predict, bg)
        shap_vals = explainer.shap_values(X_test_t[:150])
        X_test_t = X_test_t[:150]

    mean_abs_shap = np.abs(shap_vals).mean(axis=0)
    # Directional correlation between feature value and SHAP value
    dirs = []
    for j in range(shap_vals.shape[1]):
        col_vals = X_test_t[:, j]
        if np.std(col_vals) > 1e-9 and np.std(shap_vals[:, j]) > 1e-9:
            corr = float(np.corrcoef(col_vals, shap_vals[:, j])[0, 1])
        else:
            corr = 0.0
        dirs.append(corr)

    shap_df = (
        pd.DataFrame(
            {
                "transformed_feature": feature_names,
                "mean_abs_shap": np.round(mean_abs_shap, 5),
                "direction_corr": np.round(dirs, 3),
            }
        )
        .sort_values("mean_abs_shap", ascending=False)
        .reset_index(drop=True)
    )
    shap_df.to_csv(results_dir / "shap_feature_importance.csv", index=False)

    # Plot top 12 SHAP features
    top_shap = shap_df.head(12).iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5.5))
    colors = ["#2a9d8f" if c >= 0 else "#e76f51" for c in top_shap["direction_corr"]]
    ax.barh(top_shap["transformed_feature"], top_shap["mean_abs_shap"], color=colors)
    ax.set_xlabel("Mean |SHAP value| (impact on log1p(ROAS) prediction)")
    ax.set_title(f"Top 12 SHAP Drivers ({model_type} on Temporal Holdout)")
    ax.grid(axis="x", alpha=0.3)
    plt.tight_layout()
    fig.savefig(figures_dir / "shap_top_features.png", dpi=160)
    plt.close(fig)

    return {
        "permutation_importance": perm_df,
        "shap_importance": shap_df,
        "model_type": model_type,
    }
