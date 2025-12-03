"""
Professional PDF Resume Generator with LaTeX-style formatting
Optimized for single-page A4 format
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, KeepTogether
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib.colors import HexColor
import re


def generate_professional_pdf(content, output_path):
    """Generate a tightly formatted, single-page A4 PDF resume"""

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=0.45 * inch,
        leftMargin=0.45 * inch,
        topMargin=0.42 * inch,
        bottomMargin=0.42 * inch,
    )

    styles = getSampleStyleSheet()
    story = []

    name_style = ParagraphStyle(
        "Name",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=HexColor("#1a202c"),
        alignment=TA_CENTER,
        fontName="Helvetica-Bold",
        spaceAfter=3,
        leading=19,
    )

    contact_style = ParagraphStyle(
        "Contact",
        parent=styles["BodyText"],
        fontSize=8.2,
        textColor=HexColor("#4a5568"),
        alignment=TA_CENTER,
        leading=9.6,
        spaceAfter=5,
    )

    section_heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=10,
        textColor=HexColor("#2b6cb0"),
        fontName="Helvetica-Bold",
        spaceBefore=5,
        spaceAfter=2,
        leading=11,
    )

    subsection_style = ParagraphStyle(
        "Subsection",
        parent=styles["BodyText"],
        fontSize=9,
        textColor=HexColor("#1a202c"),
        fontName="Helvetica-Bold",
        spaceAfter=1,
        leading=10.5,
    )

    body_style = ParagraphStyle(
        "Body",
        parent=styles["BodyText"],
        fontSize=8.3,
        textColor=HexColor("#2d3748"),
        leading=10,
        spaceAfter=1.6,
    )

    date_location_style = ParagraphStyle(
        "DateLocation",
        parent=styles["BodyText"],
        fontSize=8,
        textColor=HexColor("#718096"),
        fontName="Helvetica-Oblique",
        leading=9.5,
        spaceAfter=1.5,
    )

    bullet_style = ParagraphStyle(
        "Bullet",
        parent=styles["BodyText"],
        fontSize=8.3,
        textColor=HexColor("#2d3748"),
        leading=10.2,
        leftIndent=14,
        bulletIndent=7,
        spaceAfter=1.4,
    )

    sub_bullet_style = ParagraphStyle(
        "SubBullet",
        parent=bullet_style,
        leftIndent=20,
        bulletIndent=11,
        fontSize=7.9,
    )

    def clean_markdown(text: str) -> str:
        text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
        text = re.sub(r"\*(.+?)\*", r"<i>\1</i>", text)
        return re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", text)

    def is_contact_line(text: str) -> bool:
        lowered = text.lower()
        return (
            any(token in lowered for token in ["@", "linkedin", "github", "portfolio", "http", "tel:", "+"])
            or "|" in text
        )

    lines = content.splitlines()
    name_found = False
    contact_info = []
    contact_rendered = False
    section_pattern = re.compile(r"^\*\*(.+?)\*\*$")
    current_section = None
    inline_sections = {
        "SKILLS",
        "TECHNICAL SKILLS",
        "CORE COMPETENCIES",
        "CERTIFICATIONS",
        "CERTIFICATIONS & ADDITIONAL",
        "CERTIFICATIONS AND ADDITIONAL",
        "ACHIEVEMENTS",
        "ACHIEVEMENTS & RESEARCH",
        "ACHIEVEMENTS AND RESEARCH",
        "ADDITIONAL INFORMATION",
        "CREDENTIALS & AWARDS",
        "CREDENTIALS AND AWARDS",
        "AWARDS",
        "RESEARCH",
    }
    inline_items = []

    def flush_inline_items():
        nonlocal inline_items
        if inline_items:
            inline_text = " <font color=\"#a0aec0\">•</font> ".join(inline_items)
            story.append(Paragraph(inline_text, body_style))
            inline_items = []

    i = 0
    while i < len(lines):
        raw_line = lines[i]
        if not raw_line.strip():
            flush_inline_items()
            i += 1
            continue

        stripped = raw_line.lstrip()
        indent_spaces = len(raw_line) - len(stripped)
        line = stripped.rstrip()
        line_clean = clean_markdown(line)

        if not name_found and not line.startswith("##"):
            if not any(token in line.lower() for token in ["@", "linkedin", "github", "http", "tel:", "+"]):
                story.append(Paragraph(clean_markdown(line).upper(), name_style))
                name_found = True
                i += 1
                continue

        if name_found and not contact_rendered:
            if contact_info and is_contact_line(line):
                contact_info.append(line_clean)
                i += 1
                continue
            if not contact_info and is_contact_line(line):
                contact_info.append(line_clean)
                i += 1
                continue
            if contact_info:
                contact_text = " <font color=\"#cbd5e0\">•</font> ".join(contact_info)
                story.append(Paragraph(contact_text, contact_style))
                story.append(
                    HRFlowable(
                        width="100%",
                        thickness=0.7,
                        color=HexColor("#cbd5e0"),
                        spaceBefore=2,
                        spaceAfter=4,
                    )
                )
                contact_info = []
                contact_rendered = True

        section_match = section_pattern.match(line)
        if section_match:
            heading = section_match.group(1).strip().upper()
            flush_inline_items()
            if heading in {"ANALYSIS", "IMPROVED RESUME"}:
                current_section = None
                i += 1
                continue
            current_section = heading
            story.append(Paragraph(heading, section_heading_style))
            story.append(
                HRFlowable(
                    width="100%",
                    thickness=0.4,
                    color=HexColor("#2b6cb0"),
                    spaceBefore=1,
                    spaceAfter=2,
                )
            )
            i += 1
            continue

        bullet_match = re.match(r"^[\-\*•]\s+(.*)", line)
        if bullet_match:
            bullet_text = bullet_match.group(1).strip()
            bullet_clean = clean_markdown(bullet_text)
            if current_section in inline_sections:
                inline_items.append(bullet_clean)
                i += 1
                continue
            flush_inline_items()
            bullet_paragraph = Paragraph(
                f"<font color='#4299e1'>▪</font> {bullet_clean}",
                bullet_style if indent_spaces < 2 else sub_bullet_style,
            )
            story.append(bullet_paragraph)
            i += 1
            continue

        if i + 1 < len(lines):
            next_line = lines[i + 1].strip()
            date_pattern = r"(\d{4}|(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|Present|Current)"
            if re.search(date_pattern, next_line, re.IGNORECASE):
                flush_inline_items()
                job_block = [Paragraph(line_clean, subsection_style)]
                job_block.append(Paragraph(clean_markdown(next_line), date_location_style))
                story.append(KeepTogether(job_block))
                i += 2
                continue

        if not line.startswith("##"):
            flush_inline_items()
            story.append(Paragraph(line_clean, body_style))

        i += 1

    flush_inline_items()

    if contact_info and not contact_rendered:
        contact_text = " <font color=\"#cbd5e0\">•</font> ".join(contact_info)
        story.append(Paragraph(contact_text, contact_style))
        story.append(
            HRFlowable(
                width="100%",
                thickness=0.7,
                color=HexColor("#cbd5e0"),
                spaceBefore=2,
                spaceAfter=4,
            )
        )
        contact_rendered = True

    try:
        doc.build(story)
    except Exception as e:
        raise Exception(f"PDF generation failed: {str(e)}")
