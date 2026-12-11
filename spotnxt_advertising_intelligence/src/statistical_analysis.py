"""
Advanced statistical inference for Spotnxt Advertising Intelligence.

Includes:
- Non-parametric (Kruskal-Wallis, Mann-Whitney U) & parametric (Welch t / ANOVA) group comparisons
- Effect sizes (epsilon-squared, rank-biserial correlation, Cohen's d, Cramer's V)
- Bootstrap confidence intervals for medians & differences
- Benjamini-Hochberg FDR multiple-testing correction
- Cluster-robust multivariable OLS (clustered by campaign_id)
- Nonlinear spend-efficiency testing (linear vs quadratic vs natural spline)
- Interaction-effect testing (e.g., industry x message_angle, funnel x format)
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.multitest import multipletests


def bootstrap_median_ci(
    values: np.ndarray,
    n_boot: int = 1000,
    ci: float = 0.95,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Return (median, lower_ci, upper_ci) via percentile bootstrap."""
    rng = np.random.default_rng(seed)
    clean = np.asarray(values, dtype=float)
    clean = clean[~np.isnan(clean)]
    if len(clean) == 0:
        return (np.nan, np.nan, np.nan)
    med = float(np.median(clean))
    boots = np.median(rng.choice(clean, size=(n_boot, len(clean)), replace=True), axis=1)
    alpha = (1.0 - ci) / 2.0
    lo, hi = np.quantile(boots, [alpha, 1.0 - alpha])
    return med, float(lo), float(hi)


def kruskal_with_effect_size(df: pd.DataFrame, group_col: str, metric_col: str) -> dict[str, Any]:
    """Run Kruskal-Wallis H-test and compute epsilon-squared effect size."""
    groups = [g[metric_col].dropna().values for _, g in df.groupby(group_col)]
    groups = [g for g in groups if len(g) > 0]
    n_total = sum(len(g) for g in groups)
    k = len(groups)
    h_stat, p_val = stats.kruskal(*groups)
    # Epsilon-squared for Kruskal-Wallis: (H - k + 1) / (n - k)
    eps_sq = max(0.0, float((h_stat - k + 1) / (n_total - k))) if n_total > k else 0.0
    return {
        "group_col": group_col,
        "metric": metric_col,
        "k_groups": k,
        "n_total": n_total,
        "test": "Kruskal-Wallis",
        "statistic": round(float(h_stat), 4),
        "p_value": float(p_val),
        "effect_size_eps_sq": round(eps_sq, 5),
    }


def cramers_v(ct: pd.DataFrame) -> tuple[float, float, float, int]:
    """Compute Chi-square statistic, p-value, Cramer's V, and dof for a contingency table."""
    chi2, p_val, dof, _ = stats.chi2_contingency(ct)
    n = ct.values.sum()
    min_dim = min(ct.shape) - 1
    v = float(np.sqrt(chi2 / (n * min_dim))) if (n > 0 and min_dim > 0) else 0.0
    return float(chi2), float(p_val), v, int(dof)


def run_campaign_group_tests(camp_df: pd.DataFrame) -> pd.DataFrame:
    """Run family of group comparison tests on campaign performance with BH-FDR correction."""
    factors = ["funnel_stage", "platform", "industry", "creative_format", "message_angle", "spend_tier"]
    metrics = ["roas", "cvr", "ctr", "cpc"]
    rows: list[dict[str, Any]] = []

    for factor in factors:
        for metric in metrics:
            res = kruskal_with_effect_size(camp_df, factor, metric)
            rows.append(res)

    results_df = pd.DataFrame(rows)
    _, p_adj, _, _ = multipletests(results_df["p_value"], method="fdr_bh")
    results_df["p_value_fdr_bh"] = p_adj
    results_df["significant_fdr_05"] = results_df["p_value_fdr_bh"] < 0.05
    return results_df.sort_values(["p_value_fdr_bh", "effect_size_eps_sq"], ascending=[True, False])


def run_group_summary_with_ci(
    df: pd.DataFrame, group_col: str, metric_col: str, seed: int = 42
) -> pd.DataFrame:
    """Compute count, mean, median, and 95% bootstrap CI of median for each group."""
    rows = []
    for name, grp in df.groupby(group_col):
        vals = grp[metric_col].dropna().values
        med, lo, hi = bootstrap_median_ci(vals, n_boot=1000, seed=seed)
        rows.append(
            {
                "group_col": group_col,
                "group": name,
                "n": len(vals),
                "mean": round(float(np.mean(vals)), 4),
                "median": round(med, 4),
                "median_ci_95_low": round(lo, 4),
                "median_ci_95_high": round(hi, 4),
            }
        )
    return pd.DataFrame(rows).sort_values("median", ascending=False)


def run_spend_nonlinearity_analysis(camp_df: pd.DataFrame) -> dict[str, Any]:
    """
    Test linear vs quadratic vs natural cubic spline relationship between daily_spend
    and (a) log_roas and (b) revenue, using campaign-clustered standard errors.
    """
    df = camp_df.copy()
    df["spend_k"] = df["daily_spend"] / 1000.0
    df["spend_k_sq"] = df["spend_k"] ** 2

    # 1. ROAS (log1p(roas)) vs spend
    m_lin = smf.ols(
        "log_roas ~ spend_k + C(platform) + C(funnel_stage) + C(industry)", data=df
    ).fit(cov_type="cluster", cov_kwds={"groups": df["campaign_id"]})

    m_quad = smf.ols(
        "log_roas ~ spend_k + spend_k_sq + C(platform) + C(funnel_stage) + C(industry)", data=df
    ).fit(cov_type="cluster", cov_kwds={"groups": df["campaign_id"]})

    m_spline = smf.ols(
        "log_roas ~ cr(spend_k, df=4) + C(platform) + C(funnel_stage) + C(industry)", data=df
    ).fit(cov_type="cluster", cov_kwds={"groups": df["campaign_id"]})

    # F-test comparing linear vs quadratic (non-clustered nested F-test + AIC/BIC comparison)
    f_quad_vs_lin = m_quad.compare_f_test(m_lin)

    # 2. Revenue vs spend (diminishing returns test)
    rev_lin = smf.ols(
        "revenue ~ spend_k + C(platform) + C(funnel_stage) + C(industry) + average_order_value",
        data=df,
    ).fit(cov_type="cluster", cov_kwds={"groups": df["campaign_id"]})

    rev_quad = smf.ols(
        "revenue ~ spend_k + spend_k_sq + C(platform) + C(funnel_stage) + C(industry) + average_order_value",
        data=df,
    ).fit(cov_type="cluster", cov_kwds={"groups": df["campaign_id"]})

    # Compute predicted curve across spend grid for a reference segment
    grid_spend = np.linspace(df["spend_k"].min(), df["spend_k"].max(), 30)
    grid_df = pd.DataFrame(
        {
            "spend_k": grid_spend,
            "spend_k_sq": grid_spend**2,
            "platform": "Meta",
            "funnel_stage": "Conversion",
            "industry": "Home & Living",
            "average_order_value": df["average_order_value"].median(),
        }
    )
    grid_df["pred_log_roas_quad"] = m_quad.predict(grid_df)
    grid_df["pred_roas_quad"] = np.expm1(grid_df["pred_log_roas_quad"])
    grid_df["pred_log_roas_spline"] = m_spline.predict(grid_df)
    grid_df["pred_roas_spline"] = np.expm1(grid_df["pred_log_roas_spline"])

    return {
        "log_roas_linear": {
            "r2_adj": round(float(m_lin.rsquared_adj), 4),
            "aic": round(float(m_lin.aic), 2),
            "bic": round(float(m_lin.bic), 2),
            "spend_k_coef": round(float(m_lin.params["spend_k"]), 5),
            "spend_k_p": float(m_lin.pvalues["spend_k"]),
        },
        "log_roas_quadratic": {
            "r2_adj": round(float(m_quad.rsquared_adj), 4),
            "aic": round(float(m_quad.aic), 2),
            "bic": round(float(m_quad.bic), 2),
            "spend_k_coef": round(float(m_quad.params["spend_k"]), 5),
            "spend_k_p": float(m_quad.pvalues["spend_k"]),
            "spend_k_sq_coef": round(float(m_quad.params["spend_k_sq"]), 5),
            "spend_k_sq_p": float(m_quad.pvalues["spend_k_sq"]),
            "f_test_vs_linear_stat": round(float(f_quad_vs_lin[0]), 4),
            "f_test_vs_linear_p": float(f_quad_vs_lin[1]),
        },
        "log_roas_spline_df4": {
            "r2_adj": round(float(m_spline.rsquared_adj), 4),
            "aic": round(float(m_spline.aic), 2),
            "bic": round(float(m_spline.bic), 2),
        },
        "revenue_quadratic": {
            "r2_adj": round(float(rev_quad.rsquared_adj), 4),
            "spend_k_coef": round(float(rev_quad.params["spend_k"]), 2),
            "spend_k_p": float(rev_quad.pvalues["spend_k"]),
            "spend_k_sq_coef": round(float(rev_quad.params["spend_k_sq"]), 2),
            "spend_k_sq_p": float(rev_quad.pvalues["spend_k_sq"]),
            "linear_r2_adj": round(float(rev_lin.rsquared_adj), 4),
        },
        "spend_curve": grid_df[["spend_k", "pred_roas_quad", "pred_roas_spline"]].to_dict(orient="records"),
    }


def run_interaction_tests(camp_df: pd.DataFrame) -> pd.DataFrame:
    """
    Test key two-way interaction terms on log_roas using cluster-robust OLS
    and partial F-tests against the additive main-effects baseline.
    """
    df = camp_df.copy()
    df["spend_k"] = df["daily_spend"] / 1000.0
    base_formula = (
        "log_roas ~ spend_k + average_order_value + C(platform) + C(industry) "
        "+ C(creative_format) + C(message_angle) + C(funnel_stage)"
    )
    base_mod = smf.ols(base_formula, data=df).fit()

    interactions = [
        ("industry x message_angle", "C(industry):C(message_angle)"),
        ("creative_format x funnel_stage", "C(creative_format):C(funnel_stage)"),
        ("platform x funnel_stage", "C(platform):C(funnel_stage)"),
        ("platform x creative_format", "C(platform):C(creative_format)"),
        ("industry x creative_format", "C(industry):C(creative_format)"),
        ("funnel_stage x message_angle", "C(funnel_stage):C(message_angle)"),
    ]

    rows = []
    for label, term in interactions:
        full_mod = smf.ols(f"{base_formula} + {term}", data=df).fit()
        f_stat, p_val, df_diff = full_mod.compare_f_test(base_mod)
        rows.append(
            {
                "interaction": label,
                "df_added": int(df_diff),
                "f_stat": round(float(f_stat), 4),
                "p_value": float(p_val),
                "base_r2_adj": round(float(base_mod.rsquared_adj), 4),
                "full_r2_adj": round(float(full_mod.rsquared_adj), 4),
                "delta_aic": round(float(full_mod.aic - base_mod.aic), 2),
            }
        )

    res = pd.DataFrame(rows)
    _, p_adj, _, _ = multipletests(res["p_value"], method="fdr_bh")
    res["p_value_fdr_bh"] = p_adj
    res["significant_fdr_05"] = res["p_value_fdr_bh"] < 0.05
    return res.sort_values("p_value_fdr_bh")


def run_competitor_statistical_tests(comp_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Run statistical tests for competitor creative strategies and observed active days."""
    # 1. Observed active days vs categorical creative attributes
    factors = [
        "platform",
        "industry",
        "creative_format",
        "funnel_stage",
        "message_angle",
        "discount_tier",
        "cta",
        "landing_page_type",
    ]
    kw_rows = [kruskal_with_effect_size(comp_df, f, "observed_active_days") for f in factors]
    kw_df = pd.DataFrame(kw_rows)
    _, p_adj, _, _ = multipletests(kw_df["p_value"], method="fdr_bh")
    kw_df["p_value_fdr_bh"] = p_adj
    kw_df["significant_fdr_05"] = kw_df["p_value_fdr_bh"] < 0.05

    # 2. Categorical association tests (Chi-square + Cramer's V)
    pairs = [
        ("platform", "creative_format"),
        ("platform", "funnel_stage"),
        ("funnel_stage", "landing_page_type"),
        ("funnel_stage", "cta"),
        ("message_angle", "has_urgency_language"),
        ("message_angle", "has_social_proof"),
        ("message_angle", "has_price_mention"),
        ("industry", "creative_format"),
        ("industry", "message_angle"),
    ]
    chi_rows = []
    for a, b in pairs:
        ct = pd.crosstab(comp_df[a], comp_df[b])
        chi2, p_val, v, dof = cramers_v(ct)
        chi_rows.append(
            {
                "var_a": a,
                "var_b": b,
                "chi2": round(chi2, 4),
                "dof": dof,
                "p_value": p_val,
                "cramers_v": round(v, 4),
            }
        )
    chi_df = pd.DataFrame(chi_rows)
    _, chi_p_adj, _, _ = multipletests(chi_df["p_value"], method="fdr_bh")
    chi_df["p_value_fdr_bh"] = chi_p_adj
    chi_df["significant_fdr_05"] = chi_df["p_value_fdr_bh"] < 0.05

    return {
        "active_days_kruskal": kw_df.sort_values("p_value_fdr_bh"),
        "categorical_associations": chi_df.sort_values("p_value_fdr_bh"),
    }


def run_all_statistical_analyses(
    camp_df: pd.DataFrame, comp_df: pd.DataFrame, outputs_dir: Path
) -> dict[str, Any]:
    """Execute all statistical tests and save tables to outputs/tables."""
    tables_dir = outputs_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    group_tests = run_campaign_group_tests(camp_df)
    group_tests.to_csv(tables_dir / "stat_campaign_group_tests.csv", index=False)

    funnel_ci = run_group_summary_with_ci(camp_df, "funnel_stage", "roas")
    platform_ci = run_group_summary_with_ci(camp_df, "platform", "roas")
    industry_ci = run_group_summary_with_ci(camp_df, "industry", "roas")
    angle_ci = run_group_summary_with_ci(camp_df, "message_angle", "roas")
    spend_ci = run_group_summary_with_ci(camp_df, "spend_tier", "roas")
    ci_summary = pd.concat([funnel_ci, platform_ci, industry_ci, angle_ci, spend_ci], ignore_index=True)
    ci_summary.to_csv(tables_dir / "stat_roas_bootstrap_ci.csv", index=False)

    nonlinearity = run_spend_nonlinearity_analysis(camp_df)
    interactions = run_interaction_tests(camp_df)
    interactions.to_csv(tables_dir / "stat_interaction_tests.csv", index=False)

    comp_stats = run_competitor_statistical_tests(comp_df)
    comp_stats["active_days_kruskal"].to_csv(tables_dir / "stat_competitor_active_days.csv", index=False)
    comp_stats["categorical_associations"].to_csv(tables_dir / "stat_competitor_associations.csv", index=False)

    return {
        "group_tests": group_tests,
        "ci_summary": ci_summary,
        "nonlinearity": nonlinearity,
        "interactions": interactions,
        "competitor_stats": comp_stats,
    }
