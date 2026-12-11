# Spotnxt Data Scientist Intern – Sample Dataset

All records in this package are **synthetic and created for this hiring assignment**. They do not represent real brands, customers, platform data, or actual campaign outcomes.

## Files
- `competitor_ads.csv` – 600 synthetic competitor-ad observations and metadata.
- `creative_features.csv` – 600 creative-level feature rows; join to competitor ads using `ad_id`.
- `campaign_performance.csv` – 1,800 synthetic daily campaign-performance rows.

## Suggested join / analysis keys
- `creative_features.ad_id` joins to `competitor_ads.ad_id`.
- The competitor-ad dataset and first-party campaign-performance dataset are intentionally not directly joinable at individual-ad level. Candidates should explain what additional identifiers or event instrumentation would be required to connect competitor intelligence to a customer's campaign outcomes.

## Important caveats
- Competitor-ad fields such as `observed_active_days` are observations, not proof that an ad is profitable or successful.
- Competitor spend, impressions, clicks, conversions and revenue are not supplied. Do not infer these from ad longevity.
- `campaign_performance.csv` contains first-party synthetic outcome data. It can be used to explore associations, but observational relationships do not establish causation.
- The dataset contains noise and imperfect relationships by design. Candidates should validate assumptions, check data quality, avoid leakage, and discuss limitations.

## Assignment
Using this data, identify one useful advertising-intelligence problem and build a reproducible analysis or prototype that turns data into a practical recommendation for a marketer. Include:
1. Data quality checks and exploratory analysis.
2. Feature engineering and a justified analytical or machine-learning approach.
3. Validation strategy and limitations.
4. A recommendation workflow or prototype.
5. A business-impact measurement plan.

Candidates may use Python, SQL, notebooks, or other tools. They should submit code, findings, and a short explanation of how the solution would be deployed in Spotnxt.
