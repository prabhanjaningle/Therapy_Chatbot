import numpy as np
from sentence_transformers import SentenceTransformer

from app.core.config import (
    EMBEDDING_MODEL,
    EMBEDDING_DEVICE,
    EMBEDDING_DIMENSION,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_NORMALIZE,
)


class EmbeddingService:
    """Generates text embeddings using a local Sentence Transformer."""

    QUERY_PREFIX = (
        "Represent this sentence for searching relevant passages: "
    )

    def __init__(self):
        self.model = None

    def _load_model(self):
        """Load the model only when first required."""

        if self.model is None:
            try:
                self.model = SentenceTransformer(
                    EMBEDDING_MODEL,
                    device=EMBEDDING_DEVICE,
                )

                actual_dimension = (
                    self.model.get_embedding_dimension()
                )

                if actual_dimension != EMBEDDING_DIMENSION:
                    self.model = None
                    raise ValueError(
                        f"Expected {EMBEDDING_DIMENSION} dimensions, "
                        f"but model returned {actual_dimension}."
                    )

            except Exception as error:
                raise RuntimeError(
                    f"Failed to load embedding model: {error}"
                ) from error

        return self.model

    def _validate_embeddings(self, embeddings):
        """Validate generated embedding vectors."""

        embeddings = np.asarray(embeddings, dtype=np.float32)

        if embeddings.shape[-1] != EMBEDDING_DIMENSION:
            raise ValueError("Unexpected embedding dimensions.")

        if not np.isfinite(embeddings).all():
            raise ValueError("Embeddings contain invalid values.")

        return embeddings

    def embed_query(self, query):
        """Generate an embedding for a search query."""

        if not isinstance(query, str) or not query.strip():
            raise ValueError("Query cannot be empty.")

        model = self._load_model()

        try:
            embedding = model.encode(
                self.QUERY_PREFIX + query.strip(),
                convert_to_numpy=True,
                normalize_embeddings=EMBEDDING_NORMALIZE,
            )

            return self._validate_embeddings(embedding)

        except Exception as error:
            raise RuntimeError(
                f"Failed to embed query: {error}"
            ) from error

    def embed_documents(self, documents):
        """Generate embeddings for document passages."""

        if not isinstance(documents, list):
            raise TypeError("Documents must be provided as a list.")

        if not documents:
            return np.empty(
                (0, EMBEDDING_DIMENSION),
                dtype=np.float32,
            )

        if any(
            not isinstance(text, str) or not text.strip()
            for text in documents
        ):
            raise ValueError(
                "Documents must contain non-empty strings."
            )

        model = self._load_model()

        try:
            embeddings = model.encode(
                documents,
                batch_size=EMBEDDING_BATCH_SIZE,
                convert_to_numpy=True,
                normalize_embeddings=EMBEDDING_NORMALIZE,
                show_progress_bar=False,
            )

            embeddings = self._validate_embeddings(embeddings)

            if embeddings.shape != (
                len(documents),
                EMBEDDING_DIMENSION,
            ):
                raise ValueError(
                    "Unexpected embedding output shape."
                )

            return embeddings

        except Exception as error:
            raise RuntimeError(
                f"Failed to embed documents: {error}"
            ) from error


# Shared service instance
embedding_service = EmbeddingService()
