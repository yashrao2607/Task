-- Spotnxt Advertising Intelligence: Analytical SQL Queries (SQLite compatible)
-- Each query serves a concrete advertising decision-support purpose.

-- QUERY 1: campaign_level_summary
-- Purpose: Aggregate daily rows to campaign-level totals, efficiency metrics, and rank campaigns by ROAS.
WITH camp_agg AS (
    SELECT
        campaign_id,
        COUNT(*) AS active_row_count,
        COUNT(DISTINCT customer_id) AS customer_count,
        ROUND(SUM(daily_spend), 2) AS total_spend,
        SUM(impressions) AS total_impressions,
        SUM(clicks) AS total_clicks,
        SUM(conversions) AS total_conversions,
        ROUND(SUM(revenue), 2) AS total_revenue,
        ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
        ROUND(1.0 * SUM(clicks) / NULLIF(SUM(impressions), 0), 5) AS blended_ctr,
        ROUND(1.0 * SUM(conversions) / NULLIF(SUM(clicks), 0), 5) AS blended_cvr,
        ROUND(SUM(daily_spend) / NULLIF(SUM(conversions), 0), 2) AS blended_cpa
    FROM campaign_performance
    GROUP BY campaign_id
)
SELECT
    *,
    RANK() OVER (ORDER BY blended_roas DESC) AS roas_rank,
    ROUND(PERCENT_RANK() OVER (ORDER BY total_spend), 3) AS spend_percentile
FROM camp_agg
ORDER BY blended_roas DESC;

-- QUERY 2: platform_comparison
-- Purpose: Compare Meta vs Google on volume, spend share, and efficiency.
SELECT
    platform,
    COUNT(*) AS observations,
    ROUND(SUM(daily_spend), 2) AS total_spend,
    ROUND(100.0 * SUM(daily_spend) / SUM(SUM(daily_spend)) OVER (), 2) AS spend_share_pct,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
    ROUND(AVG(roas), 3) AS mean_daily_roas,
    ROUND(AVG(ctr), 5) AS mean_ctr,
    ROUND(AVG(cvr), 5) AS mean_cvr,
    ROUND(SUM(daily_spend) / NULLIF(SUM(conversions), 0), 2) AS blended_cpa
FROM campaign_performance
GROUP BY platform
ORDER BY blended_roas DESC;

-- QUERY 3: industry_benchmarks
-- Purpose: Establish industry-level baseline benchmarks for spend, AOV, and efficiency.
SELECT
    industry,
    COUNT(*) AS observations,
    ROUND(SUM(daily_spend), 2) AS total_spend,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
    ROUND(AVG(average_order_value), 2) AS mean_aov,
    ROUND(AVG(ctr), 5) AS mean_ctr,
    ROUND(AVG(cvr), 5) AS mean_cvr,
    RANK() OVER (ORDER BY SUM(revenue) / NULLIF(SUM(daily_spend), 0) DESC) AS efficiency_rank
FROM campaign_performance
GROUP BY industry
ORDER BY blended_roas DESC;

-- QUERY 4: creative_format_performance
-- Purpose: Evaluate creative formats across CTR, CVR, and ROAS.
SELECT
    creative_format,
    COUNT(*) AS observations,
    ROUND(SUM(daily_spend), 2) AS total_spend,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
    ROUND(AVG(ctr), 5) AS mean_ctr,
    ROUND(AVG(cvr), 5) AS mean_cvr,
    ROUND(SUM(daily_spend) / NULLIF(SUM(clicks), 0), 2) AS blended_cpc
FROM campaign_performance
GROUP BY creative_format
ORDER BY blended_roas DESC;

-- QUERY 5: funnel_stage_analysis
-- Purpose: Quantify conversion and ROAS lift across Awareness, Consideration, and Conversion.
SELECT
    funnel_stage,
    COUNT(*) AS observations,
    ROUND(SUM(daily_spend), 2) AS total_spend,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
    ROUND(AVG(ctr), 5) AS mean_ctr,
    ROUND(AVG(cvr), 5) AS mean_cvr,
    ROUND(SUM(daily_spend) / NULLIF(SUM(conversions), 0), 2) AS blended_cpa
FROM campaign_performance
GROUP BY funnel_stage
ORDER BY blended_roas DESC;

-- QUERY 6: high_spend_low_efficiency_campaigns
-- Purpose: Flag campaigns in the top quartile of spend but bottom half of ROAS for budget audit.
WITH camp_stats AS (
    SELECT
        campaign_id,
        COUNT(*) AS n_rows,
        ROUND(SUM(daily_spend), 2) AS total_spend,
        ROUND(SUM(revenue), 2) AS total_revenue,
        ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
        SUM(conversions) AS total_conversions
    FROM campaign_performance
    GROUP BY campaign_id
),
ranked AS (
    SELECT
        *,
        NTILE(4) OVER (ORDER BY total_spend DESC) AS spend_quartile_desc,
        NTILE(4) OVER (ORDER BY blended_roas ASC) AS roas_quartile_asc
    FROM camp_stats
)
SELECT
    campaign_id,
    n_rows,
    total_spend,
    total_revenue,
    blended_roas,
    total_conversions,
    spend_quartile_desc,
    roas_quartile_asc
FROM ranked
WHERE spend_quartile_desc = 1 AND roas_quartile_asc <= 2
ORDER BY total_spend DESC;

-- QUERY 7: campaign_efficiency_quadrant_summary
-- Purpose: Summarize revenue, spend, and conversion share by efficiency quadrant.
SELECT
    efficiency_quadrant,
    COUNT(*) AS observations,
    ROUND(SUM(daily_spend), 2) AS total_spend,
    ROUND(100.0 * SUM(daily_spend) / SUM(SUM(daily_spend)) OVER (), 2) AS spend_share_pct,
    ROUND(SUM(revenue), 2) AS total_revenue,
    ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 2) AS revenue_share_pct,
    ROUND(SUM(revenue) / NULLIF(SUM(daily_spend), 0), 3) AS blended_roas,
    ROUND(AVG(cvr), 5) AS mean_cvr
FROM campaign_performance
GROUP BY efficiency_quadrant
ORDER BY blended_roas DESC;

-- QUERY 8: competitor_creative_strategy_summary
-- Purpose: Summarize competitor creative distribution by platform, format, and funnel stage.
SELECT
    platform,
    creative_format,
    funnel_stage,
    COUNT(*) AS ad_count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_ads_pct,
    ROUND(AVG(offer_discount_pct), 2) AS avg_discount_pct,
    ROUND(AVG(observed_active_days), 2) AS avg_observed_active_days,
    ROUND(AVG(persuasion_cue_count), 2) AS avg_persuasion_cues
FROM competitor_ads
GROUP BY platform, creative_format, funnel_stage
ORDER BY ad_count DESC;

-- QUERY 9: brand_creative_diversity_sql
-- Purpose: Measure brand-level ad volume, format breadth, angle breadth, and discount posture.
SELECT
    brand_id,
    MIN(industry) AS primary_industry,
    COUNT(*) AS total_ads,
    COUNT(DISTINCT creative_format) AS distinct_formats,
    COUNT(DISTINCT message_angle) AS distinct_angles,
    COUNT(DISTINCT funnel_stage) AS distinct_funnels,
    ROUND(AVG(offer_discount_pct), 2) AS avg_discount_pct,
    ROUND(AVG(observed_active_days), 2) AS avg_observed_active_days,
    RANK() OVER (ORDER BY COUNT(DISTINCT message_angle) DESC, COUNT(DISTINCT creative_format) DESC, COUNT(*) DESC) AS diversity_rank
FROM competitor_ads
GROUP BY brand_id
ORDER BY diversity_rank ASC;
