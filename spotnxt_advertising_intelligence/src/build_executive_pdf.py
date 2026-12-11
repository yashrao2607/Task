"""
Generate a crisp, 2-page executive brief PDF matching the React editorial design
system (#FAF9F6 paper, #111111 ink, #0E6251 emerald, #B83A24 vermilion)
in clear, jargon-free business language.
"""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

PAPER = colors.HexColor("#FAF9F6")
WHITE = colors.HexColor("#FFFFFF")
INK = colors.HexColor("#111111")
MUTED = colors.HexColor("#555555")
ACCENT = colors.HexColor("#0E6251")
ACCENT_WASH = colors.HexColor("#EDF5F2")
ALERT = colors.HexColor("#B83A24")
ALERT_WASH = colors.HexColor("#FAEEEB")
RULE = colors.HexColor("#DCD7CC")


def _draw_page_chrome(canvas, doc):
    canvas.saveState()
    # Top thin accent rule
    canvas.setStrokeColor(INK)
    canvas.setLineWidth(1.0)
    canvas.line(16 * mm, A4[1] - 11 * mm, A4[0] - 16 * mm, A4[1] - 11 * mm)

    # Bottom hairline footer
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(0.6)
    canvas.line(16 * mm, 13 * mm, A4[0] - 16 * mm, 13 * mm)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        16 * mm,
        8.5 * mm,
        "Spotnxt Data Scientist Intern Brief  |  Synthetic Dataset (Observational)  |  Live App: https://web-gamma-olive-90.vercel.app",
    )
    canvas.drawRightString(A4[0] - 16 * mm, 8.5 * mm, f"Page {doc.page} of 2")
    canvas.restoreState()


def build_executive_pdf(project_root: Path | None = None) -> Path:
    root = project_root or Path(__file__).resolve().parent.parent
    out_pdf = root / "reports" / "Spotnxt_Executive_Brief.pdf"
    figs = root / "outputs" / "figures"

    doc = SimpleDocTemplate(
        str(out_pdf),
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=15 * mm,
        bottomMargin=16 * mm,
        title="Spotnxt Advertising Intelligence — Executive Brief",
    )

    styles = getSampleStyleSheet()
    kicker = ParagraphStyle(
        "Kicker",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=7.5,
        textColor=ACCENT,
        spaceAfter=3,
    )
    h1 = ParagraphStyle(
        "H1",
        parent=styles["Heading1"],
        fontName="Times-Bold",
        fontSize=19,
        leading=22,
        textColor=INK,
        spaceAfter=5,
    )
    lead = ParagraphStyle(
        "Lead",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.0,
        leading=12.8,
        textColor=MUTED,
        spaceAfter=8,
    )
    h2 = ParagraphStyle(
        "H2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=10.2,
        leading=13,
        textColor=INK,
        spaceBefore=9,
        spaceAfter=4,
    )
    body = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.6,
        leading=12.2,
        textColor=INK,
        spaceAfter=4,
    )
    note = ParagraphStyle(
        "Note",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=7.6,
        leading=10.5,
        textColor=MUTED,
        spaceAfter=3,
    )

    story = []

    # =========================================================================
    # PAGE 1
    # =========================================================================
    story.append(Paragraph("01 / EXECUTIVE SUMMARY  ·  SPOTNXT DATA SCIENTIST INTERN", kicker))
    story.append(Paragraph("Where Ad Spend Leaks—and How to Reallocate It", h1))
    story.append(
        Paragraph(
            "We analyzed <b>1,800 daily campaign records</b> (180 campaigns) and <b>600 competitor ads</b> (60 brands) "
            "to find what actually drives return on ad spend (ROAS), where budget is wasted, and how marketers can "
            "predict campaign efficiency before launching.",
            lead,
        )
    )

    # Hairline KPI Strip matching React UI
    kpi_data = [
        ["TOTAL AD SPEND", "TOTAL REVENUE", "OVERALL ROAS", "WASTED SPEND SHARE"],
        ["Rs. 114.89L", "Rs. 10.53Cr", "9.16x", "35.3% of Budget"],
        ["180 campaigns · 1,800 days", "Avg order value: Rs. 3,622", "1.36% CTR · 2.69% CVR", "Rs. 40.52L at only 3.35x ROAS"],
    ]
    kpi_tbl = Table(kpi_data, colWidths=[44 * mm, 45 * mm, 43 * mm, 46 * mm])
    kpi_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PAPER),
                ("LINEABOVE", (0, 0), (-1, 0), 0.8, INK),
                ("LINEBELOW", (0, -1), (-1, -1), 0.8, INK),
                ("LINEAFTER", (0, 0), (2, -1), 0.5, RULE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 6.8),
                ("TEXTCOLOR", (0, 0), (-1, 0), MUTED),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 13),
                ("TEXTCOLOR", (0, 1), (2, 1), INK),
                ("TEXTCOLOR", (3, 1), (3, 1), ALERT),
                ("FONTNAME", (0, 2), (-1, 2), "Helvetica"),
                ("FONTSIZE", (0, 2), (-1, 2), 7.2),
                ("TEXTCOLOR", (0, 2), (-1, 2), MUTED),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(kpi_tbl)

    story.append(Paragraph("Key Discoveries (In Plain English)", h2))
    bullets = [
        "<b>1. One-third of the budget is stuck in low-return ads:</b> High-spend / low-ROAS campaigns eat up "
        "<b>35.3% of all spend (Rs. 40.52L)</b> but bring back only <b>12.9% of revenue (3.35x ROAS)</b>. Meanwhile, "
        "smaller high-efficiency campaigns return <b>15.01x ROAS</b> on just 14.2% of the budget.",
        "<b>2. Spending over ~Rs. 7,500/day on one ad set hurts efficiency:</b> Returns rise smoothly at first, "
        "peak around <b>Rs. 7,500/day</b>, and then bend downward (statistically confirmed, p &lt; 0.0001). "
        "Splitting large budgets across two parallel ad sets protects ROAS.",
        "<b>3. Funnel stage is the biggest lever:</b> Bottom-of-funnel <b>Conversion</b> ads convert at <b>3.23%</b> "
        "with <b>7.57x median ROAS</b>, clearly beating Consideration ads (2.33% CVR, 5.55x ROAS).",
        "<b>4. Don't trust small subgroup spikes without testing:</b> While some combinations look great on the "
        "surface (like Fashion + Social Proof), statistical checks show these differences could be random noise "
        "(FDR p = 0.112). Treat them as A/B test ideas, not guaranteed rules.",
    ]
    for b in bullets:
        story.append(Paragraph(b, body))

    story.append(Paragraph("Portfolio Breakdown: Where Money Goes vs. Where Revenue Comes From", h2))
    quad_data = [
        ["Campaign Segment", "Rows", "Share of Spend", "Share of Revenue", "Blended ROAS", "Conversion Rate"],
        ["High Spend / High ROAS (Winners)", "460", "36.96%", "59.25%", "14.69x", "3.42%"],
        ["Low Spend / High ROAS (Untapped Gems)", "440", "14.20%", "23.26%", "15.01x", "3.22%"],
        ["High Spend / Low ROAS (Efficiency Drain)", "440", "35.27%", "12.90%", "3.35x", "2.21%"],
        ["Low Spend / Low ROAS (Underperformers)", "460", "13.57%", "4.58%", "3.10x", "1.90%"],
    ]
    qt = Table(quad_data, colWidths=[66 * mm, 16 * mm, 24 * mm, 26 * mm, 24 * mm, 22 * mm])
    qt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.6),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 3), (-1, 3), ALERT_WASH),
                ("TEXTCOLOR", (0, 3), (-1, 3), ALERT),
                ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(qt)
    story.append(Spacer(1, 5))

    fig1 = figs / "fig1_spend_roas_nonlinearity.png"
    if fig1.exists():
        story.append(Image(str(fig1), width=136 * mm, height=64 * mm, kind="proportional"))

    story.append(PageBreak())

    # =========================================================================
    # PAGE 2
    # =========================================================================
    story.append(Paragraph("02 / COMPETITORS, PREDICTIVE MODEL & ACTION PLAN", kicker))
    story.append(Paragraph("Competitor Insights & Pre-Launch Prediction", h2))
    story.append(
        Paragraph(
            "• <b>Competitor Archetypes (600 Ads):</b> Competitor ads fall into 5 clear styles—led by "
            "<i>Balanced Video Storytellers</i> (34.7%) and <i>Price-Transparent Direct Sellers</i> (24.8%). "
            "Crucially, how long an ad stays active does <b>not</b> prove it is profitable (no link to discounts or funnel stage).",
            body,
        )
    )
    story.append(
        Paragraph(
            "• <b>Honest Pre-Launch Predictor:</b> We built a machine-learning model using <b>only information known before launch</b> "
            "(spend, expected order value, platform, funnel, format, angle) and tested it on future dates. "
            "<b>RandomForest</b> beats the baseline cleanly (R² = 0.343 on log-ROAS; 0.428 on revenue), driven mainly by "
            "expected order value (AOV) and Conversion funnel stage.",
            body,
        )
    )

    ml_data = [
        ["Model Tested", "Cross-Val Error", "Future Test Error", "Test R² (ROAS)", "Revenue R²"],
        ["RandomForest (Best)", "0.6861", "0.6804", "0.3429", "0.4281"],
        ["Ridge Regression", "0.6902", "0.6813", "0.3412", "0.3899"],
        ["XGBoost", "0.6987", "0.7068", "0.2910", "0.4519"],
        ["Median Baseline", "0.8359", "0.8403", "-0.0023", "0.1285"],
    ]
    ml_t = Table(ml_data, colWidths=[34 * mm, 21 * mm, 22 * mm, 19 * mm, 16 * mm])
    ml_t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 1), (-1, 1), ACCENT_WASH),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    shap_img = figs / "shap_top_features.png"
    right_cell = Image(str(shap_img), width=64 * mm, height=40 * mm, kind="proportional") if shap_img.exists() else Paragraph("", note)
    combo = Table([[ml_t, right_cell]], colWidths=[114 * mm, 64 * mm])
    combo.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(combo)

    story.append(Paragraph("What Should Marketers Do? (5 Testable Actions)", h2))
    rec_data = [
        ["Action", "What to Do", "Why It Matters", "How to Test Safely"],
        [
            "REC-01\n(High)",
            "Cap single ad sets near Rs. 7,500/day; split extra budget into 2 sets.",
            "Stops diminishing returns above Rs. 7,500/day.",
            "Split test capped vs. uncapped campaigns; track Blended ROAS.",
        ],
        [
            "REC-02\n(High)",
            "Shift 15-25% of Efficiency Drain spend to Conversion & Untapped Gems.",
            "Moves budget from 3.35x ROAS toward 15.01x tier.",
            "21-day holdout budget shift; track Portfolio ROAS & Conversions.",
        ],
        [
            "REC-03\n(Med)",
            "Use Social Proof / Problem-Solution angles & Video/Carousel formats.",
            "Highest conversion rate (3.23%) and click rate.",
            "2x2 creative A/B test with fixed daily budget; track CVR & CPA.",
        ],
        [
            "REC-04\n(Med)",
            "Test creative combos that competitors rarely use (whitespace).",
            "13 of 120 industry/format/angle combos have <=1 competitor ad.",
            "Use 10-15% test budget against current control; track ROAS & CPM.",
        ],
        [
            "REC-05\n(Med)",
            "Use the pre-launch ROAS predictor as a planning guardrail.",
            "Flags weak campaign setups before money is spent.",
            "4-week shadow mode; track % of launches landing in Drain tier.",
        ],
    ]
    rt = Table(rec_data, colWidths=[16 * mm, 55 * mm, 52 * mm, 55 * mm])
    rt.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), INK),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.2),
                ("LEADING", (0, 0), (-1, -1), 9.6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(rt)

    story.append(Paragraph("Illustrative Business Impact (Assuming Rs. 10,00,000 Monthly Spend)", h2))
    imp_data = [
        ["Scenario", "Blended ROAS", "Monthly Revenue", "Extra Monthly Revenue", "Extra Profit Proxy (30% Margin)"],
        ["Current Baseline", "9.164x", "Rs. 91,63,660", "Rs. 0", "Rs. 0"],
        ["+3% Efficiency Lift", "9.439x", "Rs. 94,38,570", "+Rs. 2,74,910 / mo", "+Rs. 82,473 / mo"],
        ["+5% Efficiency Lift", "9.622x", "Rs. 96,21,843", "+Rs. 4,58,183 / mo", "+Rs. 1,37,455 / mo (+Rs. 16.49L/yr)"],
        ["+10% Efficiency Lift", "10.080x", "Rs. 1,00,80,026", "+Rs. 9,16,366 / mo", "+Rs. 2,74,910 / mo"],
    ]
    it = Table(imp_data, colWidths=[36 * mm, 24 * mm, 34 * mm, 36 * mm, 48 * mm])
    it.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
                ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 7.4),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                ("BACKGROUND", (0, 3), (-1, 3), ACCENT_WASH),
                ("FONTNAME", (0, 3), (-1, 3), "Helvetica-Bold"),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(it)
    story.append(Spacer(1, 5))
    story.append(HRFlowable(width="100%", thickness=0.5, color=RULE))
    story.append(Spacer(1, 3))
    story.append(
        Paragraph(
            "<b>Note on Limitations:</b> All data is synthetic and observational—these numbers show strong associations and "
            "scenario estimates, not guaranteed causal profit. Full code, SQL, 7 notebooks, and tests (4/4 passing) are included.",
            note,
        )
    )

    doc.build(story, onFirstPage=_draw_page_chrome, onLaterPages=_draw_page_chrome)
    pages = len(PdfReader(str(out_pdf)).pages)
    print(f"Generated {out_pdf} ({pages} pages)")
    return out_pdf


if __name__ == "__main__":
    build_executive_pdf()
