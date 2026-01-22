"""SSE streaming API endpoints."""

import json
from typing import Any
from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage, BaseMessage

from ..core.supervisor import get_graph

router = APIRouter()

RELEVANT_EVENTS = [
    "on_chain_start",
    "on_chain_stream",
    "on_chain_end",
    "on_tool_start",
    "on_tool_end",
    "on_chat_model_stream",
]


def serialize_value(obj: Any) -> Any:
    """Recursively serialize objects for JSON transmission."""
    if obj is None:
        return None
    if isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, BaseMessage):
        return {
            "type": obj.__class__.__name__,
            "content": obj.content,
            "additional_kwargs": getattr(obj, 'additional_kwargs', {}),
        }
    elif isinstance(obj, dict):
        return {k: serialize_value(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [serialize_value(item) for item in obj]
    else:
        # For any other object, try to convert to string representation
        try:
            return str(obj)
        except Exception:
            return f"<{type(obj).__name__}>"


def format_event(event: dict) -> dict:
    """Format LangGraph event for SSE transmission."""
    formatted = {
        "event": event.get("event"),
        "name": event.get("name"),
        "data": serialize_value(event.get("data", {})),
        "run_id": event.get("run_id"),
    }

    # Extract usage metadata if available
    if "usage_metadata" in event.get("data", {}):
        formatted["usage_metadata"] = event["data"]["usage_metadata"]

    return formatted


@router.get("/threads/{thread_id}/stream")
async def stream_chat(
    thread_id: str,
    query: str = Query(..., description="User query to process"),
):
    """Stream agent execution for a thread."""

    async def event_generator():
        try:
            graph = await get_graph()
            config = {"configurable": {"thread_id": thread_id}}
            inputs = {"messages": [HumanMessage(content=query)]}

            last_tokens = 0
            last_cost = 0.0

            async for event in graph.astream_events(inputs, config, version="v2"):
                if event.get("event") in RELEVANT_EVENTS:
                    formatted = format_event(event)
                    yield f"data: {json.dumps(formatted)}\n\n"

                # Check for state updates with token/cost changes
                if event.get("event") == "on_chain_end":
                    print(f"DEBUG STREAM: on_chain_end event detected, name={event.get('name')}")
                    state = await graph.aget_state(config)
                    if state and state.values:
                        current_tokens = state.values.get("session_tokens", 0)
                        current_cost = state.values.get("session_cost", 0.0)
                        print(f"DEBUG STREAM: State tokens={current_tokens}, cost={current_cost}, last_tokens={last_tokens}, last_cost={last_cost}")

                        # Emit usage update if changed
                        if current_tokens != last_tokens or current_cost != last_cost:
                            token_delta = current_tokens - last_tokens
                            cost_delta = current_cost - last_cost

                            usage_event = {
                                "event": "usage_update",
                                "usage_metadata": {
                                    "total_tokens": token_delta,
                                    "input_tokens": int(token_delta * 0.7),  # Estimate
                                    "output_tokens": int(token_delta * 0.3),  # Estimate
                                },
                                "session_total_tokens": current_tokens,
                                "session_total_cost": current_cost,
                            }
                            print(f"DEBUG STREAM: Emitting usage_update event: {usage_event}")
                            yield f"data: {json.dumps(usage_event)}\n\n"

                            last_tokens = current_tokens
                            last_cost = current_cost
                    else:
                        print(f"DEBUG STREAM: No state or state.values")

                # Check for approval gate pause
                if event.get("name") == "approval_gate":
                    state = await graph.aget_state(config)
                    if state and state.values.get("approval_pending"):
                        plan_data = {
                            "event": "approval_required",
                            "plan": state.values.get("current_plan"),
                        }
                        yield f"data: {json.dumps(plan_data)}\n\n"
                        return

            yield 'data: {"event": "done"}\n\n'
        except Exception as e:
            error_data = {"event": "error", "message": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/threads/{thread_id}/resume")
async def resume_stream(thread_id: str):
    """Resume streaming after approval."""

    async def event_generator():
        try:
            graph = await get_graph()
            config = {"configurable": {"thread_id": thread_id}}

            # Resume from last checkpoint with None input
            async for event in graph.astream_events(None, config, version="v2"):
                if event.get("event") in RELEVANT_EVENTS:
                    formatted = format_event(event)
                    yield f"data: {json.dumps(formatted)}\n\n"

            yield 'data: {"event": "done"}\n\n'
        except Exception as e:
            error_data = {"event": "error", "message": str(e)}
            yield f"data: {json.dumps(error_data)}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
