import { useState } from 'react'
import { StreamEvent } from '../../services/stream'

interface ExecutionDetailsProps {
  events: StreamEvent[]
  plan: Array<{ task: string; agent_name: string; reasoning: string }> | null
  isStreaming: boolean
}

interface ToolCall {
  name: string
  input: string
  output?: string
  status: 'running' | 'completed' | 'error'
}

interface AgentExecution {
  agentName: string
  task?: string
  status: 'running' | 'completed' | 'error'
  toolCalls: ToolCall[]
}

// Extract only relevant execution info from events
function parseExecutionInfo(
  events: StreamEvent[],
  plan: Array<{ task: string; agent_name: string; reasoning: string }> | null
): AgentExecution[] {
  const executions: AgentExecution[] = []
  let currentExecution: AgentExecution | null = null

  // Relevant event names to track
  const agentPatterns = ['executor', 'agent', 'react']
  const ignoredNames = [
    'RunnableSequence',
    'RunnableLambda',
    'Prompt',
    'PromptTemplate',
    'ChatPromptTemplate',
    'call_model',
    'should_continue',
    'check_execution_complete',
    'LangGraph',
  ]

  for (const event of events) {
    const eventName = event.name || ''

    // Skip ignored internal events
    if (ignoredNames.some((ignored) => eventName.includes(ignored))) {
      continue
    }

    // Detect agent/executor start
    if (event.event === 'on_chain_start') {
      const isAgent = agentPatterns.some((pattern) =>
        eventName.toLowerCase().includes(pattern)
      )

      if (isAgent || eventName === 'planner' || eventName === 'synthesizer') {
        // Find matching plan step to get agent name
        const planStep = plan?.find((p) =>
          eventName.toLowerCase().includes(p.agent_name.toLowerCase().replace(/\s+/g, ''))
        )

        currentExecution = {
          agentName: planStep?.agent_name || formatAgentName(eventName),
          task: planStep?.task,
          status: 'running',
          toolCalls: [],
        }
        executions.push(currentExecution)
      }
    }

    // Track tool calls
    if (event.event === 'on_tool_start') {
      const data = event.data as { input?: Record<string, unknown> }
      const toolCall: ToolCall = {
        name: eventName,
        input: formatInput(data?.input),
        status: 'running',
      }

      if (currentExecution) {
        currentExecution.toolCalls.push(toolCall)
      } else {
        // Tool call without agent context - create implicit execution
        const implicitExecution: AgentExecution = {
          agentName: 'Agent',
          status: 'running',
          toolCalls: [toolCall],
        }
        executions.push(implicitExecution)
        currentExecution = implicitExecution
      }
    }

    // Track tool results - match by tool name since events may come out of order
    if (event.event === 'on_tool_end') {
      const data = event.data as { output?: unknown }
      const output = formatOutput(data?.output)

      // Find the matching running tool call (search in all executions)
      for (const exec of executions) {
        const runningTool = exec.toolCalls.find(
          (t) => t.status === 'running' && t.name === eventName
        )
        if (runningTool) {
          runningTool.output = output
          runningTool.status = 'completed'
          break
        }
      }

      // Fallback: update the last running tool in current execution
      if (currentExecution) {
        const lastRunningTool = [...currentExecution.toolCalls].reverse().find(
          (t) => t.status === 'running'
        )
        if (lastRunningTool && !lastRunningTool.output) {
          lastRunningTool.output = output
          lastRunningTool.status = 'completed'
        }
      }
    }

    // Mark agent completion
    if (event.event === 'on_chain_end' && currentExecution) {
      if (eventName === currentExecution.agentName || eventName.includes('agent')) {
        currentExecution.status = 'completed'
      }
    }
  }

  // Deduplicate and clean up
  return executions.filter((exec) => exec.toolCalls.length > 0 || exec.agentName !== 'Agent')
}

function formatAgentName(name: string): string {
  // Convert technical names to readable format
  return name
    .replace(/([A-Z])/g, ' $1')
    .replace(/_/g, ' ')
    .replace(/^\s+/, '')
    .split(' ')
    .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
    .join(' ')
    .trim()
}

function formatInput(input: Record<string, unknown> | undefined): string {
  if (!input) return ''
  // Show only key parameters, not the full object
  const keys = Object.keys(input)
  if (keys.length === 1) {
    const value = input[keys[0]]
    return typeof value === 'string' ? value : JSON.stringify(value)
  }
  return JSON.stringify(input, null, 2)
}

function formatOutput(output: unknown): string {
  if (typeof output === 'string') return output
  if (output === null || output === undefined) return ''

  // Handle ToolMessage format: { type: "ToolMessage", content: "...", ... }
  if (typeof output === 'object') {
    const obj = output as Record<string, unknown>

    // Extract content from ToolMessage
    if (obj.content && typeof obj.content === 'string') {
      return obj.content
    }

    // Extract from nested output
    if (obj.output && typeof obj.output === 'string') {
      return obj.output
    }

    // Extract content from nested structure
    if (obj.output && typeof obj.output === 'object') {
      const nested = obj.output as Record<string, unknown>
      if (nested.content && typeof nested.content === 'string') {
        return nested.content
      }
    }
  }

  // Fallback to JSON but make it compact
  return JSON.stringify(output)
}

export default function ExecutionDetails({ events, plan, isStreaming }: ExecutionDetailsProps) {
  const [expanded, setExpanded] = useState(false)
  const executions = parseExecutionInfo(events, plan)

  // Count total tool calls
  const totalToolCalls = executions.reduce((sum, exec) => sum + exec.toolCalls.length, 0)

  if (events.length === 0 && !plan) {
    return null
  }

  // Determine what agents were used
  const agentNames = plan?.map((p) => p.agent_name) || executions.map((e) => e.agentName)
  const uniqueAgents = [...new Set(agentNames)].filter(Boolean)

  return (
    <div className="border border-gray-200 rounded-lg bg-white shadow-sm">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full px-4 py-2.5 flex items-center justify-between hover:bg-gray-50 transition-colors rounded-lg"
      >
        <div className="flex items-center space-x-3">
          {/* Status badge */}
          <span
            className={`px-2 py-0.5 rounded-full text-xs font-medium ${
              isStreaming
                ? 'bg-blue-100 text-blue-700'
                : 'bg-green-100 text-green-700'
            }`}
          >
            {isStreaming ? 'Running' : 'Done'}
          </span>

          {/* Agent summary */}
          <span className="text-sm text-gray-700">
            {uniqueAgents.length > 0 ? (
              <>
                <span className="font-medium">{uniqueAgents.join(', ')}</span>
                {totalToolCalls > 0 && (
                  <span className="text-gray-500 ml-1">
                    • {totalToolCalls} tool{totalToolCalls !== 1 ? 's' : ''} used
                  </span>
                )}
              </>
            ) : (
              'Processing...'
            )}
          </span>
        </div>

        <span className="text-gray-400 text-xs">
          {expanded ? '▲' : '▼'}
        </span>
      </button>

      {expanded && (
        <div className="border-t border-gray-100 px-4 py-3 space-y-3">
          {/* Plan Section */}
          {plan && plan.length > 0 && (
            <div>
              <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Plan
              </h4>
              <div className="space-y-1.5">
                {plan.map((step, idx) => (
                  <div
                    key={idx}
                    className="flex items-start space-x-2 text-sm"
                  >
                    <span className="text-gray-400 font-mono text-xs mt-0.5">
                      {idx + 1}.
                    </span>
                    <div>
                      <span className="font-medium text-gray-800">
                        {step.agent_name}
                      </span>
                      <span className="text-gray-500 ml-1">— {step.task}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Tool Calls Section */}
          {executions.some((e) => e.toolCalls.length > 0) && (
            <div>
              <h4 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2">
                Tool Calls
              </h4>
              <div className="space-y-2">
                {executions
                  .filter((exec) => exec.toolCalls.length > 0)
                  .map((exec, execIdx) => (
                    <div key={execIdx} className="space-y-1.5">
                      {exec.toolCalls.map((tool, toolIdx) => (
                        <div
                          key={toolIdx}
                          className="bg-gray-50 rounded-md p-2.5 text-sm"
                        >
                          <div className="flex items-center space-x-2">
                            {tool.status === 'running' ? (
                              <span className="w-2 h-2 bg-blue-500 rounded-full animate-pulse" />
                            ) : (
                              <span className="text-green-500 text-xs">✓</span>
                            )}
                            <span className="font-medium text-purple-700">
                              {tool.name}
                            </span>
                          </div>

                          {/* Input */}
                          {tool.input && (
                            <div className="mt-1.5 pl-4">
                              <span className="text-xs text-gray-500">Input: </span>
                              <span className="text-xs text-gray-700 font-mono">
                                {tool.input.length > 100
                                  ? tool.input.substring(0, 100) + '...'
                                  : tool.input}
                              </span>
                            </div>
                          )}

                          {/* Output */}
                          {tool.output && (
                            <div className="mt-1 pl-4">
                              <span className="text-xs text-gray-500">Result: </span>
                              <span className="text-xs text-gray-700">
                                {tool.output.length > 150
                                  ? tool.output.substring(0, 150) + '...'
                                  : tool.output}
                              </span>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  ))}
              </div>
            </div>
          )}

          {/* Show message if no tools were called */}
          {!executions.some((e) => e.toolCalls.length > 0) && !plan && (
            <p className="text-sm text-gray-500 italic">
              No tool calls in this execution
            </p>
          )}
        </div>
      )}
    </div>
  )
}
