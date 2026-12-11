# Spotnxt Data Scientist Intern — Advertising Intelligence

End-to-end statistical, competitive, SQL, and machine-learning decision-support project built for the **Spotnxt Data Scientist Intern** hiring evaluation.

- **Live Web Prototype (React + TypeScript)**: https://web-gamma-olive-90.vercel.app
- **Final Report**: [`spotnxt_advertising_intelligence/reports/final_report.md`](spotnxt_advertising_intelligence/reports/final_report.md)
- **Data Quality Audit**: [`spotnxt_advertising_intelligence/reports/data_quality_report.md`](spotnxt_advertising_intelligence/reports/data_quality_report.md)

## Key Highlights
1. **Pareto Capital Asymmetry**: *High Spend / Low ROAS* rows consume **35.3% of spend (₹40.52L)** for **12.9% of revenue (3.35x ROAS)**, whereas *Low Spend / High ROAS* rows return **15.01x ROAS**.
2. **Diminishing Marginal Returns (~₹7,500/day)**: Campaign-clustered quadratic OLS (`F = 37.01, p = 1.44e-09`) identifies an inverted-U spend–ROAS inflection near ₹7,500/day.
3. **Funnel Stage Dominance**: Conversion-stage campaigns deliver **3.23% median CVR** and **7.57x median ROAS** (`p_fdr = 6.25e-29` and `3.06e-08`).
4. **Leakage-Free ML & SHAP**: Temporal holdout + 5-fold `GroupKFold` (`campaign_id`) with strict pre-launch features (`RandomForest` `R² = 0.343` on `log1p(ROAS)`, `0.428` on implied revenue).

## Repository Structure

```text
spotnxt_advertising_intelligence/
├── src/            # Modular Python pipeline (audit, FE, stats, competitor, ML, SHAP, SQL, recs)
├── sql/            # 9 analytical SQL queries (CTEs & window functions)
├── notebooks/      # 7 executed Jupyter notebooks (01..07)
├── models/         # Serialized leakage-free models (.joblib)
├── outputs/        # Figures, statistical/SQL tables, and model evaluation metrics
├── reports/        # Data quality & final executive reports
├── dashboard/      # 5-page Streamlit decision-support app
├── web/            # React + TypeScript + Vite editorial decision-support web app
├── tests/          # Automated pytest suite (4/4 passing)
└── main.py         # Reproducible end-to-end runner
```

## Quickstart

```bash
cd spotnxt_advertising_intelligence
pip install -r requirements.txt
python main.py
pytest -v

# Launch Streamlit dashboard
streamlit run dashboard/app.py

# Or run the React web app locally
cd web && npm install && npm run dev
```
