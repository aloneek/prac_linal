"""Build the stand-alone PageRank PDF from the team report's Markdown section."""

import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate, Frame, Image, KeepTogether, PageBreak, PageTemplate, Paragraph,
    Preformatted, Spacer, Table, TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents


HERE = Path(__file__).resolve().parent
LAB = HERE.parent


class Report(BaseDocTemplate):
    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name == "ReportHeading":
            title = flowable.getPlainText()
            self.canv.bookmarkPage(title)
            self.canv.addOutlineEntry(title, title)
            self.notify("TOCEntry", (0, title, self.page, title))


def register_fonts():
    mac_fonts = Path("/System/Library/Fonts/Supplemental")
    if mac_fonts.is_dir():
        font_dir = mac_fonts
        files = ("Times New Roman.ttf", "Times New Roman Bold.ttf",
                 "Times New Roman Italic.ttf", "Courier New.ttf")
    else:
        font_dir = Path(os.environ.get("REPORT_FONT_DIR", "/usr/share/fonts/truetype/liberation2"))
        files = ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf",
                 "LiberationSerif-Italic.ttf", "LiberationMono-Regular.ttf")
    for name, file in zip(("Serif", "SerifBold", "SerifItalic", "Mono"), files):
        pdfmetrics.registerFont(TTFont(name, str(font_dir / file)))
    pdfmetrics.registerFontFamily("Serif", normal="Serif", bold="SerifBold", italic="SerifItalic")


def footer(canvas, doc):
    if doc.page > 1:
        canvas.setFont("Serif", 11)
        canvas.drawCentredString(A4[0] / 2, 11 * mm, str(doc.page))


def inline(text):
    return text.replace("<code>", '<font name="Mono" size="11">').replace("</code>", "</font>")


def main():
    register_fonts()
    body = ParagraphStyle("Body", fontName="Serif", fontSize=13, leading=19.5,
                          alignment=TA_JUSTIFY, firstLineIndent=12.5 * mm, spaceAfter=8)
    centered = ParagraphStyle("Center", parent=body, alignment=TA_CENTER, firstLineIndent=0)
    heading = ParagraphStyle("ReportHeading", parent=body, fontName="SerifBold", fontSize=15,
                             leading=19, firstLineIndent=0, spaceBefore=5, spaceAfter=12,
                             keepWithNext=True)
    title = ParagraphStyle("Title", parent=centered, fontName="SerifBold", fontSize=19, leading=26)
    equation = ParagraphStyle("Equation", parent=centered, fontSize=12.5, leading=19, spaceAfter=9)
    caption = ParagraphStyle("Caption", parent=centered, fontSize=12, leading=16, spaceAfter=8)
    right = ParagraphStyle("Right", parent=body, firstLineIndent=0, alignment=TA_RIGHT)
    label = ParagraphStyle("Label", parent=body, firstLineIndent=0, spaceAfter=5, keepWithNext=True)
    table_cell = ParagraphStyle("Cell", parent=centered, fontSize=11, leading=14, spaceAfter=0)
    table_header = ParagraphStyle("CellHeader", parent=table_cell, fontName="SerifBold")
    code = ParagraphStyle("Code", fontName="Mono", fontSize=8.2, leading=11.2)

    doc = Report(
        str(HERE / "task2.pdf"), pagesize=A4,
        leftMargin=30 * mm, rightMargin=15 * mm, topMargin=20 * mm, bottomMargin=20 * mm,
        title="ЛР5. Задание 2. Алгоритм Google PageRank", author="Осипов А. П.",
    )
    doc.addPageTemplates(PageTemplate(
        id="Report", onPage=footer,
        frames=[Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height,
                      leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)],
    ))
    toc = TableOfContents(levelStyles=[ParagraphStyle("TOC", parent=body, firstLineIndent=0)])
    story = [
        Paragraph("Университет ИТМО<br/>Практическая линейная алгебра", centered),
        Spacer(1, 150),
        Paragraph("Лабораторная работа № 5<br/>Спектральная теория графов", title),
        Paragraph("Задание 2. Алгоритм Google PageRank", centered),
        Spacer(1, 120),
        Paragraph("Выполнил студент группы R3243 Осипов А. П.<br/>"
                  "Преподаватель Догадин Е. В.", right),
        Spacer(1, 130),
        Paragraph("Санкт-Петербург, 2026", centered),
        PageBreak(),
        Paragraph("Содержание", title),
        Spacer(1, 20),
        toc,
        PageBreak(),
    ]

    source = (LAB / "draft_task2.md").read_text(encoding="utf-8").strip()
    for block in source.split("\n\n"):
        if block.startswith("# "):
            story.append(Paragraph(block[2:], title))
        elif block.startswith("## "):
            if block.startswith(("## 2.2 ", "## 2.3 ", "## 2.4 ")):
                story.append(PageBreak())
            story.append(Paragraph(block[3:], heading))
        elif block.startswith("!["):
            text, path = re.fullmatch(r"!\[(.+)\]\((.+)\)", block).groups()
            image_path = str(LAB / path)
            width, height = ImageReader(image_path).getSize()
            graphic = Image(image_path, width=285, height=285 * height / width)
            story.append(KeepTogether([
                graphic, Paragraph(f"Рисунок 1 — {text}", caption),
            ]))
        elif block.startswith("|"):
            lines = block.splitlines()
            rows = [
                [Paragraph(inline(cell.strip()), table_header if row == 0 else table_cell)
                 for cell in line.strip("|").split("|")]
                for row, line in enumerate([lines[0], *lines[2:]])
            ]
            table = Table(rows, colWidths=[doc.width / len(rows[0])] * len(rows[0]),
                          repeatRows=1, hAlign="CENTER", spaceAfter=10)
            table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#ededed")),
                ("LINEABOVE", (0, 0), (-1, 0), 0.6, colors.black),
                ("LINEBELOW", (0, 0), (-1, 0), 0.4, colors.black),
                ("LINEBELOW", (0, -1), (-1, -1), 0.6, colors.black),
                ("INNERGRID", (0, 1), (-1, -1), 0.25, colors.HexColor("#d4d4d4")),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]))
            story.append(table)
        elif block.startswith("> "):
            story.append(Paragraph("<br/>".join(inline(line[2:]) for line in block.splitlines()), equation))
        else:
            story.append(Paragraph(inline(block), label if block.startswith("Таблица ") else body))

    listing = (LAB / "code" / "task2.py").read_text(encoding="utf-8").rstrip()
    numbered = "\n".join(f"{number:3}  {line}" for number, line in enumerate(listing.splitlines(), start=1))
    story.extend([
        PageBreak(),
        Paragraph("Приложение А. Программа расчёта PageRank", heading),
        Preformatted(numbered, code),
    ])
    doc.multiBuild(story)
    print(HERE / "task2.pdf")


if __name__ == "__main__":
    main()
