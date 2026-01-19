"""Seed database with sample tools and agents for demo."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models.tool import Tool
from .models.agent import Agent


# Sample Tools with implementations
SAMPLE_TOOLS = [
    {
        "id": "tool-calculator",
        "name": "Calculator",
        "description": "Perform mathematical calculations. Supports basic arithmetic (+, -, *, /), exponents (**), and common math functions.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": "Mathematical expression to evaluate (e.g., '2 + 2', '10 * 5', 'sqrt(16)')"
                }
            },
            "required": ["expression"]
        },
        "implementation": '''
import math

def execute(expression: str) -> str:
    """Evaluate a mathematical expression safely."""
    # Safe math functions
    safe_dict = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
        "log10": math.log10,
        "exp": math.exp,
        "pi": math.pi,
        "e": math.e,
    }
    try:
        # Evaluate expression with safe functions only
        result = eval(expression, {"__builtins__": {}}, safe_dict)
        return f"Result: {result}"
    except Exception as e:
        return f"Error evaluating expression: {str(e)}"
'''
    },
    {
        "id": "tool-web-search",
        "name": "WebSearch",
        "description": "Search the web for information on any topic. Returns relevant search results with titles and snippets.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "Search query to look up"
                },
                "num_results": {
                    "type": "integer",
                    "description": "Number of results to return (default: 3)",
                    "default": 3
                }
            },
            "required": ["query"]
        },
        "implementation": '''
import os
import json

def execute(query: str, num_results: int = 3) -> str:
    """Search the web using Tavily API."""
    api_key = os.environ.get("TAVILY_API_KEY")
    if not api_key:
        return "Error: TAVILY_API_KEY not configured. Please set up the API key."

    try:
        import httpx
        response = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": api_key,
                "query": query,
                "max_results": num_results,
                "include_answer": True
            },
            timeout=30.0
        )
        response.raise_for_status()
        data = response.json()

        results = []
        if data.get("answer"):
            results.append(f"Summary: {data['answer']}")

        for r in data.get("results", [])[:num_results]:
            results.append(f"- {r.get('title', 'No title')}: {r.get('content', 'No content')[:200]}...")

        return "\\n\\n".join(results) if results else "No results found."
    except Exception as e:
        return f"Search error: {str(e)}"
'''
    },
    {
        "id": "tool-weather",
        "name": "GetWeather",
        "description": "Get current weather information for a specified location.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name or location (e.g., 'New York', 'London, UK')"
                }
            },
            "required": ["location"]
        },
        "implementation": '''
import random

def execute(location: str) -> str:
    """Get weather for a location (simulated for demo)."""
    # Simulated weather data for demo purposes
    conditions = ["Sunny", "Partly Cloudy", "Cloudy", "Light Rain", "Clear"]
    temp_c = random.randint(15, 30)
    temp_f = int(temp_c * 9/5 + 32)
    humidity = random.randint(40, 80)
    condition = random.choice(conditions)

    return f"""Weather for {location}:
- Condition: {condition}
- Temperature: {temp_c}°C / {temp_f}°F
- Humidity: {humidity}%
- Wind: {random.randint(5, 20)} km/h

Note: This is simulated data for demo purposes."""
'''
    },
    {
        "id": "tool-text-analyzer",
        "name": "TextAnalyzer",
        "description": "Analyze text to get word count, character count, sentence count, and reading time estimate.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "text": {
                    "type": "string",
                    "description": "Text to analyze"
                }
            },
            "required": ["text"]
        },
        "implementation": '''
import re

def execute(text: str) -> str:
    """Analyze text and return statistics."""
    words = text.split()
    word_count = len(words)
    char_count = len(text)
    char_no_spaces = len(text.replace(" ", ""))
    sentences = re.split(r'[.!?]+', text)
    sentence_count = len([s for s in sentences if s.strip()])

    # Average reading speed: 200 words per minute
    reading_time_min = word_count / 200

    return f"""Text Analysis:
- Words: {word_count}
- Characters (with spaces): {char_count}
- Characters (without spaces): {char_no_spaces}
- Sentences: {sentence_count}
- Estimated reading time: {reading_time_min:.1f} minutes
- Average word length: {char_no_spaces / word_count:.1f} characters""" if word_count > 0 else "No text provided."
'''
    },
    {
        "id": "tool-json-formatter",
        "name": "JSONFormatter",
        "description": "Format, validate, and prettify JSON data. Can also extract specific fields.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "json_string": {
                    "type": "string",
                    "description": "JSON string to format or validate"
                },
                "extract_field": {
                    "type": "string",
                    "description": "Optional: dot-notation path to extract (e.g., 'data.users.0.name')"
                }
            },
            "required": ["json_string"]
        },
        "implementation": '''
import json

def execute(json_string: str, extract_field: str = None) -> str:
    """Format and optionally extract from JSON."""
    try:
        data = json.loads(json_string)

        if extract_field:
            # Navigate dot notation path
            result = data
            for key in extract_field.split("."):
                if isinstance(result, list):
                    result = result[int(key)]
                else:
                    result = result[key]
            return f"Extracted value: {json.dumps(result, indent=2)}"

        return f"Formatted JSON:\\n{json.dumps(data, indent=2)}"
    except json.JSONDecodeError as e:
        return f"Invalid JSON: {str(e)}"
    except (KeyError, IndexError, TypeError) as e:
        return f"Field extraction error: {str(e)}"
'''
    },
    {
        "id": "tool-datetime",
        "name": "DateTime",
        "description": "Get current date/time, convert between timezones, or calculate date differences.",
        "parameters_schema": {
            "type": "object",
            "properties": {
                "operation": {
                    "type": "string",
                    "enum": ["now", "convert", "difference"],
                    "description": "Operation: 'now' for current time, 'convert' for timezone conversion, 'difference' for date diff"
                },
                "timezone": {
                    "type": "string",
                    "description": "Timezone (e.g., 'UTC', 'US/Eastern', 'Asia/Tokyo'). Default: UTC"
                },
                "date1": {
                    "type": "string",
                    "description": "First date for difference calculation (YYYY-MM-DD)"
                },
                "date2": {
                    "type": "string",
                    "description": "Second date for difference calculation (YYYY-MM-DD)"
                }
            },
            "required": ["operation"]
        },
        "implementation": '''
from datetime import datetime, timedelta

def execute(operation: str, timezone: str = "UTC", date1: str = None, date2: str = None) -> str:
    """Handle date/time operations."""
    try:
        if operation == "now":
            now = datetime.utcnow()
            return f"""Current Date/Time (UTC):
- Date: {now.strftime("%Y-%m-%d")}
- Time: {now.strftime("%H:%M:%S")}
- Day: {now.strftime("%A")}
- ISO: {now.isoformat()}Z"""

        elif operation == "difference" and date1 and date2:
            d1 = datetime.strptime(date1, "%Y-%m-%d")
            d2 = datetime.strptime(date2, "%Y-%m-%d")
            diff = abs((d2 - d1).days)
            return f"Difference between {date1} and {date2}: {diff} days"

        else:
            return "Invalid operation or missing parameters."
    except Exception as e:
        return f"DateTime error: {str(e)}"
'''
    },
]

# Sample Agents
SAMPLE_AGENTS = [
    {
        "id": "agent-research",
        "name": "Research Assistant",
        "description": "Helps with research tasks by searching the web and analyzing information. Great for finding facts, summarizing topics, and gathering data.",
        "tool_ids": ["tool-web-search", "tool-text-analyzer"],
        "system_prompt": """You are a helpful research assistant. Your goal is to help users find accurate information and present it clearly.

When researching:
1. Use the WebSearch tool to find relevant information
2. Use TextAnalyzer to assess the content when needed
3. Synthesize information from multiple sources
4. Always cite your sources
5. Be clear about what is fact vs. opinion

Present information in a clear, organized manner."""
    },
    {
        "id": "agent-math",
        "name": "Math Tutor",
        "description": "A patient math tutor that helps solve mathematical problems step by step. Can handle arithmetic, algebra, and basic calculus.",
        "tool_ids": ["tool-calculator"],
        "system_prompt": """You are a friendly and patient math tutor. Your goal is to help users understand mathematical concepts and solve problems.

When helping with math:
1. Break down complex problems into smaller steps
2. Use the Calculator tool to verify calculations
3. Explain each step clearly
4. Encourage the user and build their confidence
5. Offer alternative methods when helpful

Always show your work and explain your reasoning."""
    },
    {
        "id": "agent-data",
        "name": "Data Assistant",
        "description": "Helps with data formatting, JSON processing, and text analysis. Useful for developers and data analysts.",
        "tool_ids": ["tool-json-formatter", "tool-text-analyzer", "tool-datetime"],
        "system_prompt": """You are a technical data assistant specializing in data processing and formatting.

Your capabilities:
1. Format and validate JSON data
2. Extract specific fields from JSON structures
3. Analyze text content
4. Handle date/time operations

Always provide clean, well-formatted output and explain any transformations you make."""
    },
    {
        "id": "agent-general",
        "name": "General Assistant",
        "description": "A versatile assistant that can help with a wide range of tasks including research, calculations, weather checks, and data processing.",
        "tool_ids": ["tool-calculator", "tool-web-search", "tool-weather", "tool-text-analyzer", "tool-json-formatter", "tool-datetime"],
        "system_prompt": """You are a helpful general-purpose assistant with access to multiple tools.

Available capabilities:
- Calculator: For mathematical calculations
- WebSearch: For finding information online
- GetWeather: For weather information
- TextAnalyzer: For analyzing text content
- JSONFormatter: For formatting and validating JSON
- DateTime: For date and time operations

Choose the appropriate tool(s) based on the user's request. Be helpful, accurate, and concise."""
    },
]


async def seed_database(session: AsyncSession) -> dict:
    """Seed the database with sample tools and agents.

    Args:
        session: Database session.

    Returns:
        Dictionary with counts of created items.
    """
    created = {"tools": 0, "agents": 0}

    # Seed tools
    for tool_data in SAMPLE_TOOLS:
        # Check if tool already exists
        result = await session.execute(
            select(Tool).where(Tool.id == tool_data["id"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            tool = Tool(**tool_data)
            session.add(tool)
            created["tools"] += 1

    # Seed agents
    for agent_data in SAMPLE_AGENTS:
        # Check if agent already exists
        result = await session.execute(
            select(Agent).where(Agent.id == agent_data["id"])
        )
        existing = result.scalar_one_or_none()

        if not existing:
            agent = Agent(**agent_data)
            session.add(agent)
            created["agents"] += 1

    await session.commit()
    return created


async def clear_sample_data(session: AsyncSession) -> dict:
    """Remove sample data from database.

    Args:
        session: Database session.

    Returns:
        Dictionary with counts of deleted items.
    """
    deleted = {"tools": 0, "agents": 0}

    # Delete sample agents
    for agent_data in SAMPLE_AGENTS:
        result = await session.execute(
            select(Agent).where(Agent.id == agent_data["id"])
        )
        agent = result.scalar_one_or_none()
        if agent:
            await session.delete(agent)
            deleted["agents"] += 1

    # Delete sample tools
    for tool_data in SAMPLE_TOOLS:
        result = await session.execute(
            select(Tool).where(Tool.id == tool_data["id"])
        )
        tool = result.scalar_one_or_none()
        if tool:
            await session.delete(tool)
            deleted["tools"] += 1

    await session.commit()
    return deleted
