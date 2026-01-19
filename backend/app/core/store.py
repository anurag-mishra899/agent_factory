"""LangGraph store for long-term memory."""

from functools import lru_cache
from langgraph.store.memory import InMemoryStore

from ..config import get_settings

settings = get_settings()

_store: InMemoryStore | None = None


def get_memory_store() -> InMemoryStore:
    """Get cross-thread memory store for user preferences and archived context.

    Returns:
        InMemoryStore instance for long-term memory persistence.
    """
    global _store

    if _store is None:
        _store = InMemoryStore()

    return _store


async def store_context(
    user_id: str,
    context_id: str,
    content: str,
    summary: str | None = None,
) -> None:
    """Store archived context in the memory store.

    Args:
        user_id: User identifier for namespace.
        context_id: Unique context identifier.
        content: Content to store.
        summary: Optional summary of the content.
    """
    store = get_memory_store()
    store.put(
        namespace=(user_id, "archived_context"),
        key=context_id,
        value={"content": content, "summary": summary or content[:200]},
    )


async def retrieve_context(user_id: str, query: str, limit: int = 5) -> list[dict]:
    """Retrieve context from memory store.

    Args:
        user_id: User identifier for namespace.
        query: Search query.
        limit: Maximum results to return.

    Returns:
        List of matching context records.
    """
    store = get_memory_store()
    try:
        results = store.search(
            namespace=(user_id, "archived_context"),
            query=query,
            limit=limit,
        )
        return [r.value for r in results]
    except Exception:
        # Search may not be available without embeddings
        return []
