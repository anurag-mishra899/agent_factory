import { create } from 'zustand'
import { Tool, Agent } from '../services/api'

interface RegistryState {
  tools: Tool[]
  agents: Agent[]
  selectedTool: Tool | null
  selectedAgent: Agent | null
  isToolWizardOpen: boolean
  isAgentWizardOpen: boolean
  setTools: (tools: Tool[]) => void
  setAgents: (agents: Agent[]) => void
  selectTool: (tool: Tool | null) => void
  selectAgent: (agent: Agent | null) => void
  openToolWizard: () => void
  closeToolWizard: () => void
  openAgentWizard: () => void
  closeAgentWizard: () => void
}

export const useRegistryStore = create<RegistryState>((set) => ({
  tools: [],
  agents: [],
  selectedTool: null,
  selectedAgent: null,
  isToolWizardOpen: false,
  isAgentWizardOpen: false,

  setTools: (tools) => set({ tools }),
  setAgents: (agents) => set({ agents }),
  selectTool: (tool) => set({ selectedTool: tool }),
  selectAgent: (agent) => set({ selectedAgent: agent }),
  openToolWizard: () => set({ isToolWizardOpen: true }),
  closeToolWizard: () => set({ isToolWizardOpen: false, selectedTool: null }),
  openAgentWizard: () => set({ isAgentWizardOpen: true }),
  closeAgentWizard: () => set({ isAgentWizardOpen: false, selectedAgent: null }),
}))
