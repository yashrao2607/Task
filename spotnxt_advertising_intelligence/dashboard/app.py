"""
Spotnxt Advertising Intelligence — Decision-Support System

Run:
    streamlit run dashboard/app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROC_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "outputs"
MODELS_DIR = ROOT / "models"

QUADRANT_COLORS = {
    "High Spend / High ROAS (Scalable Winners)": "#0F766E",
    "Low Spend / High ROAS (Untapped Gems)": "#0284C7",
    "High Spend / Low ROAS (Efficiency Drain)": "#C2410C",
    "Low Spend / Low ROAS (Underperformers)": "#94A3B8",
}

st.set_page_config(
    page_title="Spotnxt | Advertising Intelligence",
    page_icon="◆",
    layout="wide",
    initial_sidebar_state="expanded",
)


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            color: #0F172A;
        }
        .stApp {
            background-color: #F8FAFC;
            color: #0F172A;
        }
        .stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp label, .stApp span {
            color: #0F172A;
        }
        section[data-testid="stSidebar"] {
            background-color: #0F172A;
            color: #F8FAFC;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        section[data-testid="stSidebar"] .stRadio label {
            padding: 6px 10px;
            border-radius: 6px;
            font-weight: 500;
        }
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-top: 3px solid #0F766E;
            border-radius: 8px;
            padding: 16px 18px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .kpi-card.warn {
            border-top-color: #C2410C;
        }
        .kpi-label {
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #64748B;
            font-weight: 600;
            margin-bottom: 6px;
        }
        .kpi-value {
            font-family: 'IBM Plex Mono', monospace;
            font-size: 1.55rem;
            font-weight: 600;
            color: #0F172A;
            line-height: 1.2;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 6px;
        }
        .section-tag {
            display: inline-block;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #0F766E;
            background: #CCFBF1;
            padding: 3px 8px;
            border-radius: 4px;
            margin-bottom: 6px;
        }
        .callout-box {
            background: #FFFFFF;
            border-left: 4px solid #0F766E;
            border-top: 1px solid #E2E8F0;
            border-right: 1px solid #E2E8F0;
            border-bottom: 1px solid #E2E8F0;
            border-radius: 0 8px 8px 0;
            padding: 14px 18px;
            margin: 10px 0 18px 0;
        }
        .callout-box.caution {
            border-left-color: #C2410C;
        }
        .rec-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 18px 20px;
            margin-bottom: 14px;
        }
        .badge {
            display: inline-block;
            font-family: 'IBM Plex Mono', monospace;
            font-size: 0.72rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 4px;
            margin-right: 8px;
        }
        .badge-high { background: #FFEDD5; color: #9A3412; }
        .badge-med { background: #E0F2FE; color: #075985; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 400) -> go.Figure:
    fig.update_layout(
        template="plotly_white",
        height=height,
        margin=dict(l=28, r=20, t=72, b=36),
        font=dict(family="Inter, sans-serif", color="#0F172A", size=12),
        title=dict(font=dict(size=15, color="#0F172A"), x=0.0, y=0.97, xanchor="left", yanchor="top"),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="right",
            x=1.0,
            font=dict(color="#0F172A", size=11),
        ),
    )
    fig.update_xaxes(showgrid=False, linecolor="#CBD5E1", tickfont=dict(color="#334155"), title_font=dict(color="#0F172A"))
    fig.update_yaxes(gridcolor="#F1F5F9", linecolor="#CBD5E1", tickfont=dict(color="#334155"), title_font=dict(color="#0F172A"))
    return fig


def kpi_card(label: str, value: str, sub: str, warn: bool = False) -> None:
    cls = "kpi-card warn" if warn else "kpi-card"
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="kpi-label">{label}</div>
            <div class="kpi-value">{value}</div>
            <div class="kpi-sub">{sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data
def load_data() -> dict[str, pd.DataFrame]:
    camp = pd.read_csv(PROC_DIR / "campaign_segmented.csv", parse_dates=["date"])
    median_aov = camp["average_order_value"].median()
    camp["aov_adjusted_roas"] = camp["roas"] * (median_aov / camp["average_order_value"])
    return {
        "camp": camp,
        "comp": pd.read_csv(OUT_DIR / "tables" / "comp_ads_with_archetypes.csv"),
        "comp_arch": pd.read_csv(OUT_DIR / "tables" / "comp_archetype_profiles.csv"),
        "brand_div": pd.read_csv(OUT_DIR / "tables" / "comp_brand_diversity.csv"),
        "whitespace": pd.read_csv(OUT_DIR / "tables" / "comp_whitespace_hypotheses.csv"),
        "model_comp": pd.read_csv(OUT_DIR / "model_results" / "model_comparison.csv"),
        "shap": pd.read_csv(OUT_DIR / "model_results" / "shap_feature_importance.csv"),
        "perm": pd.read_csv(OUT_DIR / "model_results" / "permutation_importance.csv"),
        "recs": pd.read_csv(OUT_DIR / "tables" / "marketing_recommendations.csv"),
        "impact": pd.read_csv(OUT_DIR / "tables" / "business_impact_scenarios.csv"),
    }


@st.cache_resource
def load_model():
    return joblib.load(MODELS_DIR / "best_roas_model.joblib")


def predict_with_interval(model_pipe, input_row: pd.DataFrame) -> tuple[float, float, float]:
    """Return (mean_pred_roas, p25_roas, p75_roas) using RandomForest tree distribution."""
    prep = model_pipe.named_steps["prep"]
    est = model_pipe.named_steps["model"]
    X_t = prep.transform(input_row)
    if hasattr(est, "estimators_"):
        tree_preds = np.array([tree.predict(X_t)[0] for tree in est.estimators_])
        med_log = float(np.mean(tree_preds))
        p25_log, p75_log = np.quantile(tree_preds, [0.25, 0.75])
    else:
        med_log = float(est.predict(X_t)[0])
        p25_log, p75_log = med_log - 0.35, med_log + 0.35
    return (
        max(float(np.expm1(med_log)), 0.0),
        max(float(np.expm1(p25_log)), 0.0),
        max(float(np.expm1(p75_log)), 0.0),
    )


def main() -> None:
    inject_custom_css()
    if not (PROC_DIR / "campaign_segmented.csv").exists():
        st.error("Processed datasets missing. Run `python main.py` first.")
        return

    data = load_data()
    camp = data["camp"]

    st.sidebar.markdown("### ◆ SPOTNXT INTELLIGENCE")
    st.sidebar.caption("Advertising Decision-Support Prototype")
    st.sidebar.markdown("---")
    page = st.sidebar.radio(
        "Workspace",
        [
            "Executive Overview",
            "Campaign Intelligence",
            "Competitor Intelligence",
            "Predictive Analytics",
            "Marketing Recommendations",
        ],
        label_visibility="collapsed",
    )
    st.sidebar.markdown("---")
    st.sidebar.caption(
        "Scope: 1,800 first-party rows (180 campaigns) & 600 competitor ads (60 brands). "
        "Synthetic data; observational associations do not imply causation."
    )

    if page == "Executive Overview":
        st.markdown('<span class="section-tag">01 / Portfolio Health</span>', unsafe_allow_html=True)
        st.title("Executive Advertising Intelligence")

        total_spend = camp["daily_spend"].sum()
        total_rev = camp["revenue"].sum()
        blended_roas = total_rev / total_spend
        total_conv = int(camp["conversions"].sum())
        avg_ctr = camp["ctr"].mean() * 100
        avg_cvr = camp["cvr"].mean() * 100

        drain = camp[camp["efficiency_quadrant"] == "High Spend / Low ROAS (Efficiency Drain)"]
        drain_spend_pct = 100.0 * drain["daily_spend"].sum() / total_spend
        drain_roas = drain["revenue"].sum() / drain["daily_spend"].sum()

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            kpi_card("Total Ad Spend", f"₹{total_spend/1e5:,.2f}L", f"{camp['campaign_id'].nunique()} campaigns · {len(camp):,} rows")
        with c2:
            kpi_card("Total Revenue", f"₹{total_rev/1e7:,.2f}Cr", f"{total_conv:,} conversions · Avg AOV ₹{camp['average_order_value'].mean():,.0f}")
        with c3:
            kpi_card("Blended ROAS", f"{blended_roas:.2f}x", f"CTR {avg_ctr:.2f}% · CVR {avg_cvr:.2f}%")
        with c4:
            kpi_card("Efficiency Drain Share", f"{drain_spend_pct:.1f}%", f"₹{drain['daily_spend'].sum()/1e5:.1f}L spend at {drain_roas:.2f}x ROAS", warn=True)

        st.markdown(
            """
            <div class="callout-box">
            <strong>Core Diagnosis:</strong> Portfolio ROAS (9.16x) masks a severe capital-allocation imbalance.
            <strong>35.3% of total budget</strong> sits in <em>High Spend / Low ROAS</em> rows generating <strong>3.35x</strong> ROAS
            (barely above a 30%-margin breakeven of 3.33x), while <em>Low Spend / High ROAS Gems</em> deliver <strong>15.01x</strong>
            on 14.2% of spend.
            </div>
            """,
            unsafe_allow_html=True,
        )

        col_left, col_right = st.columns([1.25, 1.0])
        with col_left:
            quad = (
                camp.groupby("efficiency_quadrant")
                .agg(
                    spend_pct=("daily_spend", lambda s: 100.0 * s.sum() / total_spend),
                    rev_pct=("revenue", lambda s: 100.0 * s.sum() / total_rev),
                )
                .reset_index()
            )
            fig_q = go.Figure()
            fig_q.add_trace(go.Bar(name="Share of Spend (%)", x=quad["efficiency_quadrant"], y=quad["spend_pct"], marker_color="#334155"))
            fig_q.add_trace(go.Bar(name="Share of Revenue (%)", x=quad["efficiency_quadrant"], y=quad["rev_pct"], marker_color="#0F766E"))
            fig_q.update_layout(barmode="group", title="Spend vs. Revenue Share by Efficiency Quadrant")
            st.plotly_chart(style_plotly(fig_q, 380), use_container_width=True)

        with col_right:
            funnel_s = (
                camp.groupby("funnel_stage")
                .agg(median_roas=("roas", "median"), median_cvr=("cvr", lambda s: s.median() * 100))
                .reindex(["Awareness", "Consideration", "Conversion"])
                .reset_index()
            )
            fig_f = px.bar(
                funnel_s,
                x="funnel_stage",
                y="median_roas",
                text=funnel_s.apply(lambda r: f"{r['median_roas']:.2f}x\n({r['median_cvr']:.2f}% CVR)", axis=1),
                color="funnel_stage",
                color_discrete_sequence=["#94A3B8", "#64748B", "#0F766E"],
                title="Funnel Stage Efficiency (p_fdr = 3.06e-08)",
            )
            fig_f.update_traces(textposition="outside", showlegend=False)
            fig_f.update_yaxes(range=[0, 9.5], title="Median ROAS")
            st.plotly_chart(style_plotly(fig_f, 380), use_container_width=True)

    elif page == "Campaign Intelligence":
        st.markdown('<span class="section-tag">02 / First-Party Diagnostics</span>', unsafe_allow_html=True)
        st.title("Campaign Efficiency & Diminishing-Returns Lab")

        f1, f2, f3, f4 = st.columns(4)
        ind_sel = f1.multiselect("Industry", sorted(camp["industry"].unique()), default=sorted(camp["industry"].unique()))
        plat_sel = f2.multiselect("Platform", sorted(camp["platform"].unique()), default=sorted(camp["platform"].unique()))
        fmt_sel = f3.multiselect("Format", sorted(camp["creative_format"].unique()), default=sorted(camp["creative_format"].unique()))
        fun_sel = f4.multiselect("Funnel Stage", sorted(camp["funnel_stage"].unique()), default=sorted(camp["funnel_stage"].unique()))

        filt = camp[
            camp["industry"].isin(ind_sel)
            & camp["platform"].isin(plat_sel)
            & camp["creative_format"].isin(fmt_sel)
            & camp["funnel_stage"].isin(fun_sel)
        ]
        if filt.empty:
            st.warning("No observations match the selected filters.")
            return

        tab1, tab2, tab3 = st.tabs(["Efficiency Matrix & Conditional Reversals", "Spend Diminishing Returns (Split vs. Scale)", "Campaign Triage List"])

        with tab1:
            c1, c2 = st.columns([1.2, 1.0])
            with c1:
                fig_sc = px.scatter(
                    filt,
                    x="daily_spend",
                    y="revenue",
                    color="efficiency_quadrant",
                    color_discrete_map=QUADRANT_COLORS,
                    hover_data=["campaign_id", "industry", "platform", "funnel_stage", "roas", "average_order_value"],
                    title=f"Spend vs. Revenue Matrix ({len(filt):,} rows)",
                    opacity=0.68,
                )
                st.plotly_chart(style_plotly(fig_sc, 420), use_container_width=True)
            with c2:
                plat_fun = (
                    filt.groupby(["funnel_stage", "platform"])["roas"]
                    .agg(["mean", "median"])
                    .reset_index()
                )
                fig_pf = px.bar(
                    plat_fun,
                    x="funnel_stage",
                    y="mean",
                    color="platform",
                    barmode="group",
                    color_discrete_map={"Meta": "#0F766E", "Google": "#334155"},
                    title="Conditional Platform Performance (Mean ROAS by Funnel)",
                )
                st.plotly_chart(style_plotly(fig_pf, 420), use_container_width=True)

            st.caption(
                "Note: Google leads mean ROAS in Awareness (8.90x vs. 8.34x), whereas Meta leads in Conversion (10.87x vs. 9.16x). "
                "Aggregate platform averages hide this funnel-stage reversal."
            )

        with tab2:
            st.subheader("Empirical Spend–ROAS Inflection (~₹7,500/day)")
            filt_c = filt.copy()
            filt_c["spend_bin"] = pd.cut(filt_c["daily_spend"], bins=8)
            binned = (
                filt_c.groupby("spend_bin", observed=False)
                .agg(mid_spend=("daily_spend", "mean"), med_roas=("roas", "median"), mean_roas=("roas", "mean"))
                .dropna()
            )
            fig_nl = go.Figure()
            fig_nl.add_trace(go.Scatter(x=binned["mid_spend"], y=binned["med_roas"], mode="lines+markers", name="Median ROAS", line=dict(color="#0F766E", width=3)))
            fig_nl.add_trace(go.Scatter(x=binned["mid_spend"], y=binned["mean_roas"], mode="lines+markers", name="Mean ROAS", line=dict(color="#64748B", dash="dot")))
            fig_nl.add_vline(x=7500, line_dash="dash", line_color="#C2410C", annotation_text="Quadratic Peak (~₹7,500/day)")
            fig_nl.update_layout(title="Observed Spend Tier Curve vs. Quadratic Inflection", xaxis_title="Daily Spend (₹)", yaxis_title="ROAS")
            st.plotly_chart(style_plotly(fig_nl, 360), use_container_width=True)

            st.markdown("#### Split-vs-Scale Budget Allocator (Quadratic Curve Simulation)")
            target_budget = st.slider("Proposed Daily Budget for a Single Ad Set (₹)", 4000, 16000, 12000, 500)
            base_c = 1.95
            s_single = target_budget / 1000.0
            s_split = (target_budget / 2.0) / 1000.0
            roas_single = float(np.expm1(base_c + 0.17578 * s_single - 0.01172 * (s_single**2)))
            roas_split = float(np.expm1(base_c + 0.17578 * s_split - 0.01172 * (s_split**2)))
            sc1, sc2, sc3 = st.columns(3)
            with sc1:
                kpi_card("1 Ad Set (Concentrated)", f"{roas_single:.2f}x", f"Est. rev: ₹{roas_single*target_budget:,.0f}", warn=True)
            with sc2:
                kpi_card("2 Parallel Ad Sets (Split)", f"{roas_split:.2f}x", f"Est. rev: ₹{roas_split*target_budget:,.0f}")
            with sc3:
                kpi_card("Estimated Efficiency Delta", f"{((roas_split/roas_single)-1)*100:+.1f}%", "Directional quadratic estimate")

        with tab3:
            st.subheader("Monday-Morning Audit: Top Efficiency-Drain & Unstable Campaigns")
            triage = (
                filt.groupby("campaign_id")
                .agg(
                    rows=("performance_row_id", "count"),
                    total_spend=("daily_spend", "sum"),
                    total_revenue=("revenue", "sum"),
                    blended_roas=("roas", lambda s: filt.loc[s.index, "revenue"].sum() / filt.loc[s.index, "daily_spend"].sum()),
                    aov_adj_roas=("aov_adjusted_roas", "median"),
                    roas_std=("roas", "std"),
                )
                .reset_index()
            )
            triage["roas_cv"] = (triage["roas_std"] / triage["blended_roas"]).round(2)
            drain_list = triage[triage["total_spend"] >= triage["total_spend"].median()].sort_values("blended_roas").head(12)
            st.dataframe(drain_list.round(2), use_container_width=True, hide_index=True)

    elif page == "Competitor Intelligence":
        st.markdown('<span class="section-tag">03 / Market Landscape</span>', unsafe_allow_html=True)
        st.title("Competitor Creative Archetypes & Whitespace")
        st.markdown(
            """
            <div class="callout-box caution">
            <strong>Methodological Guardrail:</strong> Competitor records contain no spend, clicks, conversions, or revenue.
            <code>observed_active_days</code> measures observed run duration only—not profitability. Whitespace cells below
            are testable hypotheses, not proven market gaps.
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            fig_arch = px.bar(
                data["comp_arch"].sort_values("n_ads"),
                x="n_ads",
                y="archetype_name",
                orientation="h",
                color="mean_active_days",
                color_continuous_scale="Teal",
                text="pct_ads",
                title="5 Discovered Competitor Creative Archetypes (n=600)",
            )
            fig_arch.update_traces(texttemplate="%{text}%", textposition="outside")
            st.plotly_chart(style_plotly(fig_arch, 390), use_container_width=True)

        with c2:
            fig_brand = px.scatter(
                data["brand_div"],
                x="diversity_composite_index",
                y="mean_discount_pct",
                size="n_ads",
                color="strategy_style",
                hover_data=["brand_id", "primary_industry", "mean_active_days"],
                color_discrete_map={"Diversified Multi-Angle": "#0F766E", "Concentrated / Focused": "#C2410C"},
                title="Brand Strategy Map: Creative Diversity vs. Discount Posture (60 Brands)",
            )
            st.plotly_chart(style_plotly(fig_brand, 390), use_container_width=True)

        st.subheader("Whitespace Opportunity Matrix (Competitor Scarcity × 1P Historical ROAS)")
        ws_only = st.checkbox("Filter to competitor-underrepresented cells (<= 2 ads)", value=True)
        ws_df = data["whitespace"]
        if ws_only:
            ws_df = ws_df[ws_df["is_underexplored_competitor"]]
        st.dataframe(
            ws_df[
                [
                    "industry",
                    "creative_format",
                    "message_angle",
                    "competitor_ad_count",
                    "first_party_rows",
                    "first_party_median_roas",
                    "whitespace_hypothesis_score",
                ]
            ].head(15).round(3),
            use_container_width=True,
            hide_index=True,
        )

    elif page == "Predictive Analytics":
        st.markdown('<span class="section-tag">04 / Leakage-Free ML</span>', unsafe_allow_html=True)
        st.title("Pre-Launch ROAS Predictor & Counterfactuals")

        split_meta = json.loads((OUT_DIR / "model_results" / "split_metadata.json").read_text())
        st.caption(
            f"Validation: Temporal Holdout (>= {split_meta['cutoff_date']}, n={split_meta['test_rows']}) & "
            f"5-Fold GroupKFold by campaign_id (n={split_meta['train_rows']}). Policy: {split_meta['feature_policy']}"
        )

        st.dataframe(data["model_comp"], use_container_width=True, hide_index=True)

        c1, c2 = st.columns(2)
        with c1:
            top_shap = data["shap"].head(10).iloc[::-1]
            fig_sh = px.bar(
                top_shap,
                x="mean_abs_shap",
                y="transformed_feature",
                color="direction_corr",
                orientation="h",
                color_continuous_scale="RdBu",
                title="Top 10 SHAP Drivers (Temporal Holdout)",
            )
            st.plotly_chart(style_plotly(fig_sh, 380), use_container_width=True)
        with c2:
            top_perm = data["perm"].head(8).iloc[::-1]
            fig_pm = px.bar(
                top_perm,
                x="importance_mean",
                y="feature",
                orientation="h",
                color_discrete_sequence=["#0F766E"],
                title="Permutation Importance (Raw Pre-Launch Features)",
            )
            st.plotly_chart(style_plotly(fig_pm, 380), use_container_width=True)

        st.markdown("---")
        st.subheader("Pre-Launch Planner & Counterfactual Simulator")
        model = load_model()
        p1, p2, p3, p4 = st.columns(4)
        industry = p1.selectbox("Industry", sorted(camp["industry"].unique()))
        platform = p2.selectbox("Platform", sorted(camp["platform"].unique()))
        funnel = p3.selectbox("Funnel Stage", ["Awareness", "Consideration", "Conversion"], index=2)
        c_format = p4.selectbox("Creative Format", sorted(camp["creative_format"].unique()))

        p5, p6, p7, p8 = st.columns(4)
        angle = p5.selectbox("Message Angle", sorted(camp["message_angle"].unique()))
        spend = p6.number_input("Daily Spend (₹)", 500.0, 20000.0, 6000.0, 500.0)
        aov = p7.number_input("Expected AOV (₹)", 700.0, 8000.0, 3600.0, 100.0)
        dow = p8.slider("Day of Week (0=Mon..6=Sun)", 0, 6, 2)

        def make_row(pltf: str, fnl: str, sp: float) -> pd.DataFrame:
            return pd.DataFrame(
                [
                    {
                        "daily_spend": sp,
                        "log_daily_spend": np.log1p(sp),
                        "average_order_value": aov,
                        "day_of_week": dow,
                        "is_weekend": int(dow >= 5),
                        "week_of_month": 2,
                        "month": 11,
                        "days_since_start": 60,
                        "industry": industry,
                        "platform": pltf,
                        "creative_format": c_format,
                        "message_angle": angle,
                        "funnel_stage": fnl,
                        "platform_x_format": f"{pltf} | {c_format}",
                        "platform_x_funnel": f"{pltf} | {fnl}",
                        "industry_x_angle": f"{industry} | {angle}",
                        "funnel_x_format": f"{fnl} | {c_format}",
                    }
                ]
            )

        pred_roas, p25, p75 = predict_with_interval(model, make_row(platform, funnel, spend))
        alt_pltf = "Google" if platform == "Meta" else "Meta"
        alt_roas, _, _ = predict_with_interval(model, make_row(alt_pltf, funnel, spend))
        conv_roas, _, _ = predict_with_interval(model, make_row(platform, "Conversion", spend))

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            kpi_card("Predicted ROAS", f"{pred_roas:.2f}x", f"Tree IQR: {p25:.2f}x – {p75:.2f}x")
        with m2:
            kpi_card("Expected Revenue", f"₹{pred_roas*spend:,.0f}", f"30% margin proxy: ₹{(pred_roas*spend*0.30-spend):,.0f}")
        with m3:
            kpi_card(f"Counterfactual: {alt_pltf}", f"{alt_roas:.2f}x", f"Delta vs. {platform}: {(alt_roas-pred_roas):+.2f}x")
        with m4:
            kpi_card("Counterfactual: Conversion", f"{conv_roas:.2f}x", f"Delta vs. {funnel}: {(conv_roas-pred_roas):+.2f}x")

    elif page == "Marketing Recommendations":
        st.markdown('<span class="section-tag">05 / Action & Impact</span>', unsafe_allow_html=True)
        st.title("Evidence-Backed Recommendations & Impact Model")

        for _, row in data["recs"].iterrows():
            badge_cls = "badge-high" if row["priority"] == "High" else "badge-med"
            st.markdown(
                f"""
                <div class="rec-card">
                    <div><span class="badge {badge_cls}">{row['id']} · {row['priority'].upper()}</span>
                    <strong>{row['recommendation']}</strong></div>
                    <p style="margin:8px 0 4px 0; color:#334155; font-size:0.9rem;"><strong>Evidence:</strong> {row['evidence']}</p>
                    <p style="margin:4px 0; color:#334155; font-size:0.9rem;"><strong>Confidence:</strong> {row['confidence']} &nbsp;|&nbsp; <strong>Expected Impact:</strong> {row['expected_impact']}</p>
                    <p style="margin:4px 0 0 0; color:#475569; font-size:0.86rem;"><strong>Experiment:</strong> {row['experiment']} &nbsp;|&nbsp; <strong>Measure:</strong> {row['measurement']}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.subheader("Hypothetical Monthly Impact Simulator (Non-Causal Sensitivity)")
        s1, s2, s3 = st.columns(3)
        budget = s1.number_input("Monthly Ad Spend (₹)", 100_000, 50_000_000, 1_000_000, 100_000)
        lift = s2.slider("Efficiency Lift Scenario (%)", 1.0, 15.0, 5.0, 0.5)
        margin = s3.slider("Assumed Gross Margin (%)", 15, 60, 30, 5) / 100.0

        obs_roas = float(camp["revenue"].sum() / camp["daily_spend"].sum())
        base_rev = budget * obs_roas
        new_rev = base_rev * (1.0 + lift / 100.0)
        inc_rev = new_rev - base_rev
        inc_gp = inc_rev * margin

        c1, c2, c3 = st.columns(3)
        with c1:
            kpi_card("Baseline Monthly Revenue", f"₹{base_rev:,.0f}", f"At observed {obs_roas:.2f}x blended ROAS")
        with c2:
            kpi_card(f"Projected Revenue (+{lift:.1f}%)", f"₹{new_rev:,.0f}", f"Incremental: +₹{inc_rev:,.0f}/mo")
        with c3:
            kpi_card("Incremental Gross Profit Proxy", f"₹{inc_gp:,.0f}/mo", f"Annualized: +₹{inc_gp*12:,.0f}/yr ({int(margin*100)}% margin)")


if __name__ == "__main__":
    main()
