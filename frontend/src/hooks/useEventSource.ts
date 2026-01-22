import { useState, useCallback, useRef } from 'react'
import { StreamEvent, StreamStatus, createEventStream, resumeEventStream } from '../services/stream'
import { useSessionStore } from '../stores/sessionStore'

interface UseEventSourceReturn {
  events: StreamEvent[]
  status: StreamStatus
  plan: unknown[] | null
  start: (threadId: string, query: string) => void
  resume: (threadId: string) => void
  stop: () => void
  clearEvents: () => void
}

export function useEventSource(): UseEventSourceReturn {
  const [events, setEvents] = useState<StreamEvent[]>([])
  const [status, setStatus] = useState<StreamStatus>('idle')
  const [plan, setPlan] = useState<unknown[] | null>(null)
  const cleanupRef = useRef<(() => void) | null>(null)
  const updateCost = useSessionStore((state) => state.updateCost)

  const stop = useCallback(() => {
    if (cleanupRef.current) {
      cleanupRef.current()
      cleanupRef.current = null
    }
  }, [])

  const clearEvents = useCallback(() => {
    setEvents([])
    setPlan(null)
    setStatus('idle')
  }, [])

  const start = useCallback((threadId: string, query: string) => {
    stop()
    setEvents([])
    setPlan(null)
    setStatus('streaming')

    cleanupRef.current = createEventStream(threadId, query, {
      onEvent: (event) => {
        setEvents((prev) => [...prev, event])
      },
      onApprovalRequired: (planData) => {
        setPlan(planData)
        setStatus('approval_required')
      },
      onComplete: () => {
        setStatus('done')
      },
      onError: () => {
        setStatus('error')
      },
      onUsage: (tokens, cost) => {
        console.log('[Token Tracking] useEventSource onUsage called:', { tokens, cost })
        updateCost(cost, tokens)
        console.log('[Token Tracking] updateCost called successfully')
      },
    })
  }, [stop])

  const resume = useCallback((threadId: string) => {
    stop()
    setStatus('streaming')

    cleanupRef.current = resumeEventStream(threadId, {
      onEvent: (event) => {
        setEvents((prev) => [...prev, event])
      },
      onComplete: () => {
        setStatus('done')
      },
      onError: () => {
        setStatus('error')
      },
      onUsage: (tokens, cost) => {
        console.log('[Token Tracking] useEventSource onUsage called:', { tokens, cost })
        updateCost(cost, tokens)
        console.log('[Token Tracking] updateCost called successfully')
      },
    })
  }, [stop])

  return {
    events,
    status,
    plan,
    start,
    resume,
    stop,
    clearEvents,
  }
}
