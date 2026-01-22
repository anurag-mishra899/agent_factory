"""Plan decomposition node for LangGraph."""

from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import AzureChatOpenAI

from ..config import get_settings
from .state import AgentFactoryState

settings = get_settings()

PLANNER_SYSTEM_PROMPT = """You are a task planning assistant. Given a user query and a list of available agents,
decompose the query into sub-tasks and assign each to the most suitable agent.

Available Agents:
{agents_description}

Your response must be a JSON array of task objects with this structure:
[
  {{
    "task": "Description of the specific task",
    "agent_id": "ID of the assigned agent",
    "agent_name": "Name of the assigned agent",
    "reasoning": "Why this agent was selected for this task"
  }}
]

Guidelines:
1. Break complex queries into logical sub-tasks
2. Match tasks to agents based on their descriptions and capabilities
3. Order tasks logically (dependencies should come first)
4. Be specific in task descriptions
5. Explain your agent selection reasoning

Return ONLY the JSON array, no other text."""


async def decompose_query(
    query: str,
    agents: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Decompose a user query into tasks with agent assignments.

    Args:
        query: User's original query.
        agents: List of available agents with id, name, description.

    Returns:
        List of task dictionaries with agent assignments.
    """
    if not agents:
        # No agents available, create a single generic task
        return [
            {
                "task": query,
                "agent_id": "default",
                "agent_name": "Default Agent",
                "reasoning": "No specialized agents available",
            }
        ]

    # Format agents description
    agents_desc = "\n".join(
        f"- {a['name']} (ID: {a['id']}): {a['description']}"
        for a in agents
    )

    llm = AzureChatOpenAI(
        azure_deployment=settings.azure_gpt41_model,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_version,
        temperature=0,
    )

    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT.format(agents_description=agents_desc)),
        HumanMessage(content=f"User Query: {query}"),
    ]

    try:
        response = await llm.ainvoke(messages)
        content = response.content.strip()

        # Extract usage metadata if available
        usage_data = {}

        # Debug: Print response structure
        print(f"DEBUG: Response type: {type(response)}")
        print(f"DEBUG: Response attributes: {dir(response)}")
        if hasattr(response, 'response_metadata'):
            print(f"DEBUG: response_metadata: {response.response_metadata}")
        if hasattr(response, 'usage_metadata'):
            print(f"DEBUG: usage_metadata: {response.usage_metadata}")

        # Try multiple possible locations for token usage
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            # LangChain >= 0.2 uses usage_metadata
            # usage_metadata can be a dict or Pydantic model
            um = response.usage_metadata
            if isinstance(um, dict):
                usage_data = {
                    'input_tokens': um.get('input_tokens', 0),
                    'output_tokens': um.get('output_tokens', 0),
                    'total_tokens': um.get('total_tokens', 0),
                }
            else:
                usage_data = {
                    'input_tokens': getattr(um, 'input_tokens', 0),
                    'output_tokens': getattr(um, 'output_tokens', 0),
                    'total_tokens': getattr(um, 'total_tokens', 0),
                }
            print(f"DEBUG: Extracted usage from usage_metadata: {usage_data}")
        elif hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            token_usage = response.response_metadata['token_usage']
            usage_data = {
                'input_tokens': token_usage.get('prompt_tokens', 0),
                'output_tokens': token_usage.get('completion_tokens', 0),
                'total_tokens': token_usage.get('total_tokens', 0),
            }
            print(f"DEBUG: Extracted usage from response_metadata: {usage_data}")

        # Parse JSON response
        import json
        # Handle markdown code blocks
        if content.startswith("```"):
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
        content = content.strip()

        plan = json.loads(content)

        # Attach usage metadata to plan for state tracking
        if usage_data:
            for task in plan:
                task['_usage_metadata'] = usage_data

        return plan
    except Exception as e:
        # Fallback to single task
        return [
            {
                "task": query,
                "agent_id": agents[0]["id"] if agents else "default",
                "agent_name": agents[0]["name"] if agents else "Default Agent",
                "reasoning": f"Fallback due to planning error: {str(e)}",
            }
        ]


async def plan_node(state: AgentFactoryState, agents: list[dict[str, Any]]) -> dict:
    """LangGraph node for 2-level iterative decomposition.

    Args:
        state: Current graph state.
        agents: Available agents.

    Returns:
        State update with current_plan and approval_pending.
    """
    # Get the last human message (user query)
    messages = state.get("messages", [])
    if not messages:
        return {}

    # Find the last HumanMessage
    query = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            query = msg.content
            break

    if not query:
        return {}

    # Decompose query into plan
    plan = await decompose_query(query, agents)

    # Extract usage metadata from plan if available
    update = {
        "current_plan": plan,
        "current_step": 0,
        "approval_pending": True,
    }

    # Track tokens if usage metadata is present
    if plan and len(plan) > 0 and '_usage_metadata' in plan[0]:
        usage = plan[0]['_usage_metadata']
        current_tokens = state.get("session_tokens", 0)
        current_cost = state.get("session_cost", 0.0)

        # Calculate cost using gpt-4o-mini pricing
        from ..middleware.cost import calculate_cost
        cost = calculate_cost(
            usage['input_tokens'],
            usage['output_tokens'],
            model="gpt-4o-mini"
        )

        update["session_tokens"] = current_tokens + usage['total_tokens']
        update["session_cost"] = current_cost + cost

    return update
