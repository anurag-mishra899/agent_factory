import { useState, useEffect, useRef } from 'react'
import MessageList from './MessageList'
import MessageInput from './MessageInput'
import PlanView from '../Plan/PlanView'
import { useChatStore } from '../../stores/chatStore'
import { useSessionStore } from '../../stores/sessionStore'
import { useSession } from '../../hooks/useSession'
import { useEventSource } from '../../hooks/useEventSource'
import { threadsApi } from '../../services/api'
import { StreamEvent } from '../../services/stream'

export default function ChatContainer() {
  const { messages, addMessage, setStreaming } = useChatStore()
  const { setPlan, setApprovalPending } = useSessionStore()
  const { ensureSession, session } = useSession()
  const { events, status, plan, start, resume, clearEvents } = useEventSource()
  const [error, setError] = useState<string | null>(null)
  const [currentPlan, setCurrentPlan] = useState<Array<{ task: string; agent_name: string; reasoning: string }> | null>(null)
  const processedRef = useRef(false)

  const handleSend = async (content: string) => {
    setError(null)
    setCurrentPlan(null)
    processedRef.current = false

    addMessage({ role: 'user', content })
    setStreaming(true)

    try {
      const { threadId } = await ensureSession()
      if (!threadId) throw new Error('Failed to create session')

      start(threadId, content)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to send message')
      setStreaming(false)
    }
  }

  const handleApprove = async (approved: boolean) => {
    if (!session.threadId) return

    try {
      await threadsApi.approve(session.threadId, approved)
      setApprovalPending(false)

      if (approved) {
        // Store the plan before resuming
        if (plan) {
          setCurrentPlan(plan as Array<{ task: string; agent_name: string; reasoning: string }>)
        }
        resume(session.threadId)
      } else {
        setPlan(null)
        setCurrentPlan(null)
        addMessage({
          role: 'system',
          content: 'Plan rejected. Please provide a new query.',
        })
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to process approval')
    }
  }

  // Extract final response from synthesizer or chain end events
  const extractFinalResponse = (eventsList: StreamEvent[]): string => {
    // First try to get from synthesizer
    const synthesizerResponse = eventsList
      .filter((e) => e.event === 'on_chain_end' && e.name === 'synthesizer')
      .map((e) => {
        const data = e.data as { output?: { final_response?: string } }
        return data?.output?.final_response || ''
      })
      .join('')

    if (synthesizerResponse) return synthesizerResponse

    // Fallback: Get streaming content from chat model
    const streamingContent = eventsList
      .filter((e) => e.event === 'on_chat_model_stream')
      .map((e) => {
        const data = e.data as { chunk?: { content?: string } | string }
        if (typeof data?.chunk === 'string') return data.chunk
        return data?.chunk?.content || ''
      })
      .join('')

    return streamingContent
  }

  // Finalize streaming when done - add message WITH execution details
  useEffect(() => {
    if (status === 'done' && !processedRef.current) {
      processedRef.current = true
      const responseContent = extractFinalResponse(events)

      if (responseContent) {
        // Add message with execution details attached
        addMessage({
          role: 'assistant',
          content: responseContent,
          executionDetails: {
            events: [...events],
            plan: currentPlan,
          },
        })
      }

      setStreaming(false)
      setCurrentPlan(null)
      clearEvents()
    }
  }, [status, events, currentPlan, addMessage, setStreaming, clearEvents])

  // Store plan when approval is required
  useEffect(() => {
    if (status === 'approval_required' && plan) {
      setCurrentPlan(plan as Array<{ task: string; agent_name: string; reasoning: string }>)
    }
  }, [status, plan])

  // Show plan if approval required
  const showPlan = status === 'approval_required' && plan

  return (
    <div className="flex flex-col h-full bg-gray-50 rounded-lg shadow">
      <div className="flex-1 overflow-hidden flex flex-col">
        {showPlan ? (
          <PlanView
            plan={plan as Array<{ task: string; agent_name: string; reasoning: string }>}
            onApprove={() => handleApprove(true)}
            onReject={() => handleApprove(false)}
          />
        ) : (
          <MessageList
            messages={messages}
            isLoading={status === 'streaming'}
            currentEvents={status === 'streaming' ? events : []}
            currentPlan={status === 'streaming' ? currentPlan : null}
          />
        )}
      </div>

      {error && (
        <div className="px-4 py-2 bg-red-50 text-red-700 text-sm border-t border-red-100">
          {error}
        </div>
      )}

      <div className="border-t border-gray-200 bg-white">
        <MessageInput
          onSend={handleSend}
          disabled={status === 'streaming' || status === 'approval_required'}
        />
      </div>
    </div>
  )
}
