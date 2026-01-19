"""Agent execution node for LangGraph."""

import logging
from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import AzureChatOpenAI
from langgraph.prebuilt import create_react_agent

from ..config import get_settings
from ..tools.registry import get_tool_registry
from .state import AgentFactoryState

settings = get_settings()
logger = logging.getLogger(__name__)


async def create_agent_executor(
    agent_config: dict[str, Any],
    tool_ids: list[str],
) -> Any:
    """Create a ReAct agent with specified tools.

    Args:
        agent_config: Agent configuration with name, description, system_prompt.
        tool_ids: List of tool IDs to load for this agent.

    Returns:
        Compiled agent executor.
    """
    registry = await get_tool_registry()
    tools = await registry.get_tools_by_ids(tool_ids)

    llm = AzureChatOpenAI(
        azure_deployment=settings.azure_gpt41_model,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_version,
        temperature=0,
    )

    system_prompt = agent_config.get("system_prompt") or (
        f"You are {agent_config['name']}. {agent_config['description']}\n"
        "Complete the assigned task using the available tools."
    )

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=system_prompt,
    )

    return agent


async def execute_task(
    task: dict[str, Any],
    agent_config: dict[str, Any],
    tool_ids: list[str],
    previous_results: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Execute a single task using an agent.

    Args:
        task: Task definition with 'task' description.
        agent_config: Agent configuration.
        tool_ids: Tool IDs available to the agent.
        previous_results: Results from previous steps to provide context.

    Returns:
        Task result dictionary.
    """
    try:
        agent = await create_agent_executor(agent_config, tool_ids)

        # Build the task message with context from previous steps
        task_content = task["task"]

        if previous_results:
            context_parts = []
            for i, prev in enumerate(previous_results):
                if prev.get("status") == "completed" and prev.get("output"):
                    output_preview = prev['output'][:500] if len(prev.get('output', '')) > 500 else prev.get('output', '')
                    context_parts.append(
                        f"Step {i + 1} ({prev.get('agent_id', 'agent')}) result:\n{prev['output']}"
                    )
                    logger.info(f"Adding context from step {i + 1}: {output_preview[:100]}...")

            if context_parts:
                context = "\n\n".join(context_parts)
                task_content = (
                    f"Previous steps completed with these results:\n\n{context}\n\n"
                    f"---\n\nYour task: {task['task']}\n\n"
                    f"Use the information from previous steps to complete your task."
                )
                logger.info(f"Task content with context (length={len(task_content)})")
        else:
            logger.info(f"No previous results to add as context")

        # Execute the task
        logger.info(f"Executing task: {task['task'][:100]}...")
        result = await agent.ainvoke({
            "messages": [HumanMessage(content=task_content)]
        })

        # Extract final response
        final_message = result.get("messages", [])[-1] if result.get("messages") else None
        output = final_message.content if final_message else "No output"

        return {
            "status": "completed",
            "output": output,
            "agent_id": task.get("agent_id"),
            "task": task.get("task"),
        }
    except Exception as e:
        return {
            "status": "failed",
            "error": str(e),
            "agent_id": task.get("agent_id"),
            "task": task.get("task"),
        }


async def executor_node(
    state: AgentFactoryState,
    agents_config: dict[str, dict[str, Any]],
) -> dict:
    """LangGraph node for executing the current plan step.

    Args:
        state: Current graph state.
        agents_config: Map of agent_id to agent configuration.

    Returns:
        State update with agent_results and incremented current_step.
    """
    plan = state.get("current_plan", [])
    current_step = state.get("current_step", 0)

    if not plan or current_step >= len(plan):
        return {}

    task = plan[current_step]
    agent_id = task.get("agent_id")
    agent_config = agents_config.get(agent_id, {})
    tool_ids = agent_config.get("tool_ids", [])

    # Collect results from previous steps to pass as context
    agent_results = state.get("agent_results", {})
    logger.info(f"Step {current_step}: agent_results keys = {list(agent_results.keys())}")

    previous_results = []
    for i in range(current_step):
        step_result = agent_results.get(f"step_{i}")
        if step_result:
            previous_results.append(step_result)
            logger.info(f"Step {current_step}: Found previous result from step_{i}")

    logger.info(f"Step {current_step}: Passing {len(previous_results)} previous results to agent")

    # Execute the task with context from previous steps
    result = await execute_task(task, agent_config, tool_ids, previous_results)

    logger.info(f"Step {current_step} completed. Result status: {result.get('status')}")

    # Return only the new step result - reducer will merge with existing
    return {
        "agent_results": {f"step_{current_step}": result},
        "current_step": current_step + 1,
        "active_agents": [agent_id],
    }
