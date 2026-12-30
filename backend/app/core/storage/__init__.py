from functools import lru_cache
from app.core.config import settings
from app.core.storage.base import BaseStorageProvider
from app.core.storage.local import LocalStorageProvider


@lru_cache
def get_storage_provider() -> BaseStorageProvider:
    """
    Factory resolving storage provider based on environment settings.
    """
    if settings.STORAGE_PROVIDER == "local":
        return LocalStorageProvider()
    # Default fallback to local storage
    return LocalStorageProvider()


__all__ = ["BaseStorageProvider", "LocalStorageProvider", "get_storage_provider"]
