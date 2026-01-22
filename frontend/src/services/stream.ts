export interface StreamEvent {
  event: string
  name?: string
  data?: Record<string, unknown>
  run_id?: string
  usage_metadata?: {
    input_tokens?: number
    output_tokens?: number
    total_tokens?: number
  }
}

export type StreamStatus = 'idle' | 'streaming' | 'approval_required' | 'done' | 'error'

export interface StreamCallbacks {
  onEvent?: (event: StreamEvent) => void
  onApprovalRequired?: (plan: unknown[]) => void
  onComplete?: () => void
  onError?: (error: Error) => void
  onUsage?: (tokens: number, cost: number) => void
}

export function createEventStream(
  threadId: string,
  query: string,
  callbacks: StreamCallbacks
): () => void {
  const url = `/api/threads/${threadId}/stream?query=${encodeURIComponent(query)}`
  const eventSource = new EventSource(url)

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as StreamEvent

      if (data.event === 'done') {
        eventSource.close()
        callbacks.onComplete?.()
        return
      }

      if (data.event === 'error') {
        eventSource.close()
        callbacks.onError?.(new Error((data as { message?: string }).message || 'Stream error'))
        return
      }

      if (data.event === 'approval_required') {
        eventSource.close()
        callbacks.onApprovalRequired?.((data as { plan?: unknown[] }).plan || [])
        return
      }

      // Handle usage_update events from backend
      if (data.event === 'usage_update') {
        console.log('[Token Tracking] Received usage_update event:', data)
        const usageData = data as any
        if (usageData.usage_metadata?.total_tokens) {
          const tokens = usageData.usage_metadata.total_tokens
          const inputTokens = usageData.usage_metadata.input_tokens || 0
          const outputTokens = usageData.usage_metadata.output_tokens || 0
          // Simple cost calculation: $0.15 per 1M input tokens, $0.60 per 1M output tokens (gpt-4o-mini pricing)
          const cost = (inputTokens / 1_000_000) * 0.15 + (outputTokens / 1_000_000) * 0.60
          console.log('[Token Tracking] Calling onUsage with tokens:', tokens, 'cost:', cost)
          callbacks.onUsage?.(tokens, cost)
        }
        return  // Don't pass usage_update events to onEvent
      }

      // Handle usage metadata if present in regular events
      if (data.usage_metadata?.total_tokens) {
        const tokens = data.usage_metadata.total_tokens
        const inputTokens = data.usage_metadata.input_tokens || 0
        const outputTokens = data.usage_metadata.output_tokens || 0
        // Simple cost calculation: $0.15 per 1M input tokens, $0.60 per 1M output tokens (gpt-4o-mini pricing)
        const cost = (inputTokens / 1_000_000) * 0.15 + (outputTokens / 1_000_000) * 0.60
        callbacks.onUsage?.(tokens, cost)
      }

      callbacks.onEvent?.(data)
    } catch {
      // Ignore parse errors
    }
  }

  eventSource.onerror = () => {
    eventSource.close()
    callbacks.onError?.(new Error('Connection lost'))
  }

  // Return cleanup function
  return () => eventSource.close()
}

export function resumeEventStream(
  threadId: string,
  callbacks: StreamCallbacks
): () => void {
  const url = `/api/threads/${threadId}/resume`
  const eventSource = new EventSource(url)

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data) as StreamEvent

      if (data.event === 'done') {
        eventSource.close()
        callbacks.onComplete?.()
        return
      }

      if (data.event === 'error') {
        eventSource.close()
        callbacks.onError?.(new Error((data as { message?: string }).message || 'Stream error'))
        return
      }

      // Handle usage_update events from backend
      if (data.event === 'usage_update') {
        console.log('[Token Tracking] Received usage_update event:', data)
        const usageData = data as any
        if (usageData.usage_metadata?.total_tokens) {
          const tokens = usageData.usage_metadata.total_tokens
          const inputTokens = usageData.usage_metadata.input_tokens || 0
          const outputTokens = usageData.usage_metadata.output_tokens || 0
          // Simple cost calculation: $0.15 per 1M input tokens, $0.60 per 1M output tokens (gpt-4o-mini pricing)
          const cost = (inputTokens / 1_000_000) * 0.15 + (outputTokens / 1_000_000) * 0.60
          console.log('[Token Tracking] Calling onUsage with tokens:', tokens, 'cost:', cost)
          callbacks.onUsage?.(tokens, cost)
        }
        return  // Don't pass usage_update events to onEvent
      }

      // Handle usage metadata if present in regular events
      if (data.usage_metadata?.total_tokens) {
        const tokens = data.usage_metadata.total_tokens
        const inputTokens = data.usage_metadata.input_tokens || 0
        const outputTokens = data.usage_metadata.output_tokens || 0
        // Simple cost calculation: $0.15 per 1M input tokens, $0.60 per 1M output tokens (gpt-4o-mini pricing)
        const cost = (inputTokens / 1_000_000) * 0.15 + (outputTokens / 1_000_000) * 0.60
        callbacks.onUsage?.(tokens, cost)
      }

      callbacks.onEvent?.(data)
    } catch {
      // Ignore parse errors
    }
  }

  eventSource.onerror = () => {
    eventSource.close()
    callbacks.onError?.(new Error('Connection lost'))
  }

  return () => eventSource.close()
}
