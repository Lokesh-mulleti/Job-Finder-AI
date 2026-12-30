import os
import uuid
from pathlib import Path
from typing import BinaryIO
from app.core.config import settings
from app.core.exceptions import AppException
from app.core.storage.base import BaseStorageProvider


class LocalStorageProvider(BaseStorageProvider):
    """
    Local filesystem storage provider with path isolation and collision-safe naming.
    """

    def __init__(self, base_dir: str | None = None) -> None:
        self.base_dir = Path(base_dir or settings.STORAGE_LOCAL_DIR).resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)

    async def save_file(
        self, file_content: bytes | BinaryIO, filename: str, subfolder: str = "resumes"
    ) -> tuple[str, str]:
        # 1. Clean and generate collision-safe filename
        safe_subfolder = subfolder.strip("/\\")
        target_dir = (self.base_dir / safe_subfolder).resolve()
        target_dir.mkdir(parents=True, exist_ok=True)

        ext = Path(filename).suffix.lower()
        if not ext:
            ext = ".bin"

        unique_name = f"{uuid.uuid4().hex}_{Path(filename).stem[:50]}{ext}"
        target_path = target_dir / unique_name

        # 2. Write file bytes
        content_bytes = (
            file_content.read() if hasattr(file_content, "read") else file_content
        )
        with open(target_path, "wb") as f:
            f.write(content_bytes)

        relative_path = str(Path(safe_subfolder) / unique_name).replace("\\", "/")
        return relative_path, str(target_path)

    async def get_file_bytes(self, file_path: str) -> bytes:
        target_path = (self.base_dir / file_path).resolve()
        if not str(target_path).startswith(str(self.base_dir)) or not target_path.exists():
            raise AppException(
                message=f"File '{file_path}' not found in storage",
                code="FILE_NOT_FOUND",
                status_code=404,
            )
        with open(target_path, "rb") as f:
            return f.read()

    async def delete_file(self, file_path: str) -> bool:
        target_path = (self.base_dir / file_path).resolve()
        if str(target_path).startswith(str(self.base_dir)) and target_path.exists():
            try:
                os.remove(target_path)
                return True
            except OSError:
                return False
        return False

    async def file_exists(self, file_path: str) -> bool:
        target_path = (self.base_dir / file_path).resolve()
        return str(target_path).startswith(str(self.base_dir)) and target_path.exists()
