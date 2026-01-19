"""Long-term memory components for Agent Factory."""

from .store import FilesystemContextStore
from .embeddings import get_embeddings, embed_text, cosine_similarity

__all__ = [
    "FilesystemContextStore",
    "get_embeddings",
    "embed_text",
    "cosine_similarity",
]
