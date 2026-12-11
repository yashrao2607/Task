"""
Automated tests for data integrity, feature engineering, leakage prevention,
SQL execution, and pipeline reproducibility.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_processed_datasets_exist_and_valid():
    camp = pd.read_csv(ROOT / "data" / "processed" / "campaign_segmented.csv")
    comp = pd.read_csv(ROOT / "data" / "processed" / "competitor_features_engineered.csv")

    assert len(camp) == 1800
    assert len(comp) == 600
    assert (camp["clicks"] <= camp["impressions"]).all()
    assert (camp["conversions"] <= camp["clicks"]).all()
    assert (camp["daily_spend"] > 0).all()
    assert (comp["observed_active_days"] >= 0).all()


def test_no_target_leakage_in_model_features():
    from src.feature_engineering import (
        PRE_LAUNCH_CATEGORICAL_FEATURES,
        PRE_LAUNCH_NUMERIC_FEATURES,
    )

    forbidden = {
        "impressions",
        "clicks",
        "conversions",
        "revenue",
        "roas",
        "log_roas",
        "ctr",
        "cvr",
        "cpc",
        "cpa",
        "rpc",
        "rpi",
        "rpconv",
    }
    used = set(PRE_LAUNCH_NUMERIC_FEATURES + PRE_LAUNCH_CATEGORICAL_FEATURES)
    assert used.isdisjoint(forbidden), f"Leakage detected: {used & forbidden}"


def test_saved_model_predicts_cleanly():
    model = joblib.load(ROOT / "models" / "best_roas_model.joblib")
    camp = pd.read_csv(ROOT / "data" / "processed" / "campaign_features.csv").head(5)
    from src.feature_engineering import (
        PRE_LAUNCH_CATEGORICAL_FEATURES,
        PRE_LAUNCH_NUMERIC_FEATURES,
    )

    preds = model.predict(camp[PRE_LAUNCH_NUMERIC_FEATURES + PRE_LAUNCH_CATEGORICAL_FEATURES])
    assert len(preds) == 5
    assert np.all(np.isfinite(preds))


def test_sql_and_report_outputs_exist():
    tables = ROOT / "outputs" / "tables"
    expected_sql = [
        "sql_campaign_level_summary.csv",
        "sql_platform_comparison.csv",
        "sql_industry_benchmarks.csv",
        "sql_creative_format_performance.csv",
        "sql_funnel_stage_analysis.csv",
        "sql_high_spend_low_efficiency_campaigns.csv",
        "sql_campaign_efficiency_quadrant_summary.csv",
        "sql_competitor_creative_strategy_summary.csv",
        "sql_brand_creative_diversity_sql.csv",
    ]
    for fname in expected_sql:
        assert (tables / fname).exists(), f"Missing SQL output: {fname}"

    split_meta = json.loads((ROOT / "outputs" / "model_results" / "split_metadata.json").read_text())
    assert split_meta["train_rows"] + split_meta["test_rows"] == 1800
