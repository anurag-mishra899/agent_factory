"""Supervisor graph for multi-agent orchestration."""

from typing import Any, Literal
from sqlalchemy import select
from langgraph.graph import StateGraph, START, END
from langgraph.graph.state import CompiledStateGraph

from ..database import async_session_maker
from ..models.agent import Agent as AgentModel
from .state import AgentFactoryState
from .checkpointer import get_checkpointer
from .store import get_memory_store
from .planner import plan_node
from .executor import executor_node
from .synthesizer import synthesizer_node

# Cached graph instance
_graph: CompiledStateGraph | None = None
_agents_config: dict[str, dict[str, Any]] = {}
_agents_list: list[dict[str, Any]] = []


async def load_agents() -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Load agents from database.

    Returns:
        Tuple of (agents_list for planning, agents_config for execution).
    """
    async with async_session_maker() as session:
        result = await session.execute(select(AgentModel))
        agents = result.scalars().all()

        agents_list = []
        agents_config = {}

        for agent in agents:
            agents_list.append({
                "id": agent.id,
                "name": agent.name,
                "description": agent.description,
            })
            agents_config[agent.id] = {
                "id": agent.id,
                "name": agent.name,
                "description": agent.description,
                "tool_ids": agent.tool_ids,
                "system_prompt": agent.system_prompt,
            }

        return agents_list, agents_config


async def planner_wrapper(state: AgentFactoryState) -> dict:
    """Wrapper for plan_node with agents loaded from DB."""
    global _agents_list
    if not _agents_list:
        _agents_list, _ = await load_agents()
    return await plan_node(state, _agents_list)


def approval_node(state: AgentFactoryState) -> dict:
    """Wait for user approval of plan."""
    approval = state.get("approval_response")

    if approval == "approved":
        return {"approval_pending": False}
    elif approval == "rejected":
        # Re-plan triggered
        return {"current_plan": None, "approval_pending": False}
    # Still waiting - will be updated via API
    return {}


def check_approval(state: AgentFactoryState) -> Literal["planner", "executor", END]:
    """Route based on approval status."""
    if state.get("approval_pending"):
        return END  # Pause execution, wait for API update
    if state.get("current_plan") is None:
        return "planner"  # Re-plan after rejection
    return "executor"


async def executor_wrapper(state: AgentFactoryState) -> dict:
    """Wrapper for executor_node with agents config."""
    global _agents_config
    if not _agents_config:
        _, _agents_config = await load_agents()
    return await executor_node(state, _agents_config)


def check_execution_complete(state: AgentFactoryState) -> Literal["executor", "synthesizer"]:
    """Check if all plan steps are complete."""
    plan = state.get("current_plan", [])
    current_step = state.get("current_step", 0)

    if current_step >= len(plan):
        return "synthesizer"
    return "executor"


async def build_supervisor_graph() -> CompiledStateGraph:
    """Build the supervisor graph for multi-agent orchestration.

    Returns:
        Compiled LangGraph StateGraph.
    """
    builder = StateGraph(AgentFactoryState)

    # Add nodes
    builder.add_node("planner", planner_wrapper)
    builder.add_node("approval_gate", approval_node)
    builder.add_node("executor", executor_wrapper)
    builder.add_node("synthesizer", synthesizer_node)

    # Define edges
    builder.add_edge(START, "planner")
    builder.add_edge("planner", "approval_gate")
    builder.add_conditional_edges("approval_gate", check_approval)
    builder.add_conditional_edges("executor", check_execution_complete)
    builder.add_edge("synthesizer", END)

    # Get checkpointer and store
    checkpointer = await get_checkpointer()
    store = get_memory_store()

    # Compile with persistence
    graph = builder.compile(
        checkpointer=checkpointer,
    )

    return graph


async def get_graph() -> CompiledStateGraph:
    """Get or create the singleton graph instance.

    Returns:
        Compiled supervisor graph.
    """
    global _graph

    if _graph is None:
        _graph = await build_supervisor_graph()

    return _graph


async def reload_graph() -> CompiledStateGraph:
    """Force reload of the graph (e.g., after agent changes).

    Returns:
        Fresh compiled supervisor graph.
    """
    global _graph, _agents_config, _agents_list

    _agents_config = {}
    _agents_list = []
    _graph = await build_supervisor_graph()

    return _graph
