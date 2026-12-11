# Data Quality & Audit Report

## 1. Executive Audit Summary

All three synthetic datasets (`competitor_ads.csv`, `creative_features.csv`, and `campaign_performance.csv`) were audited for structural integrity, missingness, duplicate keys, domain consistency, date validity, logical consistency, and outliers. Overall, the datasets are structurally clean (0 missing values, 0 exact duplicate rows, 0 funnel-logic violations such as `clicks > impressions` or `conversions > clicks`), with several **important structural nuances** that directly govern downstream feature engineering, validation, and modeling:

1. **Shared Campaign & Customer Identifiers**: `campaign_performance.csv` has 1,800 rows across 180 `campaign_id`s and 30 `customer_id`s, with up to 16 customers and 5 industries sharing a single `campaign_id`, plus 85 repeated `(campaign_id, date)` pairs and 4 repeated `(campaign_id, customer_id, date)` pairs. Therefore, `performance_row_id` is the true row-level primary key, and `campaign_id`/`customer_id` must be treated carefully in group-aware and temporal validation.
2. **Pre-configured AOV vs. Realized Revenue/Conversion**: In `campaign_performance.csv`, `average_order_value` is populated even on the 53 zero-conversion rows, and for positive-conversion rows, `revenue / (conversions * average_order_value)` ranges from 0.85 to 1.1499 (mean 0.9995). Thus `average_order_value` acts as an expected/baseline order value with multiplicative noise around realized revenue rather than a post-hoc division.
3. **Templated Competitor Copy**: `creative_text` in `competitor_ads.csv` has only 119 unique strings across 600 ads, indicating templated copy rather than diverse natural language. Heavyweight NLP topic modeling is therefore unwarranted; structured creative metadata and lightweight TF-IDF similarity are more appropriate.
4. **Right-Skewed Revenue Outliers**: `revenue` shows 109 upper-fence IQR outliers (6.06% of rows). Inspection confirms these are valid high-volume, high-AOV conversion days—not data errors—so they are retained and handled via robust/log-transformed modeling and sensitivity checks rather than deletion.

## 2. Dataset Structural Overview

| Dataset | Rows | Columns | Missing Values | Exact Duplicates | Primary Key |
| --- | ---: | ---: | ---: | ---: | --- |
| `competitor_ads.csv` | 600 | 17 | 0 | 0 | `ad_id` (600 unique) |
| `creative_features.csv` | 600 | 11 | 0 | 0 | `ad_id` (600 unique) |
| `campaign_performance.csv` | 1800 | 15 | 0 | 0 | `performance_row_id` (1800 unique) |

## 3. Cross-Table & Domain Alignment

- `ad_id` overlap between `competitor_ads` and `creative_features`: **600 / 600** (100% 1:1 join).
- Mismatches across all 7 shared columns (`industry`, `creative_format`, `message_angle`, `headline_length_chars`, `primary_text_length_chars`, `offer_discount_pct`, `landing_page_type`): **0**.
- Categorical levels (`industry`, `platform`, `creative_format`, `message_angle`, `funnel_stage`) align 100% between `competitor_ads` and `campaign_performance`.

## 4. Logical Consistency & Date Validity

### Competitor Ads (`competitor_ads.csv`)
- Date range: `first_seen_date` from **2026-08-01** to **2026-11-28**; `last_seen_date` from **2026-08-07** to **2027-02-10**.
- `last_seen_date < first_seen_date`: **0** violations.
- `observed_active_days != (last_seen_date - first_seen_date).days`: **0** violations.
- Discount bounds `[0, 100]` and positive text lengths: **0** violations.

### Campaign Performance (`campaign_performance.csv`)
- Date range: **2026-09-01** to **2026-11-29** (0 invalid dates).
- `clicks > impressions`: **0** violations.
- `conversions > clicks`: **0** violations.
- `daily_spend <= 0` or `impressions <= 0` or `clicks == 0`: **0** violations.
- Zero-conversion rows: **53** (all have `revenue == 0`, 0 inconsistencies).

## 5. Outlier Assessment & Treatment Policy

| Dataset | Feature | Q1 | Q3 | Upper Fence | Above Upper Fence | Treatment |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `campaign_performance` | `daily_spend` | 3587.5725 | 9231.36 | 17697.0413 | 0 (0.0%) | Retained; evaluated via log/median & sensitivity checks |
| `campaign_performance` | `impressions` | 21299.75 | 55867.5 | 107719.125 | 49 (2.72%) | Retained; evaluated via log/median & sensitivity checks |
| `campaign_performance` | `clicks` | 261.75 | 760.0 | 1507.375 | 68 (3.78%) | Retained; evaluated via log/median & sensitivity checks |
| `campaign_performance` | `conversions` | 5.0 | 22.0 | 47.5 | 85 (4.72%) | Retained; evaluated via log/median & sensitivity checks |
| `campaign_performance` | `revenue` | 14225.9375 | 78734.63 | 175497.6688 | 109 (6.06%) | Retained; evaluated via log/median & sensitivity checks |
| `campaign_performance` | `average_order_value` | 2213.85 | 5017.395 | 9222.7125 | 0 (0.0%) | Retained; evaluated via log/median & sensitivity checks |
| `competitor_ads` | `offer_discount_pct` | 5.0 | 25.0 | 55.0 | 0 (0.0%) | Retained; no invalid values |
| `competitor_ads` | `headline_length_chars` | 37.0 | 75.25 | 132.625 | 0 (0.0%) | Retained; no invalid values |
| `competitor_ads` | `primary_text_length_chars` | 141.5 | 333.0 | 620.25 | 0 (0.0%) | Retained; no invalid values |
| `competitor_ads` | `observed_active_days` | 19.0 | 53.0 | 104.0 | 0 (0.0%) | Retained; no invalid values |