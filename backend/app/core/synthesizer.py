"""Result synthesis node for LangGraph."""

from typing import Any
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from langchain_openai import AzureChatOpenAI

from ..config import get_settings
from .state import AgentFactoryState

settings = get_settings()

SYNTHESIZER_SYSTEM_PROMPT = """You are a result synthesizer. Given the original user query and results from multiple agent executions,
create a coherent, comprehensive response that addresses the user's needs.

Guidelines:
1. Combine relevant information from all agent results
2. Maintain a clear, organized structure
3. Highlight key findings and insights
4. Note any failures or incomplete results
5. Provide actionable conclusions when appropriate

Be concise but thorough."""


async def synthesize_results(
    original_query: str,
    plan: list[dict[str, Any]],
    results: dict[str, Any],
) -> tuple[str, dict]:
    """Synthesize results from multiple agent executions.

    Args:
        original_query: The user's original query.
        plan: The executed plan with tasks.
        results: Results from agent executions.

    Returns:
        Tuple of (synthesized response string, usage metadata dict).
    """
    if not results:
        return "No results to synthesize.", {}

    # Format results for the synthesizer
    results_text = []
    for i, task in enumerate(plan):
        step_result = results.get(f"step_{i}", {})
        status = step_result.get("status", "unknown")
        output = step_result.get("output", step_result.get("error", "No output"))

        results_text.append(
            f"Task {i + 1}: {task.get('task')}\n"
            f"Agent: {task.get('agent_name')}\n"
            f"Status: {status}\n"
            f"Result: {output}\n"
        )

    formatted_results = "\n---\n".join(results_text)

    llm = AzureChatOpenAI(
        azure_deployment=settings.azure_gpt41_model,
        azure_endpoint=settings.azure_openai_endpoint,
        api_key=settings.azure_openai_api_key,
        api_version=settings.azure_openai_version,
        temperature=0.3,
    )

    messages = [
        SystemMessage(content=SYNTHESIZER_SYSTEM_PROMPT),
        HumanMessage(
            content=f"Original Query: {original_query}\n\nAgent Results:\n{formatted_results}"
        ),
    ]

    try:
        response = await llm.ainvoke(messages)

        # Extract usage metadata if available
        usage_data = {}
        if hasattr(response, 'usage_metadata') and response.usage_metadata:
            # LangChain >= 0.2 uses usage_metadata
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
        elif hasattr(response, 'response_metadata') and 'token_usage' in response.response_metadata:
            token_usage = response.response_metadata['token_usage']
            usage_data = {
                'input_tokens': token_usage.get('prompt_tokens', 0),
                'output_tokens': token_usage.get('completion_tokens', 0),
                'total_tokens': token_usage.get('total_tokens', 0),
            }

        return response.content, usage_data
    except Exception as e:
        # Fallback to simple concatenation
        return f"Results Summary:\n\n{formatted_results}\n\n(Synthesis error: {str(e)})", {}


async def synthesizer_node(state: AgentFactoryState) -> dict:
    """LangGraph node for synthesizing final results.

    Args:
        state: Current graph state.

    Returns:
        State update with final_response and messages.
    """
    plan = state.get("current_plan", [])
    results = state.get("agent_results", {})
    messages = state.get("messages", [])

    # Get original query from the LAST human message (for consecutive queries)
    original_query = ""
    for msg in reversed(messages):
        if isinstance(msg, HumanMessage):
            original_query = msg.content
            break

    # Synthesize results
    final_response, usage_data = await synthesize_results(original_query, plan, results)

    # Update tokens and cost if usage data is available
    update = {
        "final_response": final_response,
        "messages": [AIMessage(content=final_response)],
    }

    if usage_data and usage_data.get('total_tokens'):
        current_tokens = state.get("session_tokens", 0)
        current_cost = state.get("session_cost", 0.0)

        # Calculate cost using gpt-4o-mini pricing
        from ..middleware.cost import calculate_cost
        cost = calculate_cost(
            usage_data['input_tokens'],
            usage_data['output_tokens'],
            model="gpt-4o-mini"
        )

        update["session_tokens"] = current_tokens + usage_data['total_tokens']
        update["session_cost"] = current_cost + cost

    return update
