import { useState, useCallback, useEffect } from 'react'
import { threadsApi } from '../services/api'

interface Session {
  threadId: string | null
  createdAt: string | null
}

const SESSION_KEY = 'agent_factory_session'

export function useSession() {
  const [session, setSession] = useState<Session>(() => {
    const stored = sessionStorage.getItem(SESSION_KEY)
    if (stored) {
      try {
        return JSON.parse(stored)
      } catch {
        return { threadId: null, createdAt: null }
      }
    }
    return { threadId: null, createdAt: null }
  })

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<Error | null>(null)

  useEffect(() => {
    if (session.threadId) {
      sessionStorage.setItem(SESSION_KEY, JSON.stringify(session))
    }
  }, [session])

  const createSession = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await threadsApi.create()
      const newSession: Session = {
        threadId: response.thread_id,
        createdAt: response.created_at,
      }
      setSession(newSession)
      return newSession
    } catch (err) {
      setError(err instanceof Error ? err : new Error('Failed to create session'))
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  const clearSession = useCallback(() => {
    setSession({ threadId: null, createdAt: null })
    sessionStorage.removeItem(SESSION_KEY)
  }, [])

  const ensureSession = useCallback(async () => {
    if (session.threadId) {
      return session
    }
    return createSession()
  }, [session, createSession])

  return {
    session,
    loading,
    error,
    createSession,
    clearSession,
    ensureSession,
  }
}
