"""Build a downloadable PDF from one saved design-history record."""

from datetime import timezone
from html import escape
from io import BytesIO
import re
import unicodedata

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image as ReportImage,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from roomify_ai.models import SavedDesign


class ReportGenerationError(RuntimeError):
    """A safe message when the PDF report cannot be built."""


def _plain_text(value: object) -> str:
    """Normalize untrusted app text for ReportLab's built-in PDF fonts."""
    text = str(value or "")
    replacements = {
        "\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"',
        "\u2013": "-", "\u2014": "-", "\u2022": "-", "\u00a0": " ",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"\s+", " ", text).strip()


def _paragraph(text: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(_plain_text(text)), style)


def _add_bullet_section(story: list, title: str, values: list, styles: dict) -> None:
    clean_values = [_plain_text(value) for value in values if _plain_text(value)]
    if not clean_values:
        return
    content = [_paragraph(title, styles["section"])]
    content.extend(
        Paragraph(f"- {escape(value)}", styles["body"])
        for value in clean_values
    )
    story.append(KeepTogether(content))
    story.append(Spacer(1, 3 * mm))


def build_design_report_pdf(design: SavedDesign) -> bytes:
    """Return a locally generated PDF containing only data in the saved design."""
    buffer = BytesIO()
    styles_base = getSampleStyleSheet()
    styles = {
        "title": ParagraphStyle(
            "RoomifyTitle", parent=styles_base["Title"], fontName="Helvetica-Bold",
            fontSize=22, leading=27, textColor=colors.HexColor("#183B3B"),
            alignment=TA_LEFT, spaceAfter=4 * mm,
        ),
        "subtitle": ParagraphStyle(
            "RoomifySubtitle", parent=styles_base["Normal"], fontName="Helvetica",
            fontSize=9, leading=13, textColor=colors.HexColor("#52636A"),
            spaceAfter=5 * mm,
        ),
        "section": ParagraphStyle(
            "RoomifySection", parent=styles_base["Heading2"], fontName="Helvetica-Bold",
            fontSize=13, leading=17, textColor=colors.HexColor("#183B3B"),
            spaceBefore=3 * mm, spaceAfter=2 * mm, keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "RoomifyBody", parent=styles_base["BodyText"], fontName="Helvetica",
            fontSize=9, leading=13, textColor=colors.HexColor("#263238"),
            alignment=TA_LEFT, spaceAfter=1.4 * mm,
        ),
        "small": ParagraphStyle(
            "RoomifySmall", parent=styles_base["BodyText"], fontName="Helvetica",
            fontSize=8, leading=11, textColor=colors.HexColor("#52636A"),
        ),
    }

    def draw_footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#D8E0E1"))
        canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#52636A"))
        canvas.drawString(18 * mm, 9 * mm, "Roomify AI - Concept report")
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Page {document.page}")
        canvas.restoreState()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=17 * mm,
        bottomMargin=21 * mm,
        title="Roomify AI - Design report",
        author="Roomify AI",
    )
    story = [
        _paragraph("Roomify AI - Design report", styles["title"]),
        _paragraph("A local summary of one saved design. This is not a construction plan or supplier quotation.", styles["subtitle"]),
    ]

    saved_date = design.created_at
    if saved_date.tzinfo is None:
        saved_date = saved_date.replace(tzinfo=timezone.utc)
    metadata = [
        ["Room / title", _plain_text(design.title)],
        ["Theme", _plain_text(design.theme)],
        ["Budget ceiling", f"{_plain_text(design.currency)} {_plain_text(f'{design.budget:,.0f}')}"] ,
        ["Saved", saved_date.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")],
    ]
    meta_table = Table(
        [[_paragraph(label, styles["small"]), _paragraph(value, styles["body"])] for label, value in metadata],
        colWidths=[42 * mm, 132 * mm],
    )
    meta_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF3F1")),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8E0E1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.extend([meta_table, Spacer(1, 5 * mm)])

    if design.photo_bytes:
        try:
            photo = ReportImage(BytesIO(design.photo_bytes), width=174 * mm, height=104 * mm, kind="proportional")
            photo.hAlign = "CENTER"
            story.extend([photo, Spacer(1, 4 * mm)])
        except (OSError, ValueError, TypeError) as exc:
            raise ReportGenerationError("The saved room photo could not be added to the PDF report.") from exc

    payload = design.payload
    preferences = payload.get("preferences", {})
    notes = _plain_text(preferences.get("room_notes", ""))
    story.append(_paragraph("Room information", styles["section"]))
    story.append(_paragraph(notes or "No room notes were saved.", styles["body"]))
    instructions = _plain_text(preferences.get("prompt", ""))
    if instructions:
        story.append(_paragraph("User design instructions", styles["section"]))
        story.append(_paragraph(instructions, styles["body"]))

    analysis = payload.get("room_analysis") or {}
    if analysis:
        story.append(_paragraph("Saved room observations", styles["section"]))
        story.append(_paragraph(f"Room type: {analysis.get('room_type', 'Not specified')}", styles["body"]))
        _add_bullet_section(story, "Visible objects", analysis.get("visible_objects", []), styles)
        _add_bullet_section(story, "Style observations", analysis.get("style_observations", []), styles)
        _add_bullet_section(story, "Analysis caveats", analysis.get("caveats", []), styles)

    brief = payload.get("design_brief") or {}
    if brief:
        story.append(_paragraph("Local text concept", styles["section"]))
        story.append(_paragraph(brief.get("design_direction", ""), styles["body"]))
        palette = brief.get("palette", [])
        if palette:
            story.append(_paragraph("Palette: " + " | ".join(_plain_text(item) for item in palette), styles["body"]))
        _add_bullet_section(story, "Furniture and storage", brief.get("furniture", []), styles)
        _add_bullet_section(story, "Lighting", brief.get("lighting", []), styles)
        _add_bullet_section(story, "Finishes and decor", brief.get("finishes_and_decor", []), styles)
        if brief.get("budget_note"):
            story.append(_paragraph(brief["budget_note"], styles["body"]))

    recommendations = payload.get("recommendations") or {}
    if recommendations:
        for item in recommendations.get("items", []):
            section_name = _plain_text(item.get("category", "Suggestion"))
            suggestion = _plain_text(item.get("suggestion", ""))
            reason = _plain_text(item.get("reason", ""))
            if suggestion:
                story.append(_paragraph(section_name, styles["section"]))
                story.append(_paragraph(suggestion, styles["body"]))
                if reason:
                    story.append(_paragraph(reason, styles["small"]))

        palette = recommendations.get("palette", [])
        if palette:
            story.append(_paragraph("Color palette", styles["section"]))
            palette_rows = [["Color", "HEX", "Suggested use"]]
            palette_rows.extend([
                [_plain_text(color.get("name", "")), _plain_text(color.get("hex_value", "")), _plain_text(color.get("suggested_use", ""))]
                for color in palette
            ])
            palette_table = Table(palette_rows, colWidths=[38 * mm, 25 * mm, 111 * mm], repeatRows=1)
            palette_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B3B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8E0E1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("LEADING", (0, 0), (-1, -1), 11),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.extend([palette_table, Spacer(1, 3 * mm)])
        _add_bullet_section(story, "Space guidance", recommendations.get("space_guidance", []), styles)

        allocations = recommendations.get("budget_allocations", [])
        if allocations:
            story.append(_paragraph("Illustrative budget allocation", styles["section"]))
            rows = [["Area", "Share", "Example allocation"]]
            for allocation in allocations:
                amount = allocation.get("amount")
                value = f"{design.currency} {amount:,.0f}" if amount is not None else "Not provided"
                rows.append([
                    _plain_text(allocation.get("category", "")),
                    f"{_plain_text(allocation.get('percentage', ''))}%",
                    value,
                ])
            allocation_table = Table(rows, colWidths=[78 * mm, 30 * mm, 66 * mm], repeatRows=1)
            allocation_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B3B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D8E0E1")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.extend([allocation_table, Spacer(1, 3 * mm)])
        _add_bullet_section(story, "Assumptions and limitations", recommendations.get("assumptions", []), styles)

    story.append(Spacer(1, 4 * mm))
    story.append(_paragraph(
        "Limitations: This report summarizes saved prototype data. Measurements, product prices, labor, taxes, "
        "delivery, local availability, and affordability are not independently verified. This is not an architectural "
        "or construction drawing. Roomify AI image generation is disabled.",
        styles["small"],
    ))

    try:
        document.build(story, onFirstPage=draw_footer, onLaterPages=draw_footer)
    except Exception as exc:
        raise ReportGenerationError("The PDF report could not be created from this saved design.") from exc
    return buffer.getvalue()
