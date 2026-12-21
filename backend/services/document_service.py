from io import BytesIO
from pathlib import Path

from pypdf import PdfReader
from docx import Document


ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt",
    ".csv"
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_TEXT_LENGTH = 200000


def extract_document(filename, file_data):

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:

        raise ValueError(
            "Unsupported file format."
        )

    if not file_data:

        raise ValueError("File is empty.")

    if len(file_data) > MAX_FILE_SIZE:

        raise ValueError(
            "Maximum file size is 10 MB."
        )

    pages = []

    # PDF document extraction
    if extension == ".pdf":

        reader = PdfReader(
            BytesIO(file_data)
        )

        if reader.is_encrypted:

            raise ValueError(
                "Password protected PDFs are not supported."
            )

        if len(reader.pages) > 200:

            raise ValueError(
                "Maximum 200 PDF pages supported."
            )

        for page_number, page in enumerate(
            reader.pages,
            start=1
        ):

            text = page.extract_text() or ""

            if text.strip():

                pages.append({
                    "page_number": page_number,
                    "text": text.strip()
                })

    # Microsoft Word extraction
    elif extension == ".docx":

        document = Document(
            BytesIO(file_data)
        )

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
            if paragraph.text.strip()
        ]

        for table in document.tables:

            for row in table.rows:

                paragraphs.append(
                    " | ".join(
                        cell.text for cell in row.cells
                    )
                )

        pages.append({
            "page_number": None,
            "text": "\n".join(paragraphs)
        })

    # Text and CSV extraction
    elif extension in {".txt", ".csv"}:

        text = file_data.decode("utf-8-sig")

        pages.append({
            "page_number": None,
            "text": text
        })

    total_text = "\n".join(
        page["text"] for page in pages
    )

    if not total_text.strip():

        raise ValueError(
            "No readable text found. Scanned PDFs require OCR."
        )

    if len(total_text) > MAX_TEXT_LENGTH:

        raise ValueError(
            "Document text is too large."
        )

    return {
        "filename": Path(filename).name,
        "file_type": extension,
        "pages": pages,
        "content": total_text
    }