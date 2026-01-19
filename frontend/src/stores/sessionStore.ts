import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface PlanStep {
  task: string
  agent_id: string
  agent_name: string
  reasoning: string
  status: string
}

interface SessionState {
  threadId: string | null
  currentPlan: PlanStep[] | null
  approvalPending: boolean
  sessionCost: number
  sessionTokens: number
  setThreadId: (threadId: string) => void
  setPlan: (plan: PlanStep[] | null) => void
  setApprovalPending: (pending: boolean) => void
  updateCost: (cost: number, tokens: number) => void
  clearSession: () => void
}

export const useSessionStore = create<SessionState>()(
  persist(
    (set) => ({
      threadId: null,
      currentPlan: null,
      approvalPending: false,
      sessionCost: 0,
      sessionTokens: 0,

      setThreadId: (threadId) => set({ threadId }),

      setPlan: (plan) => set({ currentPlan: plan }),

      setApprovalPending: (pending) => set({ approvalPending: pending }),

      updateCost: (cost, tokens) =>
        set((state) => ({
          sessionCost: state.sessionCost + cost,
          sessionTokens: state.sessionTokens + tokens,
        })),

      clearSession: () =>
        set({
          threadId: null,
          currentPlan: null,
          approvalPending: false,
          sessionCost: 0,
          sessionTokens: 0,
        }),
    }),
    {
      name: 'agent-factory-session',
      partialize: (state) => ({ threadId: state.threadId }),
    }
  )
)
