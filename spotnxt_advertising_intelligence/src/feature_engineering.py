"""
Feature engineering for campaign performance and competitor creative intelligence.

Clearly separates:
1. Pre-launch / decision-time features (safe for predictive modeling without target leakage).
2. Post-outcome / realized performance metrics (used for EDA, segmentation, and BI).
"""

from __future__ import annotations

import numpy as np
import pandas as pd


ASSUMED_GROSS_MARGIN = 0.30  # Explicitly documented assumption for profitability proxy


def engineer_campaign_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create campaign economics, efficiency benchmarks, temporal, and interaction features."""
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"])

    # --- A. Campaign Economics (zero-denominator safe) ---
    out["ctr"] = np.where(out["impressions"] > 0, out["clicks"] / out["impressions"], np.nan)
    out["cvr"] = np.where(out["clicks"] > 0, out["conversions"] / out["clicks"], np.nan)
    out["cpc"] = np.where(out["clicks"] > 0, out["daily_spend"] / out["clicks"], np.nan)
    out["cpa"] = np.where(out["conversions"] > 0, out["daily_spend"] / out["conversions"], np.nan)
    out["cpm"] = np.where(out["impressions"] > 0, (out["daily_spend"] / out["impressions"]) * 1000.0, np.nan)
    out["roas"] = np.where(out["daily_spend"] > 0, out["revenue"] / out["daily_spend"], np.nan)
    out["log_roas"] = np.log1p(np.maximum(out["roas"], 0.0))
    out["rpc"] = np.where(out["clicks"] > 0, out["revenue"] / out["clicks"], np.nan)
    out["rpi"] = np.where(out["impressions"] > 0, out["revenue"] / out["impressions"], np.nan)
    out["rpconv"] = np.where(out["conversions"] > 0, out["revenue"] / out["conversions"], np.nan)

    # Profitability proxy (explicitly assumes 30% gross margin; NOT actual profit)
    out["gross_profit_proxy_30pct"] = (out["revenue"] * ASSUMED_GROSS_MARGIN) - out["daily_spend"]
    out["is_profitable_30pct_proxy"] = (out["roas"] >= (1.0 / ASSUMED_GROSS_MARGIN)).astype(int)

    # --- B. Scaling & Relative Efficiency Benchmarks ---
    out["log_daily_spend"] = np.log1p(out["daily_spend"])
    out["spend_tier"] = pd.qcut(
        out["daily_spend"], q=4, labels=["Q1_Low", "Q2_Moderate", "Q3_High", "Q4_VeryHigh"]
    ).astype(str)

    # Relative indices against sufficiently populated group medians (min group size >= 300 here)
    ind_med_roas = out.groupby("industry")["roas"].transform("median")
    plat_med_roas = out.groupby("platform")["roas"].transform("median")
    funnel_med_roas = out.groupby("funnel_stage")["roas"].transform("median")
    funnel_med_cvr = out.groupby("funnel_stage")["cvr"].transform("median")
    plat_med_ctr = out.groupby("platform")["ctr"].transform("median")

    out["roas_index_vs_industry"] = np.where(ind_med_roas > 0, out["roas"] / ind_med_roas, np.nan)
    out["roas_index_vs_platform"] = np.where(plat_med_roas > 0, out["roas"] / plat_med_roas, np.nan)
    out["roas_index_vs_funnel"] = np.where(funnel_med_roas > 0, out["roas"] / funnel_med_roas, np.nan)
    out["cvr_index_vs_funnel"] = np.where(funnel_med_cvr > 0, out["cvr"] / funnel_med_cvr, np.nan)
    out["ctr_index_vs_platform"] = np.where(plat_med_ctr > 0, out["ctr"] / plat_med_ctr, np.nan)

    # --- C. Temporal Features (pre-launch / calendar safe) ---
    out["day_of_week"] = out["date"].dt.dayofweek
    out["day_name"] = out["date"].dt.day_name()
    out["is_weekend"] = (out["day_of_week"] >= 5).astype(int)
    out["week_of_month"] = ((out["date"].dt.day - 1) // 7 + 1).astype(int)
    out["month"] = out["date"].dt.month
    out["days_since_start"] = (out["date"] - out["date"].min()).dt.days

    # --- D. Interaction Features (pre-launch categorical combinations) ---
    out["platform_x_format"] = out["platform"] + " | " + out["creative_format"]
    out["platform_x_funnel"] = out["platform"] + " | " + out["funnel_stage"]
    out["industry_x_angle"] = out["industry"] + " | " + out["message_angle"]
    out["industry_x_format"] = out["industry"] + " | " + out["creative_format"]
    out["format_x_angle"] = out["creative_format"] + " | " + out["message_angle"]
    out["funnel_x_angle"] = out["funnel_stage"] + " | " + out["message_angle"]
    out["funnel_x_format"] = out["funnel_stage"] + " | " + out["creative_format"]

    # --- E. Efficiency Quadrant (for BI / EDA) ---
    med_spend = out["daily_spend"].median()
    med_roas = out["roas"].median()
    conditions = [
        (out["daily_spend"] >= med_spend) & (out["roas"] >= med_roas),
        (out["daily_spend"] >= med_spend) & (out["roas"] < med_roas),
        (out["daily_spend"] < med_spend) & (out["roas"] >= med_roas),
        (out["daily_spend"] < med_spend) & (out["roas"] < med_roas),
    ]
    labels = [
        "High Spend / High ROAS (Scalable Winners)",
        "High Spend / Low ROAS (Efficiency Drain)",
        "Low Spend / High ROAS (Untapped Gems)",
        "Low Spend / Low ROAS (Underperformers)",
    ]
    out["efficiency_quadrant"] = np.select(conditions, labels, default="Unclassified")

    return out


def engineer_competitor_features(df: pd.DataFrame) -> pd.DataFrame:
    """Create creative intelligence, complexity, discount, and interaction features."""
    out = df.copy()
    out["first_seen_date"] = pd.to_datetime(out["first_seen_date"])
    out["last_seen_date"] = pd.to_datetime(out["last_seen_date"])

    # Text length & ratio features
    out["headline_to_body_ratio"] = out["headline_length_chars"] / np.maximum(
        out["primary_text_length_chars"], 1
    )
    out["total_copy_length_chars"] = out["headline_length_chars"] + out["primary_text_length_chars"]
    out["headline_length_cat"] = pd.qcut(
        out["headline_length_chars"], q=3, labels=["Short", "Medium", "Long"]
    ).astype(str)
    out["primary_text_length_cat"] = pd.qcut(
        out["primary_text_length_chars"], q=3, labels=["Short", "Medium", "Long"]
    ).astype(str)

    # Discount intensity
    out["has_discount"] = (out["offer_discount_pct"] > 0).astype(int)
    out["discount_tier"] = pd.cut(
        out["offer_discount_pct"],
        bins=[-1, 0, 10, 20, 100],
        labels=["None (0%)", "Low (1-10%)", "Medium (11-20%)", "High (>20%)"],
    ).astype(str)

    # Persuasion cue count (creative complexity proxy: 0 to 4)
    out["persuasion_cue_count"] = (
        out["has_social_proof"]
        + out["has_price_mention"]
        + out["has_urgency_language"]
        + out["has_discount"]
    )

    # Combinations
    out["platform_x_format"] = out["platform"] + " | " + out["creative_format"]
    out["format_x_angle"] = out["creative_format"] + " | " + out["message_angle"]
    out["funnel_x_format"] = out["funnel_stage"] + " | " + out["creative_format"]
    out["funnel_x_angle"] = out["funnel_stage"] + " | " + out["message_angle"]
    out["industry_x_angle"] = out["industry"] + " | " + out["message_angle"]
    out["discount_x_format"] = out["discount_tier"] + " | " + out["creative_format"]

    # Temporal & persistence indicators (note: NOT profitability!)
    out["first_seen_month"] = out["first_seen_date"].dt.to_period("M").astype(str)
    p75_days = out["observed_active_days"].quantile(0.75)
    out["is_top_quartile_persistence"] = (out["observed_active_days"] >= p75_days).astype(int)

    return out


# Strict feature availability policy for predictive modeling
PRE_LAUNCH_NUMERIC_FEATURES = [
    "daily_spend",
    "log_daily_spend",
    "average_order_value",
    "day_of_week",
    "is_weekend",
    "week_of_month",
    "month",
    "days_since_start",
]

PRE_LAUNCH_CATEGORICAL_FEATURES = [
    "industry",
    "platform",
    "creative_format",
    "message_angle",
    "funnel_stage",
    "platform_x_format",
    "platform_x_funnel",
    "industry_x_angle",
    "funnel_x_format",
]
