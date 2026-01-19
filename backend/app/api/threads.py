"""Thread management API endpoints."""

import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, status

from ..schemas.plan import ApprovalRequest, ThreadResponse, ThreadState, CheckpointHistory
from ..core.supervisor import get_graph

router = APIRouter()


@router.post("/threads", response_model=ThreadResponse)
async def create_thread():
    """Create a new conversation thread."""
    thread_id = str(uuid.uuid4())
    return ThreadResponse(
        thread_id=thread_id,
        created_at=datetime.utcnow().isoformat(),
    )


@router.get("/threads/{thread_id}/state")
async def get_thread_state(thread_id: str):
    """Get current state of a thread."""
    try:
        graph = await get_graph()
        config = {"configurable": {"thread_id": thread_id}}
        state = await graph.aget_state(config)

        if state is None or state.values is None:
            return {"values": {}, "next": None, "config": config}

        return {
            "values": state.values,
            "next": state.next,
            "config": state.config,
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get thread state: {str(e)}",
        )


@router.get("/threads/{thread_id}/history")
async def get_thread_history(thread_id: str):
    """Get checkpoint history for a thread."""
    try:
        graph = await get_graph()
        config = {"configurable": {"thread_id": thread_id}}
        history = []

        async for h in graph.aget_state_history(config):
            history.append({
                "checkpoint_id": h.config.get("configurable", {}).get("checkpoint_id"),
                "values": h.values,
                "next": h.next,
            })

        return history
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get thread history: {str(e)}",
        )


@router.post("/threads/{thread_id}/approve")
async def approve_plan(thread_id: str, request: ApprovalRequest):
    """Approve or reject plan, then resume execution."""
    try:
        graph = await get_graph()
        config = {"configurable": {"thread_id": thread_id}}

        # Update state using LangGraph's native method
        await graph.aupdate_state(
            config,
            {
                "approval_response": "approved" if request.approved else "rejected",
                "approval_pending": False,
            },
        )

        return {"status": "updated", "thread_id": thread_id, "approved": request.approved}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update approval: {str(e)}",
        )
