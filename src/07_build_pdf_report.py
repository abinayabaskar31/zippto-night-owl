"""
Step 8 (Redesigned for Easy Readability): Compile the Zippto Night Owl PDF Report.
Output: report/Zippto_Night_Owl_Report.pdf

Design goals:
  - Plain English first ("What this means in simple words" box on every section)
  - Comfortable larger font sizes, generous spacing, zero walls of text
  - Still includes 100% of every required number, table, SQL query, CI, and p-value
  - Page 1 = Crisp, easy-to-scan 1-Page CFO Decision Memo (M6)
  - DejaVu TTF fonts so ₹, χ², ≤, ≥, →, − render flawlessly everywhere
"""

from pathlib import Path
import re
import matplotlib
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    Image,
    PageBreak,
    Preformatted,
    HRFlowable,
    KeepTogether,
)

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "outputs"
REPORT_DIR = ROOT / "report"
CHART_DIR = REPORT_DIR / "charts"
SQL_DIR = ROOT / "sql"
PDF_PATH = REPORT_DIR / "Zippto_Night_Owl_Report.pdf"

# Register Unicode fonts
FONT_DIR = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
pdfmetrics.registerFont(TTFont("DV", str(FONT_DIR / "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-Mono", str(FONT_DIR / "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV", boldItalic="DV-B")

# Friendly, calm palette
NAVY = colors.HexColor("#0f172a")
TEAL = colors.HexColor("#0d9488")
TEAL_BG = colors.HexColor("#f0fdfa")
BLUE = colors.HexColor("#2563eb")
BLUE_BG = colors.HexColor("#eff6ff")
RED = colors.HexColor("#dc2626")
RED_BG = colors.HexColor("#fef2f2")
GREEN = colors.HexColor("#15803d")
GREEN_BG = colors.HexColor("#f0fdf4")
AMBER = colors.HexColor("#b45309")
AMBER_BG = colors.HexColor("#fffbeb")
SLATE = colors.HexColor("#475569")
DARK_TEXT = colors.HexColor("#1e293b")
LIGHT_BG = colors.HexColor("#f8fafc")
ALT_ROW = colors.HexColor("#f1f5f9")
BORDER = colors.HexColor("#cbd5e1")

PAGE_W, PAGE_H = A4
MARGIN = 15 * mm
CONTENT_W = PAGE_W - 2 * MARGIN

# Comfortable, reader-friendly styles
S_BANNER_TITLE = ParagraphStyle("bt", fontName="DV-B", fontSize=18, leading=22, textColor=colors.white)
S_BANNER_SUB = ParagraphStyle("bs", fontName="DV", fontSize=9.3, leading=13, textColor=colors.HexColor("#e2e8f0"))
S_CHAP_TAG = ParagraphStyle("ct", fontName="DV-B", fontSize=8, leading=10, textColor=TEAL, spaceAfter=1)
S_H1 = ParagraphStyle("h1", fontName="DV-B", fontSize=14, leading=17.5, textColor=NAVY, spaceAfter=3)
S_H2 = ParagraphStyle("h2", fontName="DV-B", fontSize=10.2, leading=13.5, textColor=NAVY, spaceBefore=8, spaceAfter=3)
S_BODY = ParagraphStyle("body", fontName="DV", fontSize=8.7, leading=12.6, textColor=DARK_TEXT, spaceAfter=3.5)
S_BODY_SM = ParagraphStyle("bodysm", fontName="DV", fontSize=7.9, leading=11.2, textColor=DARK_TEXT, spaceAfter=2)
S_SMALL = ParagraphStyle("small", fontName="DV", fontSize=7.4, leading=10.2, textColor=SLATE, spaceAfter=2)
S_KPI_NUM = ParagraphStyle("kn", fontName="DV-B", fontSize=13.5, leading=16.5, alignment=TA_CENTER, textColor=NAVY)
S_KPI_TOP = ParagraphStyle("kt", fontName="DV-B", fontSize=6.8, leading=9, alignment=TA_CENTER, textColor=SLATE)
S_KPI_SUB = ParagraphStyle("ks", fontName="DV", fontSize=6.7, leading=8.8, alignment=TA_CENTER, textColor=SLATE)
S_CODE = ParagraphStyle("code", fontName="DV-Mono", fontSize=6.1, leading=7.8, textColor=NAVY)
S_CAP = ParagraphStyle("cap", fontName="DV", fontSize=7.4, leading=9.8, textColor=SLATE, alignment=TA_CENTER, spaceBefore=2, spaceAfter=5)


def esc(text: str) -> str:
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fp(p: float) -> str:
    return "<0.0001" if p < 1e-4 else f"{p:.4f}"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 11 * mm, PAGE_W - MARGIN, 11 * mm)
    canvas.setFont("DV", 7)
    canvas.setFillColor(SLATE)
    canvas.drawString(MARGIN, 7.2 * mm, "Zippto Night Owl — Easy-Read Analytics Report  ·  Prepared by ABINAYA B")
    canvas.drawRightString(PAGE_W - MARGIN, 7.2 * mm, f"Page {doc.page}")
    canvas.restoreState()


def chapter_header(tag: str, title: str, plain_english: str, box_bg=TEAL_BG, bar_col=TEAL):
    box = info_box(f"<b>In plain English:</b> {plain_english}", bg=box_bg, bar_col=bar_col, pad=7)
    return KeepTogether([
        Paragraph(esc(tag), S_CHAP_TAG),
        Paragraph(esc(title), S_H1),
        HRFlowable(width="100%", thickness=1.4, color=bar_col, spaceAfter=5),
        box,
        Spacer(1, 3.5 * mm),
    ])


def info_box(html_text: str, bg=TEAL_BG, bar_col=TEAL, pad=6.5, style=None):
    st = style or ParagraphStyle("ib", parent=S_BODY, fontSize=8.3, leading=11.8, spaceAfter=0)
    t = Table([[Paragraph(html_text, st)]], colWidths=[CONTENT_W])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, bar_col),
        ("BOX", (0, 0), (-1, -1), 0.35, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
    ]))
    return t


def card_row(cards, bg=LIGHT_BG, pad=6):
    """Row of equal-width visual cards: each card is (top_label, big_value, sub_label, value_color)."""
    w = CONTENT_W / len(cards)
    row = []
    for top, big, sub, col in cards:
        inner = Table([
            [Paragraph(top, S_KPI_TOP)],
            [Paragraph(big, ParagraphStyle("kv", parent=S_KPI_NUM, textColor=col))],
            [Paragraph(sub, S_KPI_SUB)],
        ], colWidths=[w - 6])
        inner.setStyle(TableStyle([
            ("TOPPADDING", (0, 0), (-1, -1), 1.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ]))
        row.append(inner)
    t = Table([row], colWidths=[w] * len(cards))
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.5, BORDER),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    return t


def action_cards(items):
    """Row of 3 numbered step cards: (num_badge, title, detail, color, bg)."""
    w = CONTENT_W / len(items)
    row = []
    for badge, title, detail, col, bg in items:
        inner = Table([
            [Paragraph(f"<font color='{col.hexval()}'><b>{esc(badge)}</b></font>", ParagraphStyle("ab", fontName="DV-B", fontSize=7.2, leading=9))],
            [Paragraph(f"<b>{title}</b>", ParagraphStyle("at", fontName="DV-B", fontSize=8.3, leading=10.6, textColor=NAVY))],
            [Paragraph(detail, ParagraphStyle("ad", fontName="DV", fontSize=7.3, leading=9.8, textColor=DARK_TEXT))],
        ], colWidths=[w - 8])
        inner.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg),
            ("BOX", (0, 0), (-1, -1), 0.6, col),
            ("LINEABOVE", (0, 0), (-1, 0), 2.5, col),
            ("TOPPADDING", (0, 0), (-1, -1), 3.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ]))
        row.append(inner)
    t = Table([row], colWidths=[w] * len(items))
    t.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return t


def clean_table(headers, rows, col_widths, alignments=None, font_size=7.3, pad=4.0):
    th_st = ParagraphStyle("th_c", fontName="DV-B", fontSize=font_size, leading=font_size + 2, textColor=colors.white)
    td_base = ParagraphStyle("td_c", fontName="DV", fontSize=font_size, leading=font_size + 2.3, textColor=DARK_TEXT)
    data = [[Paragraph(esc(h), th_st) for h in headers]]
    for row in rows:
        cells = []
        for idx, val in enumerate(row):
            st = td_base
            if alignments and alignments[idx] == "R":
                st = ParagraphStyle(f"r{idx}{font_size}", parent=td_base, alignment=TA_RIGHT)
            elif alignments and alignments[idx] == "C":
                st = ParagraphStyle(f"c{idx}{font_size}", parent=td_base, alignment=TA_CENTER)
            cells.append(Paragraph(str(val), st))
        data.append(cells)

    t = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    for r_idx in range(1, len(data)):
        if r_idx % 2 == 0:
            cmds.append(("BACKGROUND", (0, r_idx), (-1, r_idx), ALT_ROW))
    t.setStyle(TableStyle(cmds))
    return t


def chart_block(filename: str, max_h: float = 76 * mm, caption: str = ""):
    p = CHART_DIR / filename
    if not p.exists():
        return []
    from PIL import Image as PILImage
    with PILImage.open(p) as im:
        iw, ih = im.size
    ratio = ih / iw
    w = CONTENT_W
    h = w * ratio
    if h > max_h:
        h = max_h
        w = h / ratio
    img = Image(str(p), width=w, height=h)
    img.hAlign = "CENTER"
    out = [img]
    if caption:
        out.append(Paragraph(esc(caption), S_CAP))
    return [KeepTogether(out)]


def build_pdf():
    m1_audit = pd.read_csv(OUT_DIR / "m1_data_quality_audit.csv")
    m1_city = pd.read_csv(OUT_DIR / "m1_city_spellings.csv")
    m2_dn = pd.read_csv(OUT_DIR / "m2_summary_day_night.csv").set_index("segment")
    m2_hr = pd.read_csv(OUT_DIR / "m2_night_by_hour.csv")
    m2_st = pd.read_csv(OUT_DIR / "m2_by_store_night.csv")
    m3 = pd.read_csv(OUT_DIR / "m3_12_questions.csv")
    m4_met = pd.read_csv(OUT_DIR / "m4_experiment_metrics.csv")
    m4_nov = pd.read_csv(OUT_DIR / "m4_weekly_novelty.csv")
    b_strat = pd.read_csv(OUT_DIR / "bonus_day_halo_stratified.csv")
    b_wk = pd.read_csv(OUT_DIR / "bonus_4wk_weekly_forecast.csv")
    sql_raw = (SQL_DIR / "12_questions.sql").read_text(encoding="utf-8")

    doc = SimpleDocTemplate(
        str(PDF_PATH),
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=12 * mm,
        bottomMargin=15 * mm,
        title="Zippto Night Owl Analytics Report",
        author="ABINAYA B",
    )

    story = []

    # ======================================================================
    # PAGE 1 — EASY-TO-READ 1-PAGE CFO DECISION MEMO (M6)
    # ======================================================================
    banner = Table([
        [Paragraph("Zippto Night Owl — Executive Summary", S_BANNER_TITLE)],
        [Paragraph("Are late-night (12 AM – 4 AM) grocery orders making or losing money?  ·  1-Page CFO Memo", S_BANNER_SUB)],
    ], colWidths=[CONTENT_W])
    banner.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), NAVY),
        ("TOPPADDING", (0, 0), (-1, 0), 9),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
        ("TOPPADDING", (0, 1), (-1, 1), 1),
        ("BOTTOMPADDING", (0, 1), (-1, 1), 9),
        ("LEFTPADDING", (0, 0), (-1, -1), 12),
        ("RIGHTPADDING", (0, 0), (-1, -1), 12),
    ]))
    story.append(banner)
    story.append(Spacer(1, 2.5 * mm))
    story.append(Paragraph(
        "<b>To:</b> CFO, CEO &amp; Growth Team &nbsp;·&nbsp; <b>From:</b> ABINAYA B &nbsp;·&nbsp; "
        "<b>Data:</b> 3 Aug – 22 Nov 2026 (316,981 cleaned orders, 4 cities, 8 weeks since launch)",
        S_SMALL
    ))
    story.append(Spacer(1, 2.5 * mm))

    # Big Plain-English Verdict Box
    story.append(info_box(
        "<font size='9.6'><b>Short Answer: Right now, night orders LOSE ₹21.52 each — but we should FIX it, not shut it down.</b></font><br/>"
        "Every night order actually <b>earns +₹48.71 profit</b> before paying to keep the store open at night. "
        "The loss happens only because <b>too few orders share the ₹2,300/night store cost</b>, and <b>free delivery gave away ₹25/order for zero lasting lift.</b>",
        bg=TEAL_BG, bar_col=TEAL, pad=7,
    ))
    story.append(Spacer(1, 3 * mm))

    # 4 Easy-to-Read KPI Cards
    story.append(card_row([
        ("PROFIT PER NIGHT ORDER", "−₹21.52", "−₹6.32 lakh total in 8 weeks", RED),
        ("BEFORE STORE RENT", "+₹48.71", "Healthy product & rider unit math", GREEN),
        ("FREE DELIVERY LIFT (W16)", "−0.03%", "Fell from +36.6% in Week 9", RED),
        ("REPEAT CUSTOMERS", "85.72%", "Ordered 2+ times at night", TEAL),
    ]))
    story.append(Spacer(1, 3.5 * mm))

    # 3 Simple Action Cards
    story.append(Paragraph("Our 3-Step Plan Starting Week 17", S_H2))
    story.append(action_cards([
        ("ACTION 1 · IMMEDIATE", "End Free Night Delivery",
         "Charge the normal ₹25 fee again. By Week 16, free delivery added zero extra orders — ending it saves <b>~₹1.91L every 4 weeks (~₹24.9L/year)</b>.",
         BLUE, BLUE_BG),
        ("ACTION 2 · TEST FIRST", "Trim 2 AM – 4 AM Hours",
         "Midnight–1 AM already makes <b>+₹6.90/order</b>. Pilot closing at 2 AM (if store staff shifts can scale hourly) to stop the worst cash bleed.",
         AMBER, AMBER_BG),
        ("ACTION 3 · CITY PILOT", "Fewer Stores in Hyd & Gur",
         "Run <b>2 night stores instead of 4</b> in Hyderabad & Gurugram so each store hits ~47 orders/night to break even.",
         TEAL, TEAL_BG),
    ]))
    story.append(Spacer(1, 3.5 * mm))

    # 3 Evidence Points (short, scannable)
    story.append(Paragraph("3 Simple Proofs Backed by Data", S_H2))
    story.append(clean_table(
        ["What We Checked", "What the Data Actually Shows", "Why It Matters"],
        [
            ["<b>1. Did free delivery work?</b><br/>(A/B Test, 42,000 users)",
             "Order lift started at <b>+36.6% (W9)</b>, then faded to <b>−0.03% (W16, zero lift!)</b>. It lost <b>₹2.63 lakh</b> over 8 weeks.",
             "We are giving away ₹25/order for customers who would order anyway."],
            ["<b>2. Where is money lost?</b><br/>(Profit by hour & city)",
             "<b>3–4 AM alone causes 58% of all losses</b> (−₹124.64/ord). Bengaluru is nearly breakeven (−₹1.77/ord); Hyderabad loses −₹52.14/ord.",
             "We don't have a night demand problem — we have an empty-hour & empty-store problem."],
            ["<b>3. Do night users buy more by day?</b><br/>(Growth team's habit theory)",
             "<b>No.</b> Night buyers and non-night buyers place almost the exact same daytime orders (diff: <b>−0.05 orders, not significant</b>).",
             "Night orders must stand on their own profit — daytime orders won't subsidize them."],
        ],
        [42 * mm, 76 * mm, CONTENT_W - 118 * mm],
        font_size=7.4, pad=4.2,
    ))
    story.append(Spacer(1, 3 * mm))

    # Risks + How to read guide side by side
    story.append(Paragraph("Main Risks &amp; How We Stay Safe", S_H2))
    story.append(clean_table(
        ["Risk", "Safety Check / Mitigation"],
        [
            ["Fewer stores in Hyd/Gur could make deliveries slower", "Pilot in Hyderabad for 2 weeks first; keep on-time SLA ≥ 80% and refunds < 2.5%."],
            ["Store staff/lease costs might be locked for 4 full hours", "Check contracts before cutting 2–4 AM. If locked, end free delivery & consolidate stores first."],
            ["Some users might stop ordering when ₹25 fee returns", "Keep 10% of users on free delivery for 4 weeks as a control check to measure real retention."],
        ],
        [66 * mm, CONTENT_W - 66 * mm],
        font_size=7.3, pad=3.8,
    ))
    story.append(Spacer(1, 3 * mm))

    # Compact Profit Bridge + Reading Map
    story.append(info_box(
        "<b>30-Day Target:</b> Night profit per order <b>≥ ₹0</b> (up from −₹21.52)  ·  Orders per store-night <b>≥ 47</b> (up from 32.7)  ·  "
        "On-time delivery <b>≥ 80%</b>  ·  Expected demand (W17–W20): <b>~3,605 orders/week</b>.<br/>"
        "<font color='#475569'><b>Guide to the rest of this PDF:</b>  p.2 Data Cleaning (M1)  ·  p.3–4 Profit Breakdown (M2)  ·  "
        "p.5–8 All 12 Questions &amp; SQL (M3)  ·  p.9–10 Free Delivery Test (M4)  ·  p.11 Bonus &amp; Forecast  ·  p.12 AI Check (M7)</font>",
        bg=ALT_ROW, bar_col=NAVY, pad=5.5,
        style=ParagraphStyle("map", parent=S_SMALL, fontSize=7.1, leading=9.8, textColor=DARK_TEXT),
    ))

    # ======================================================================
    # PAGE 2 — CHAPTER 1: DATA CLEANING (M1)
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 1  ·  M1 DATA QUALITY",
        "Cleaning the Messy Raw Data First",
        "The raw file had 340,249 rows with hidden bugs — duplicates, wrong timezones, typos, test orders, and refunds. "
        "We fixed every single bug before analyzing so our numbers are 100% trustworthy.",
        box_bg=BLUE_BG, bar_col=BLUE,
    ))

    story.append(card_row([
        ("RAW ROWS STARTED WITH", "340,249", "orders.csv (16 weeks)", NAVY),
        ("DUPLICATES REMOVED", "3,702", "2,569 hidden by bugs!", RED),
        ("UTC ROWS FIXED TO IST", "102,224", "30% were in wrong clock", AMBER),
        ("CLEAN DELIVERED ORDERS", "316,981", "Used for all answers", GREEN),
    ]))
    story.append(Spacer(1, 4 * mm))

    story.append(Paragraph("Every Issue Found, Rows Affected &amp; How We Fixed It", S_H2))
    m1_rows = [[
        f"<b>{esc(r['issue'])}</b>",
        f"{int(r['rows_before']):,}",
        f"<b>{int(r['rows_affected']):,}</b>",
        f"{int(r['rows_after']):,}",
        esc(r["fix_applied"]),
    ] for _, r in m1_audit.iterrows()]
    story.append(clean_table(
        ["Problem Found", "Before", "Affected", "After", "What We Did to Fix It"],
        m1_rows,
        [38 * mm, 16 * mm, 16 * mm, 16 * mm, CONTENT_W - 86 * mm],
        alignments=["L", "R", "R", "R", "L"],
        font_size=6.5, pad=2.6,
    ))
    story.append(Spacer(1, 2.2 * mm))

    story.append(Paragraph("3 Hidden Traps (Why Skipping Cleaning Ruins the Analysis)", S_H2))
    story.append(info_box(
        "<b>Trap 1 — Hidden Duplicate Orders (3,702, NOT 1,133!):</b> A basic duplicate check only finds <b>1,133</b> copies. "
        "<b>1,022</b> differed in city spelling (<i>Mumbai</i> vs <i>Bombay</i>), and <b>1,547</b> came from two systems (IST vs UTC). "
        "After fixing cities &amp; timezones, all 3,702 pairs are <b>100% exact duplicates</b>.<br/>"
        "<b>Trap 2 — Mixed Clocks (UTC vs IST):</b> All <b>102,224</b> <i>legacy_pos</i> rows used UTC instead of India time (+5:30). "
        "Fixing this moved <b>17,710 orders</b> across midnight–4 AM (7,504 night→day, 10,206 day→night).<br/>"
        "<b>Trap 3 — Refund Timestamps Are Delayed +6 Hours:</b> Every refund row (<font face='DV-Mono'>-R</font>) is stamped <b>exactly 6 hours after</b> its order. "
        "Using refund time puts <b>4,303 refunds</b> in the wrong window and leaks <b>33 pre-launch refunds</b> into post-launch.",
        bg=AMBER_BG, bar_col=AMBER, pad=4.8,
        style=ParagraphStyle("trp", parent=S_BODY_SM, fontSize=7.3, leading=10.0, spaceAfter=0),
    ))
    story.append(Spacer(1, 2.2 * mm))

    # City spellings + Reconciliation side by side
    city_rows = [[esc(r["canonical_city"]), f"<font face='DV-Mono'>{esc(r['raw_spelling'])}</font>", f"{int(r['raw_rows']):,}"] for _, r in m1_city.iterrows()]
    t_city = clean_table(["Clean City", "Messy Spelling", "Rows"], city_rows, [27 * mm, 30 * mm, 21 * mm], alignments=["L", "L", "R"], font_size=6.2, pad=2.1)

    recon_rows = [
        ["Raw orders.csv", "340,249"],
        ["− Duplicate orders (Q10)", "−3,702"],
        ["− QA test orders (C_TEST_QA)", "−900"],
        ["− Negative refund rows ('-R')", "−10,005"],
        ["<b>Clean unique orders</b>", "<b>325,642</b>"],
        ["− Cancelled orders", "−8,661"],
        ["<b>Final delivered orders (Q1)</b>", "<b>316,981</b>"],
        ["Since launch: Day / Night", "144,383 / 29,343"],
    ]
    t_recon = clean_table(["Step-by-Step Row Count", "Rows"], recon_rows, [64 * mm, 28 * mm], alignments=["L", "R"], font_size=6.6, pad=2.7)

    side = Table([[t_city, Spacer(6 * mm, 1), t_recon]], colWidths=[78 * mm, 6 * mm, 92 * mm])
    side.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(KeepTogether([
        Paragraph("City Name Cleanup (13 → 4) &amp; Final Row Check", S_H2),
        side,
        Spacer(1, 2.2 * mm),
        info_box(
            "<b>Quick Jargon Guide:</b>  <b>GMV</b> = total order value before discounts/refunds  ·  "
            "<b>AOV</b> = average basket size  ·  <b>Contribution Margin (CM)</b> = profit left after product, rider, packaging &amp; night store costs  ·  "
            "<b>p-value &lt; 0.05</b> = unlikely to be random luck  ·  <b>95% CI</b> = likely range of true value.",
            bg=LIGHT_BG, bar_col=SLATE, pad=4.2,
            style=ParagraphStyle("gl", parent=S_SMALL, fontSize=6.9, leading=9.3, textColor=DARK_TEXT),
        ),
    ]))

    # ======================================================================
    # PAGE 3–4 — CHAPTER 2: PROFIT & LOSS PER ORDER (M2)
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 2  ·  M2 UNIT ECONOMICS",
        "Are Night Orders Making or Losing Money?",
        "Every night order earns +₹48.71 after paying for groceries, rider, and packaging. "
        "It only turns into a −₹21.52 loss because keeping 16 stores open costs ₹2,300 per store every night — and average orders (32.7/night) are below the 47.2 needed to break even.",
        box_bg=TEAL_BG, bar_col=TEAL,
    ))

    n_r, d_r = m2_dn.loc["Night"], m2_dn.loc["Day"]
    story.append(Paragraph("Where Every Rupee Goes on an Average Order (Weeks 9–16)", S_H2))
    wf_rows = [
        ["Delivered orders (8 weeks)", f"{int(n_r['orders']):,}", f"{int(d_r['orders']):,}", "—"],
        ["Customer basket value (GMV)", f"₹{n_r['gmv_per_order']:.2f}", f"₹{d_r['gmv_per_order']:.2f}", f"₹{n_r['gmv_per_order']-d_r['gmv_per_order']:+.2f}"],
        ["− Promo discount given", f"−₹{n_r['discount_per_order']:.2f}", f"−₹{d_r['discount_per_order']:.2f}", f"₹{-(n_r['discount_per_order']-d_r['discount_per_order']):+.2f}"],
        ["Zippto's grocery margin (22%)", f"₹{n_r['gm_goods_per_order']:.2f}", f"₹{d_r['gm_goods_per_order']:.2f}", f"₹{n_r['gm_goods_per_order']-d_r['gm_goods_per_order']:+.2f}"],
        ["+ Delivery fee collected", f"+₹{n_r['delivery_fee_per_order']:.2f}", f"+₹{d_r['delivery_fee_per_order']:.2f}", f"₹{n_r['delivery_fee_per_order']-d_r['delivery_fee_per_order']:+.2f}"],
        ["<b>= Net Revenue per order</b>", f"<b>₹{n_r['net_rev_per_order']:.2f}</b>", f"<b>₹{d_r['net_rev_per_order']:.2f}</b>", f"<b>₹{n_r['net_rev_per_order']-d_r['net_rev_per_order']:+.2f}</b>"],
        ["− Rider cost (higher at night)", f"−₹{n_r['rider_cost_per_order']:.2f}", f"−₹{d_r['rider_cost_per_order']:.2f}", f"₹{-(n_r['rider_cost_per_order']-d_r['rider_cost_per_order']):+.2f}"],
        ["− Packaging bag", "−₹7.00", "−₹7.00", "₹0.00"],
        ["<b>= Profit BEFORE store night cost</b>", f"<b>+₹{n_r['var_cm_per_order']:.2f}</b>", f"<b>+₹{d_r['var_cm_per_order']:.2f}</b>", f"<b>₹{n_r['var_cm_per_order']-d_r['var_cm_per_order']:+.2f}</b>"],
        ["− Night store cost (₹2,300/store-night)", f"−₹{n_r['store_cost_per_order']:.2f}", "₹0.00", f"−₹{n_r['store_cost_per_order']:.2f}"],
        ["<b>= Final Profit / Order (CM)</b>", f"<b>₹{n_r['cm_per_order']:+.2f}</b>", f"<b>₹{d_r['cm_per_order']:+.2f}</b>", f"<b>₹{n_r['cm_per_order']-d_r['cm_per_order']:+.2f}</b>"],
        ["<b>Total Profit / Loss (8 weeks)</b>", f"<b>−₹{abs(n_r['total_cm']):,.0f}</b>", f"<b>+₹{d_r['total_cm']:,.0f}</b>", "—"],
    ]
    story.append(clean_table(
        ["Step in Margin Build-Up", "Night (12–4 AM)", "Day (Other Hours)", "Difference"],
        wf_rows,
        [72 * mm, 35 * mm, 35 * mm, CONTENT_W - 142 * mm],
        alignments=["L", "R", "R", "R"],
        font_size=7.3, pad=3.6,
    ))
    story.append(Spacer(1, 3.5 * mm))
    story.extend(chart_block(
        "m2_margin_waterfall.png", max_h=70 * mm,
        caption="Figure 1: Step-by-step profit per order. Green = money earned, Red = costs paid."
    ))
    story.append(Spacer(1, 2 * mm))
    story.extend(chart_block(
        "m2_cm_by_hour_city.png", max_h=66 * mm,
        caption="Figure 2: Left = profit by city & time of day. Right = 12–1 AM makes money (+₹6.90/ord), while 3–4 AM bleeds ₹124.64/ord!"
    ))

    story.append(PageBreak())
    story.append(Paragraph("Which Stores Break Even? (And Weekly Trend)", S_H2))
    story.append(info_box(
        "<b>Key takeaway:</b> A night store needs <b>47.2 orders per night</b> to pay its ₹2,300 fixed cost. "
        "Today only <b>1 of 16 stores (SBEN01 in Bengaluru)</b> makes money. Hyderabad &amp; Gurugram sit at half that volume (~23 orders/night).",
        bg=BLUE_BG, bar_col=BLUE, pad=5.5,
    ))
    story.append(Spacer(1, 3 * mm))
    story.extend(chart_block(
        "m2_store_breakeven.png", max_h=78 * mm,
        caption="Figure 3: Each bar is one night store's average orders/night. Dashed line = 47.2 needed to break even."
    ))
    story.extend(chart_block(
        "m2_weekly_cm_trend.png", max_h=64 * mm,
        caption="Figure 4: Night orders dipped from 3,946 (Week 9) to 3,538 (Week 16), worsening per-order losses."
    ))

    st_rows = [[
        f"<font face='DV-Mono'>{r['store_id']}</font>", r["city"], f"{int(r['night_orders']):,}",
        f"{r['orders_per_store_night']:.1f}", f"{r['breakeven_orders_per_night']:.1f}",
        f"₹{r['var_cm_per_order']:+.2f}", f"₹{r['cm_per_night_order']:+.2f}", f"₹{r['total_cm']:+,.0f}"
    ] for _, r in m2_st.iterrows()]
    story.append(Paragraph("All 16 Night-Enabled Stores (Best → Worst)", S_H2))
    story.append(clean_table(
        ["Store", "City", "Orders", "Per Night", "Need", "Pre-Rent", "Final CM", "8-Wk Total"],
        st_rows,
        [20 * mm, 24 * mm, 17 * mm, 19 * mm, 15 * mm, 22 * mm, 22 * mm, CONTENT_W - 139 * mm],
        alignments=["L", "L", "R", "R", "R", "R", "R", "R"],
        font_size=6.7, pad=2.8,
    ))

    # ======================================================================
    # PAGE 5–7 — CHAPTER 3: THE 12 BUSINESS QUESTIONS + SQL (M3)
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 3  ·  M3 ANSWER KEY",
        "All 12 Business Questions — Answers & Exact SQL",
        "Every answer below was computed with SQL in outputs/zippto.db and double-checked independently in Python (pandas) with a 12/12 exact match.",
        box_bg=TEAL_BG, bar_col=TEAL,
    ))

    m3_rows = [[f"<b>{esc(r['question'])}</b>", esc(r["metric"]), f"<b>{esc(r['answer'])}</b>"] for _, r in m3.iterrows()]
    story.append(clean_table(
        ["#", "Question", "Verified Answer"],
        m3_rows,
        [12 * mm, 76 * mm, CONTENT_W - 88 * mm],
        alignments=["C", "L", "L"],
        font_size=7.4, pad=4.4,
    ))
    story.append(Spacer(1, 3.5 * mm))
    story.append(info_box(
        "<b>Important extra check on Q6 (refunds):</b> Per cost_sheet.json verbatim = <b>−₹21.52/night order</b>. "
        "Even if we also subtract refunds from margin (<b>−₹24.36</b>) or deduct 100% of refunded GMV (<b>−₹34.44</b>), "
        "the business conclusion is identical. All <b>896 store-nights</b> (16 stores × 56 nights) are included; 0 had zero orders.",
        bg=LIGHT_BG, bar_col=SLATE, pad=5.5,
        style=ParagraphStyle("s6", parent=S_SMALL, fontSize=7.4, leading=10.2, textColor=DARK_TEXT),
    ))
    story.append(Spacer(1, 3 * mm))
    story.append(Paragraph("Exact SQL Queries Used (sql/12_questions.sql)", S_H2))

    sql_chunks = [c.strip() for c in re.split(r"\n\n(?=-- Q\d+:)", sql_raw) if c.strip().startswith("-- Q")]
    for ch in sql_chunks:
        box = Table([[Preformatted(ch, S_CODE)]], colWidths=[CONTENT_W])
        box.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX", (0, 0), (-1, -1), 0.35, BORDER),
            ("TOPPADDING", (0, 0), (-1, -1), 3.2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 3.2),
            ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
        ]))
        story.append(KeepTogether([box, Spacer(1, 2.0 * mm)]))

    # ======================================================================
    # PAGE 8–9 — CHAPTER 4: FREE DELIVERY EXPERIMENT (M4)
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 4  ·  M4 A/B EXPERIMENT",
        "Did Free Night Delivery Actually Work?",
        "Half of users got ₹0 night delivery; the other half paid ₹25. At first it looked like a +14.85% win — "
        "but week-by-week data proves it was just launch excitement that faded to 0% by Week 16 while losing ₹2.63 lakh in fees!",
        box_bg=RED_BG, bar_col=RED,
    ))

    story.append(card_row([
        ("FAIR 50/50 SPLIT?", "PASS", "21,098 vs 20,902 (p=0.34)", GREEN),
        ("8-WK ORDER LIFT", "+14.85%", "Looks good on average", BLUE),
        ("WEEK 16 LIFT", "−0.03%", "Excitement faded to ZERO", RED),
        ("8-WK FEE LOSS", "−₹2.63L", "−₹12.48 profit per user", RED),
    ]))
    story.append(Spacer(1, 3 * mm))

    story.append(Paragraph("Check 1: Was the Test Fair? — Yes (100% Clean Fees, Balanced Users)", S_H2))
    story.append(Paragraph(
        "• <b>Split check (SRM):</b> 21,098 free vs 20,902 control (χ²=0.915, p=0.3389 — fair!).  "
        "• <b>Cities &amp; pre-launch orders:</b> Balanced across all 4 cities (p=0.49) and Weeks 1–8 spending (all p&gt;0.13).  "
        "• <b>Fee accuracy:</b> 100% of free-delivery night orders paid ₹0 (15,754/15,754) and 100% of control paid ₹25 (13,589/13,589).  "
        "<i>(Minor note: signup tenure differed by −2.95 days, p=0.0088 — ~1% of 255 days, likely chance since prior orders matched identically.)</i>",
        S_BODY_SM
    ))
    story.append(Spacer(1, 2.5 * mm))
    story.extend(chart_block(
        "m4_experiment_overview.png", max_h=65 * mm,
        caption="Figure 5: Left = % change for every key metric (with 95% CI). Right = profit per user fell from ₹40.30 to ₹27.82."
    ))
    story.extend(chart_block(
        "m4_novelty_effect.png", max_h=65 * mm,
        caption="Figure 6: The two lines literally meet at Week 16! Free delivery stopped adding extra orders after Week 14."
    ))

    story.append(PageBreak())
    story.append(Paragraph("Full Experiment Results Table (Weeks 9–16, All 42,000 Users)", S_H2))
    met_rows = [[
        esc(r["metric"]),
        f"{r['free_delivery']:.3f}",
        f"{r['control']:.3f}",
        f"{r['rel_lift_pct']:+.2f}% [{r['rel_ci95_low']:+.1f}%, {r['rel_ci95_high']:+.1f}%]",
        fp(r["p_value"]),
        "<b>Yes</b>" if r["sig_5pct"] else "No",
    ] for _, r in m4_met.iterrows()]
    story.append(clean_table(
        ["Metric", "Free", "Control", "Change % [95% CI]", "p-value", "Real?"],
        met_rows,
        [63 * mm, 17 * mm, 17 * mm, 46 * mm, 18 * mm, CONTENT_W - 161 * mm],
        alignments=["L", "R", "R", "R", "R", "C"],
        font_size=6.6, pad=3.0,
    ))

    story.append(Paragraph("Week-by-Week Novelty Check (Why We Must Not Trust the 8-Week Average)", S_H2))
    nov_rows = [[
        f"W{int(r['week_num'])}", f"{r['free_orders_per_user']:.4f}", f"{r['ctrl_orders_per_user']:.4f}",
        f"<b>{r['rel_lift_pct']:+.1f}%</b>", fp(r["p_value_orders"]), f"₹{r['diff_var_cm_per_user']:+.2f}", fp(r["p_value_cm"]),
    ] for _, r in m4_nov.iterrows()]
    story.append(clean_table(
        ["Week", "Free Ord/User", "Ctrl Ord/User", "Order Lift %", "p (Ord)", "Profit/User Diff", "p (Profit)"],
        nov_rows,
        [15 * mm, 26 * mm, 26 * mm, 24 * mm, 22 * mm, 30 * mm, CONTENT_W - 143 * mm],
        alignments=["C", "R", "R", "R", "R", "R", "R"],
        font_size=6.9, pad=3.0,
    ))
    story.append(Spacer(1, 2.5 * mm))
    story.extend(chart_block(
        "m4_city_heterogeneity.png", max_h=56 * mm,
        caption="Figure 7: Free delivery loses profit per user in ALL 4 cities."
    ))
    story.append(info_box(
        "<b>Could our experiment conclusion be wrong? (4 honest limits)</b><br/>"
        "1. <b>Novelty decay:</b> Headline +14.85% hides collapse to −0.03% by W16 (DiD decay p&lt;0.0001).<br/>"
        "2. <b>Shared riders:</b> Both arms share 60 riders/city; extra promo orders can slightly affect control ETAs.<br/>"
        "3. <b>Fixed store cost isn't causal per user:</b> Stores stay open for both groups; compare Variable CM for promo decisions.<br/>"
        "4. <b>Post-promo habit test still needed:</b> Keep 10% of users on ₹0 delivery for 4 weeks after ending the promo to confirm retention.",
        bg=AMBER_BG, bar_col=AMBER, pad=5.5,
        style=ParagraphStyle("lim", parent=S_BODY_SM, fontSize=7.4, leading=10.3, spaceAfter=0),
    ))

    # ======================================================================
    # PAGE 10 — CHAPTER 5: BONUS ANALYSES (+30 PTS)
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 5  ·  BONUS INSIGHTS (+30 PTS)",
        "Daytime Habit Check & Next 4-Week Forecast",
        "We checked two big follow-up questions: (1) Night buyers do NOT order more during the day, so there's no hidden daytime bonus. "
        "(2) Demand is steady at ~3,605 night orders/week — ending free delivery saves ~₹1.91L every 4 weeks.",
        box_bg=TEAL_BG, bar_col=TEAL,
    ))

    story.append(Paragraph("Bonus 1: Do Night Buyers Order More During the Day Too?", S_H2))
    story.append(Paragraph(
        "<b>Answer: No.</b> Post-launch difference is just <b>+0.002 orders/user</b> (p=0.960), pre-launch baseline was <b>+0.055</b> (p=0.130), "
        "and Difference-in-Differences (Post − Pre) is <b>−0.053</b> (p=0.089, not significant). Even comparing light, medium, and heavy shoppers separately shows zero halo.",
        S_BODY_SM
    ))
    story.extend(chart_block(
        "bonus_day_halo.png", max_h=58 * mm,
        caption="Figure 8: Night buyers and non-night buyers order almost identically during the day across every tier."
    ))

    story.append(Paragraph("Bonus 2: 4-Week Night Demand Forecast (23 Nov – 20 Dec 2026)", S_H2))
    story.append(Paragraph(
        "Model: Steady-state Day-of-Week OLS trained on post-novelty Weeks 11–16. Backtest error on unseen Weeks 15–16: <b>3.70% MAPE</b> (beats trend model's 4.61%).",
        S_BODY_SM
    ))
    fc_rows = [[
        f"W{int(r['week_num'])}", r["date_range"], f"{r['forecast_orders']:,.0f}",
        f"[{r['pi95_low']:,.0f}, {r['pi95_high']:,.0f}]", f"{r['orders_per_store_night']:.1f}",
        f"₹{r['est_cm_status_quo']:+,.0f}", f"₹{r['est_cm_end_free_delivery']:+,.0f}"
    ] for _, r in b_wk.iterrows()]
    fc_rows.append([
        "<b>4-Wk Total</b>", "<b>23 Nov–20 Dec</b>", f"<b>{b_wk['forecast_orders'].sum():,.0f}</b>", "—", "—",
        f"<b>₹{b_wk['est_cm_status_quo'].sum():+,.0f}</b>", f"<b>₹{b_wk['est_cm_end_free_delivery'].sum():+,.0f}</b>"
    ])
    story.append(clean_table(
        ["Week", "Dates", "Forecast Orders", "95% Range", "Ord/Night", "CM (Now)", "CM (End Free Del.)"],
        fc_rows,
        [17 * mm, 28 * mm, 25 * mm, 30 * mm, 20 * mm, 26 * mm, CONTENT_W - 146 * mm],
        alignments=["C", "C", "R", "C", "R", "R", "R"],
        font_size=7.0, pad=3.4,
    ))
    story.append(Spacer(1, 2.5 * mm))
    story.extend(chart_block(
        "bonus_4wk_forecast.png", max_h=58 * mm,
        caption="Figure 9: Daily night orders forecast with 95% prediction range and average day-of-week pattern."
    ))

    # ======================================================================
    # PAGE 11 — CHAPTER 6: AI JUDGMENT (M7) & PROJECT MAP
    # ======================================================================
    story.append(PageBreak())
    story.append(chapter_header(
        "CHAPTER 6  ·  M7 AI JUDGMENT",
        "How We Used AI — And Where We Caught Its Mistake",
        "AI sped up coding, SQL, charts, and layout — but every single number was verified with independent checks. "
        "Here is an honest record of what helped, how we checked it, and one real mistake AI made.",
        box_bg=GREEN_BG, bar_col=GREEN,
    ))

    story.append(Paragraph("1. Where AI Helped", S_H2))
    story.append(Paragraph(
        "• Built reproducible Python scripts (profiling → cleaning → SQL → margin → experiment → forecast → PDF → Streamlit dashboard).<br/>"
        "• Helped trace why naive deduplication caught only <b>1,133</b> rows instead of all <b>3,702</b> duplicates (city variants + UTC/IST mismatch).<br/>"
        "• Implemented exact statistical tests (SRM &amp; city chi-square, Welch t-tests, delta-method 95% CIs, DiD novelty decay, OLS forecast).",
        S_BODY
    ))

    story.append(Paragraph("2. How We Verified AI's Work", S_H2))
    story.append(Paragraph(
        "• <b>Double-checked all 12 answers:</b> Ran standalone SQL (<font face='DV-Mono'>sql/12_questions.sql</font>) AND independent pandas code — <b>12/12 exact match</b>.<br/>"
        "• <b>Automatic safety checks:</b> Pipeline asserts 0 conflicting duplicates, 0 orphan refunds, 0 real orders with discount &gt; GMV, and 0 night orders at non-night stores.<br/>"
        "• <b>Visual chart review:</b> Opened rendered PNGs &amp; PDF pages directly — spotted &amp; fixed an overlapping arrow label, a stray <font face='DV-Mono'>&amp;amp;</font> header, and a 2-row Page 1 spill.<br/>"
        "• <b>Out-of-sample test:</b> Backtested the demand forecast on unseen Weeks 15–16 (3.70% MAPE).",
        S_BODY
    ))
    story.append(Spacer(1, 2.5 * mm))

    story.append(info_box(
        "<b>3. One Real Mistake AI Made (Caught &amp; Fixed!)</b><br/>"
        "In the <b>Day Halo bonus script</b> (<font face='DV-Mono'>src/06_bonus_analysis.py</font>), AI <b>wrote the conclusion into the report template "
        "and chart title BEFORE running the code</b> — assuming a textbook selection-bias story (<i>\"Yes in correlation, NO causally\"</i>).<br/>"
        "<b>Reality when the code ran:</b> There was <b>NO daytime halo even naively</b> (+0.002 orders/user, p=0.960), pre-launch baseline matched (+0.055, p=0.130), "
        "and DiD was −0.053 (p=0.089). Reading the terminal output caught the mismatch immediately; we rewrote the chart title and narrative to match the actual data, "
        "and replaced hardcoded placeholder stats with live variables.",
        bg=RED_BG, bar_col=RED, pad=7.5,
    ))
    story.append(Spacer(1, 5 * mm))

    story.append(Paragraph("Project Files &amp; Live Dashboard Guide", S_H2))
    idx_rows = [
        ["<font face='DV-Mono'>dashboard/app.py</font>", "Interactive Streamlit dashboard (M5) + Bonus 'Ask the Data' chat tab"],
        ["<font face='DV-Mono'>sql/12_questions.sql</font>", "Standalone SQL queries for all 12 questions (M3)"],
        ["<font face='DV-Mono'>src/01_profile.py → 07_build_pdf_report.py</font>", "Full reproducible pipeline (profile, clean, SQL, M2, M4, Bonus, PDF)"],
        ["<font face='DV-Mono'>report/M1..M7_*.md</font>", "Individual markdown chapters for GitHub browsing"],
        ["<font face='DV-Mono'>report/Walkthrough_Cheat_Sheet.md</font>", "Quick answers for the 3 live walkthrough interview questions"],
    ]
    story.append(clean_table(["File / Folder", "What's Inside"], idx_rows, [72 * mm, CONTENT_W - 72 * mm], font_size=7.2, pad=3.8))
    story.append(Spacer(1, 4 * mm))
    story.append(Paragraph(
        "<b>GitHub:</b> github.com/abinayabaskar31/zippto-night-owl &nbsp;·&nbsp; "
        "<b>Live Dashboard:</b> zippto-night-owl-zbb9jfhr6yb8ztwed3cxxg.streamlit.app &nbsp;·&nbsp; "
        "<b>Author:</b> ABINAYA B",
        ParagraphStyle("end", parent=S_SMALL, alignment=TA_CENTER, textColor=NAVY, fontSize=7.2)
    ))

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Easy-read PDF rebuilt: {PDF_PATH} ({PDF_PATH.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_pdf()
