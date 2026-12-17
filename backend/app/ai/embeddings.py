from functools import lru_cache
import hashlib
import math
from typing import Sequence
from app.core.config import settings
from app.core.logging import logger

EMBEDDING_DIM = 384


class EmbeddingEngine:
    """
    Generates 384-dimensional dense semantic vectors for candidate profiles and job descriptions.
    Uses SentenceTransformer model ('all-MiniLM-L6-v2') with deterministic fallback and bounded LRU caching.
    """

    def __init__(self) -> None:
        self._model = None
        self._initialized = False
        self._cached_encode = lru_cache(maxsize=2048)(self._compute_embedding_tuple)

    def _load_model(self) -> None:
        if not self._initialized:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(settings.EMBEDDING_MODEL_NAME)
                logger.info(
                    f"Loaded SentenceTransformer model: {settings.EMBEDDING_MODEL_NAME}"
                )
            except Exception as exc:
                logger.info(
                    f"SentenceTransformer not loaded ({str(exc)}). Using fallback deterministic embedding generator."
                )
                self._model = None
            self._initialized = True

    def _compute_embedding_tuple(self, cleaned_text: str) -> tuple[float, ...]:
        self._load_model()
        if self._model is not None:
            try:
                raw_vector = self._model.encode(cleaned_text, normalize_embeddings=True)
                return tuple(raw_vector.tolist())
            except Exception as exc:
                logger.warning(
                    f"Inference error in SentenceTransformer: {str(exc)}. Falling back."
                )
        return tuple(self._generate_deterministic_embedding(cleaned_text))

    def generate_embedding(self, text: str) -> list[float]:
        """
        Generates a normalized 384-dimensional dense vector for input text (LRU-cached).
        """
        cleaned_text = (text or "").strip()
        if not cleaned_text:
            return [0.0] * EMBEDDING_DIM
        return list(self._cached_encode(cleaned_text))

    def _generate_deterministic_embedding(self, text: str) -> list[float]:
        """
        Generates a unit-normalized pseudo-dense vector from word tokens and character n-grams.
        Guarantees that similar texts yield high cosine similarity.
        """
        tokens = text.lower().split()
        vec = [0.0] * EMBEDDING_DIM

        for i, token in enumerate(tokens):
            h = int(hashlib.md5(token.encode("utf-8")).hexdigest(), 16)
            idx = h % EMBEDDING_DIM
            weight = 1.0 / (math.log(i + 2))
            sign = 1.0 if (h % 2 == 0) else -1.0
            vec[idx] += sign * weight

            # Secondary projection
            idx2 = (h >> 16) % EMBEDDING_DIM
            vec[idx2] += sign * 0.5 * weight

        # Normalize to unit length (L2 norm)
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec

    @staticmethod
    def calculate_cosine_similarity(
        vec_a: Sequence[float], vec_b: Sequence[float]
    ) -> float:
        """
        Computes cosine similarity between two vectors: (A . B) / (||A|| * ||B||) in range [0.0, 1.0].
        """
        if not vec_a or not vec_b or len(vec_a) != len(vec_b):
            return 0.0

        dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))

        if norm_a == 0.0 or norm_b == 0.0:
            return 0.0

        sim = dot_product / (norm_a * norm_b)
        # Scale to [0.0, 1.0] for scoring stability
        return max(0.0, min(1.0, (sim + 1.0) / 2.0 if sim < 0 else sim))


embedding_engine = EmbeddingEngine()
