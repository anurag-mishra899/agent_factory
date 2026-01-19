"""Pydantic schemas for Tool API."""

from datetime import datetime
from pydantic import BaseModel, Field
from typing import Any


class ToolBase(BaseModel):
    """Base schema for Tool."""

    name: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    parameters_schema: dict[str, Any] = Field(default_factory=dict)
    implementation: str = Field(..., min_length=1)


class ToolCreate(ToolBase):
    """Schema for creating a Tool."""
    pass


class ToolUpdate(BaseModel):
    """Schema for updating a Tool."""

    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = Field(None, min_length=1)
    parameters_schema: dict[str, Any] | None = None
    implementation: str | None = Field(None, min_length=1)


class ToolResponse(ToolBase):
    """Schema for Tool response."""

    id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ToolList(BaseModel):
    """Schema for list of Tools."""

    items: list[ToolResponse]
    total: int
