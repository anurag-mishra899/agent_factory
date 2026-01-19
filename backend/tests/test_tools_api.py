"""Tests for tools API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_list_tools_empty(client: AsyncClient):
    """Test listing tools when none exist."""
    response = await client.get("/api/tools")
    assert response.status_code == 200
    data = response.json()
    assert data["items"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_create_tool(client: AsyncClient):
    """Test creating a new tool."""
    tool_data = {
        "name": "test_tool",
        "description": "A test tool",
        "parameters_schema": {
            "properties": {
                "input": {"type": "string", "description": "Input value"}
            },
            "required": ["input"],
        },
        "implementation": 'def execute(input):\n    return f"Got: {input}"',
    }

    response = await client.post("/api/tools", json=tool_data)
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "test_tool"
    assert data["description"] == "A test tool"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_tool_duplicate_name(client: AsyncClient):
    """Test that creating a tool with duplicate name fails."""
    tool_data = {
        "name": "duplicate_tool",
        "description": "First tool",
        "parameters_schema": {},
        "implementation": "def execute(): return 'first'",
    }

    response = await client.post("/api/tools", json=tool_data)
    assert response.status_code == 201

    # Try to create another with the same name
    tool_data["description"] = "Second tool"
    response = await client.post("/api/tools", json=tool_data)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_get_tool(client: AsyncClient):
    """Test getting a specific tool."""
    # Create a tool first
    tool_data = {
        "name": "get_test_tool",
        "description": "Tool for get test",
        "parameters_schema": {},
        "implementation": "def execute(): return 'test'",
    }
    create_response = await client.post("/api/tools", json=tool_data)
    tool_id = create_response.json()["id"]

    # Get the tool
    response = await client.get(f"/api/tools/{tool_id}")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "get_test_tool"


@pytest.mark.asyncio
async def test_get_tool_not_found(client: AsyncClient):
    """Test getting a non-existent tool."""
    response = await client.get("/api/tools/non-existent-id")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_tool(client: AsyncClient):
    """Test updating a tool."""
    # Create a tool first
    tool_data = {
        "name": "update_test_tool",
        "description": "Original description",
        "parameters_schema": {},
        "implementation": "def execute(): return 'original'",
    }
    create_response = await client.post("/api/tools", json=tool_data)
    tool_id = create_response.json()["id"]

    # Update the tool
    update_data = {"description": "Updated description"}
    response = await client.put(f"/api/tools/{tool_id}", json=update_data)
    assert response.status_code == 200
    data = response.json()
    assert data["description"] == "Updated description"
    assert data["name"] == "update_test_tool"  # Unchanged


@pytest.mark.asyncio
async def test_delete_tool(client: AsyncClient):
    """Test deleting a tool."""
    # Create a tool first
    tool_data = {
        "name": "delete_test_tool",
        "description": "Tool to delete",
        "parameters_schema": {},
        "implementation": "def execute(): return 'delete'",
    }
    create_response = await client.post("/api/tools", json=tool_data)
    tool_id = create_response.json()["id"]

    # Delete the tool
    response = await client.delete(f"/api/tools/{tool_id}")
    assert response.status_code == 204

    # Verify it's gone
    response = await client.get(f"/api/tools/{tool_id}")
    assert response.status_code == 404
