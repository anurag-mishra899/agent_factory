"""Tool CRUD API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.tool import Tool
from ..models.agent import Agent
from ..schemas.tool import ToolCreate, ToolUpdate, ToolResponse, ToolList

router = APIRouter()


@router.get("/tools", response_model=ToolList)
async def list_tools(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List all tools."""
    result = await db.execute(
        select(Tool).offset(skip).limit(limit).order_by(Tool.created_at.desc())
    )
    tools = result.scalars().all()

    count_result = await db.execute(select(func.count()).select_from(Tool))
    total = count_result.scalar()

    return ToolList(
        items=[ToolResponse.model_validate(t) for t in tools],
        total=total,
    )


@router.post("/tools", response_model=ToolResponse, status_code=status.HTTP_201_CREATED)
async def create_tool(
    tool_data: ToolCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new tool."""
    # Check for duplicate name
    result = await db.execute(select(Tool).where(Tool.name == tool_data.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Tool with name '{tool_data.name}' already exists",
        )

    tool = Tool(**tool_data.model_dump())
    db.add(tool)
    await db.flush()
    await db.refresh(tool)
    return ToolResponse.model_validate(tool)


@router.get("/tools/{tool_id}", response_model=ToolResponse)
async def get_tool(
    tool_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get tool by ID."""
    result = await db.execute(select(Tool).where(Tool.id == tool_id))
    tool = result.scalar_one_or_none()

    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool with id '{tool_id}' not found",
        )

    return ToolResponse.model_validate(tool)


@router.put("/tools/{tool_id}", response_model=ToolResponse)
async def update_tool(
    tool_id: str,
    tool_data: ToolUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a tool."""
    result = await db.execute(select(Tool).where(Tool.id == tool_id))
    tool = result.scalar_one_or_none()

    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool with id '{tool_id}' not found",
        )

    # Check for duplicate name if name is being updated
    if tool_data.name and tool_data.name != tool.name:
        name_result = await db.execute(
            select(Tool).where(Tool.name == tool_data.name)
        )
        if name_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Tool with name '{tool_data.name}' already exists",
            )

    update_data = tool_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(tool, field, value)

    await db.flush()
    await db.refresh(tool)
    return ToolResponse.model_validate(tool)


@router.delete("/tools/{tool_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tool(
    tool_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a tool and remove references from agents."""
    result = await db.execute(select(Tool).where(Tool.id == tool_id))
    tool = result.scalar_one_or_none()

    if not tool:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tool with id '{tool_id}' not found",
        )

    # Auto-cleanup: Remove tool references from all agents
    agents_result = await db.execute(select(Agent))
    agents = agents_result.scalars().all()

    for agent in agents:
        if tool_id in agent.tool_ids:
            agent.tool_ids = [tid for tid in agent.tool_ids if tid != tool_id]

    await db.delete(tool)
    return None
