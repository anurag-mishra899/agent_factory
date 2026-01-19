"""Pydantic schemas for Plan and Approval."""

from pydantic import BaseModel, Field
from typing import Any


class PlanStep(BaseModel):
    """Schema for a single plan step."""

    task: str = Field(..., description="Task description")
    agent_id: str = Field(..., description="ID of the agent assigned to this task")
    agent_name: str = Field(..., description="Name of the agent assigned")
    reasoning: str = Field(..., description="Explanation for agent selection")
    status: str = Field(default="pending", description="Step status: pending, running, completed, failed")
    result: Any | None = Field(default=None, description="Task result after completion")


class Plan(BaseModel):
    """Schema for a complete plan."""

    steps: list[PlanStep]
    current_step: int = Field(default=0)
    approval_pending: bool = Field(default=True)


class ApprovalRequest(BaseModel):
    """Schema for plan approval request."""

    approved: bool = Field(..., description="Whether the plan is approved")
    feedback: str | None = Field(None, description="Optional feedback for rejection")


class ThreadResponse(BaseModel):
    """Schema for thread creation response."""

    thread_id: str
    created_at: str


class ThreadState(BaseModel):
    """Schema for thread state response."""

    values: dict[str, Any]
    next: list[str] | None
    config: dict[str, Any]


class CheckpointHistory(BaseModel):
    """Schema for checkpoint history entry."""

    checkpoint_id: str
    values: dict[str, Any]
    next: list[str] | None
