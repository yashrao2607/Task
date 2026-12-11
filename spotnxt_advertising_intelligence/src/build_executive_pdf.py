"""
Generate a clean, 2-page Project Summary PDF matching the ReguGuard document template:
- Clean white A4 pages, centered title header, natural prose sections
- Crisp black-and-white SVG architecture diagram (Figure 1)
- Light-grey header tables (#F2F2F2) with subtle 1px borders (#CCCCCC)
- Clear, plain-English explanation written in an authentic human voice.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

from pypdf import PdfReader

CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>Spotnxt Advertising Intelligence — Project Summary</title>
<style>
  @page { size: A4 portrait; margin: 0; }
  * { box-sizing: border-box; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  html, body {
    margin: 0; padding: 0;
    background: #FFFFFF;
    color: #111111;
    font-family: "Calibri", "Segoe UI", "Plus Jakarta Sans", Arial, sans-serif;
    font-size: 9.6pt;
    line-height: 1.44;
  }
  .page {
    width: 210mm;
    height: 297mm;
    padding: 15mm 18mm 14mm;
    background: #FFFFFF;
    position: relative;
    page-break-after: always;
    overflow: hidden;
  }
  .page:last-child { page-break-after: auto; }

  .title-block {
    text-align: center;
    margin-bottom: 12px;
  }
  .doc-type {
    font-size: 11.5pt;
    font-weight: 700;
    margin: 0 0 2px 0;
  }
  .doc-course {
    font-size: 9.5pt;
    font-weight: 700;
    color: #222222;
    margin: 0 0 4px 0;
  }
  .doc-title {
    font-size: 12pt;
    font-weight: 700;
    margin: 0 0 4px 0;
  }
  .doc-by {
    font-size: 9.5pt;
    color: #222222;
    margin: 0;
  }

  h2 {
    font-size: 11.2pt;
    font-weight: 700;
    margin: 11px 0 4px 0;
    color: #000000;
  }
  h3 {
    font-size: 10pt;
    font-weight: 700;
    margin: 8px 0 3px 0;
    color: #000000;
  }
  p {
    margin: 0 0 7px 0;
    text-align: justify;
  }

  .diagram-box {
    margin: 6px 0 4px 0;
    text-align: center;
  }
  .fig-caption {
    text-align: center;
    font-size: 8.5pt;
    font-style: italic;
    font-weight: 700;
    color: #222222;
    margin: 3px 0 9px 0;
  }

  table {
    width: 100%;
    border-collapse: collapse;
    margin: 5px 0 10px 0;
    font-size: 8.4pt;
    line-height: 1.35;
  }
  th, td {
    border: 1px solid #BFBFBF;
    padding: 5px 7px;
    vertical-align: top;
    text-align: left;
  }
  th {
    background: #EFEFEF;
    font-weight: 700;
    color: #000000;
  }
  .num {
    text-align: right;
    font-variant-numeric: tabular-nums;
  }

  .page-num {
    position: absolute;
    bottom: 8mm;
    right: 18mm;
    font-size: 8pt;
    color: #666666;
  }
</style>
</head>
<body>

<!-- ============================= PAGE 1 ============================= -->
<div class="page">
  <div class="title-block">
    <p class="doc-type">Project Summary</p>
    <p class="doc-course">Spotnxt Data Scientist Intern — Hiring Assignment</p>
    <p class="doc-title">Spotnxt Advertising Intelligence: Statistical Inference, Competitor Strategy &amp; Pre-Launch ML</p>
    <p class="doc-by">By <strong>Yash Yadav</strong> &nbsp;|&nbsp; Live Prototype: https://web-gamma-olive-90.vercel.app</p>
  </div>

  <h2>Section 1: Abstract and Methodology</h2>
  <h3>Abstract</h3>
  <p>
    Performance marketing teams often make budget decisions using a single blended number such as overall Return on Ad Spend (ROAS). In practice, that average hides two costly mistakes: overspending on ad sets that have already hit diminishing returns, and misreading competitor activity as proof of profitability. This project builds an end-to-end Advertising Intelligence system on Spotnxt's synthetic dataset (1,800 daily first-party campaign records across 180 campaigns and 30 customers, paired with 600 competitor ads across 60 brands). Rather than running a generic exploratory notebook or fitting a black-box model with target leakage, we combine a strict data quality audit, FDR-corrected statistical testing, SQL analytics, competitor archetype discovery, and a leakage-free pre-launch predictor inside an interactive decision-support web app.
  </p>
  <p>
    We deliberately separated exploratory discovery, formal statistical testing, and predictive modeling instead of treating every pattern as a rule. In observational ad data, raw pivot tables can easily mislead—for example, a small subgroup may look strong simply due to random noise, or an ad's high ROAS may be driven purely by a higher product price (AOV) rather than better creative. Separating these stages allows us to distinguish verified drivers from testable A/B hypotheses and build a system whose recommendations are transparent, falsifiable, and ready for real-world experimentation.
  </p>

  <h3>Methodology &amp; System Architecture</h3>
  <div class="diagram-box">
    <svg viewBox="0 0 680 185" width="100%" style="display:block; margin:0 auto;">
      <defs>
        <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
          <path d="M 0 1 L 10 5 L 0 9 z" fill="#222222"/>
        </marker>
      </defs>

      <!-- Outer subtle frame -->
      <rect x="6" y="4" width="668" height="176" fill="none" stroke="#CCCCCC" stroke-width="1" rx="3"/>

      <!-- Row 1: Inputs & Audit -->
      <rect x="20" y="18" width="138" height="44" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="89" y="36" text-anchor="middle" font-size="9.5" font-weight="700">Raw Datasets (3 CSVs)</text>
      <text x="89" y="49" text-anchor="middle" font-size="8" fill="#444">1,800 1P rows + 600 Comp ads</text>

      <line x1="158" y1="40" x2="188" y2="40" stroke="#222222" stroke-width="1.2" marker-end="url(#arrow)"/>

      <rect x="190" y="18" width="142" height="44" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="261" y="36" text-anchor="middle" font-size="9.5" font-weight="700">Phase 1: Data Audit</text>
      <text x="261" y="49" text-anchor="middle" font-size="8" fill="#444">ID, date, logic &amp; AOV checks</text>

      <line x1="332" y1="40" x2="362" y2="40" stroke="#222222" stroke-width="1.2" marker-end="url(#arrow)"/>

      <rect x="364" y="18" width="144" height="44" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="436" y="36" text-anchor="middle" font-size="9.5" font-weight="700">Feature Engineering</text>
      <text x="436" y="49" text-anchor="middle" font-size="8" fill="#444">Pre-launch vs. outcome split</text>

      <line x1="508" y1="40" x2="534" y2="40" stroke="#222222" stroke-width="1.2" marker-end="url(#arrow)"/>

      <rect x="536" y="18" width="124" height="44" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="598" y="36" text-anchor="middle" font-size="9.5" font-weight="700">SQLite Analytics</text>
      <text x="598" y="49" text-anchor="middle" font-size="8" fill="#444">9 CTE &amp; Window queries</text>

      <!-- Connector down -->
      <line x1="436" y1="62" x2="436" y2="88" stroke="#222222" stroke-width="1.2" marker-end="url(#arrow)"/>

      <!-- Row 2: Parallel Engines -->
      <rect x="20" y="90" width="194" height="48" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="117" y="109" text-anchor="middle" font-size="9.5" font-weight="700">Statistical Inference Engine</text>
      <text x="117" y="122" text-anchor="middle" font-size="8" fill="#444">Kruskal-Wallis, BH-FDR, Clustered OLS</text>

      <rect x="242" y="90" width="196" height="48" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="340" y="109" text-anchor="middle" font-size="9.5" font-weight="700">Leakage-Free ML &amp; SHAP</text>
      <text x="340" y="122" text-anchor="middle" font-size="8" fill="#444">Temporal Holdout + GroupKFold (5)</text>

      <rect x="466" y="90" width="194" height="48" fill="#FFFFFF" stroke="#222222" stroke-width="1.2"/>
      <text x="563" y="109" text-anchor="middle" font-size="9.5" font-weight="700">Competitor Intelligence</text>
      <text x="563" y="122" text-anchor="middle" font-size="8" fill="#444">5 Archetypes, Diversity &amp; Whitespace</text>

      <!-- Horizontal bus & Output -->
      <line x1="214" y1="114" x2="242" y2="114" stroke="#222222" stroke-width="1"/>
      <line x1="438" y1="114" x2="466" y2="114" stroke="#222222" stroke-width="1"/>
      <line x1="340" y1="138" x2="340" y2="152" stroke="#222222" stroke-width="1.2"/>
      <rect x="145" y="152" width="390" height="22" fill="#F2F2F2" stroke="#222222" stroke-width="1.2"/>
      <text x="340" y="166" text-anchor="middle" font-size="8.8" font-weight="700">Decision Support: Recommendations, A/B Test Plan, React &amp; Streamlit Apps</text>
    </svg>
  </div>
  <div class="fig-caption">Figure 1: End-to-end architecture of the Spotnxt Advertising Intelligence pipeline.</div>

  <p>
    <strong>Data Audit &amp; Structural Findings:</strong> All three datasets have zero missing values and zero funnel-logic errors (clicks never exceed impressions; conversions never exceed clicks). However, the audit uncovered three crucial structural facts: (1) a single <code>campaign_id</code> can span multiple customers and industries, so <code>performance_row_id</code> is the true row key and validation must group by <code>campaign_id</code>; (2) <code>average_order_value</code> is populated even on zero-conversion rows and tracks realized revenue within ±15% multiplicative noise, making it a valid pre-launch feature; and (3) competitor <code>creative_text</code> uses 119 templated strings across 600 ads, making structured metadata clustering far more reliable than heavy NLP.
  </p>

  <div class="page-num">1</div>
</div>

<!-- ============================= PAGE 2 ============================= -->
<div class="page">
  <h2>Section 2: Key Discoveries, ML Validation and Action Plan</h2>
  <h3>2.1 Core Analytical &amp; Statistical Findings</h3>
  <p>
    Across ₹114.89L in ad spend and ₹10.53Cr in revenue (9.16x overall ROAS), formal hypothesis testing with Benjamini-Hochberg FDR correction reveals that portfolio averages mask major capital inefficiencies and nonlinear spending limits:
  </p>

  <table>
    <thead>
      <tr>
        <th style="width:24%;">Finding</th>
        <th style="width:42%;">What the Data Shows (Plain English)</th>
        <th style="width:34%;">Statistical Evidence &amp; Guardrail</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Pareto Capital Leak</strong></td>
        <td>High Spend / Low ROAS rows consume <strong>35.3% of spend (₹40.52L)</strong> yet generate only <strong>12.9% of revenue (3.35x ROAS)</strong>. Low Spend / High ROAS Gems return <strong>15.01x ROAS</strong> on 14.2% of spend.</td>
        <td>SQL Window &amp; Quadrant audit (440 drain rows barely above an illustrative 30%-margin breakeven of 3.33x).</td>
      </tr>
      <tr>
        <td><strong>Diminishing Returns (~₹7,500/day)</strong></td>
        <td>Efficiency improves with spend up to ~₹7,500/day per ad set, then bends downward. Scaling one ad set past ₹7,500/day erodes marginal ROAS.</td>
        <td>Campaign-clustered quadratic OLS: spend_k = +0.1758, spend_k² = -0.0117 (<strong>F = 37.01, p = 1.44e-09</strong>).</td>
      </tr>
      <tr>
        <td><strong>Funnel Stage Dominance</strong></td>
        <td>Bottom-of-funnel <strong>Conversion</strong> ads achieve <strong>3.23% median CVR</strong> and <strong>7.57x median ROAS</strong> vs. Consideration (2.33% CVR, 5.55x ROAS).</td>
        <td>Kruskal-Wallis: CVR H = 136.24 (<strong>p_fdr = 6.25e-29</strong>); ROAS H = 39.57 (<strong>p_fdr = 3.06e-08</strong>).</td>
      </tr>
      <tr>
        <td><strong>Honest Null on Interactions</strong></td>
        <td>Raw subgroup cells vary (e.g., Fashion + Social Proof = 11.29x), but differences do not hold up after multiple-testing correction.</td>
        <td>Partial F-test with BH-FDR: Industry × Angle <strong>p_fdr = 0.112</strong> (not significant). Treated as A/B test ideas only.</td>
      </tr>
      <tr>
        <td><strong>Competitor Archetypes</strong></td>
        <td>600 competitor ads cluster into 5 archetypes (led by <em>Balanced Video Storytellers</em> at 34.7% and <em>Price-Transparent Direct Sellers</em> at 24.8%).</td>
        <td><code>observed_active_days</code> has no significant link to funnel or discount (<strong>p_fdr = 0.996</strong>); longevity ≠ profit.</td>
      </tr>
    </tbody>
  </table>

  <h3>2.2 Leakage-Free Pre-Launch ML &amp; Explainability</h3>
  <p>
    To help marketers screen campaign setups before spending budget, we trained six models to predict <code>log1p(ROAS)</code> using <strong>only pre-launch inputs</strong> (planned spend, expected AOV, platform, industry, funnel, format, angle, and calendar features—zero clicks, impressions, or conversions). We validated on a strict <strong>temporal holdout</strong> (post-2026-11-06, n=472) and 5-fold <code>GroupKFold</code> grouped by <code>campaign_id</code>. <strong>RandomForest</strong> achieved <strong>R² = 0.343</strong> on log-ROAS (RMSE 0.680 vs. Median Baseline 0.840) and <strong>R² = 0.428</strong> on implied revenue. SHAP analysis shows expected <strong>AOV</strong> (0.388) and <strong>Conversion funnel</strong> (0.053) are the top pre-launch drivers.
  </p>

  <h3>2.3 Prioritized Recommendations &amp; Financial Impact</h3>
  <table>
    <thead>
      <tr>
        <th style="width:13%;">ID (Priority)</th>
        <th style="width:45%;">Recommended Action</th>
        <th style="width:42%;">Controlled Experiment &amp; Measurement</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>REC-01</strong> (High)</td>
        <td>Cap single ad-set daily spend near <strong>₹7,500/day</strong>; split excess budget into two parallel Conversion ad sets.</td>
        <td>Split test capped vs. uncapped ad sets; measure Blended ROAS &amp; Marginal CPA.</td>
      </tr>
      <tr>
        <td><strong>REC-02</strong> (High)</td>
        <td>Reallocate 15–25% of Efficiency Drain spend toward Conversion &amp; Untapped Gem configurations.</td>
        <td>21-day matched holdout budget shift; measure Portfolio ROAS &amp; 30%-margin profit proxy.</td>
      </tr>
      <tr>
        <td><strong>REC-03</strong> (Med)</td>
        <td>Prioritize Social Proof / Problem-Solution angles and Video / Carousel formats in Conversion campaigns.</td>
        <td>2×2 creative A/B test holding budget constant; measure CVR, CTR, and CPA.</td>
      </tr>
      <tr>
        <td><strong>REC-04</strong> (Med)</td>
        <td>Test competitor-underrepresented whitespace cells (13 of 120 combos have ≤1 competitor ad) with 10–15% test budget.</td>
        <td>Multi-cell creative test against incumbent control; measure Incremental ROAS &amp; CPM.</td>
      </tr>
      <tr>
        <td><strong>REC-05</strong> (Med)</td>
        <td>Deploy the RandomForest pre-launch scorer in <strong>shadow mode</strong> as a campaign-planning QA guardrail.</td>
        <td>4-week shadow evaluation; measure % of new launches landing in Efficiency Drain.</td>
      </tr>
    </tbody>
  </table>

  <p>
    <strong>Illustrative Impact &amp; Limitations:</strong> On a hypothetical <strong>₹10,00,000/month</strong> ad budget (at the observed 9.164x blended ROAS and an assumed 30% gross margin), a <strong>+5% efficiency lift</strong> corresponds to <strong>+₹4,58,183/month</strong> in incremental revenue and <strong>+₹1,37,455/month</strong> (+₹16.49L/year) in gross profit proxy. Because all records are synthetic and observational, these figures represent non-causal scenario estimates requiring live A/B validation. All code, 9 SQL queries, 7 executed notebooks, automated tests (4/4 passing), Streamlit dashboard, and the React prototype (<strong>https://web-gamma-olive-90.vercel.app</strong>) are included in the repository.
  </p>

  <div class="page-num">2</div>
</div>

</body>
</html>
"""


def build_executive_pdf(project_root: Path | None = None) -> Path:
    root = project_root or Path(__file__).resolve().parent.parent
    out_pdf = root / "reports" / "Spotnxt_Executive_Brief.pdf"
    tmp_html = root / "reports" / "_brief_tmp.html"
    tmp_html.write_text(HTML_TEMPLATE, encoding="utf-8")

    try:
        subprocess.run(
            [
                CHROME_PATH,
                "--headless=new",
                "--disable-gpu",
                "--no-pdf-header-footer",
                f"--print-to-pdf={out_pdf}",
                tmp_html.as_uri(),
            ],
            check=True,
        )
    finally:
        if tmp_html.exists():
            tmp_html.unlink()

    pages = len(PdfReader(str(out_pdf)).pages)
    print(f"Generated {out_pdf} ({pages} pages)")
    return out_pdf


if __name__ == "__main__":
    build_executive_pdf()
