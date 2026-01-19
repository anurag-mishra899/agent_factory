const API_BASE = '/api'

export interface Tool {
  id: string
  name: string
  description: string
  parameters_schema: Record<string, unknown>
  implementation: string
  created_at: string
  updated_at: string
}

export interface ToolCreate {
  name: string
  description: string
  parameters_schema: Record<string, unknown>
  implementation: string
}

export interface Agent {
  id: string
  name: string
  description: string
  tool_ids: string[]
  system_prompt: string | null
  created_at: string
  updated_at: string
}

export interface AgentCreate {
  name: string
  description: string
  tool_ids: string[]
  system_prompt?: string
}

export interface PlanStep {
  task: string
  agent_id: string
  agent_name: string
  reasoning: string
  status: string
  result?: unknown
}

export interface ThreadResponse {
  thread_id: string
  created_at: string
}

export interface ThreadState {
  values: Record<string, unknown>
  next: string[] | null
  config: Record<string, unknown>
}

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  })

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }))
    throw new Error(error.detail || `HTTP ${response.status}`)
  }

  return response.json()
}

// Tools API
export const toolsApi = {
  list: () => fetchJson<{ items: Tool[]; total: number }>(`${API_BASE}/tools`),
  get: (id: string) => fetchJson<Tool>(`${API_BASE}/tools/${id}`),
  create: (data: ToolCreate) =>
    fetchJson<Tool>(`${API_BASE}/tools`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: Partial<ToolCreate>) =>
    fetchJson<Tool>(`${API_BASE}/tools/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (id: string) =>
    fetch(`${API_BASE}/tools/${id}`, { method: 'DELETE' }),
}

// Agents API
export const agentsApi = {
  list: () => fetchJson<{ items: Agent[]; total: number }>(`${API_BASE}/agents`),
  get: (id: string) => fetchJson<Agent>(`${API_BASE}/agents/${id}`),
  create: (data: AgentCreate) =>
    fetchJson<Agent>(`${API_BASE}/agents`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  update: (id: string, data: Partial<AgentCreate>) =>
    fetchJson<Agent>(`${API_BASE}/agents/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  delete: (id: string) =>
    fetch(`${API_BASE}/agents/${id}`, { method: 'DELETE' }),
}

// Threads API
export const threadsApi = {
  create: () => fetchJson<ThreadResponse>(`${API_BASE}/threads`, { method: 'POST' }),
  getState: (threadId: string) =>
    fetchJson<ThreadState>(`${API_BASE}/threads/${threadId}/state`),
  getHistory: (threadId: string) =>
    fetchJson<unknown[]>(`${API_BASE}/threads/${threadId}/history`),
  approve: (threadId: string, approved: boolean) =>
    fetchJson<{ status: string; thread_id: string }>(
      `${API_BASE}/threads/${threadId}/approve`,
      {
        method: 'POST',
        body: JSON.stringify({ approved }),
      }
    ),
}
