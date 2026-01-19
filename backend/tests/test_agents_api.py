"""Tests for agents API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_agents_empty(client: AsyncClient):
    """Test listing agents when none exist."""
    response = await client.get("/api/agents")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_create_agent(client: AsyncClient):
    """Test creating a new agent."""
    agent_data = {
        "name": "test_agent",
        "description": "A test agent for processing tasks",
        "tool_ids": [],
        "system_prompt": "You are a helpful test agent.",
    }

    response = await client.post("/api/agents", json=agent_data)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "test_agent"
    assert data["description"] == "A test agent for processing tasks"
    assert data["tool_ids"] == []
    assert data["system_prompt"] == "You are a helpful test agent."
    assert "id" in data


@pytest.mark.asyncio
async def test_create_agent_with_tools(client: AsyncClient):
    """Test creating an agent with assigned tools."""
    # First create a tool
    tool_data = {
        "name": "agent_tool",
        "description": "Tool for agent",
        "parameters_schema": {},
        "implementation": "def execute(): return 'test'",
    }
    tool_response = await client.post("/api/tools", json=tool_data)
    tool_id = tool_response.json()["id"]

    # Create agent with the tool
    agent_data = {
        "name": "agent_with_tools",
        "description": "Agent with tools",
        "tool_ids": [tool_id],
    }

    response = await client.post("/api/agents", json=agent_data)
    assert response.status_code == 201
    data = response.json()
    assert tool_id in data["tool_ids"]


@pytest.mark.asyncio
async def test_create_agent_invalid_tool(client: AsyncClient):
    """Test creating an agent with non-existent tool ID fails."""
    agent_data = {
        "name": "invalid_tool_agent",
        "description": "Agent with invalid tool",
        "tool_ids": ["non-existent-tool-id"],
    }

    response = await client.post("/api/agents", json=agent_data)
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_create_agent_duplicate_name(client: AsyncClient):
    """Test that creating an agent with duplicate name fails."""
    agent_data = {
        "name": "duplicate_agent",
        "description": "First agent",
        "tool_ids": [],
    }

    response = await client.post("/api/agents", json=agent_data)
    assert response.status_code == 201

    # Try to create another with the same name
    response = await client.post("/api/agents", json=agent_data)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_update_agent(client: AsyncClient):
    """Test updating an agent."""
    # Create an agent first
    agent_data = {
        "name": "update_test_agent",
        "description": "Original description",
        "tool_ids": [],
    }
    create_response = await client.post("/api/agents", json=agent_data)
    agent_id = create_response.json()["id"]

    # Update the agent
    update_data = {"description": "Updated description"}
    response = await client.put(f"/api/agents/{agent_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Updated description"


@pytest.mark.asyncio
async def test_delete_agent(client: AsyncClient):
    """Test deleting an agent."""
    # Create an agent first
    agent_data = {
        "name": "delete_test_agent",
        "description": "Agent to delete",
        "tool_ids": [],
    }
    create_response = await client.post("/api/agents", json=agent_data)
    agent_id = create_response.json()["id"]

    # Delete the agent
    response = await client.delete(f"/api/agents/{agent_id}")
    assert response.status_code == 204

    # Verify it's gone
    response = await client.get(f"/api/agents/{agent_id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_tool_cleanup_on_delete(client: AsyncClient):
    """Test that deleting a tool removes it from agents."""
    # Create a tool
    tool_data = {
        "name": "cleanup_tool",
        "description": "Tool to be deleted",
        "parameters_schema": {},
        "implementation": "def execute(): return 'test'",
    }
    tool_response = await client.post("/api/tools", json=tool_data)
    tool_id = tool_response.json()["id"]

    # Create an agent with the tool
    agent_data = {
        "name": "cleanup_agent",
        "description": "Agent with tool to be deleted",
        "tool_ids": [tool_id],
    }
    agent_response = await client.post("/api/agents", json=agent_data)
    agent_id = agent_response.json()["id"]

    # Delete the tool
    await client.delete(f"/api/tools/{tool_id}")

    # Verify the agent no longer has the tool
    response = await client.get(f"/api/agents/{agent_id}")
    assert response.status_code == 200
    data = response.json()
    assert tool_id not in data["tool_ids"]
