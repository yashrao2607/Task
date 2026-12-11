"""
Generate a crisp, 2-page executive brief PDF using ReportLab with editorial styling.
"""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor("#111111")
MUTED = colors.HexColor("#555555")
ACCENT = colors.HexColor("#0E6251")
ALERT = colors.HexColor("#B83A24")
PAPER = colors.HexColor("#FAF9F6")
RULE = colors.HexColor("#DCD7CC")
ACCENT_WASH = colors.HexColor("#EDF5F2")


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(15 * mm, 12 * mm, A4[0] - 15 * mm, 12 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        15 * mm,
        8 * mm,
        "Spotnxt Data Scientist Intern Evaluation  |  Synthetic & Observational Dataset  |  Live App: https://web-gamma-olive-90.vercel.app",
    )
    canvas.drawRightString(A4[0] - 15 * mm, 8 * mm, f"Page {doc.page} of 2")
    canvas.restoreState()


def build_executive_pdf(project_root: Path | None = None) -> Path:
    root = project_root or Path(__file__).resolve().parent.parent
    out_pdf = root / "reports" / "Spotnxt_Executive_Brief.pdf"
    figs = root / "outputs" / "figures"

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=15 * mm,
        rightMargin=15 * mm,
        topMargin=13 * mm,
        bottomMargin=15 * mm,
        title="Spotnxt Advertising Intelligence — Executive Brief",
    )

    styles = getSampleStyleSheet()
    kicker = ParagraphStyle(
        "Kicker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        textColor=ACCENT,
        spaceAfter=2,
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=20,
        textColor=INK,
        spaceAfter=4,
    )
    h2 = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=13,
        textColor=INK,
        spaceBefore=7,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.4,
        leading=11.5,
        textColor=INK,
        spaceAfter=3.5,
    )
    small = ParagraphStyle(
        "Small",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.6,
        leading=10,
        textColor=MUTED,
        spaceAfter=2,
    )

    story = []

    # --- PAGE 1 ---
    story.append(Paragraph("SPOTNXT DATA SCIENTIST INTERN EVALUATION  ·  EXECUTIVE BRIEF", kicker))
    story.append(Paragraph("Advertising Intelligence: Capital Efficiency, Inflection & Pre-Launch ML", h1))
    story.append(
        Paragraph(
            "End-to-end analysis of <b>1,800 first-party campaign observations</b> (180 campaigns, 30 customers) and "
            "<b>600 competitor ads</b> (60 brands). All findings are strictly observational and validated with "
            "Benjamini-Hochberg FDR correction, campaign-clustered regressions, and leakage-free temporal holdouts.",
            body,
        )
    )
    story.append(Spacer(1, 3))

    # KPI Strip
    kpi_data = [
        ["TOTAL AD SPEND", "TOTAL REVENUE", "BLENDED ROAS", "EFFICIENCY DRAIN SHARE"],
        ["Rs. 114.89L", "Rs. 10.53Cr", "9.16x", "35.3% of Spend"],
        ["180 campaigns · 1,800 rows", "61,100+ conversions · Avg AOV Rs.3,622", "CTR 1.36% · CVR 2.69%", "Rs.40.52L at 3.35x ROAS"],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[44 * mm, 45 * mm, 44 * mm, 47 * mm])
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PAPER),
                ("BOX", (0, 0), (-1, -1), 0.7, RULE),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, RULE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 6.8),
                ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 12),
                ("TEXTCOLOR", (0, 1), (2, 1), INK),
                ("TEXTCOLOR", (3, 1), (3, 1), ALERT),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica"),
                ("FONTSIZE", (0, 2), (-1, 2), 7),
                ("TEXTCOLOR", (0, 2), (-1, 2), MUTED),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_tbl)

    story.append(Paragraph("1. Core Statistical & Portfolio Discoveries", h2))
    findings = [
        "<b>Pareto Capital Asymmetry:</b> High Spend / Low ROAS rows consume <b>35.27% of total spend (Rs.40.52L)</b> "
        "yet return only <b>12.90% of revenue (3.35x ROAS)</b>—barely above an illustrative 30%-margin breakeven (3.33x). "
        "Low Spend / High ROAS Gems consume 14.20% of spend for 23.26% of revenue (<b>15.01x ROAS</b>).",
        "<b>Diminishing Marginal Returns (~Rs.7,500/day):</b> Campaign-clustered quadratic OLS confirms an inverted-U "
        "spend-ROAS curve (spend_k = +0.1758, spend_k² = -0.0117; <b>F = 37.01, p = 1.44e-09</b>), peaking near ~Rs.7,500/day.",
        "<b>Funnel Stage Dominance:</b> Conversion campaigns achieve <b>3.23% median CVR</b> and <b>7.57x median ROAS</b> "
        "vs. Consideration (2.33% CVR, 5.55x ROAS; Kruskal-Wallis <b>p_fdr = 6.25e-29</b> for CVR, <b>3.06e-08</b> for ROAS).",
        "<b>Disciplined Null on Two-Way Interactions:</b> Although raw subgroup cells vary (e.g., Fashion + Social Proof), "
        "formal FDR-corrected interaction F-tests show no two-way interaction reaches p_fdr &lt; 0.05 (<b>p_fdr = 0.112</b>); "
        "subgroup spikes are framed as A/B hypotheses rather than hard rules.",
    ]
    for f in findings:
        story.append(Paragraph(f"• {f}", body))

    story.append(Paragraph("2. Efficiency Quadrant Breakdown (SQL & Feature Audit)", h2))
    quad_tbl_data = [
        ["Efficiency Quadrant", "Rows", "Spend Share", "Revenue Share", "Blended ROAS", "Mean CVR"],
        ["High Spend / High ROAS (Scalable Winners)", "460", "36.96%", "59.25%", "14.69x", "3.42%"],
        ["Low Spend / High ROAS (Untapped Gems)", "440", "14.20%", "23.26%", "15.01x", "3.22%"],
        ["High Spend / Low ROAS (Efficiency Drain)", "440", "35.27%", "12.90%", "3.35x", "2.21%"],
        ["Low Spend / Low ROAS (Underperformers)", "460", "13.57%", "4.58%", "3.10x", "1.90%"],
    ]
    qt = Table(quad_tbl_data, colWidths=[68 * mm, 16 * mm, 24 * mm, 26 * mm, 24 * mm, 22 * mm])
    qt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.5),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 3), (-1, 3), colors.HexColor("#FAEEEB")),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(qt)
    story.append(Spacer(1, 5))

    fig1 = figs / "fig1_spend_roas_nonlinearity.png"
    if fig1.exists():
        story.append(Image(str(fig1), width=142 * mm, height=68 * mm, kind="proportional"))

    story.append(PageBreak())

    # --- PAGE 2 ---
    story.append(Paragraph("PAGE 2  ·  COMPETITOR INTELLIGENCE, ML VALIDATION & ACTION PLAYBOOK", kicker))
    story.append(Paragraph("3. Competitor Creative Archetypes & Leakage-Free ML", h2))
    story.append(
        Paragraph(
            "• <b>Competitor Landscape (600 Ads, 60 Brands):</b> K-Means clustering identifies 5 creative archetypes "
            "(<i>Balanced Video Storytellers</i> 34.7%, <i>Price-Transparent Direct Sellers</i> 24.8%, <i>Social-Proof Builders</i> 15.0%, "
            "<i>Urgency Promoters</i> 14.3%, <i>Hybrid</i> 11.2%). Neither funnel stage nor discount tier significantly predicts "
            "observed_active_days (<b>p_fdr = 0.996</b>); longevity is never equated with profitability.",
            body,
        )
    )
    story.append(
        Paragraph(
            "• <b>Leakage-Free Pre-Launch ROAS Model:</b> Trained strictly on pre-launch features (zero clicks/impressions/conversions) "
            "using a temporal holdout (post-2026-11-06, n=472) and 5-fold GroupKFold by campaign_id. <b>RandomForest</b> achieves "
            "<b>R² = 0.343</b> on log1p(ROAS) (MAE = 0.532, RMSE = 0.680; <b>R² = 0.428</b> on implied revenue) vs. DummyBaseline (R² = -0.002).",
            body,
        )
    )

    # Side-by-side: Model Benchmark Table + SHAP image
    ml_data = [
        ["Model", "GroupCV RMSE", "Test RMSE", "Test R²", "Rev R²"],
        ["RandomForest", "0.6861", "0.6804", "0.3429", "0.4281"],
        ["RidgeRegression", "0.6902", "0.6813", "0.3412", "0.3899"],
        ["XGBoost", "0.6987", "0.7068", "0.2910", "0.4519"],
        ["DummyBaseline", "0.8359", "0.8403", "-0.0023", "0.1285"],
    ]
    ml_t = Table(ml_data, colWidths=[31 * mm, 21 * mm, 18 * mm, 15 * mm, 15 * mm])
    ml_t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 1), (-1, 1), ACCENT_WASH),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )

    shap_img = figs / "shap_top_features.png"
    right_cell = Image(str(shap_img), width=76 * mm, height=44 * mm, kind="proportional") if shap_img.exists() else Paragraph("", small)
    combo = Table([[ml_t, right_cell]], colWidths=[102 * mm, 78 * mm])
    combo.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(combo)

    story.append(Paragraph("4. Prioritized Business Recommendations & Experimentation Plan", h2))
    rec_data = [
        ["ID", "Action", "Supporting Evidence", "A/B Experiment & Primary Metric"],
        [
            "REC-01\n(High)",
            "Cap single ad-set spend near ~Rs.7,500/day; split overflow into parallel Conversion sets.",
            "Quadratic inflection p = 1.44e-09 (diminishing marginal ROAS > Rs.7.5k).",
            "Campaign split test (cap vs. uncapped); Primary: Blended ROAS & Marginal CPA.",
        ],
        [
            "REC-02\n(High)",
            "Reallocate 15-25% of Efficiency Drain spend to Conversion & Untapped Gems.",
            "35.3% of spend returns 3.35x vs. 15.01x in Untapped Gems.",
            "21-day matched holdout budget shift; Primary: Portfolio ROAS & Profit Proxy.",
        ],
        [
            "REC-03\n(Med)",
            "Prioritize Social Proof / Problem-Solution angles & Video/Carousel formats.",
            "Angle -> CVR (p_fdr=3.21e-04); Format -> CTR (p_fdr=0.0345).",
            "2x2 Creative A/B test holding budget fixed; Primary: CVR & CPA.",
        ],
        [
            "REC-04\n(Med)",
            "Test competitor-underrepresented whitespace cells (<=2 ads, high 1P ROAS).",
            "13/120 industry x format x angle cells have <=1 competitor ad.",
            "10-15% test-budget cell vs. incumbent; Primary: Incremental ROAS & CPM.",
        ],
        [
            "REC-05\n(Med)",
            "Deploy RandomForest pre-launch scorer in shadow mode for QA.",
            "Temporal holdout R² = 0.343 (log-ROAS), beats baseline.",
            "4-week shadow evaluation; Primary: % new launches in Efficiency Drain.",
        ],
    ]
    rt = Table(rec_data, colWidths=[16 * mm, 56 * mm, 52 * mm, 56 * mm])
    rt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.1),
                ("LEADING", (0, 0), (-1, -1), 9.2),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(rt)

    story.append(Paragraph("5. Hypothetical Monthly Financial Impact (Rs.10,00,000 Spend, Non-Causal Scenario)", h2))
    imp_data = [
        ["Scenario", "Blended ROAS", "Monthly Revenue", "Incremental Revenue", "Incremental 30% Margin Profit Proxy"],
        ["Baseline (Observed)", "9.164x", "Rs. 91,63,660", "Rs. 0", "Rs. 0"],
        ["+3% Efficiency Lift", "9.439x", "Rs. 94,38,570", "+Rs. 2,74,910 / mo", "+Rs. 82,473 / mo"],
        ["+5% Efficiency Lift", "9.622x", "Rs. 96,21,843", "+Rs. 4,58,183 / mo", "+Rs. 1,37,455 / mo (+Rs. 16.49L/yr)"],
        ["+10% Efficiency Lift", "10.080x", "Rs. 1,00,80,026", "+Rs. 9,16,366 / mo", "+Rs. 2,74,910 / mo"],
    ]
    it = Table(imp_data, colWidths=[38 * mm, 24 * mm, 34 * mm, 36 * mm, 48 * mm])
    it.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.3),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 3), (-1, 3), ACCENT_WASH),
                ("TOPPADDING", (0, 0), (-1, -1), 3.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ]
        )
    )
    story.append(it)
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            "<b>Deliverables & Reproducibility:</b> Full Python/SQL pipeline (main.py), 7 executed Jupyter notebooks, "
            "pytest suite (4/4 passing), Streamlit app (dashboard/app.py), and live React prototype at "
            "<b>https://web-gamma-olive-90.vercel.app</b>.",
            small,
        )
    )

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    pages = len(PdfReader(str(out_pdf)).pages)
    print(f"Generated {out_pdf} ({pages} pages)")
    return out_pdf


if __name__ == "__main__":
    build_executive_pdf()
