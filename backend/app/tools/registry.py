"""Tool registry for managing and loading tools."""

from typing import Any
from langchain_core.tools import BaseTool
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import async_session_maker
from ..models.tool import Tool as ToolModel
from .dynamic import create_tool_from_schema


class ToolRegistry:
    """Registry for managing LangChain tools loaded from database."""

    def __init__(self):
        self._tools: dict[str, BaseTool] = {}
        self._tool_models: dict[str, ToolModel] = {}

    async def load_all(self) -> None:
        """Load all tools from database."""
        async with async_session_maker() as session:
            result = await session.execute(select(ToolModel))
            tools = result.scalars().all()

            self._tools.clear()
            self._tool_models.clear()

            for tool_model in tools:
                try:
                    langchain_tool = create_tool_from_schema(tool_model)
                    self._tools[tool_model.id] = langchain_tool
                    self._tool_models[tool_model.id] = tool_model
                except Exception as e:
                    print(f"Failed to load tool {tool_model.name}: {e}")

    async def get_tool(self, tool_id: str) -> BaseTool | None:
        """Get a tool by ID."""
        if tool_id not in self._tools:
            await self.load_all()
        return self._tools.get(tool_id)

    async def get_tools_by_ids(self, tool_ids: list[str]) -> list[BaseTool]:
        """Get multiple tools by their IDs."""
        tools = []
        for tool_id in tool_ids:
            tool = await self.get_tool(tool_id)
            if tool:
                tools.append(tool)
        return tools

    async def get_all_tools(self) -> list[BaseTool]:
        """Get all registered tools."""
        await self.load_all()
        return list(self._tools.values())

    async def get_tool_descriptions(self) -> list[dict[str, Any]]:
        """Get descriptions of all tools for agent matching."""
        await self.load_all()
        return [
            {
                "id": tool_id,
                "name": tool.name,
                "description": tool.description,
            }
            for tool_id, tool in self._tools.items()
        ]

    def clear(self) -> None:
        """Clear the registry cache."""
        self._tools.clear()
        self._tool_models.clear()


# Singleton instance
_registry: ToolRegistry | None = None


async def get_tool_registry() -> ToolRegistry:
    """Get the singleton tool registry instance."""
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
        await _registry.load_all()
    return _registry
