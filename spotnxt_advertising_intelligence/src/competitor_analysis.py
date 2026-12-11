"""
Competitor creative intelligence: brand diversity, creative archetype clustering,
and competitive whitespace opportunity-hypothesis scoring.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.metrics import silhouette_score
from sklearn.mixture import GaussianMixture
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def _shannon_entropy(series: pd.Series) -> float:
    probs = series.value_counts(normalize=True).values
    probs = probs[probs > 0]
    return float(-np.sum(probs * np.log2(probs))) if len(probs) > 0 else 0.0


def compute_brand_diversity(comp_df: pd.DataFrame) -> pd.DataFrame:
    """Compute brand-level creative diversity metrics and concentration profiles."""
    rows = []
    for brand_id, grp in comp_df.groupby("brand_id"):
        rows.append(
            {
                "brand_id": brand_id,
                "primary_industry": grp["industry"].mode().iloc[0],
                "n_ads": len(grp),
                "n_formats": grp["creative_format"].nunique(),
                "n_angles": grp["message_angle"].nunique(),
                "n_funnel_stages": grp["funnel_stage"].nunique(),
                "n_platforms": grp["platform"].nunique(),
                "format_entropy": round(_shannon_entropy(grp["creative_format"]), 3),
                "angle_entropy": round(_shannon_entropy(grp["message_angle"]), 3),
                "mean_discount_pct": round(float(grp["offer_discount_pct"].mean()), 2),
                "mean_persuasion_cues": round(float(grp["persuasion_cue_count"].mean()), 2),
                "mean_active_days": round(float(grp["observed_active_days"].mean()), 2),
            }
        )
    out = pd.DataFrame(rows)
    out["diversity_composite_index"] = (
        (out["format_entropy"] / max(out["format_entropy"].max(), 1e-6)) * 0.5
        + (out["angle_entropy"] / max(out["angle_entropy"].max(), 1e-6)) * 0.5
    ).round(3)
    out["strategy_style"] = np.where(
        out["diversity_composite_index"] >= out["diversity_composite_index"].median(),
        "Diversified Multi-Angle",
        "Concentrated / Focused",
    )
    return out.sort_values("diversity_composite_index", ascending=False).reset_index(drop=True)


def discover_competitor_archetypes(
    comp_df: pd.DataFrame, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """
    Cluster competitor ads into creative archetypes using mixed-feature encoding
    and evaluate K=2..6 via Silhouette score.
    """
    num_cols = [
        "offer_discount_pct",
        "headline_length_chars",
        "primary_text_length_chars",
        "persuasion_cue_count",
        "has_social_proof",
        "has_price_mention",
        "has_urgency_language",
    ]
    cat_cols = ["platform", "creative_format", "funnel_stage", "landing_page_type"]

    pre = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_cols),
            ("cat", OneHotEncoder(sparse_output=False, handle_unknown="ignore"), cat_cols),
        ]
    )
    X = pre.fit_transform(comp_df[num_cols + cat_cols])

    diagnostics = []
    best_k = 4
    best_sil = -1.0
    for k in range(2, 7):
        km = KMeans(n_clusters=k, n_init=20, random_state=seed)
        labels = km.fit_predict(X)
        sil = float(silhouette_score(X, labels))
        gmm = GaussianMixture(n_components=k, random_state=seed, n_init=5)
        gmm_labels = gmm.fit_predict(X)
        gmm_sil = float(silhouette_score(X, gmm_labels))
        diagnostics.append(
            {
                "k": k,
                "kmeans_silhouette": round(sil, 4),
                "gmm_silhouette": round(gmm_sil, 4),
                "kmeans_inertia": round(float(km.inertia_), 2),
            }
        )
        if sil > best_sil:
            best_sil = sil
            best_k = k

    # Fit final KMeans with best_k (or k=4 if tied/interpretable)
    final_km = KMeans(n_clusters=best_k, n_init=30, random_state=seed)
    df_out = comp_df.copy()
    df_out["archetype_id"] = final_km.fit_predict(X)

    # Profile clusters and assign descriptive business identities
    profile = (
        df_out.groupby("archetype_id")
        .agg(
            n_ads=("ad_id", "count"),
            pct_ads=("ad_id", lambda s: round(100.0 * len(s) / len(df_out), 1)),
            mean_discount=("offer_discount_pct", "mean"),
            mean_headline_len=("headline_length_chars", "mean"),
            mean_primary_len=("primary_text_length_chars", "mean"),
            pct_social_proof=("has_social_proof", lambda s: 100.0 * s.mean()),
            pct_price_mention=("has_price_mention", lambda s: 100.0 * s.mean()),
            pct_urgency=("has_urgency_language", lambda s: 100.0 * s.mean()),
            mean_active_days=("observed_active_days", "mean"),
            top_format=("creative_format", lambda s: s.mode().iloc[0]),
            top_funnel=("funnel_stage", lambda s: s.mode().iloc[0]),
            top_angle=("message_angle", lambda s: s.mode().iloc[0]),
        )
        .reset_index()
    )

    name_map = {}
    for _, row in profile.iterrows():
        aid = int(row["archetype_id"])
        if row["pct_urgency"] >= 60:
            label = "Urgency & Scarcity Promoters"
        elif row["mean_discount"] >= 22:
            label = "Heavy-Discount Offer Pushers"
        elif row["pct_social_proof"] >= 50:
            label = "Social-Proof & Trust Builders"
        elif row["pct_price_mention"] >= 60:
            label = "Price-Transparent Direct Sellers"
        else:
            label = f"Balanced {row['top_format']} Storytellers"
        if label in name_map.values():
            label = f"{label} ({aid})"
        name_map[aid] = label

    df_out["archetype_name"] = df_out["archetype_id"].map(name_map)
    profile["archetype_name"] = profile["archetype_id"].map(name_map)

    return df_out, profile.round(2), {
        "best_k": best_k,
        "best_silhouette": round(best_sil, 4),
        "k_diagnostics": diagnostics,
    }


def analyze_competitive_whitespace(
    comp_df: pd.DataFrame, camp_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Identify underrepresented (industry x creative_format x message_angle) combinations
    in competitor observations and cross-reference with first-party historical benchmarks.

    Note: Competitor rarity is NOT proof of commercial opportunity; outputs are framed
    explicitly as testable opportunity hypotheses.
    """
    industries = sorted(comp_df["industry"].unique())
    formats = sorted(comp_df["creative_format"].unique())
    angles = sorted(comp_df["message_angle"].unique())
    grid = pd.MultiIndex.from_product(
        [industries, formats, angles],
        names=["industry", "creative_format", "message_angle"],
    ).to_frame(index=False)

    comp_counts = (
        comp_df.groupby(["industry", "creative_format", "message_angle"])
        .agg(
            competitor_ad_count=("ad_id", "count"),
            competitor_mean_active_days=("observed_active_days", "mean"),
        )
        .reset_index()
    )

    camp_bench = (
        camp_df.groupby(["industry", "creative_format", "message_angle"])
        .agg(
            first_party_rows=("performance_row_id", "count"),
            first_party_median_roas=("roas", "median"),
            first_party_mean_roas=("roas", "mean"),
            first_party_median_cvr=("cvr", "median"),
            first_party_total_spend=("daily_spend", "sum"),
        )
        .reset_index()
    )

    ws = grid.merge(comp_counts, on=["industry", "creative_format", "message_angle"], how="left")
    ws["competitor_ad_count"] = ws["competitor_ad_count"].fillna(0).astype(int)
    ws = ws.merge(camp_bench, on=["industry", "creative_format", "message_angle"], how="left")

    # Opportunity hypothesis score: combines competitor scarcity + first-party ROAS + sample confidence
    max_comp = max(ws["competitor_ad_count"].max(), 1)
    ws["competitor_scarcity_score"] = 1.0 - (ws["competitor_ad_count"] / max_comp)
    roas_min = ws["first_party_median_roas"].min()
    roas_max = ws["first_party_median_roas"].max()
    ws["first_party_roas_norm"] = (ws["first_party_median_roas"] - roas_min) / max(
        roas_max - roas_min, 1e-6
    )
    ws["sample_confidence_weight"] = np.minimum(ws["first_party_rows"].fillna(0) / 15.0, 1.0)

    ws["whitespace_hypothesis_score"] = (
        (0.45 * ws["competitor_scarcity_score"] + 0.55 * ws["first_party_roas_norm"].fillna(0))
        * ws["sample_confidence_weight"]
    ).round(3)

    ws["is_underexplored_competitor"] = ws["competitor_ad_count"] <= 2
    return ws.sort_values("whitespace_hypothesis_score", ascending=False).reset_index(drop=True)


def run_competitor_intelligence(
    comp_df: pd.DataFrame, camp_df: pd.DataFrame, outputs_dir: Path
) -> dict[str, Any]:
    """Run all competitor intelligence analyses and export tables."""
    tables_dir = outputs_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    brand_div = compute_brand_diversity(comp_df)
    brand_div.to_csv(tables_dir / "comp_brand_diversity.csv", index=False)

    comp_arch_df, arch_profile, arch_diag = discover_competitor_archetypes(comp_df)
    comp_arch_df.to_csv(tables_dir / "comp_ads_with_archetypes.csv", index=False)
    arch_profile.to_csv(tables_dir / "comp_archetype_profiles.csv", index=False)

    whitespace = analyze_competitive_whitespace(comp_df, camp_df)
    whitespace.to_csv(tables_dir / "comp_whitespace_hypotheses.csv", index=False)

    return {
        "brand_diversity": brand_div,
        "comp_with_archetypes": comp_arch_df,
        "archetype_profiles": arch_profile,
        "archetype_diagnostics": arch_diag,
        "whitespace": whitespace,
    }
