"""Agent CRUD API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models.agent import Agent
from ..models.tool import Tool
from ..schemas.agent import AgentCreate, AgentUpdate, AgentResponse, AgentList

router = APIRouter()


@router.get("/agents", response_model=AgentList)
async def list_agents(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    """List all agents."""
    result = await db.execute(
        select(Agent).offset(skip).limit(limit).order_by(Agent.created_at.desc())
    )
    agents = result.scalars().all()

    count_result = await db.execute(select(func.count()).select_from(Agent))
    total = count_result.scalar()

    return AgentList(
        items=[AgentResponse.model_validate(a) for a in agents],
        total=total,
    )


@router.post("/agents", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    agent_data: AgentCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new agent."""
    # Check for duplicate name
    result = await db.execute(select(Agent).where(Agent.name == agent_data.name))
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Agent with name '{agent_data.name}' already exists",
        )

    # Validate tool IDs exist
    if agent_data.tool_ids:
        for tool_id in agent_data.tool_ids:
            tool_result = await db.execute(select(Tool).where(Tool.id == tool_id))
            if not tool_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Tool with id '{tool_id}' not found",
                )

    agent = Agent(**agent_data.model_dump())
    db.add(agent)
    await db.flush()
    await db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Get agent by ID."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent with id '{agent_id}' not found",
        )

    return AgentResponse.model_validate(agent)


@router.put("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    agent_data: AgentUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update an agent."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent with id '{agent_id}' not found",
        )

    # Check for duplicate name if name is being updated
    if agent_data.name and agent_data.name != agent.name:
        name_result = await db.execute(
            select(Agent).where(Agent.name == agent_data.name)
        )
        if name_result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Agent with name '{agent_data.name}' already exists",
            )

    # Validate tool IDs exist if being updated
    if agent_data.tool_ids is not None:
        for tool_id in agent_data.tool_ids:
            tool_result = await db.execute(select(Tool).where(Tool.id == tool_id))
            if not tool_result.scalar_one_or_none():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Tool with id '{tool_id}' not found",
                )

    update_data = agent_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(agent, field, value)

    await db.flush()
    await db.refresh(agent)
    return AgentResponse.model_validate(agent)


@router.delete("/agents/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_agent(
    agent_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete an agent (hard delete)."""
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent with id '{agent_id}' not found",
        )

    await db.delete(agent)
    return None
