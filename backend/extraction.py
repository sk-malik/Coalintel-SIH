"""
Unified document extraction for CoalIntel AI.

Given an uploaded file, this module produces:
  - full plain text (used for classification and the query search index)
  - a best-effort source page label (for citations in query answers)
  - a small dict of structured fields (Mine, Year, Production, Area) pulled
    out with regex heuristics, where present

Supports: PDF (digital text or scanned/OCR), PNG/JPG images, XLSX/XLS, DOCX, CSV, JSON, TXT.
"""

import io
import re
import os
import shutil
import platform

import pymupdf as fitz  # PyMuPDF (import name 'pymupdf' avoids the deprecated 'fitz' alias warning)
import pytesseract
from PIL import Image
import pandas as pd
from docx import Document as DocxDocument

# Fallback for Windows: if `tesseract` isn't resolvable via PATH (a common
# gotcha when the installer's "Add to PATH" step gets missed), search the
# handful of places the official installer is known to put it, in order of
# likelihood, and use the first one that actually exists.
def _find_tesseract_windows():
    candidates = [
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ]
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        candidates.append(os.path.join(local_appdata, "Programs", "Tesseract-OCR", "tesseract.exe"))
    user_profile = os.environ.get("USERPROFILE")
    if user_profile:
        candidates.append(os.path.join(user_profile, "Tesseract-OCR", "tesseract.exe"))
    # A portable copy the user drops directly in the project folder, e.g.
    # coalintel-ai/tesseract-portable/tesseract.exe -- no install/PATH needed.
    candidates.append(str(
        __import__("pathlib").Path(__file__).resolve().parent.parent
        / "tesseract-portable" / "tesseract.exe"
    ))
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


if platform.system() == "Windows" and shutil.which("tesseract") is None:
    _found = _find_tesseract_windows()
    if _found:
        pytesseract.pytesseract.tesseract_cmd = _found

TESSERACT_INSTALL_HELP = (
    "OCR isn't available because Tesseract OCR isn't installed (or isn't where "
    "this app can find it). This only affects scanned PDFs and images -- digital "
    "PDFs, XLSX, DOCX, CSV, JSON and TXT files all still work normally.\n\n"
    "To fix it:\n"
    "1. Download the installer from https://github.com/UB-Mannheim/tesseract/wiki\n"
    "2. Run it and install to the default location (C:\\Program Files\\Tesseract-OCR)\n"
    "3. Restart the server (Ctrl+C, then re-run the start command) -- no code changes needed, "
    "it's auto-detected at that location.\n\n"
    "If you installed it somewhere else, either add that folder to your Windows PATH, or drop "
    "a copy of the Tesseract-OCR folder into this project as 'tesseract-portable' "
    "(so tesseract.exe sits at coalintel-ai/tesseract-portable/tesseract.exe)."
)


def _require_tesseract():
    """Raise a clear, actionable error up front rather than letting pytesseract's
    own cryptic exception surface to the user."""
    if pytesseract.pytesseract.tesseract_cmd != "tesseract" and os.path.exists(
        pytesseract.pytesseract.tesseract_cmd
    ):
        return  # already resolved to a real file via the fallback above
    if shutil.which(pytesseract.pytesseract.tesseract_cmd) is None:
        raise RuntimeError(TESSERACT_INSTALL_HELP)


# A PDF page is treated as "scanned" (needs OCR) if PyMuPDF extracts
# almost no text directly from it.
MIN_TEXT_LEN_FOR_DIGITAL_PAGE = 20

SUPPORTED_EXTENSIONS = {"pdf", "png", "jpg", "jpeg", "xlsx", "xls", "docx", "csv", "json", "txt"}


def get_extension(filename: str) -> str:
    return filename.rsplit(".", 1)[-1].lower() if "." in filename else ""


def _ocr_pixmap(pix: "fitz.Pixmap") -> str:
    _require_tesseract()
    img_bytes = pix.tobytes("png")
    image = Image.open(io.BytesIO(img_bytes))
    return pytesseract.image_to_string(image)


def _extract_pdf(file_path: str):
    doc = fitz.open(file_path)
    page_texts = []
    for page in doc:
        text = page.get_text().strip()
        if len(text) < MIN_TEXT_LEN_FOR_DIGITAL_PAGE:
            # likely a scanned page -- rasterize and OCR it
            pix = page.get_pixmap(dpi=200)
            text = _ocr_pixmap(pix).strip()
        page_texts.append(text)
    doc.close()

    full_text = "\n\n".join(page_texts)
    best_page = _page_with_most_signal(page_texts)
    return full_text, f"Page {best_page + 1}"


def _extract_image(file_path: str):
    _require_tesseract()
    image = Image.open(file_path)
    text = pytesseract.image_to_string(image)
    return text, "Page 1 (OCR)"


def _extract_tabular(file_path: str, ext: str):
    if ext == "csv":
        df = pd.read_csv(file_path)
    else:
        df = pd.read_excel(file_path)
    # Flatten the sheet into readable text so it can be classified/searched
    # like any other document.
    text = df.to_string(index=False)
    return text, "Sheet1"


def _extract_docx(file_path: str):
    """Extract readable text from DOCX paragraphs and tables."""
    doc = DocxDocument(file_path)
    parts = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)

    # Preserve table contents as tab-separated rows so structured data is
    # searchable/classifiable by the same downstream pipeline.
    for table_index, table in enumerate(doc.tables, start=1):
        parts.append(f"[Table {table_index}]")
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            parts.append("\t".join(cells))

    return "\n".join(parts), "Page 1"


def _extract_json(file_path: str):
    """Extract JSON as readable text while preserving nested structure."""
    import json
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        data = json.load(f)
    return json.dumps(data, ensure_ascii=False, indent=2), "Page 1"


def _extract_txt(file_path: str):
    with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
        return f.read(), "Page 1"


def _page_with_most_signal(page_texts):
    """Pick the page most likely to contain the key figures (longest text,
    as a simple proxy) so citations point somewhere useful."""
    if not page_texts:
        return 0
    lengths = [len(t) for t in page_texts]
    return lengths.index(max(lengths))


# --- Structured field extraction (regex heuristics) ---

FIELD_PATTERNS = {
    "Mine": [
        r"(?:Mine|Site|Project)\s*[:\-]\s*([A-Za-z0-9 \-]{3,40})",
        r'"(?:mine|site|project)"\s*:\s*"([^"]+)"',
    ],
    "Year": [
        r"\b(20\d{2})\b",
    ],
    "Production": [
        r"([\d,]+\.?\d*)\s*(?:tonnes|MT|lakh tonnes)",
        r'"(?:raw_coal_tonnes|production|coal_production)"\s*:\s*([\d,]+\.?\d*)',
    ],
    "Area": [
        r"([\d,]+\.?\d*)\s*(?:hectares|lakh cubic metres|MCM|sq\.?\s*km)",
    ],
}


def extract_fields(text: str) -> dict:
    fields = {}
    for field_name, patterns in FIELD_PATTERNS.items():
        value = None
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                value = match.group(1).strip().rstrip(",.")
                break
        fields[field_name] = value
    return fields


def extract_document(file_path: str, filename: str) -> dict:
    """Main entry point. Returns:
        {
            "text": str,
            "file_type": str,
            "source_page": str,
            "fields": {"Mine": ..., "Year": ..., "Production": ..., "Area": ...}
        }
    """
    ext = get_extension(filename)
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '.{ext}'. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if ext == "pdf":
        text, source_page = _extract_pdf(file_path)
    elif ext in ("png", "jpg", "jpeg"):
        text, source_page = _extract_image(file_path)
    elif ext in ("xlsx", "xls", "csv"):
        text, source_page = _extract_tabular(file_path, ext)
    elif ext == "docx":
        text, source_page = _extract_docx(file_path)
    elif ext == "json":
        text, source_page = _extract_json(file_path)
    else:  # txt
        text, source_page = _extract_txt(file_path)

    fields = extract_fields(text)

    return {
        "text": text,
        "file_type": ext,
        "source_page": source_page,
        "fields": fields,
    }
