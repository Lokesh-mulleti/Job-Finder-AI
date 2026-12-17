from abc import ABC, abstractmethod


class BaseDocumentExtractor(ABC):
    """
    Abstract extractor interface for ingesting raw bytes from various file formats.
    """

    @abstractmethod
    def extract_text(self, file_bytes: bytes) -> str:
        """
        Extracts clean, normalized text from raw document bytes.
        """
        pass
