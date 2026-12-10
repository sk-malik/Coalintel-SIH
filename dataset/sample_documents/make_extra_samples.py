"""
One-off script that generated the 4 extra sample PDFs in this folder.
Kept here for reference / in case you want to regenerate or add more.
Run from the project root: python -m dataset.sample_documents.make_extra_samples
"""

import os
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER

OUT_DIR = os.path.dirname(__file__)

styles = getSampleStyleSheet()
tag_style = ParagraphStyle('tag', parent=styles['Normal'], textColor='red', alignment=TA_CENTER, fontSize=9)

docs = {
    "sample_production_analysis_report.pdf": (
        "Production Analysis Report",
        [
            "Subsidiary-wide Production Analysis, CMPDI. Reporting Period: FY 2025-26.",
            "Aggregate raw coal production across all opencast and underground mines in the "
            "subsidiary totalled 18.4 million tonnes for the year, against an annual target of "
            "19.2 million tonnes, a shortfall of 4.2 percent attributed to monsoon disruptions "
            "and equipment downtime at two major sites.",
            "Year-on-year comparison shows production increased by 6.8 percent over the previous "
            "fiscal year, driven primarily by ramp-up at newly developed opencast blocks.",
            "The highest-producing site for the period was Gevra Opencast Project, followed by "
            "Kusmunda OCP and Dipka Mine. Underground mines collectively contributed 8 percent "
            "of total output.",
            "Analysis indicates that overburden-to-coal ratio efficiency improved across the "
            "portfolio, and dispatch-to-production alignment remained within acceptable variance "
            "throughout the year.",
        ],
    ),
    "sample_safety_compliance_report.pdf": (
        "Safety Compliance Report",
        [
            "Subsidiary-wide Safety Compliance Report, CMPDI. Reporting Period: FY 2025-26.",
            "Across all monitored sites, overall PPE compliance averaged 93 percent, with three "
            "sites falling below the 90 percent threshold and flagged for corrective audits.",
            "A total of 4 reportable incidents were recorded subsidiary-wide during the year, all "
            "classified as minor with no fatalities, compared to 7 incidents in the prior year.",
            "Mock evacuation drills were conducted quarterly at all underground sites, with average "
            "evacuation times improving across the portfolio.",
            "Methane monitoring compliance remained at 100 percent across all gassy mines, and all "
            "statutory safety inspections mandated by the Directorate General of Mines Safety were "
            "completed on schedule.",
            "Recommendations for the coming year include upgrading refuge chamber capacity at two "
            "underground sites and renewing fire safety certification subsidiary-wide.",
        ],
    ),
    "sample_environmental_summary_report.pdf": (
        "Environmental Summary Report",
        [
            "Subsidiary-wide Environmental Summary Report, CMPDI. Reporting Period: FY 2025-26.",
            "Ambient air quality across monitored sites averaged within CPCB prescribed limits for "
            "industrial areas, with PM10 levels trending downward compared to the previous year "
            "due to expanded water-sprinkling measures on haul roads.",
            "Cumulative afforestation across all reclaimed overburden dumps in the subsidiary "
            "reached 1,240 hectares this year, part of the ongoing progressive mine closure and "
            "land reclamation plan.",
            "Mine water discharge treatment plants across all sites processed a combined total "
            "meeting prescribed effluent standards, with no violations recorded during statutory "
            "inspections.",
            "Noise level monitoring near residential clusters adjacent to mining areas remained "
            "within daytime and nighttime limits at all but one site, which has since implemented "
            "additional noise barriers.",
        ],
    ),
    "sample_general_mining_report.pdf": (
        "General Mining Report",
        [
            "General Subsidiary Overview Report, CMPDI / CIL. Reporting Period: FY 2025-26.",
            "This report provides a consolidated overview of subsidiary operations across "
            "production, safety, environmental compliance, and ongoing development projects "
            "for the reporting period.",
            "A total of 14 mines and projects were active during the year, comprising 9 opencast "
            "and 5 underground operations, employing approximately 12,400 personnel across all "
            "sites.",
            "Capital expenditure utilisation across ongoing development and expansion projects "
            "stood at 71 percent of the sanctioned annual budget, broadly in line with physical "
            "progress achieved.",
            "Administrative updates during the period included revised shift schedules at select "
            "sites and the rollout of a new digital document management initiative across "
            "subsidiary offices.",
            "Overall, the subsidiary's performance during the period is assessed as satisfactory "
            "against targeted production, safety, and environmental compliance benchmarks.",
        ],
    ),
}

for fname, (title, paragraphs) in docs.items():
    path = os.path.join(OUT_DIR, fname)
    doc = SimpleDocTemplate(path, pagesize=letter, topMargin=54, bottomMargin=54)
    story = [
        Paragraph("SYNTHETIC SAMPLE DOCUMENT — FOR TESTING ONLY", tag_style),
        Spacer(1, 10),
        Paragraph(title, styles['Title']),
        Spacer(1, 14),
    ]
    for p in paragraphs:
        story.append(Paragraph(p, styles['Normal']))
        story.append(Spacer(1, 10))
    doc.build(story)
    print(f"Wrote {path}")
