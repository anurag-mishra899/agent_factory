"""Context offloading middleware for managing conversation length."""

import uuid
from typing import Any
from langchain_core.messages import BaseMessage, SystemMessage, HumanMessage, AIMessage

from ..config import get_settings
from ..memory.store import FilesystemContextStore

settings = get_settings()


def estimate_tokens(messages: list[BaseMessage]) -> int:
    """Estimate token count for a list of messages.

    Uses a simple heuristic: ~4 characters per token.

    Args:
        messages: List of messages to estimate.

    Returns:
        Estimated token count.
    """
    total_chars = sum(len(msg.content) for msg in messages if hasattr(msg, "content"))
    return total_chars // 4


def get_model_context_limit(model: str = "gpt-4o-mini") -> int:
    """Get the context limit for a model.

    Args:
        model: Model name.

    Returns:
        Context window size in tokens.
    """
    limits = {
        "gpt-4o": 128000,
        "gpt-4o-mini": 128000,
        "gpt-4-turbo": 128000,
        "gpt-4": 8192,
        "gpt-3.5-turbo": 16385,
        "claude-3-opus": 200000,
        "claude-3-sonnet": 200000,
        "claude-3-haiku": 200000,
    }
    return limits.get(model, 128000)


def select_messages_to_archive(
    messages: list[BaseMessage],
    keep_recent: int = 10,
) -> list[BaseMessage]:
    """Select messages to archive based on age.

    Keeps the most recent messages and system prompts.

    Args:
        messages: All messages.
        keep_recent: Number of recent messages to keep.

    Returns:
        List of messages to archive.
    """
    # Always keep system messages
    system_msgs = [m for m in messages if isinstance(m, SystemMessage)]
    other_msgs = [m for m in messages if not isinstance(m, SystemMessage)]

    if len(other_msgs) <= keep_recent:
        return []

    # Archive older messages
    to_archive = other_msgs[:-keep_recent]
    return to_archive


def summarize_messages(messages: list[BaseMessage]) -> str:
    """Create a summary of archived messages.

    Args:
        messages: Messages to summarize.

    Returns:
        Summary string.
    """
    if not messages:
        return ""

    summary_parts = []
    for msg in messages:
        role = "User" if isinstance(msg, HumanMessage) else "Assistant"
        content = msg.content[:200] + "..." if len(msg.content) > 200 else msg.content
        summary_parts.append(f"[{role}]: {content}")

    return "Previous conversation summary:\n" + "\n".join(summary_parts)


class ContextOffloadMiddleware:
    """Middleware for offloading context when approaching token limits.

    Automatically archives older messages when context exceeds threshold
    and injects a summary to maintain conversation coherence.
    """

    def __init__(
        self,
        threshold: float = None,
        store: FilesystemContextStore = None,
        user_id: str = "default",
    ):
        """Initialize context offload middleware.

        Args:
            threshold: Context usage threshold (0-1) to trigger offloading.
            store: Context store for archival.
            user_id: User ID for storage namespace.
        """
        self.threshold = threshold or settings.context_offload_threshold
        self.store = store or FilesystemContextStore()
        self.user_id = user_id

    def should_offload(self, messages: list[BaseMessage], model: str = "gpt-4o-mini") -> bool:
        """Check if context should be offloaded.

        Args:
            messages: Current messages.
            model: Model being used.

        Returns:
            True if offloading is needed.
        """
        token_count = estimate_tokens(messages)
        max_tokens = get_model_context_limit(model)
        return token_count > self.threshold * max_tokens

    def process(
        self,
        messages: list[BaseMessage],
        model: str = "gpt-4o-mini",
    ) -> tuple[list[BaseMessage], list[str]]:
        """Process messages and offload if needed.

        Args:
            messages: Current messages.
            model: Model being used.

        Returns:
            Tuple of (processed messages, list of archived context IDs).
        """
        if not self.should_offload(messages, model):
            return messages, []

        # Select messages to archive
        to_archive = select_messages_to_archive(messages)
        if not to_archive:
            return messages, []

        # Archive messages
        archive_ids = self.store.archive(self.user_id, to_archive)

        # Generate summary
        summary = summarize_messages(to_archive)

        # Build new message list
        system_msgs = [m for m in messages if isinstance(m, SystemMessage)]
        other_msgs = [m for m in messages if not isinstance(m, SystemMessage)]
        keep_msgs = other_msgs[-10:]  # Keep last 10 non-system messages

        # Inject summary as system message
        summary_msg = SystemMessage(content=summary)
        new_messages = system_msgs + [summary_msg] + keep_msgs

        return new_messages, archive_ids

    async def retrieve_context(self, query: str, top_k: int = 5) -> list[dict]:
        """Retrieve relevant archived context.

        Args:
            query: Search query.
            top_k: Number of results to return.

        Returns:
            List of relevant context records.
        """
        return self.store.retrieve(self.user_id, query, top_k)
