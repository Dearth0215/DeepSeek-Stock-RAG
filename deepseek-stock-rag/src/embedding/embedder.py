"""
Embedding model integrations — supports both local BGE-M3 models
and DeepSeek's cloud embedding API.
"""
import logging
import numpy as np
from typing import TYPE_CHECKING

from src.config import config

logger = logging.getLogger(__name__)

# Lazy-loaded singletons
_embedder = None
_embedding_dim = None

if TYPE_CHECKING:
    import chromadb


class Embedder:
    """
    Text embedder with dual-mode support:
    - "local": Uses sentence-transformers with BGE-M3 (GPU if available)
    - "deepseek": Uses DeepSeek's cloud embedding API
    """

    def __init__(self):
        self.mode = config.EMBEDDING_MODE
        self._model = None
        self._device = None
        logger.info(f"Embedder initialized in '{self.mode}' mode")

    @property
    def embedding_dim(self) -> int:
        """Get the dimensionality of embeddings for this model."""
        if self.mode == "local":
            if self._model is None:
                self._load_local_model()
            return self._model.get_sentence_embedding_dimension()
        else:
            # DeepSeek embedding dimension
            return 1536  # text-embedding-3-small

    def _load_local_model(self):
        """Lazy-load the local sentence-transformers model."""
        if self._model is not None:
            return

        from sentence_transformers import SentenceTransformer
        import torch

        model_name = config.LOCAL_EMBEDDING_MODEL
        self._device = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Loading local embedding model '{model_name}' on {self._device}...")
        try:
            self._model = SentenceTransformer(model_name, device=self._device)
            logger.info(f"Model loaded. Dim={self._model.get_sentence_embedding_dimension()}")
        except Exception as e:
            logger.warning(f"Failed to load {model_name}: {e}. Falling back to cpu.")
            self._device = "cpu"
            self._model = SentenceTransformer(model_name, device="cpu")

    def embed_texts(self, texts: list[str]) -> np.ndarray:
        """
        Embed a list of texts into vectors.

        Args:
            texts: List of text strings to embed.

        Returns:
            numpy array of shape (len(texts), embedding_dim)
        """
        if not texts:
            return np.array([])

        if self.mode == "local":
            if self._model is None:
                self._load_local_model()
            embeddings = self._model.encode(
                texts,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return np.array(embeddings)

        elif self.mode == "deepseek":
            # Use DeepSeek's embedding API via OpenAI-compatible client
            from openai import OpenAI
            client = OpenAI(
                api_key=config.DEEPSEEK_API_KEY,
                base_url=config.DEEPSEEK_BASE_URL,
            )
            try:
                response = client.embeddings.create(
                    model=config.DEEPSEEK_EMBEDDING_MODEL,
                    input=texts,
                )
                return np.array([d.embedding for d in response.data])
            except Exception as e:
                logger.error(f"DeepSeek embedding API error: {e}")
                raise
        else:
            raise ValueError(f"Unknown embedding mode: {self.mode}")

    def embed_query(self, query: str) -> np.ndarray:
        """
        Embed a single query string.

        Args:
            query: The query text.

        Returns:
            1D numpy array of the embedding vector.
        """
        result = self.embed_texts([query])
        return result[0] if len(result) > 0 else np.array([])


def get_embedder() -> Embedder:
    """Get or create the Embedder singleton."""
    global _embedder
    if _embedder is None:
        _embedder = Embedder()
    return _embedder


def get_chroma_embedding_fn():
    """
    Return an embedding function compatible with ChromaDB's API.
    This is used when creating ChromaDB collections.
    """
    embedder = get_embedder()

    if embedder.mode == "local":
        # For local models, use SentenceTransformer directly
        embedder._load_local_model()

        class LocalEmbeddingFunction:
            def __call__(self, input_texts: list[str]) -> list[list[float]]:
                embeddings = embedder.embed_texts(input_texts)
                return embeddings.tolist()

        return LocalEmbeddingFunction()

    else:
        # For DeepSeek API, we provide a callable wrapper
        class DeepSeekEmbeddingFunction:
            def __call__(self, input_texts: list[str]) -> list[list[float]]:
                embeddings = embedder.embed_texts(input_texts)
                return embeddings.tolist()

        return DeepSeekEmbeddingFunction()
