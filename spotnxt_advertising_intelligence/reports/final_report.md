# Spotnxt Advertising Intelligence: End-to-End Statistical, Competitive & Predictive Analysis

**Prepared for:** Spotnxt Data Scientist Intern Hiring Evaluation  
**Dataset Scope:** Synthetic sample dataset (`competitor_ads.csv`: 600 rows; `creative_features.csv`: 600 rows; `campaign_performance.csv`: 1,800 rows across 180 campaigns and 30 customers)  

---

## 1. Executive Summary

This project delivers a reproducible, leakage-free advertising intelligence system that connects **first-party campaign economics** with **competitor creative intelligence** to guide budget allocation, creative testing, and pre-launch campaign planning.

Across 1,800 daily campaign observations totaling **₹1,14,89,500** in ad spend and **₹10,52,85,875** in revenue (blended ROAS **9.16x**), our investigation uncovered **six primary, statistically validated findings**:

1. **Severe Pareto Asymmetry in Spend vs. Revenue**: *High Spend / Low ROAS (Efficiency Drain)* observations (440 rows) consume **35.27% of total spend (₹40.52L)** yet generate only **12.90% of revenue (₹1.36Cr)** at a blended ROAS of **3.35x**—barely above a 30%-margin breakeven (3.33x). Conversely, *Low Spend / High ROAS (Untapped Gems)* consume **14.20% of spend** for **23.26% of revenue (15.01x ROAS)**.
2. **Diminishing Marginal Returns Beyond ~₹7,500/day**: Campaign-clustered quadratic OLS (`F = 37.01, p = 1.44e-09`) and 4-df natural cubic splines confirm an inverted-U spend–ROAS relationship peaking near **~₹7,500/day** (`spend_k = +0.1758`, `spend_k² = -0.0117`).
3. **Funnel Stage Is the Strongest Controllable Performance Lever**: Conversion-stage campaigns achieve **3.23% median CVR** and **7.57x median ROAS**, significantly outperforming Consideration (**2.33% CVR**, **5.55x ROAS**; Kruskal-Wallis `p_fdr = 6.25e-29` for CVR, `p_fdr = 3.06e-08` for ROAS).
4. **Disciplined Null Finding on Two-Way Interactions**: Although raw subgroup medians vary (e.g., Fashion + Social Proof at 11.29x mean ROAS), formal partial F-tests with Benjamini-Hochberg FDR correction show no two-way interaction reaches `p_fdr < 0.05` (`industry × message_angle` `p_raw = 0.0187`, `p_fdr = 0.112`). Subgroup spikes are therefore framed as A/B test hypotheses rather than hard rules.
5. **Pre-Launch AOV & Funnel Stage Drive Predictable ROAS Signal**: Under a strict leakage-free temporal holdout (post-`2026-11-06`) and `GroupKFold(5)` by `campaign_id`, `RandomForest` achieves **R² = 0.343** on `log1p(ROAS)` (**R² = 0.428** on implied revenue), outperforming `DummyBaseline` (`R² = -0.002`). SHAP analysis identifies `average_order_value` (`mean |SHAP| = 0.388`) and `funnel_stage = Conversion` (`0.053`) as dominant pre-launch drivers.
6. **Five Competitor Creative Archetypes & Testable Whitespace**: Clustering 600 competitor ads reveals 5 distinct archetypes (led by *Balanced Video Storytellers* at 34.7% and *Price-Transparent Direct Sellers* at 24.8%). Cross-referencing competitor scarcity against first-party benchmarks surfaces testable creative whitespace hypotheses without equating competitor longevity (`observed_active_days`) with profitability.

---

## 2. Business Problem

Performance marketers face two recurring challenges:
1. **Budget Misallocation**: Scaling spend blindly on high-revenue or broad-funnel campaigns often triggers diminishing marginal returns and silent margin erosion.
2. **Disconnected Creative Strategy**: Teams rarely connect competitor creative monitoring (formats, angles, discounts, cues) with first-party efficiency benchmarks in a disciplined, hypothesis-driven testing workflow.

---

## 3. Dataset Understanding & Constraints

- `competitor_ads.csv` (600 rows, 60 `brand_id`s, `2026-08-01` to `2027-02-10`): Ad-level metadata and `observed_active_days`. Contains **no** competitor spend, impressions, clicks, conversions, or revenue.
- `creative_features.csv` (600 rows): Joins 1:1 with `competitor_ads.csv` on `ad_id` and adds `has_social_proof`, `has_price_mention`, and `has_urgency_language`.
- `campaign_performance.csv` (1,800 rows, 180 `campaign_id`s, 30 `customer_id`s, `2026-09-01` to `2026-11-29`): First-party daily performance rows. Intentionally **not joinable** to competitor ads at individual-ad level.

**Required Instrumentation to Bridge Competitor & First-Party Data in Production**: To link competitor intelligence to first-party outcomes in Spotnxt, the platform would need shared taxonomy/creative-embedding IDs, auction-overlap timestamps, impression-share / Auction Insights exports, and brand-level spend-tier estimates.

---

## 4. Data Quality Investigation

Full details are documented in [data_quality_report.md](data_quality_report.md). Key findings:
- **Zero missing values**, **zero exact duplicate rows**, and **zero funnel-logic violations** (`clicks > impressions = 0`, `conversions > clicks = 0`, `daily_spend <= 0 = 0`).
- **100% 1:1 join** between `competitor_ads` and `creative_features` with 0 mismatches across all 7 shared columns.
- **Structural Identifier Nuance**: Multiple `customer_id`s and industries share a single `campaign_id`, and 4 `(campaign_id, customer_id, date)` pairs have multiple rows. `performance_row_id` is the unique key, and `GroupKFold` by `campaign_id` is enforced in ML validation.
- **Pre-configured AOV**: `average_order_value` is populated even on the 53 zero-conversion rows and exhibits `Uniform(0.85, 1.15)` multiplicative noise relative to `revenue / conversions` on positive-conversion rows.
- **Templated Competitor Copy**: `creative_text` has 119 unique templated strings across 600 ads, making structured metadata clustering more appropriate than heavy NLP topic modeling.
- **Outliers**: Right-skewed `revenue` outliers (5.3% above IQR upper fence) are genuine high-volume conversion days and are retained via `log1p` transformation and median/bootstrap inference.

---

## 5. Research Questions

1. **Efficiency & Scaling**: Are high-revenue campaigns always efficient, and does spending more exhibit diminishing returns?
2. **Conditional Performance**: Do creative formats and message angles perform differently across funnel stages and industries, or are apparent differences sampling noise?
3. **Competitor Strategy**: What creative archetypes exist, how diverse are brands, and which combinations are underrepresented?
4. **Predictive Decision Support**: How accurately can pre-launch attributes predict `log1p(ROAS)` without target leakage?

---

## 6. Feature Engineering

Implemented in `src/feature_engineering.py`:
- **Campaign Economics (Zero-Safe)**: `ctr`, `cvr`, `cpc`, `cpa`, `cpm`, `roas`, `log_roas`, `rpc`, `rpi`, `rpconv`, and an explicitly assumed 30%-margin `gross_profit_proxy_30pct` (clearly distinguished from true net profit).
- **Relative Benchmarks & Quadrants**: `roas_index_vs_industry`, `roas_index_vs_platform`, `roas_index_vs_funnel`, and 4-quadrant `efficiency_quadrant`.
- **Competitor Intelligence**: `headline_to_body_ratio`, `discount_tier`, `persuasion_cue_count` (0–4), and `is_top_quartile_persistence`.
- **Strict Feature Availability Policy**: Predictive models use **only** `PRE_LAUNCH_NUMERIC_FEATURES` and `PRE_LAUNCH_CATEGORICAL_FEATURES` (`daily_spend`, `log_daily_spend`, `average_order_value`, calendar features, and pre-launch categoricals/interactions).

---

## 7. Exploratory & SQL Analysis

Nine analytical SQL queries (`sql/advertising_intelligence.sql`) executed via SQLite with CTEs and window functions confirm:

| Efficiency Quadrant | Rows | Spend Share | Revenue Share | Blended ROAS | Mean CVR |
| --- | ---: | ---: | ---: | ---: | ---: |
| High Spend / High ROAS (Scalable Winners) | 460 | 36.96% | 59.25% | 14.69x | 3.42% |
| Low Spend / High ROAS (Untapped Gems) | 440 | 14.20% | 23.26% | 15.01x | 3.22% |
| High Spend / Low ROAS (Efficiency Drain) | 440 | 35.27% | 12.90% | 3.35x | 2.21% |
| Low Spend / Low ROAS (Underperformers) | 460 | 13.57% | 4.58% | 3.10x | 1.90% |

---

## 8. Advanced Statistical Findings

All multi-test families were corrected using **Benjamini-Hochberg FDR** (`outputs/tables/stat_*.csv`):
- **Funnel Stage -> CVR & ROAS**: Kruskal-Wallis `H = 136.24` (`p_fdr = 6.25e-29`, `eps² = 0.0747`) for CVR; `H = 39.57` (`p_fdr = 3.06e-08`, `eps² = 0.0209`) for ROAS.
- **Spend Tier -> CVR & ROAS**: `H = 33.72` (`p_fdr = 1.82e-06`) for CVR; `H = 25.29` (`p_fdr = 8.07e-05`) for ROAS.
- **Message Angle -> CVR**: `H = 26.65` (`p_fdr = 3.21e-04`), led by *Social Proof* (2.99% median CVR).
- **Creative Format -> CTR**: `H = 11.66` (`p_fdr = 0.0345`), led by *Video* (1.39%) and *Carousel* (1.39%).
- **Nonlinear Spend–ROAS Curvature**: Quadratic OLS (campaign-clustered SEs) yields `spend_k = +0.17578 (p=3.36e-09)` and `spend_k² = -0.01172 (p=7.70e-08)`, peaking at **~₹7,500/day** (`F = 37.01, p = 1.44e-09`).
- **Interaction Tests**: `industry × message_angle` (`p_raw = 0.0187`, `p_fdr = 0.112`) and all other two-way interactions are **not significant after FDR correction**.

---

## 9. Competitor Intelligence Findings

- **Brand Creative Diversity**: Across 60 brands (4–17 ads each), mean format breadth is 3.37/4 and mean angle breadth is 4.42/6; brands split cleanly into *Diversified Multi-Angle* vs. *Concentrated / Focused* strategies.
- **Five Competitor Archetypes (`K=5`)**:
  1. *Balanced Video Storytellers* (34.7% of ads, mean 37.9 active days)
  2. *Price-Transparent Direct Sellers* (24.8%, 100% price mention, mean 38.5 active days)
  3. *Social-Proof & Trust Builders* (15.0%, 100% social proof, mean 34.1 active days)
  4. *Urgency & Scarcity Promoters* (14.3%, 100% urgency, mean 36.5 active days)
  5. *Hybrid Social-Proof & Price Builders* (11.2%, mean 34.9 active days)
- **Observed Active Days**: Neither `funnel_stage` (`p_fdr = 0.996`) nor `discount_tier` (`p_fdr = 0.996`) significantly predicts `observed_active_days` after FDR correction; `message_angle` is borderline (`p_raw = 0.0071`, `p_fdr = 0.0571`).
- **Whitespace Hypotheses**: Out of 120 `industry × creative_format × message_angle` cells, 13 have `<=1` competitor ad. Cross-referencing with first-party ROAS highlights testable candidates (e.g., underrepresented Video/Carousel combinations in Food & Beverage and Fashion).

---

## 10. Machine Learning Methodology

- **Model A (Pre-Launch ROAS Prediction)**: Predicts `log1p(roas)` using 6 models (`DummyBaseline`, `LinearRegression`, `RidgeRegression`, `RandomForest`, `GradientBoosting`, `XGBoost`) inside `scikit-learn` `Pipeline`s.
- **Model B (Campaign Segmentation)**: K-Means & GMM evaluated across `K=2..6` on standardized economics; `K=2` maximizes Silhouette score, separating campaigns into *High-Scale Efficient Winners* (51.2% of rows, 84.3% of revenue, 12.13x median ROAS) and *Low-Scale Underperformers* (48.8% of rows, 15.7% of revenue, 3.02x median ROAS).

---

## 11. Model Validation

- **Temporal Holdout**: Trained on `2026-09-01` to `2026-11-06` (1,340 rows); tested on `2026-11-07` to `2026-11-29` (460 rows).
- **Group-Aware CV**: 5-fold `GroupKFold` grouped by `campaign_id` inside the training window.

| Model | GroupKFold RMSE (log) | Temporal Test MAE (log) | Temporal Test RMSE (log) | Temporal Test R² (log) | Implied Revenue R² |
| --- | ---: | ---: | ---: | ---: | ---: |
| **RandomForest** | **0.6861** | **0.5321** | **0.6804** | **0.3429** | 0.4281 |
| RidgeRegression | 0.6902 | 0.5422 | 0.6813 | 0.3412 | 0.3899 |
| LinearRegression | 0.6942 | 0.5439 | 0.6837 | 0.3365 | 0.3888 |
| XGBoost | 0.6987 | 0.5460 | 0.7068 | 0.2910 | **0.4519** |
| GradientBoosting | 0.6963 | 0.5449 | 0.7163 | 0.2717 | 0.4488 |
| DummyBaseline | 0.8359 | 0.6823 | 0.8403 | -0.0023 | 0.1285 |

---

## 12. Model Explainability

SHAP (`TreeExplainer` on `RandomForest`) and permutation importance on the temporal holdout agree:
1. `average_order_value` (`mean |SHAP| = 0.3877`, `+0.970` direction) — higher-ticket products structurally yield higher revenue per conversion.
2. `funnel_stage = Conversion` (`0.0527`, `+0.954`).
3. `log_daily_spend` (`0.0461`) and `daily_spend` (`0.0436`).
4. `platform_x_funnel = Meta | Conversion` (`0.0369`, `+0.954`).

---

## 13. Business Recommendations

1. **REC-01 (High)**: Cap single-ad-set daily spend near **~₹7,500/day** and split excess budget into parallel Conversion ad sets. *Test via geo/campaign split test.*
2. **REC-02 (High)**: Audit the **Efficiency Drain** quadrant (35.3% of spend, 3.35x ROAS) and reallocate 15–25% of underperforming Consideration/Awareness spend toward Conversion & Untapped Gems. *Test via 21-day holdout reallocation.*
3. **REC-03 (Medium)**: Prioritize *Social Proof* and *Problem-Solution* angles in Conversion campaigns, and *Video/Carousel* for CTR. *Test via 2×2 creative A/B test.*
4. **REC-04 (Medium)**: Run 10–15% test-budget experiments on competitor-underrepresented whitespace combinations with strong first-party benchmarks.
5. **REC-05 (Medium)**: Deploy the `RandomForest` pre-launch ROAS scorer in **shadow/advisory mode** for campaign QA.

---

## 14. Revenue-Impact Scenarios (Hypothetical, Non-Causal)

Anchored on observed blended ROAS (**9.164x**) for a hypothetical **₹10,00,000/month** ad budget assuming 30% gross margin:

| Scenario | Blended ROAS | Monthly Revenue | Incremental Monthly Revenue | Incremental 30% Margin Profit Proxy |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 9.164x | ₹91,63,660 | ₹0 | ₹0 |
| +3% Efficiency Lift | 9.439x | ₹94,38,570 | +₹2,74,910 | +₹82,473 |
| **+5% Efficiency Lift** | **9.622x** | **₹96,21,843** | **+₹4,58,183** | **+₹1,37,455** |
| +10% Efficiency Lift | 10.080x | ₹1,00,80,026 | +₹9,16,366 | +₹2,74,910 |

---

## 15. Limitations

1. **Synthetic & Observational Data**: Cannot establish causal lift without randomized holdouts.
2. **No Competitor Outcomes**: Competitor spend, conversions, and profitability are unobserved.
3. **Unobserved Margin & Audience Variables**: True net profit requires COGS, returns, and shipping; pre-launch R² (~0.34) reflects missing audience/bid/creative-quality signals.

---

## 16. Future Improvements

- Integrate post-view / multi-touch attribution and true product-level gross margins.
- Add automated creative-embedding similarity (CLIP/text embeddings) once real non-templated ad copy and images are ingested.
- Upgrade to causal uplift modeling (geo-lift / synthetic control) using A/B experiment logs.

---

## 17. Spotnxt Deployment Approach

1. **Batch ETL & Feature Store**: Schedule `data_processing.py` + `feature_engineering.py` daily via Airflow/Prefect to populate Spotnxt's warehouse.
2. **SQL Monitoring Layer**: Run `advertising_intelligence.sql` views to flag Efficiency Drain campaigns and spend >₹7,500/day alerts.
3. **Advisory Scoring API**: Serve `best_roas_model.joblib` via FastAPI in shadow mode inside Spotnxt's campaign planner UI, paired with the Streamlit decision-support dashboard.

---

## 18. Conclusion

By combining strict data auditing, FDR-corrected statistical inference, leakage-free temporal ML validation, SHAP explainability, and competitor archetype discovery, this project turns noisy synthetic ad data into a disciplined, testable, and commercially grounded decision-support system for Spotnxt.
