from dataclasses import dataclass
from io import BytesIO
from xml.sax.saxutils import escape
from zipfile import ZipFile

import pymupdf
from docx import Document
from docx.oxml.ns import qn
from openpyxl import Workbook, load_workbook
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

KINDS = {"pdf", "docx", "xlsx"}
COLUMN_LABELS = {
    "nome": "NOME", "cognome": "COGNOME", "nominativo": "PERSONA",
    "nome e cognome": "PERSONA", "cognome e nome": "COGNOME_NOME",
    "indirizzo": "INDIRIZZO", "residenza": "INDIRIZZO",
    "data di nascita": "DATA", "luogo di nascita": "LUOGO",
    "codice fiscale": "CF", "cf": "CF", "p. iva": "PIVA", "partita iva": "PIVA",
    "telefono": "TELEFONO", "cellulare": "TELEFONO",
    "email": "EMAIL", "e-mail": "EMAIL", "iban": "IBAN",
}
MAX_CELLS = 100_000
MAX_TEXT = 400_000


@dataclass
class Segment:
    text: str
    position: tuple[int, ...]
    category: str | None = None
    numeric: int | float | bool | None = None


def check_archive(data):
    with ZipFile(BytesIO(data)) as archive:
        entries = archive.infolist()
        if len(entries) > 4_000 or sum(item.file_size for item in entries) > 60_000_000:
            raise ValueError("Il documento Office espanso supera i limiti di elaborazione.")


def extract(kind, data, force_ocr):
    segments = []
    warnings = []
    groups = 1
    if kind == "pdf":
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if not document.is_pdf or document.needs_pass:
                raise ValueError("Carica un PDF valido e senza password.")
            groups = len(document)
            if groups > 100:
                raise ValueError("Il PDF può contenere al massimo 100 pagine.")
            ocr_pages = []
            empty_pages = []
            for page in document:
                native = page.get_text(sort=True)
                image = page.get_image_info()
                if force_ocr or not native.strip() or image or "\ufffd" in native:
                    longest_side = max(page.rect.width, page.rect.height)
                    dpi = min(220, int(3600 * 72 / max(1, longest_side)))
                    if dpi < 72:
                        raise ValueError("Una pagina supera le dimensioni supportate per l’OCR.")
                    textpage = page.get_textpage_ocr(
                        language="ita+eng", dpi=dpi,
                        full=force_ocr or not native.strip(),
                    )
                    recognized = page.get_text(textpage=textpage, sort=True)
                    # A failed full-page pass should not discard usable digital text.
                    native = recognized if recognized.strip() else native
                    ocr_pages.append(page.number + 1)
                if not native.strip():
                    empty_pages.append(page.number + 1)
                segments.append(Segment(native, (page.number,)))
            if ocr_pages:
                warnings.append(f"OCR eseguito su {len(ocr_pages)} pagine. Verifica le parole riconosciute.")
            if empty_pages:
                warnings.append("Pagine senza testo estratto: " + ", ".join(map(str, empty_pages)) + ".")
    elif kind == "docx":
        check_archive(data)
        document = Document(BytesIO(data))
        roots = [document.element.body]
        roots.extend(part.element for part in document.part.package.parts
                     if part.content_type.endswith((".header+xml", ".footer+xml")))
        for root in roots:
            for paragraph in root.iter(qn("w:p")):
                pieces = []
                for node in paragraph.iter(qn("w:t"), qn("w:tab"), qn("w:br")):
                    nearest = next(node.iterancestors(qn("w:p")), None)
                    if nearest is paragraph:
                        pieces.append(node.text or "" if node.tag == qn("w:t") else
                                      "\t" if node.tag == qn("w:tab") else "\n")
                segments.append(Segment("".join(pieces), (0,)))
    else:
        check_archive(data)
        book = load_workbook(BytesIO(data), read_only=True, data_only=True, keep_links=False)
        try:
            if not 1 <= len(book.worksheets) <= 50:
                raise ValueError("Il file Excel deve contenere da 1 a 50 fogli di calcolo.")
            groups = len(book.worksheets)
            visited = 0
            for sheet_index, sheet in enumerate(book.worksheets):
                sheet.reset_dimensions()
                categories = {}
                for row_index, row in enumerate(sheet.iter_rows(values_only=True), 1):
                    visited += max(1, len(row))
                    if visited > MAX_CELLS or row_index > 50_000:
                        raise ValueError("Il file Excel supera i limiti di righe o celle.")
                    for column, value in enumerate(row, 1):
                        if value is None:
                            continue
                        text = str(value)
                        if row_index == 1:
                            category = COLUMN_LABELS.get(" ".join(text.lower().split()))
                            if category:
                                categories[column] = category
                        numeric = value if isinstance(value, (int, float, bool)) else None
                        segments.append(Segment(text, (sheet_index, row_index, column),
                                                categories.get(column) if row_index > 1 else None, numeric))
        finally:
            book.close()
    if not any(segment.text.strip() for segment in segments):
        raise ValueError("Non è stato trovato testo elaborabile nel documento.")
    if sum(len(segment.text) for segment in segments) > MAX_TEXT:
        raise ValueError("Il testo estratto supera il limite di 400.000 caratteri.")
    return segments, groups, warnings


def export(kind, segments, groups):
    output = BytesIO()
    if kind == "docx":
        document = Document()
        document.core_properties.author = ""
        for segment in segments:
            document.add_paragraph(segment.text)
        document.save(output)
    elif kind == "xlsx":
        book = Workbook()
        book.remove(book.active)
        sheets = [book.create_sheet(f"Foglio {number + 1}") for number in range(groups)]
        for segment in segments:
            sheet_index, row, column = segment.position
            cell = sheets[sheet_index].cell(row, column)
            if segment.numeric is None:
                cell.value = segment.text
                cell.data_type = "s"
            else:
                cell.value = segment.numeric
        book.save(output)
    else:
        pdfmetrics.registerFont(TTFont("DejaVu", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"))
        document = SimpleDocTemplate(output, author="", title="Documento pseudonimizzato")
        style = ParagraphStyle("Document", fontName="DejaVu", fontSize=10, leading=14,
                               alignment=TA_LEFT, splitLongWords=True)
        story = []
        for index, segment in enumerate(segments):
            if index:
                story.append(PageBreak())
            for line in segment.text.expandtabs(4).split("\n"):
                story.append(Paragraph(escape(line), style) if line.strip() else Spacer(1, 14))
        document.build(story)
    return output.getvalue()
