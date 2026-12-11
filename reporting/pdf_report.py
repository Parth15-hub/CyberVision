
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def generate_pdf_report(
    data: dict,
    output_path: Path
) -> Path:

    output_path = Path(output_path)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=40,
        bottomMargin=40,
        title="CyberVision Security Assessment",
        author="CyberVision"
    )

    styles = getSampleStyleSheet()

    story = []

    def paragraph(value):

        return Paragraph(
            escape(str(value)),
            styles["BodyText"]
        )

    def heading(value):

        story.append(
            Paragraph(
                escape(value),
                styles["Heading2"]
            )
        )

    def create_table(rows, widths):

        table = Table(
            rows,
            colWidths=widths,
            repeatRows=1
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#0f172a")),

            ("TEXTCOLOR", (0, 0), (-1, 0),
             colors.white),

            ("GRID", (0, 0), (-1, -1),
             0.5, colors.lightgrey),

            ("VALIGN", (0, 0), (-1, -1),
             "TOP"),

            ("BOTTOMPADDING", (0, 0), (-1, -1),
             8),

            ("TOPPADDING", (0, 0), (-1, -1),
             8),

            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#f1f5f9")])

        ]))

        return table

    # Report title

    story.append(
        Paragraph(
            "CyberVision",
            styles["Title"]
        )
    )

    story.append(
        Paragraph(
            "Rules Before Reasoning",
            styles["Heading2"]
        )
    )

    story.append(
        paragraph(
            "Security Evidence Assessment Report"
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        paragraph(
            "Research prototype. Synthetic observations "
            "do not establish live website vulnerabilities. "
            "LLM reviews are advisory. Priority scores "
            "are not official CVSS scores."
        )
    )

    story.append(Spacer(1, 15))

    # Section 1: Assessment information

    heading("1. Assessment Information")

    for key in [
        "run_id",
        "target",
        "mode",
        "dataset_type",
        "generated_at"
    ]:

        label = key.replace("_", " ").title()

        story.append(
            paragraph(
                f"{label}: {data.get(key, 'Not available')}"
            )
        )

    story.append(Spacer(1, 15))

    # Section 2: Executive summary

    heading("2. Executive Summary")

    summary_rows = [
        ["Metric", "Value"]
    ]

    for name, value in data.get(
        "summary", {}
    ).items():

        summary_rows.append([
            paragraph(name),
            paragraph(value)
        ])

    story.append(
        create_table(
            summary_rows,
            [300, 170]
        )
    )

    story.append(Spacer(1, 15))

    # Section 3: Prioritized findings

    heading("3. Prioritized Findings")

    findings = data.get("findings", [])

    findings_rows = [
        ["Finding", "Severity", "Verdict", "Score"]
    ]

    for item in findings:

        findings_rows.append([

            paragraph(
                item.get("title", "Unknown")
            ),

            paragraph(
                item.get("original_severity", "-")
            ),

            paragraph(
                item.get("verdict_status", "-")
            ),

            paragraph(
                item.get("final_score", "-")
            )

        ])

    story.append(
        create_table(
            findings_rows,
            [220, 75, 105, 70]
        )
    )

    story.append(Spacer(1, 15))

    # Section 4: Verification evidence

    heading("4. Verification Evidence")

    for index, item in enumerate(
        findings,
        start=1
    ):

        title = item.get("title", "Unknown")

        story.append(
            Paragraph(
                escape(f"{index}. {title}"),
                styles["Heading3"]
            )
        )

        story.append(
            paragraph(
                item.get(
                    "explanation",
                    "No explanation available."
                )
            )
        )

        story.append(
            paragraph(
                "Decision source: "
                + item.get(
                    "decision_source",
                    "Unknown"
                )
            )
        )

        review = (
            "Required"
            if item.get("requires_manual_review")
            else "Not flagged by prototype"
        )

        story.append(
            paragraph(
                f"Manual review: {review}"
            )
        )

        story.append(Spacer(1, 8))

    # Section 5: Recommendations

    heading("5. Recommendations")

    recommendations = [

        "Independently review confirmed observations.",

        "Retain unresolved findings for manual investigation.",

        "Preserve original evidence and assessment scope.",

        "Repeat authorized verification after remediation.",

        "Do not confuse synthetic results with live discoveries."

    ]

    for recommendation in recommendations:

        story.append(
            paragraph("- " + recommendation)
        )

    story.append(Spacer(1, 20))

    story.append(
        paragraph(
            "Generated by CyberVision Reporting Agent."
        )
    )

    # Generate PDF

    document.build(story)

    return output_path
