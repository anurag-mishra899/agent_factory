export interface StreamEvent {
  event: string
  name?: string
  data?: Record<string, unknown>
  run_id?: string
}

export type StreamStatus = 'idle' | 'streaming' | 'approval_required' | 'done' | 'error'

export interface StreamCallbacks {
  onEvent?: (event: StreamEvent) => void
  onApprovalRequired?: (plan: unknown[]) => void
  onComplete?: () => void
  onError?: (error: Error) => void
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
