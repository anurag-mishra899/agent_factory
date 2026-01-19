import { create } from 'zustand'
import { StreamEvent } from '../services/stream'

export interface ExecutionDetails {
  events: StreamEvent[]
  plan: Array<{ task: string; agent_name: string; reasoning: string }> | null
}

export interface Message {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  timestamp: Date
  executionDetails?: ExecutionDetails
}

interface ChatState {
  messages: Message[]
  isStreaming: boolean
  streamingContent: string
  addMessage: (message: Omit<Message, 'id' | 'timestamp'>) => void
  updateStreamingContent: (content: string) => void
  finalizeStreaming: () => void
  setStreaming: (isStreaming: boolean) => void
  clearMessages: () => void
}

export const useChatStore = create<ChatState>((set) => ({
  messages: [],
  isStreaming: false,
  streamingContent: '',

  addMessage: (message) =>
    set((state) => ({
      messages: [
        ...state.messages,
        {
          ...message,
          id: crypto.randomUUID(),
          timestamp: new Date(),
        },
      ],
    })),

  updateStreamingContent: (content) =>
    set({ streamingContent: content }),

  finalizeStreaming: () =>
    set((state) => {
      if (!state.streamingContent) return state
      return {
        messages: [
          ...state.messages,
          {
            id: crypto.randomUUID(),
            role: 'assistant',
            content: state.streamingContent,
            timestamp: new Date(),
          },
        ],
        streamingContent: '',
        isStreaming: false,
      }
    }),

  setStreaming: (isStreaming) =>
    set({ isStreaming }),

  clearMessages: () =>
    set({ messages: [], streamingContent: '', isStreaming: false }),
}))
