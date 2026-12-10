"""
Builds downloadable PDF and DOCX reports from a report_data dict assembled
by backend/routers.py (from a document, a mine's trend, or a comparison
selection).

report_data shape:
    {
        "report_type": "Production Analysis Report",
        "mine": "Bina Coal Mine",
        "period": {"from": 2020, "to": 2025},
        "summary": "free text",
        "trend": [{"year": 2020, "production": 3.21}, ...],
        "insights": ["...", "..."],
        "sources": [{"filename": "...", "page": "..."}, ...],
        "generated_at": "23 Nov 2025",   # optional, defaults to now
    }

`sections` controls which parts are included, mirroring the report screen's
checkboxes: {"summary": bool, "tables": bool, "insights": bool, "sources": bool}
"""

import io
from datetime import datetime, timezone

from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, ListFlowable, ListItem
)

from docx import Document as DocxDocument
from docx.enum.text import WD_ALIGN_PARAGRAPH

DEFAULT_SECTIONS = {"summary": True, "tables": True, "insights": True, "sources": True}


def _title(report_data: dict) -> str:
    parts = [report_data.get("report_type", "Mining Report")]
    if report_data.get("mine"):
        parts.append(f"- {report_data['mine']}")
    return " ".join(parts)


def _generated_at(report_data: dict) -> str:
    return report_data.get("generated_at") or datetime.now(timezone.utc).strftime("%d %b %Y")


def generate_pdf_report(report_data: dict, sections: dict = None) -> bytes:
    sections = sections or DEFAULT_SECTIONS
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=50, bottomMargin=50)
    styles = getSampleStyleSheet()
    story = [Paragraph(_title(report_data), styles["Title"])]

    period = report_data.get("period")
    if period:
        story.append(Paragraph(f"Period: {period.get('from')} - {period.get('to')}", styles["Normal"]))
    story.append(Spacer(1, 14))

    if sections.get("summary") and report_data.get("summary"):
        story.append(Paragraph("Summary", styles["Heading2"]))
        story.append(Paragraph(report_data["summary"], styles["Normal"]))
        story.append(Spacer(1, 12))

    if sections.get("tables") and report_data.get("trend"):
        story.append(Paragraph("Production Trend", styles["Heading2"]))
        table_data = [["Year", "Production (tonnes)"]] + [
            [str(p["year"]), f"{p['production']:,.2f}"] for p in report_data["trend"]
        ]
        table = Table(table_data, hAlign="LEFT")
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
        ]))
        story.append(table)
        story.append(Spacer(1, 12))

    if sections.get("insights") and report_data.get("insights"):
        story.append(Paragraph("AI Insights", styles["Heading2"]))
        items = [ListItem(Paragraph(i, styles["Normal"])) for i in report_data["insights"]]
        story.append(ListFlowable(items, bulletType="bullet"))
        story.append(Spacer(1, 12))

    if sections.get("sources") and report_data.get("sources"):
        story.append(Paragraph("Source References", styles["Heading2"]))
        for s in report_data["sources"]:
            story.append(Paragraph(f"- {s['filename']} ({s.get('page', 'N/A')})", styles["Normal"]))
        story.append(Spacer(1, 12))

    footer_style = ParagraphStyle("footer", parent=styles["Normal"], textColor=colors.grey, fontSize=8)
    story.append(Spacer(1, 16))
    story.append(Paragraph(f"Prepared by CoalIntel AI &middot; Generated on {_generated_at(report_data)}", footer_style))

    doc.build(story)
    return buffer.getvalue()


def generate_docx_report(report_data: dict, sections: dict = None) -> bytes:
    sections = sections or DEFAULT_SECTIONS
    document = DocxDocument()

    document.add_heading(_title(report_data), level=0)
    period = report_data.get("period")
    if period:
        document.add_paragraph(f"Period: {period.get('from')} - {period.get('to')}")

    if sections.get("summary") and report_data.get("summary"):
        document.add_heading("Summary", level=1)
        document.add_paragraph(report_data["summary"])

    if sections.get("tables") and report_data.get("trend"):
        document.add_heading("Production Trend", level=1)
        table = document.add_table(rows=1, cols=2)
        table.style = "Light Grid Accent 1"
        hdr = table.rows[0].cells
        hdr[0].text, hdr[1].text = "Year", "Production (tonnes)"
        for p in report_data["trend"]:
            row = table.add_row().cells
            row[0].text = str(p["year"])
            row[1].text = f"{p['production']:,.2f}"

    if sections.get("insights") and report_data.get("insights"):
        document.add_heading("AI Insights", level=1)
        for i in report_data["insights"]:
            document.add_paragraph(i, style="List Bullet")

    if sections.get("sources") and report_data.get("sources"):
        document.add_heading("Source References", level=1)
        for s in report_data["sources"]:
            document.add_paragraph(f"{s['filename']} ({s.get('page', 'N/A')})", style="List Bullet")

    footer = document.add_paragraph(f"Prepared by CoalIntel AI - Generated on {_generated_at(report_data)}")
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()
