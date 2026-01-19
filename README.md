# Agent Factory

Multi-agent orchestration system with FastAPI backend, React frontend, and LangGraph/LangChain core.

## Overview

Agent Factory is a platform for building and orchestrating multiple AI agents. It provides:

- **Dynamic Tool Registry**: Create, manage, and dynamically load tools from a database
- **Agent Management**: Define agents with specific capabilities and tool access
- **Multi-Agent Orchestration**: LangGraph-based supervisor for coordinating multiple agents
- **Plan-and-Execute Flow**: Automatic query decomposition with human-in-the-loop approval
- **Streaming Execution**: Real-time SSE streaming of agent execution
- **Context Management**: Automatic context offloading and filesystem-based long-term memory
- **Cost Tracking**: Token usage monitoring with configurable alerts

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     React Frontend                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │   Chat   │ │   Plan   │ │ Progress │ │ Registry │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────┬───────────────────────────────────┘
                          │ SSE / REST
┌─────────────────────────▼───────────────────────────────────┐
│                     FastAPI Backend                          │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │  Tools   │ │  Agents  │ │ Threads  │ │  Stream  │       │
│  │   API    │ │   API    │ │   API    │ │   API    │       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                  LangGraph Orchestration                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐       │
│  │ Planner  │→│ Approval │→│ Executor │→│Synthesize│       │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘       │
└─────────────────────────────────────────────────────────────┘
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- OpenAI API key

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or `venv\Scripts\activate` on Windows

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run the server
uvicorn app.main:app --reload
```

The API will be available at http://localhost:8000

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The UI will be available at http://localhost:5173

## API Endpoints

### Tools

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/tools` | List all tools |
| POST | `/api/tools` | Create a tool |
| GET | `/api/tools/{id}` | Get tool details |
| PUT | `/api/tools/{id}` | Update a tool |
| DELETE | `/api/tools/{id}` | Delete a tool |

### Agents

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/agents` | List all agents |
| POST | `/api/agents` | Create an agent |
| GET | `/api/agents/{id}` | Get agent details |
| PUT | `/api/agents/{id}` | Update an agent |
| DELETE | `/api/agents/{id}` | Delete an agent |

### Threads

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/threads` | Create a new thread |
| GET | `/api/threads/{id}/state` | Get thread state |
| GET | `/api/threads/{id}/history` | Get thread history |
| POST | `/api/threads/{id}/approve` | Approve/reject plan |
| GET | `/api/threads/{id}/stream?query=...` | Stream execution (SSE) |
| GET | `/api/threads/{id}/resume` | Resume after approval (SSE) |

### Audit

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/audit` | List audit logs |
| GET | `/api/audit/{id}` | Get audit log entry |

## Configuration

Environment variables (set in `.env`):

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Required |
| `DATABASE_URL` | SQLite database URL | `sqlite+aiosqlite:///./data/agent_factory.db` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost:5173"]` |
| `COST_ALERT_THRESHOLD` | Cost alert threshold (USD) | `10.0` |
| `CONTEXT_OFFLOAD_THRESHOLD` | Context offload threshold (0-1) | `0.6` |
| `LANGCHAIN_TRACING_V2` | Enable LangSmith tracing | `true` |
| `LANGCHAIN_API_KEY` | LangSmith API key | Optional |

## Creating Tools

Tools are defined with:
- **Name**: Unique identifier
- **Description**: What the tool does (used for agent matching)
- **Parameters Schema**: JSON Schema for input validation
- **Implementation**: Python code with an `execute` function

Example:

```python
# Parameters Schema
{
    "properties": {
        "query": {"type": "string", "description": "Search query"}
    },
    "required": ["query"]
}

# Implementation
def execute(query):
    # Your implementation here
    return f"Results for: {query}"
```

## Creating Agents

Agents are defined with:
- **Name**: Unique identifier
- **Description**: Agent capabilities (used for task matching)
- **Tool IDs**: List of tools the agent can use
- **System Prompt**: Optional custom instructions

## Execution Flow

1. **User Query**: User submits a query through the chat interface
2. **Planning**: The planner decomposes the query into tasks and assigns agents
3. **Approval**: User reviews and approves/rejects the plan
4. **Execution**: Each task is executed by its assigned agent
5. **Synthesis**: Results are combined into a final response

## Development

### Running Tests

```bash
cd backend
pytest tests/ -v
```

### Project Structure

```
agent_factory/
├── backend/
│   ├── app/
│   │   ├── api/          # FastAPI routes
│   │   ├── core/         # LangGraph orchestration
│   │   ├── middleware/   # Custom middleware
│   │   ├── memory/       # Long-term memory
│   │   ├── models/       # SQLAlchemy models
│   │   ├── schemas/      # Pydantic schemas
│   │   └── tools/        # Tool registry
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/   # React components
│       ├── hooks/        # Custom hooks
│       ├── services/     # API clients
│       └── stores/       # Zustand stores
└── data/                 # SQLite databases and memories
```

## License

MIT
