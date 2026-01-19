"""LangGraph checkpointer configuration."""

from langgraph.checkpoint.memory import InMemorySaver

_checkpointer: InMemorySaver | None = None


async def get_checkpointer() -> InMemorySaver:
    """Get in-memory checkpointer for graph state persistence.

    Returns:
        InMemorySaver instance for thread-based state persistence.
    """
    global _checkpointer

    if _checkpointer is None:
        _checkpointer = InMemorySaver()

    return _checkpointer


async def close_checkpointer() -> None:
    """Close the checkpointer connection."""
    global _checkpointer
    if _checkpointer is not None:
        _checkpointer = None
