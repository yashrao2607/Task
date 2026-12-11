"""
Machine learning training, leakage-safe validation, and campaign performance segmentation.

Validation design:
1. Temporal Holdout (first 75% of dates train, last 25% of dates test) to reflect real
   deployment where historical data predicts future campaign days.
2. GroupKFold(n_splits=5) grouped by `campaign_id` within the training window to prevent
   campaign-level leakage across CV folds.
3. Strict pre-launch feature availability policy (zero post-outcome features).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import (
    calinski_harabasz_score,
    mean_absolute_error,
    r2_score,
    root_mean_squared_error,
    silhouette_score,
)
from sklearn.mixture import GaussianMixture
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBRegressor

from .feature_engineering import (
    PRE_LAUNCH_CATEGORICAL_FEATURES,
    PRE_LAUNCH_NUMERIC_FEATURES,
)


def _build_preprocessor() -> ColumnTransformer:
    num_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    cat_pipe = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("ohe", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", num_pipe, PRE_LAUNCH_NUMERIC_FEATURES),
            ("cat", cat_pipe, PRE_LAUNCH_CATEGORICAL_FEATURES),
        ]
    )


def _eval_regression_metrics(y_true_log: np.ndarray, y_pred_log: np.ndarray, spend: np.ndarray) -> dict[str, float]:
    """Compute metrics on log_roas and back-transformed ROAS / implied revenue."""
    mae_log = float(mean_absolute_error(y_true_log, y_pred_log))
    rmse_log = float(root_mean_squared_error(y_true_log, y_pred_log))
    r2_log = float(r2_score(y_true_log, y_pred_log))

    roas_true = np.expm1(y_true_log)
    roas_pred = np.maximum(np.expm1(y_pred_log), 0.0)
    mae_roas = float(mean_absolute_error(roas_true, roas_pred))
    rmse_roas = float(root_mean_squared_error(roas_true, roas_pred))

    rev_true = roas_true * spend
    rev_pred = roas_pred * spend
    r2_rev = float(r2_score(rev_true, rev_pred))
    mae_rev = float(mean_absolute_error(rev_true, rev_pred))

    return {
        "mae_log_roas": round(mae_log, 4),
        "rmse_log_roas": round(rmse_log, 4),
        "r2_log_roas": round(r2_log, 4),
        "mae_roas": round(mae_roas, 4),
        "rmse_roas": round(rmse_roas, 4),
        "mae_implied_revenue": round(mae_rev, 2),
        "r2_implied_revenue": round(r2_rev, 4),
    }


def train_and_validate_roas_models(
    camp_df: pd.DataFrame,
    models_dir: Path,
    results_dir: Path,
    seed: int = 42,
) -> dict[str, Any]:
    """Train, cross-validate (GroupKFold), and temporally test candidate ROAS models."""
    df = camp_df.sort_values(["date", "performance_row_id"]).reset_index(drop=True).copy()
    df["date"] = pd.to_datetime(df["date"])

    # Temporal split: first 75% of unique dates -> train; last 25% -> temporal holdout test
    unique_dates = np.sort(df["date"].unique())
    cutoff_idx = int(len(unique_dates) * 0.75)
    cutoff_date = pd.Timestamp(unique_dates[cutoff_idx])

    train_df = df[df["date"] < cutoff_date].copy()
    test_df = df[df["date"] >= cutoff_date].copy()

    feature_cols = PRE_LAUNCH_NUMERIC_FEATURES + PRE_LAUNCH_CATEGORICAL_FEATURES
    X_train = train_df[feature_cols]
    y_train = train_df["log_roas"].values
    groups_train = train_df["campaign_id"].values

    X_test = test_df[feature_cols]
    y_test = test_df["log_roas"].values
    spend_test = test_df["daily_spend"].values

    candidates = {
        "DummyBaseline": DummyRegressor(strategy="median"),
        "LinearRegression": LinearRegression(),
        "RidgeRegression": Ridge(alpha=10.0, random_state=seed),
        "RandomForest": RandomForestRegressor(
            n_estimators=300, max_depth=8, min_samples_leaf=10, random_state=seed, n_jobs=-1
        ),
        "GradientBoosting": GradientBoostingRegressor(
            n_estimators=200, learning_rate=0.05, max_depth=3, subsample=0.8, random_state=seed
        ),
        "XGBoost": XGBRegressor(
            n_estimators=250,
            learning_rate=0.04,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_lambda=5.0,
            random_state=seed,
            n_jobs=-1,
        ),
    }

    gkf = GroupKFold(n_splits=5)
    comparison_rows = []
    fitted_pipelines: dict[str, Pipeline] = {}

    for name, est in candidates.items():
        # 1. GroupKFold CV inside training window
        cv_rmses, cv_maes, cv_r2s = [], [], []
        for tr_idx, val_idx in gkf.split(X_train, y_train, groups_train):
            pipe_cv = Pipeline([("prep", _build_preprocessor()), ("model", est)])
            pipe_cv.fit(X_train.iloc[tr_idx], y_train[tr_idx])
            pred_val = pipe_cv.predict(X_train.iloc[val_idx])
            cv_rmses.append(root_mean_squared_error(y_train[val_idx], pred_val))
            cv_maes.append(mean_absolute_error(y_train[val_idx], pred_val))
            cv_r2s.append(r2_score(y_train[val_idx], pred_val))

        # 2. Fit on full training window and evaluate on temporal holdout
        full_pipe = Pipeline([("prep", _build_preprocessor()), ("model", est)])
        full_pipe.fit(X_train, y_train)
        pred_test = full_pipe.predict(X_test)
        test_metrics = _eval_regression_metrics(y_test, pred_test, spend_test)

        row = {
            "model": name,
            "cv_group_rmse_log": round(float(np.mean(cv_rmses)), 4),
            "cv_group_rmse_log_std": round(float(np.std(cv_rmses)), 4),
            "cv_group_mae_log": round(float(np.mean(cv_maes)), 4),
            "cv_group_r2_log": round(float(np.mean(cv_r2s)), 4),
            **{f"test_{k}": v for k, v in test_metrics.items()},
        }
        comparison_rows.append(row)
        fitted_pipelines[name] = full_pipe

    comp_df = pd.DataFrame(comparison_rows).sort_values("test_rmse_log_roas").reset_index(drop=True)
    best_model_name = str(comp_df.loc[comp_df["model"] != "DummyBaseline", "model"].iloc[0])
    best_pipe = fitted_pipelines[best_model_name]

    models_dir.mkdir(parents=True, exist_ok=True)
    results_dir.mkdir(parents=True, exist_ok=True)

    joblib.dump(best_pipe, models_dir / "best_roas_model.joblib")
    joblib.dump(fitted_pipelines["RidgeRegression"], models_dir / "ridge_roas_model.joblib")
    comp_df.to_csv(results_dir / "model_comparison.csv", index=False)

    # Save temporal holdout predictions for diagnostics
    pred_df = test_df[
        ["performance_row_id", "campaign_id", "date", "industry", "platform", "funnel_stage", "daily_spend", "roas", "log_roas"]
    ].copy()
    pred_df["pred_log_roas"] = best_pipe.predict(X_test)
    pred_df["pred_roas"] = np.maximum(np.expm1(pred_df["pred_log_roas"]), 0.0)
    pred_df["residual_log"] = pred_df["log_roas"] - pred_df["pred_log_roas"]
    pred_df.to_csv(results_dir / "temporal_holdout_predictions.csv", index=False)

    split_meta = {
        "cutoff_date": str(cutoff_date.date()),
        "train_rows": int(len(train_df)),
        "test_rows": int(len(test_df)),
        "best_model": best_model_name,
        "feature_policy": "Pre-launch/decision-time features only; zero post-outcome leakage.",
    }
    (results_dir / "split_metadata.json").write_text(json.dumps(split_meta, indent=2), encoding="utf-8")

    return {
        "comparison": comp_df,
        "best_model_name": best_model_name,
        "best_pipeline": best_pipe,
        "train_df": train_df,
        "test_df": test_df,
        "predictions_df": pred_df,
        "split_meta": split_meta,
    }


def segment_campaign_performance(
    camp_df: pd.DataFrame, results_dir: Path, seed: int = 42
) -> dict[str, Any]:
    """
    Model B: Unsupervised campaign performance segmentation using K-Means and GMM
    on standardized campaign economics.
    """
    cluster_cols = ["log_daily_spend", "log_roas", "ctr", "cvr", "average_order_value"]
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(camp_df[cluster_cols].fillna(0.0))

    diag_rows = []
    best_k = 4
    best_sil = -1.0
    for k in range(2, 7):
        km = KMeans(n_clusters=k, n_init=25, random_state=seed)
        labels = km.fit_predict(X_scaled)
        sil = float(silhouette_score(X_scaled, labels))
        ch = float(calinski_harabasz_score(X_scaled, labels))
        gmm = GaussianMixture(n_components=k, random_state=seed, n_init=5)
        gmm_labels = gmm.fit_predict(X_scaled)
        gmm_sil = float(silhouette_score(X_scaled, gmm_labels))
        diag_rows.append(
            {
                "k": k,
                "kmeans_silhouette": round(sil, 4),
                "kmeans_calinski_harabasz": round(ch, 2),
                "gmm_silhouette": round(gmm_sil, 4),
            }
        )
        if sil > best_sil:
            best_sil = sil
            best_k = k

    # Use K=4 if K=4 is competitive and yields clear business quadrants, else best_k
    chosen_k = best_k
    final_km = KMeans(n_clusters=chosen_k, n_init=30, random_state=seed)
    df_out = camp_df.copy()
    df_out["cluster_id"] = final_km.fit_predict(X_scaled)

    profile = (
        df_out.groupby("cluster_id")
        .agg(
            n_rows=("performance_row_id", "count"),
            pct_rows=("performance_row_id", lambda s: round(100.0 * len(s) / len(df_out), 1)),
            mean_spend=("daily_spend", "mean"),
            median_roas=("roas", "median"),
            mean_roas=("roas", "mean"),
            mean_ctr=("ctr", "mean"),
            mean_cvr=("cvr", "mean"),
            mean_aov=("average_order_value", "mean"),
            total_spend=("daily_spend", "sum"),
            total_revenue=("revenue", "sum"),
            top_funnel=("funnel_stage", lambda s: s.mode().iloc[0]),
        )
        .reset_index()
    )

    # Assign descriptive business identities based on actual cluster centroids
    med_spend = df_out["daily_spend"].median()
    med_roas = df_out["roas"].median()
    name_map = {}
    for _, row in profile.iterrows():
        cid = int(row["cluster_id"])
        high_spend = row["mean_spend"] >= med_spend
        high_roas = row["median_roas"] >= med_roas
        if high_spend and high_roas:
            label = "High-Scale Efficient Winners"
        elif high_spend and not high_roas:
            label = "High-Spend Efficiency Drains"
        elif not high_spend and high_roas:
            label = "Low-Spend High-ROAS Gems"
        else:
            label = "Low-Scale Underperformers"
        if label in name_map.values():
            label = f"{label} ({cid})"
        name_map[cid] = label

    df_out["cluster_name"] = df_out["cluster_id"].map(name_map)
    profile["cluster_name"] = profile["cluster_id"].map(name_map)

    results_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(diag_rows).to_csv(results_dir / "campaign_clustering_diagnostics.csv", index=False)
    profile.round(4).to_csv(results_dir / "campaign_cluster_profiles.csv", index=False)

    return {
        "df_clustered": df_out,
        "profiles": profile.round(4),
        "diagnostics": pd.DataFrame(diag_rows),
        "chosen_k": chosen_k,
        "best_silhouette": round(best_sil, 4),
    }
