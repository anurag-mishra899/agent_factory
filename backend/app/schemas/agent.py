"""Pydantic schemas for Agent API."""

from datetime import datetime
from pydantic import BaseModel, Field


class AgentBase(BaseModel):
    """Base schema for Agent."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    tool_ids: list[str] = Field(default_factory=list)
    system_prompt: str | None = None


class AgentCreate(AgentBase):
    """Schema for creating an Agent."""
    pass


class AgentUpdate(BaseModel):
    """Schema for updating an Agent."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = Field(None, min_length=1)
    tool_ids: list[str] | None = None
    system_prompt: str | None = None


class AgentResponse(AgentBase):
    """Schema for Agent response."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AgentList(BaseModel):
    """Schema for list of Agents."""

    items: list[AgentResponse]
    total: int
