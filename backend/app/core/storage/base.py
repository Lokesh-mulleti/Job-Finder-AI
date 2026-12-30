from abc import ABC, abstractmethod
from typing import BinaryIO


class BaseStorageProvider(ABC):
    """
    Abstract interface for multi-tier file storage (Local Disk, Amazon S3, GCS).
    """

    @abstractmethod
    async def save_file(
        self, file_content: bytes | BinaryIO, filename: str, subfolder: str = "resumes"
    ) -> tuple[str, str]:
        """
        Persists a file and returns (relative_file_path, absolute_or_storage_url).
        """
        pass

    @abstractmethod
    async def get_file_bytes(self, file_path: str) -> bytes:
        """
        Retrieves raw file bytes from storage.
        """
        pass

    @abstractmethod
    async def delete_file(self, file_path: str) -> bool:
        """
        Deletes a file from storage.
        """
        pass

    @abstractmethod
    async def file_exists(self, file_path: str) -> bool:
        """
        Checks if a file exists in storage.
        """
        pass
