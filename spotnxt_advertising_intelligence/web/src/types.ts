export interface CampaignRow {
  campaign_id: string;
  industry: string;
  platform: string;
  creative_format: string;
  message_angle: string;
  funnel_stage: string;
  daily_spend: number;
  revenue: number;
  roas: number;
  ctr: number;
  cvr: number;
  average_order_value: number;
  efficiency_quadrant: string;
}

export interface SpendBin {
  mid_spend: number;
  median_roas: number;
  mean_roas: number;
  n: number;
}

export interface CompetitorArchetype {
  archetype_id: number;
  archetype_name: string;
  n_ads: number;
  pct_ads: number;
  mean_discount: number;
  mean_headline_len: number;
  mean_primary_len: number;
  pct_social_proof: number;
  pct_price_mention: number;
  pct_urgency: number;
  mean_active_days: number;
  top_format: string;
  top_funnel: string;
  top_angle: string;
}

export interface BrandDiversity {
  brand_id: string;
  primary_industry: string;
  n_ads: number;
  n_formats: number;
  n_angles: number;
  diversity_composite_index: number;
  mean_discount_pct: number;
  mean_active_days: number;
  strategy_style: string;
}

export interface WhitespaceRow {
  industry: string;
  creative_format: string;
  message_angle: string;
  competitor_ad_count: number;
  first_party_rows: number;
  first_party_median_roas: number;
  whitespace_hypothesis_score: number;
  is_underexplored_competitor: boolean;
}

export interface ModelRow {
  model: string;
  cv_group_rmse_log: number;
  cv_group_r2_log: number;
  test_mae_log_roas: number;
  test_rmse_log_roas: number;
  test_r2_log_roas: number;
  test_r2_implied_revenue: number;
}

export interface ShapRow {
  transformed_feature: string;
  mean_abs_shap: number;
  direction_corr: number;
}

export interface RecommendationRow {
  id: string;
  priority: string;
  recommendation: string;
  evidence: string;
  confidence: string;
  expected_impact: string;
  experiment: string;
  measurement: string;
}

export interface RidgeModelExport {
  intercept: number;
  coefs: number[];
  feature_names: string[];
  num_means: number[];
  num_scales: number[];
  cat_categories: string[][];
}

export interface IntelligenceBundle {
  summary: {
    total_spend: number;
    total_revenue: number;
    blended_roas: number;
    total_conversions: number;
    avg_ctr_pct: number;
    avg_cvr_pct: number;
    avg_aov: number;
    n_campaigns: number;
    n_rows: number;
    n_competitor_ads: number;
    n_brands: number;
  };
  campaigns: CampaignRow[];
  spend_curve: SpendBin[];
  competitor_archetypes: CompetitorArchetype[];
  brand_diversity: BrandDiversity[];
  whitespace: WhitespaceRow[];
  model_comparison: ModelRow[];
  shap_top: ShapRow[];
  split_meta: {
    cutoff_date: string;
    train_rows: number;
    test_rows: number;
    best_model: string;
    feature_policy: string;
  };
  ridge_model: RidgeModelExport;
  recommendations: RecommendationRow[];
}
