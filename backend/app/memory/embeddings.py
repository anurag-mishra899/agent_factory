"""Azure OpenAI embeddings for semantic search."""

import numpy as np
from functools import lru_cache
from langchain_openai import AzureOpenAIEmbeddings

from ..config import get_settings

settings = get_settings()


@lru_cache(maxsize=1)
def get_embeddings() -> AzureOpenAIEmbeddings:
    """Get cached Azure OpenAI embeddings instance.

    Returns:
        AzureOpenAIEmbeddings instance.
    """
    return AzureOpenAIEmbeddings(
        azure_deployment=settings.azure_openai_embeddings_model,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_version,
    )


async def embed_text(text: str) -> list[float]:
    """Generate embedding for text.

    Args:
        text: Text to embed.

    Returns:
        Embedding vector.
    """
    embeddings = get_embeddings()
    return await embeddings.aembed_query(text)


def embed_text_sync(text: str) -> list[float]:
    """Generate embedding for text (synchronous).

    Args:
        text: Text to embed.

    Returns:
        Embedding vector.
    """
    embeddings = get_embeddings()
    return embeddings.embed_query(text)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Calculate cosine similarity between two vectors.

    Args:
        a: First vector.
        b: Second vector.

    Returns:
        Cosine similarity score (0-1).
    """
    a_arr = np.array(a)
    b_arr = np.array(b)
    return float(np.dot(a_arr, b_arr) / (np.linalg.norm(a_arr) * np.linalg.norm(b_arr)))


def batch_embed_texts(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for multiple texts.

    Args:
        texts: List of texts to embed.

    Returns:
        List of embedding vectors.
    """
    embeddings = get_embeddings()
    return embeddings.embed_documents(texts)
