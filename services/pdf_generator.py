import io
from datetime import datetime
from typing import Any, Dict

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


NAVY = colors.HexColor("#0F4C81")
ROYAL = colors.HexColor("#1D6FD6")
SKY_BG = colors.HexColor("#EFF6FF")
SLATE = colors.HexColor("#1E293B")
MUTED = colors.HexColor("#64748B")
BORDER = colors.HexColor("#CBD5E1")
DANGER_TEXT = colors.HexColor("#B91C1C")
WARN_TEXT = colors.HexColor("#B45309")
SUCCESS_TEXT = colors.HexColor("#15803D")


def _build_workload_chart(analysis: Dict[str, Any]) -> Drawing:
    """Create a ReportLab bar chart comparing Received, Completed, and Pending counts."""
    charts = analysis["charts"]
    labels = charts["labels"]
    received = charts["received"]
    completed = charts["completed"]
    pending = charts["pending"]

    drawing = Drawing(480, 210)
    title = String(
        10,
        192,
        "Department Workload Comparison (Received vs. Completed vs. Pending)",
        fontName="Helvetica-Bold",
        fontSize=10,
        fillColor=NAVY,
    )
    drawing.add(title)

    chart = VerticalBarChart()
    chart.x = 45
    chart.y = 40
    chart.height = 130
    chart.width = 415
    chart.data = [received, completed, pending]
    chart.categoryAxis.categoryNames = [str(lbl)[:14] for lbl in labels]
    chart.categoryAxis.labels.boxAnchor = "n"
    chart.categoryAxis.labels.fontSize = 8
    chart.categoryAxis.labels.fillColor = SLATE

    max_val = max(received) if received else 100
    chart.valueAxis.valueMin = 0
    chart.valueAxis.valueMax = int(max_val * 1.15) + 10
    chart.valueAxis.labels.fontSize = 8
    chart.valueAxis.labels.fillColor = MUTED

    chart.bars[0].fillColor = ROYAL
    chart.bars[1].fillColor = colors.HexColor("#16A34A")
    chart.bars[2].fillColor = colors.HexColor("#DC2626")
    chart.barSpacing = 2
    chart.groupSpacing = 12

    legend = Legend()
    legend.x = 120
    legend.y = 14
    legend.fontName = "Helvetica"
    legend.fontSize = 8
    legend.alignment = "right"
    legend.columnMaximum = 1
    legend.colorNamePairs = [
        (ROYAL, "Received"),
        (colors.HexColor("#16A34A"), "Completed"),
        (colors.HexColor("#DC2626"), "Pending"),
    ]

    drawing.add(chart)
    drawing.add(legend)
    return drawing


def generate_pdf_report(report_data: Dict[str, Any]) -> io.BytesIO:
    """
    Generate a clean, printable government workload PDF report in memory.
    Accepts a report record dict containing title, dataset_name, created_at,
    ai_engine, narrative, and metrics (full analysis output).
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=report_data.get("title", "Public Service Workload Narrative Report"),
    )

    styles = getSampleStyleSheet()
    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=9.5,
        leading=14,
        textColor=SLATE,
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        "ReportBullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "MetaText",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        textColor=MUTED,
    )

    analysis = report_data["metrics"]
    narrative = report_data["narrative"]
    summary = analysis["summary"]
    departments = analysis["departments"]

    elements = []

    # Title Banner
    banner_data = [
        [
            Paragraph(
                f"<b><font color='#FFFFFF' size='14'>{report_data.get('title', 'Public Service Workload Report')}</font></b><br/>"
                "<font color='#DBEAFE' size='9'>Public Service Workload Narrative Assistant • Official Analytics Summary</font>",
                styles["Normal"],
            )
        ]
    ]
    banner = Table(banner_data, colWidths=[7.05 * inch])
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
            ]
        )
    )
    elements.append(banner)
    elements.append(Spacer(1, 8))

    # Metadata bar
    created_at = report_data.get("created_at") or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    dataset_name = report_data.get("dataset_name", "Active Dataset")
    ai_engine = narrative.get("engine_used") or report_data.get("ai_engine", "Verified Local NLG")
    elements.append(
        Paragraph(
            f"<b>Dataset:</b> {dataset_name} &nbsp;|&nbsp; "
            f"<b>Generated:</b> {created_at} &nbsp;|&nbsp; "
            f"<b>AI Engine:</b> {ai_engine}",
            meta_style,
        )
    )
    elements.append(Spacer(1, 10))

    # KPI Summary Grid
    kpi_rows = [
        ["TOTAL RECEIVED", "COMPLETED", "PENDING BACKLOG", "COMPLETION RATE", "AVG DAYS"],
        [
            f"{summary['total_received']:,}",
            f"{summary['total_completed']:,}",
            f"{summary['total_pending']:,}",
            f"{summary['completion_rate']:.2f}%",
            f"{summary['avg_processing_days']:.2f} d",
        ],
    ]
    kpi_table = Table(kpi_rows, colWidths=[1.41 * inch] * 5)
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), SKY_BG),
                ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 7.5),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 13),
                ("TEXTCOLOR", (0, 1), (-1, 1), SLATE),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.6, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 10))

    # Executive Narrative Summary
    elements.append(Paragraph("1. Executive AI Narrative Summary", heading_style))
    elements.append(Paragraph(narrative.get("executive_summary", ""), body_style))

    if narrative.get("ai_enhancement"):
        elements.append(
            Paragraph(
                f"<b>AI Model Perspective:</b> {narrative['ai_enhancement']}",
                body_style,
            )
        )

    # Department Table
    elements.append(Paragraph("2. Department-Wise Workload & Status Breakdown", heading_style))
    table_data = [
        [
            "Department",
            "Received",
            "Completed",
            "Pending",
            "Comp. Rate",
            "Avg Days",
            "Pressure",
            "Status",
        ]
    ]
    for d in departments:
        table_data.append(
            [
                d["department"],
                f"{d['received']:,}",
                f"{d['completed']:,}",
                f"{d['pending']:,}",
                f"{d['completion_rate']:.2f}%",
                f"{d['processing_days']:.1f}",
                f"{d['pressure_score']:.1f}",
                d["status"],
            ]
        )

    dept_table = Table(
        table_data,
        colWidths=[
            1.45 * inch,
            0.78 * inch,
            0.82 * inch,
            0.75 * inch,
            0.85 * inch,
            0.72 * inch,
            0.75 * inch,
            0.93 * inch,
        ],
    )
    table_style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 8.5),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 1), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("ALIGN", (-1, 0), (-1, -1), "CENTER"),
        ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SKY_BG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    for idx, d in enumerate(departments, start=1):
        status_color = SUCCESS_TEXT
        if d["status"] == "Overloaded":
            status_color = DANGER_TEXT
        elif d["status"] == "Moderate":
            status_color = WARN_TEXT
        table_style_cmds.append(("TEXTCOLOR", (-1, idx), (-1, idx), status_color))
        table_style_cmds.append(("FONTNAME", (-1, idx), (-1, idx), "Helvetica-Bold"))

    dept_table.setStyle(TableStyle(table_style_cmds))
    elements.append(dept_table)
    elements.append(Spacer(1, 12))

    # Embedded Bar Chart
    elements.append(_build_workload_chart(analysis))
    elements.append(Spacer(1, 8))

    # Bottlenecks & Pending Highlights
    elements.append(Paragraph("3. Identified Workload Problems & Pending Highlights", heading_style))
    for item in narrative.get("workload_problems", []):
        elements.append(Paragraph(f"&bull; {item}", bullet_style))
    for item in narrative.get("pending_highlights", []):
        elements.append(Paragraph(f"&bull; {item}", bullet_style))

    # Recommendations
    elements.append(Paragraph("4. Data-Driven Recommendations", heading_style))
    for item in narrative.get("recommendations", []):
        elements.append(Paragraph(f"&bull; {item}", bullet_style))

    elements.append(Spacer(1, 12))
    elements.append(
        Paragraph(
            "Report generated by Public Service Workload Narrative Assistant using verified Pandas & NumPy analytics.",
            meta_style,
        )
    )

    doc.build(elements)
    buffer.seek(0)
    return buffer
