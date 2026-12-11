"""
End-to-end reproducible pipeline for Spotnxt Advertising Intelligence.

Executes:
1. Data audit & cleaning (Phase 1)
2. Feature engineering (Phase 2)
3. Statistical inference & hypothesis testing (Phase 4)
4. Competitor creative intelligence & whitespace (Phase 9)
5. SQL analytical queries (Phase 15)
6. Predictive ML modeling, segmentation, & SHAP explainability (Phases 5-6)
7. Business recommendations & financial impact scenarios (Phases 7-8)
8. Publication-ready diagnostic figures in outputs/figures/
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.competitor_analysis import run_competitor_intelligence
from src.data_processing import run_data_pipeline
from src.feature_engineering import engineer_campaign_features, engineer_competitor_features
from src.model_evaluation import compute_explainability
from src.model_training import segment_campaign_performance, train_and_validate_roas_models
from src.recommendations import export_recommendations_and_impact
from src.sql_analysis import run_sql_analytics
from src.statistical_analysis import run_all_statistical_analyses


def generate_key_figures(
    camp_df: pd.DataFrame,
    comp_arch_df: pd.DataFrame,
    stat_res: dict,
    model_res: dict,
    figures_dir: Path,
) -> None:
    """Generate focused, high-signal diagnostic figures for reports."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")

    # 1. Spend vs ROAS Nonlinearity (Diminishing Returns)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.scatter(
        camp_df["daily_spend"] / 1000.0,
        camp_df["roas"],
        alpha=0.22,
        s=18,
        color="#457b9d",
        label="Daily campaign observations",
    )
    curve = pd.DataFrame(stat_res["nonlinearity"]["spend_curve"])
    ax.plot(
        curve["spend_k"],
        curve["pred_roas_spline"],
        color="#e63946",
        linewidth=2.5,
        label="Natural cubic spline fit (Conversion / Meta ref)",
    )
    ax.axvline(7.5, color="#2a9d8f", linestyle="--", linewidth=1.8, label="Quadratic peak (~₹7,500/day)")
    ax.set_ylim(0, min(45, camp_df["roas"].quantile(0.98)))
    ax.set_xlabel("Daily Spend (₹ Thousands)")
    ax.set_ylabel("ROAS (Revenue / Spend)")
    ax.set_title("Nonlinear Spend–Efficiency Curve: Diminishing Marginal ROAS Beyond ~₹7,500/day")
    ax.legend()
    plt.tight_layout()
    fig.savefig(figures_dir / "fig1_spend_roas_nonlinearity.png", dpi=160)
    plt.close(fig)

    # 2. Funnel Stage & Message Angle Performance
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    order_funnel = ["Awareness", "Consideration", "Conversion"]
    sns.boxplot(
        data=camp_df,
        x="funnel_stage",
        y="roas",
        order=order_funnel,
        ax=axes[0],
        showfliers=False,
        palette="Set2",
    )
    axes[0].set_title("ROAS Distribution by Funnel Stage (Fliers Hidden)")
    axes[0].set_xlabel("Funnel Stage")
    axes[0].set_ylabel("ROAS")

    piv = camp_df.pivot_table(index="industry", columns="message_angle", values="roas", aggfunc="median")
    sns.heatmap(piv, annot=True, fmt=".2f", cmap="YlGnBu", ax=axes[1])
    axes[1].set_title("Median ROAS: Industry × Message Angle (Exploratory)")
    axes[1].set_xlabel("Message Angle")
    axes[1].set_ylabel("Industry")
    plt.tight_layout()
    fig.savefig(figures_dir / "fig2_funnel_and_angle_matrix.png", dpi=160)
    plt.close(fig)

    # 3. Efficiency Quadrants (Spend vs Revenue)
    fig, ax = plt.subplots(figsize=(9, 5.5))
    sns.scatterplot(
        data=camp_df,
        x="daily_spend",
        y="revenue",
        hue="efficiency_quadrant",
        alpha=0.55,
        s=30,
        ax=ax,
    )
    ax.axvline(camp_df["daily_spend"].median(), color="gray", linestyle="--", alpha=0.6)
    ax.set_title("Campaign Efficiency Quadrants: Daily Spend vs. Daily Revenue")
    ax.set_xlabel("Daily Spend (₹)")
    ax.set_ylabel("Daily Revenue (₹)")
    ax.legend(title="Segment", fontsize=8, loc="upper left")
    plt.tight_layout()
    fig.savefig(figures_dir / "fig3_efficiency_quadrants.png", dpi=160)
    plt.close(fig)

    # 4. Competitor Archetypes & Active Days
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    arch_counts = comp_arch_df["archetype_name"].value_counts()
    axes[0].barh(arch_counts.index[::-1], arch_counts.values[::-1], color="#264653")
    axes[0].set_title("Competitor Creative Archetypes (n=600 Ads)")
    axes[0].set_xlabel("Ad Count")

    sns.boxplot(
        data=comp_arch_df,
        y="archetype_name",
        x="observed_active_days",
        ax=axes[1],
        palette="viridis",
    )
    axes[1].set_title("Observed Active Days by Archetype (Not Proof of Profit)")
    axes[1].set_xlabel("Observed Active Days")
    axes[1].set_ylabel("")
    plt.tight_layout()
    fig.savefig(figures_dir / "fig4_competitor_archetypes.png", dpi=160)
    plt.close(fig)

    # 5. Model Comparison (Temporal Holdout RMSE)
    comp_models = model_res["comparison"].sort_values("test_rmse_log_roas")
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    ax.barh(comp_models["model"][::-1], comp_models["test_rmse_log_roas"][::-1], color="#2a9d8f")
    ax.set_xlabel("Temporal Holdout RMSE on log1p(ROAS) (Lower is Better)")
    ax.set_title("Model Benchmark on Leakage-Free Temporal Holdout")
    plt.tight_layout()
    fig.savefig(figures_dir / "fig5_model_comparison.png", dpi=160)
    plt.close(fig)


def run_pipeline(project_root: Path | None = None) -> dict:
    """Run all analytical stages and return a summary dictionary."""
    root = project_root or Path(__file__).resolve().parent
    raw_dir = root / "data" / "raw"
    proc_dir = root / "data" / "processed"
    reports_dir = root / "reports"
    outputs_dir = root / "outputs"
    models_dir = root / "models"
    sql_file = root / "sql" / "advertising_intelligence.sql"

    comp_clean, camp_clean, audit_report = run_data_pipeline(raw_dir, proc_dir, reports_dir, outputs_dir)
    camp_fe = engineer_campaign_features(camp_clean)
    comp_fe = engineer_competitor_features(comp_clean)

    camp_fe.to_csv(proc_dir / "campaign_features.csv", index=False)
    comp_fe.to_csv(proc_dir / "competitor_features_engineered.csv", index=False)

    stat_res = run_all_statistical_analyses(camp_fe, comp_fe, outputs_dir)
    comp_intel = run_competitor_intelligence(comp_fe, camp_fe, outputs_dir)
    sql_res = run_sql_analytics(camp_fe, comp_fe, sql_file, outputs_dir)

    model_res = train_and_validate_roas_models(camp_fe, models_dir, outputs_dir / "model_results")
    seg_res = segment_campaign_performance(camp_fe, outputs_dir / "model_results")
    seg_res["df_clustered"].to_csv(proc_dir / "campaign_segmented.csv", index=False)

    explain_res = compute_explainability(
        model_res["best_pipeline"],
        model_res["train_df"],
        model_res["test_df"],
        outputs_dir / "model_results",
        outputs_dir / "figures",
    )

    recs_df, impact_df = export_recommendations_and_impact(
        camp_fe, comp_intel["whitespace"], stat_res, model_res, outputs_dir
    )

    generate_key_figures(
        camp_fe, comp_intel["comp_with_archetypes"], stat_res, model_res, outputs_dir / "figures"
    )

    summary = {
        "audit_rows": {
            "competitor_ads": len(comp_clean),
            "campaign_performance": len(camp_clean),
        },
        "best_model": model_res["best_model_name"],
        "sql_queries_executed": len(sql_res),
        "n_recommendations": len(recs_df),
    }
    (outputs_dir / "pipeline_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_pipeline()
    print("Pipeline completed successfully:", res)
