"""Tests for threads API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_thread(client: AsyncClient):
    """Test creating a new thread."""
    response = await client.post("/api/threads")
    assert response.status_code == 200
    data = response.json()
    assert "thread_id" in data
    assert "created_at" in data
    assert len(data["thread_id"]) > 0


@pytest.mark.asyncio
async def test_get_thread_state_new(client: AsyncClient):
    """Test getting state of a new thread."""
    # Create a thread
    create_response = await client.post("/api/threads")
    thread_id = create_response.json()["thread_id"]

    # Get the state - should be empty for new thread
    response = await client.get(f"/api/threads/{thread_id}/state")
    assert response.status_code == 200
    data = response.json()
    assert "values" in data


@pytest.mark.asyncio
async def test_get_thread_history_new(client: AsyncClient):
    """Test getting history of a new thread."""
    # Create a thread
    create_response = await client.post("/api/threads")
    thread_id = create_response.json()["thread_id"]

    # Get the history - should be empty for new thread
    response = await client.get(f"/api/threads/{thread_id}/history")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
