"""Bounded in-memory PDF, Word and machine-readable report exports."""

import csv
import json
from datetime import UTC
from html import escape
from io import BytesIO, StringIO

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image as PDFImage,
)
from reportlab.platypus import (
    LongTable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

from quantumshield.demo import compute_slot
from quantumshield.readiness import spreadsheet_text
from quantumshield.reporting import EDUCATIONAL, Cell, Chart, Report, ReportType, Table, report_data

NAVY = "142538"
TEAL = "0E766C"
CHARCOAL = "263749"
PALE = "EAF4F3"
MAX_EXPORT_BYTES = 2 * 1024 * 1024
FORMATS = {
    "PDF": ("pdf", "application/pdf"),
    "Word": ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    "CSV": ("csv", "text/csv"),
    "JSON": ("json", "application/json"),
}
PAGE_WIDTH = 504
PDF_FONT = "QuantumShieldSans"
PDF_BOLD = "QuantumShieldSansBold"
pdfmetrics.registerFont(TTFont(PDF_FONT, "Vera.ttf"))
pdfmetrics.registerFont(TTFont(PDF_BOLD, "VeraBd.ttf"))


class ReportSizeError(ValueError):
    """The rendered file is above the allowed download size."""


class _BoundedBuffer(BytesIO):
    def write(self, data):
        if self.tell() + len(data) > MAX_EXPORT_BYTES:
            raise ReportSizeError("The report is too large. Select fewer sections and try again.")
        return super().write(data)


def _png(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return buffer.getvalue()


def _logo() -> bytes:
    """Render the same shield-and-circuit mark used in the app."""
    scale = 4
    image = Image.new("RGBA", (64 * scale, 64 * scale))
    pen = ImageDraw.Draw(image)
    pen.rounded_rectangle((8, 8, 248, 248), 56, "#132837", "#2c5360", 8)
    shield = [
        (32, 11),
        (50, 18),
        (50, 31),
        (48, 39),
        (42, 47),
        (32, 53),
        (22, 47),
        (16, 39),
        (14, 31),
        (14, 18),
        (32, 11),
    ]
    pen.line([(x * scale, y * scale) for x, y in shield], "#62ead5", 10, joint="curve")
    pen.line([(96, 140), (128, 96), (160, 140), (96, 140)], "#62ead5", 8)
    for x, y, color in ((32, 24, "#f1fafb"), (24, 35, "#62ead5"), (40, 35, "#62ead5")):
        pen.ellipse((4 * x - 12, 4 * y - 12, 4 * x + 12, 4 * y + 12), fill=color)
    return _png(image)


def _chart_image(chart: Chart) -> tuple[bytes, float]:
    """Draw a bounded, labeled bar chart without a shared plotting backend."""
    width, row_height = 1008, 45
    bars = chart.bars[:8]
    height = 38 + row_height * len(bars)
    image = Image.new("RGB", (width, height), "#F4F8FA")
    pen = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=23)
    max_value = max((value for _, value in bars), default=0) or 1
    for row, (label, value) in enumerate(bars):
        y = 20 + row * row_height
        label = label if len(label) <= 43 else label[:40] + "..."
        pen.text((18, y), label, "#" + CHARCOAL, font)
        end = 535 + round(320 * value / max_value)
        if end > 535:
            pen.rounded_rectangle((535, y + 3, end, y + 24), 4, "#" + TEAL)
        pen.text((872, y), f"{value:g}", "#" + CHARCOAL, font)
    return _png(image), height / 2


def _display(value: Cell) -> str:
    return "" if value is None else str(value)


def _timestamp(report: Report) -> str:
    return report.generated_at.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")


def _metadata(report: Report) -> tuple[str, ...]:
    return (
        *(("Prepared for " + report.organization,) if report.organization else ()),
        "Generated " + _timestamp(report),
        f"{report.source} | {report.horizon}-year planning scenario",
        *(("Assessment filters " + report.scope,) if report.scope else ()),
        EDUCATIONAL,
    )


def _truncation(table: Table) -> str:
    return (
        f"Showing {table.document_limit} of {len(table.rows)} rows. "
        "Use CSV or JSON for the full table."
    )


def _pdf_paragraph(value: Cell, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape(_display(value)), style)


def _pdf_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()["Normal"]
    styles = {
        name: ParagraphStyle(
            name,
            parent=base,
            fontName=font,
            fontSize=size,
            leading=leading,
            textColor=colors.HexColor("#" + color),
        )
        for name, font, size, leading, color in (
            ("title", PDF_BOLD, 30, 34, NAVY),
            ("heading", PDF_BOLD, 16, 20, NAVY),
            ("caption", PDF_BOLD, 10, 13, TEAL),
            ("body", PDF_FONT, 10, 14, CHARCOAL),
            ("small", PDF_FONT, 8, 11, CHARCOAL),
            ("cell", PDF_FONT, 8, 11, CHARCOAL),
            ("number", PDF_FONT, 8, 11, CHARCOAL),
            ("header", PDF_BOLD, 8, 11, "FFFFFF"),
        )
    }
    for key in ("title", "heading", "caption", "body", "small"):
        styles[key].spaceAfter = 7
    for key in ("heading", "caption"):
        styles[key].keepWithNext = True
        styles[key].spaceBefore = 7
    styles["number"].alignment = TA_RIGHT
    return styles


def _columns(headers: tuple[str, ...]) -> list[float]:
    weights = [
        2
        if key in {"Recommended upgrade or action", "Business justification"}
        else 1.35
        if key
        in {
            "Asset",
            "Owner",
            "Algorithm / use",
            "Harvest indicator",
            "Operation",
            "Public artifact",
            "Recommended next step",
            "Measure",
        }
        else 1
        for key in headers
    ]
    return [PAGE_WIDTH * w / sum(weights) for w in weights]


def _draw_pdf_table(table: Table, styles: dict[str, ParagraphStyle]) -> list:
    body = [[_pdf_paragraph(label, styles["header"]) for label in table.headers]]
    body.extend(
        [
            _pdf_paragraph(v, styles["number" if isinstance(v, (int, float)) else "cell"])
            for v in row
        ]
        for row in table.rows[: table.document_limit]
    )
    header_row = 0
    commands = []
    if table.caption:
        caption = _pdf_paragraph(table.caption, styles["caption"])
        body.insert(0, [caption, *[""] * (len(table.headers) - 1)])
        commands.append(("SPAN", (0, 0), (-1, 0)))
        header_row = 1
    widget = LongTable(body, colWidths=_columns(table.headers), repeatRows=header_row + 1)
    widget.setStyle(
        TableStyle(
            [
                *commands,
                ("BACKGROUND", (0, header_row), (-1, header_row), colors.HexColor("#" + NAVY)),
                (
                    "ROWBACKGROUNDS",
                    (0, header_row + 1),
                    (-1, -1),
                    [colors.white, colors.HexColor("#" + PALE)],
                ),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.HexColor("#B4CBCB")),
            ]
        )
    )
    result = [widget, Spacer(1, 6)]
    if len(table.rows) > table.document_limit:
        result.append(_pdf_paragraph(_truncation(table), styles["small"]))
    return result


def _pdf_contents(report: Report, styles: dict[str, ParagraphStyle]) -> list:
    flow = [_pdf_paragraph("Contents", styles["heading"])]
    for index, section in enumerate(report.sections, 1):
        flow.append(
            Paragraph(
                f'<link href="#section{index}" color="#{TEAL}">{index}. '
                f"{escape(section.title)}</link>",
                styles["body"],
            )
        )
    return flow


def _pdf(report: Report) -> bytes:
    destination = _BoundedBuffer()
    logo = _logo()
    doc = SimpleDocTemplate(
        destination,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=60,
        bottomMargin=52,
        title=report.title,
        author="QuantumShield",
    )
    styles = _pdf_styles()
    comprehensive = report.kind == ReportType.COMPREHENSIVE
    flow = [
        Spacer(1, 103 if comprehensive else 10),
        PDFImage(BytesIO(logo), width=58, height=58, hAlign="LEFT"),
        Spacer(1, 16),
        _pdf_paragraph("QUANTUMSHIELD  /  SECURITY LAB", styles["caption"]),
        _pdf_paragraph(report.title, styles["title"]),
    ]
    flow.extend(_pdf_paragraph(line, styles["body"]) for line in _metadata(report))
    if comprehensive:
        flow.append(PageBreak())
        flow.extend(_pdf_contents(report, styles))
        flow.append(Spacer(1, 12))
    for index, section in enumerate(report.sections, 1):
        flow.append(
            Paragraph(f'<a name="section{index}"/>{escape(section.title)}', styles["heading"])
        )
        flow.extend(_pdf_paragraph(line, styles["body"]) for line in section.paragraphs)
        if section.chart and section.chart.bars:
            png, height = _chart_image(section.chart)
            flow.append(
                _pdf_paragraph(f"{section.chart.title} ({section.chart.unit})", styles["caption"])
            )
            flow.extend((PDFImage(BytesIO(png), width=PAGE_WIDTH, height=height), Spacer(1, 7)))
        for table in section.tables:
            flow.extend(_draw_pdf_table(table, styles))

    def decorate(canvas, _document):
        canvas.saveState()
        canvas.drawImage(ImageReader(BytesIO(logo)), 54, 753, 15, 15, mask="auto")
        canvas.setFont(PDF_BOLD, 9)
        canvas.setFillColor(colors.HexColor("#" + NAVY))
        canvas.drawString(75, 757, "QuantumShield  /  Security Lab")
        canvas.setStrokeColor(colors.HexColor("#" + TEAL))
        canvas.line(54, 746, 558, 746)
        canvas.line(54, 41, 558, 41)
        canvas.setFont(PDF_FONT, 8)
        canvas.drawString(54, 27, f"{report.source} | Educational assessment")
        canvas.drawRightString(558, 27, f"Page {canvas.getPageNumber()}")
        canvas.restoreState()

    doc.build(flow, onFirstPage=decorate, onLaterPages=decorate)
    return destination.getvalue()


def _element(tag: str, **attributes):
    element = OxmlElement(f"w:{tag}")
    for key, value in attributes.items():
        element.set(qn(f"w:{key}"), str(value))
    return element


def _word_table(doc, table: Table) -> None:
    if table.caption:
        doc.add_paragraph(table.caption, "Caption")
    widget = doc.add_table(rows=1, cols=len(table.headers))
    widget.autofit = False
    widths = [Pt(w) for w in _columns(table.headers)]
    for column, width in zip(widget.columns, widths, strict=True):
        column.width = width
    widget.rows[0]._tr.get_or_add_trPr().append(_element("tblHeader"))
    data = (table.headers, *table.rows[: table.document_limit])
    for index, row in enumerate(data):
        target = widget.rows[0] if index == 0 else widget.add_row()
        target._tr.get_or_add_trPr().append(_element("cantSplit"))
        for cell, value, width in zip(target.cells, row, widths, strict=True):
            cell.width = width
            if index == 0 or index % 2 == 0:
                cell._tc.get_or_add_tcPr().append(
                    _element("shd", fill=NAVY if index == 0 else PALE)
                )
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(4)
            paragraph.paragraph_format.space_before = Pt(3)
            if isinstance(value, (float, int)):
                paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            if index == 0:
                paragraph.paragraph_format.keep_with_next = True
            run = paragraph.add_run(_display(value))
            run.font.size = Pt(9)
            run.bold = index == 0
            if index == 0:
                run.font.color.rgb = RGBColor.from_string("FFFFFF")
    if len(table.rows) > table.document_limit:
        doc.add_paragraph(_truncation(table), "Caption")


def _word_contents(doc, report: Report) -> None:
    doc.add_heading("Contents", level=1)
    for index, section in enumerate(report.sections, 1):
        paragraph = doc.add_paragraph()
        link = _element("hyperlink", anchor=f"section{index}")
        run = _element("r")
        properties = _element("rPr")
        properties.append(_element("color", val=TEAL))
        run.append(properties)
        phrase = _element("t")
        phrase.text = f"{index}. {section.title}"
        run.append(phrase)
        link.append(run)
        paragraph._p.append(link)


def _word(report: Report) -> bytes:
    doc = Document()
    doc.core_properties.title = report.title
    doc.core_properties.author = "QuantumShield"
    doc.core_properties.last_modified_by = "QuantumShield"
    doc.core_properties.created = report.generated_at
    doc.core_properties.modified = report.generated_at
    for name, size, color in (
        ("Normal", 11, CHARCOAL),
        ("Title", 30, NAVY),
        ("Heading 1", 17, NAVY),
        ("Caption", 9, TEAL),
        ("Header", 9, NAVY),
        ("Footer", 9, NAVY),
    ):
        style = doc.styles[name]
        style.font.name = "Calibri"
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        for font in style.element.xpath("./w:rPr/w:rFonts"):
            for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                font.attrib.pop(qn(f"w:{attr}"), None)
    doc.styles["Normal"].paragraph_format.space_after = Pt(7)
    doc.styles["Caption"].paragraph_format.keep_with_next = True
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    section = doc.sections[0]
    section.page_width, section.page_height = Inches(8.5), Inches(11)
    section.left_margin = section.right_margin = Inches(0.75)
    section.top_margin, section.bottom_margin = Inches(0.82), Inches(0.72)
    section.header_distance, section.footer_distance = Inches(0.35), Inches(0.3)
    header = section.header.paragraphs[0]
    logo = _logo()
    header.add_run().add_picture(BytesIO(logo), width=Inches(0.23))
    header.add_run("   QuantumShield / Security Lab").bold = True
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run(report.source + " / Educational assessment / Page ")
    page = _element("fldSimple", instr="PAGE")
    run = _element("r")
    number = _element("t")
    number.text = "1"
    run.append(number)
    page.append(run)
    footer._p.append(page)
    mark = doc.add_paragraph()
    if report.kind == ReportType.COMPREHENSIVE:
        mark.paragraph_format.space_before = Pt(104)
    mark.add_run().add_picture(BytesIO(logo), width=Inches(0.8))
    doc.add_paragraph("QUANTUMSHIELD / SECURITY LAB", "Caption")
    doc.add_paragraph(report.title, "Title")
    for line in _metadata(report):
        doc.add_paragraph(line.replace(" | ", " / "))
    if report.kind == ReportType.COMPREHENSIVE:
        doc.add_page_break()
        _word_contents(doc, report)
    for index, part in enumerate(report.sections, 1):
        heading = doc.add_heading(part.title, level=1)
        heading._p.insert(1, _element("bookmarkStart", id=index, name=f"section{index}"))
        heading._p.append(_element("bookmarkEnd", id=index))
        for line in part.paragraphs:
            doc.add_paragraph(line)
        if part.chart and part.chart.bars:
            png, _ = _chart_image(part.chart)
            doc.add_paragraph(f"{part.chart.title} ({part.chart.unit})", "Caption")
            doc.add_picture(BytesIO(png), width=Pt(PAGE_WIDTH))
        for table in part.tables:
            _word_table(doc, table)
    destination = _BoundedBuffer()
    doc.save(destination)
    return destination.getvalue()


def _spreadsheet_row(cells):
    return [spreadsheet_text(value) if isinstance(value, str) else value for value in cells]


def _csv(report: Report) -> bytes:
    """Use a rectangular long format so a report can contain several table schemas."""
    destination = StringIO(newline="")
    writer = csv.writer(destination)
    writer.writerow(("section", "table", "row", "field", "value"))

    def row(*cells: Cell) -> None:
        writer.writerow(_spreadsheet_row(cells))

    for key, value in (
        ("Report type", report.kind.value),
        ("Title", report.title),
        ("Organization", report.organization),
        ("Generated", _timestamp(report)),
        ("Source", report.source),
        ("Horizon (years)", report.horizon),
        ("Scope", report.scope),
        ("Use", EDUCATIONAL),
    ):
        row("Report details", "", 0, key, value)
    for section in report.sections:
        for index, paragraph in enumerate(section.paragraphs, 1):
            row(section.title, "", index, "Narrative", paragraph)
        for table_index, table in enumerate(section.tables, 1):
            label = table.caption or f"Table {table_index}"
            for index, values in enumerate(table.rows, 1):
                for heading, value in zip(table.headers, values, strict=True):
                    row(section.title, label, index, heading, value)
    return destination.getvalue().encode("utf-8-sig")


def render_raw_table(table: Table, format_name: str, metadata: dict[str, Cell]) -> bytes:
    """Export a dashboard dataset while preserving the flat CSV columns."""
    if format_name == "CSV":
        destination = StringIO(newline="")
        writer = csv.writer(destination)
        writer.writerow(table.headers)
        writer.writerows(_spreadsheet_row(row) for row in table.rows)
        data = destination.getvalue().encode("utf-8-sig")
    elif format_name == "JSON":
        payload = {
            **metadata,
            "rows": [dict(zip(table.headers, row, strict=True)) for row in table.rows],
        }
        data = json.dumps(payload, ensure_ascii=False, allow_nan=False, indent=2).encode()
    else:
        raise ValueError("Choose CSV or JSON for raw data.")
    return _check_size(data)


def _check_size(data: bytes) -> bytes:
    if len(data) > MAX_EXPORT_BYTES:
        raise ReportSizeError("The export is too large. Narrow the scope and try again.")
    return data


def render_report(report: Report, format_name: str) -> bytes:
    try:
        render = {
            "PDF": _pdf,
            "Word": _word,
            "CSV": _csv,
            "JSON": lambda item: json.dumps(
                report_data(item), ensure_ascii=False, indent=2, allow_nan=False
            ).encode(),
        }[format_name]
    except KeyError as error:
        raise ValueError("Choose a supported export format.") from error
    with compute_slot():
        data = render(report)
    return _check_size(data)
