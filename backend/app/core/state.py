"""Agent Factory state schema for LangGraph."""

from typing import Any, Annotated
from typing_extensions import TypedDict
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


def merge_dicts(existing: dict[str, Any], new: dict[str, Any]) -> dict[str, Any]:
    """Reducer that merges dictionaries instead of replacing."""
    if existing is None:
        return new or {}
    if new is None:
        return existing
    merged = existing.copy()
    merged.update(new)
    return merged


class AgentFactoryState(TypedDict, total=False):
    """State schema for the Agent Factory supervisor graph.

    This state is persisted via SqliteSaver checkpointer and flows
    through all nodes in the graph.
    """

    # Messages - core conversation state with reducer
    messages: Annotated[list[BaseMessage], add_messages]

    # Plan tracking
    current_plan: list[dict[str, Any]] | None
    current_step: int
    approval_pending: bool
    approval_response: str | None

    # Execution tracking
    active_agents: list[str]
    agent_results: Annotated[dict[str, Any], merge_dicts]  # Use reducer to merge results

    # Cost tracking
    session_tokens: int
    session_cost: float

    # Context management
    offloaded_context_ids: list[str]

    # Agent spawning
    spawned_agents: list[str]
    spawn_depth: int

    # Final output
    final_response: str | None


def create_initial_state() -> AgentFactoryState:
    """Create initial state with default values."""
    return AgentFactoryState(
        messages=[],
        current_plan=None,
        current_step=0,
        approval_pending=False,
        approval_response=None,
        active_agents=[],
        agent_results={},
        session_tokens=0,
        session_cost=0.0,
        offloaded_context_ids=[],
        spawned_agents=[],
        spawn_depth=0,
        final_response=None,
    )
