from pathlib import Path
from app.core.exceptions import AppException
from app.services.extractors.base import BaseDocumentExtractor
from app.services.extractors.docx_extractor import DOCXDocumentExtractor
from app.services.extractors.pdf_extractor import PDFDocumentExtractor


class PlainTextExtractor(BaseDocumentExtractor):
    def extract_text(self, file_bytes: bytes) -> str:
        try:
            return file_bytes.decode("utf-8")
        except UnicodeDecodeError:
            return file_bytes.decode("latin-1", errors="ignore")


def get_document_extractor(
    filename: str, content_type: str | None = None
) -> BaseDocumentExtractor:
    """
    Resolves the appropriate text extraction engine based on file extension and MIME type.
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf" or content_type == "application/pdf":
        return PDFDocumentExtractor()
    elif (
        ext == ".docx"
        or content_type
        == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    ):
        return DOCXDocumentExtractor()
    elif ext in [".txt", ".text", ".md"]:
        return PlainTextExtractor()
    else:
        raise AppException(
            message=f"Unsupported resume file format '{ext}'. Only PDF (.pdf) and Word (.docx) documents are accepted.",
            code="UNSUPPORTED_FILE_FORMAT",
            status_code=400,
        )


__all__ = [
    "BaseDocumentExtractor",
    "PDFDocumentExtractor",
    "DOCXDocumentExtractor",
    "PlainTextExtractor",
    "get_document_extractor",
]
