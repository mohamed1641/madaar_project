# api/services/pdf_extract.py
from io import BytesIO

from pypdf import PdfReader

def extract_text_from_pdf(uploaded_file) -> str:
    """
    Extracts text from PDF.
    Strategy:
    - Try pdfplumber first (better for layout/Arabic in many PDFs)
    - Fallback to pypdf
    """
    data = uploaded_file.read()
    if not data:
        return ""

    text = ""
    try:
        import pdfplumber  # pip install pdfplumber
        with pdfplumber.open(BytesIO(data)) as pdf:
            parts = []
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
            text = "\n".join(parts).strip()
    except Exception:
        text = ""

    if len(text) >= 50:
        return text

    # Fallback: pypdf
    reader = PdfReader(BytesIO(data))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts).strip()
