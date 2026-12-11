# Spotnxt Advertising Intelligence

End-to-end statistical, competitive, SQL, and machine-learning decision-support prototype for the **Spotnxt Data Scientist Intern** assignment.

## Project Structure

```text
spotnxt_advertising_intelligence/
├── data/
│   ├── raw/                  # Extracted CSVs & README_and_assignment.txt
│   └── processed/            # Cleaned, engineered, and segmented datasets
├── notebooks/                # 7 executed Jupyter notebooks (01..07)
├── src/                      # Modular Python pipeline (audit, FE, stats, ML, SHAP, SQL, recs)
├── sql/                      # 9 analytical SQL queries (CTEs & window functions)
├── models/                   # Serialized leakage-free models (.joblib)
├── outputs/
│   ├── figures/              # Diagnostic & SHAP plots
│   ├── tables/               # Statistical, SQL, competitor, & recommendation CSVs
│   └── model_results/        # CV, temporal holdout, SHAP, & clustering metrics
├── reports/
│   ├── data_quality_report.md
│   └── final_report.md
├── dashboard/
│   └── app.py                # 5-page interactive Streamlit application
├── tests/
│   └── test_pipeline.py      # Automated pytest suite
├── main.py                   # Reproducible end-to-end runner
└── requirements.txt
```

## Quickstart

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
2. **Run the full reproducible pipeline**:
   ```bash
   python main.py
   ```
3. **Run automated tests**:
   ```bash
   pytest -v
   ```
4. **Launch the interactive Streamlit dashboard**:
   ```bash
   streamlit run dashboard/app.py
   ```
