import { useState } from 'react'
import { useMutation, useQueryClient, useQuery } from '@tanstack/react-query'
import { Agent, AgentCreate, agentsApi, toolsApi } from '../../services/api'

interface AgentWizardProps {
  agent: Agent | null
  onClose: () => void
}

export default function AgentWizard({ agent, onClose }: AgentWizardProps) {
  const [formData, setFormData] = useState<AgentCreate>({
    name: agent?.name || '',
    description: agent?.description || '',
    tool_ids: agent?.tool_ids || [],
    system_prompt: agent?.system_prompt || undefined,
  })
  const [error, setError] = useState<string | null>(null)

  const queryClient = useQueryClient()
  const { data: toolsData } = useQuery({
    queryKey: ['tools'],
    queryFn: toolsApi.list,
  })

  const createAgent = useMutation({
    mutationFn: (data: AgentCreate) => agentsApi.create(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })

  const updateAgent = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<AgentCreate> }) =>
      agentsApi.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })

  const handleSubmit = async () => {
    setError(null)
    try {
      if (agent) {
        await updateAgent.mutateAsync({ id: agent.id, data: formData })
      } else {
        await createAgent.mutateAsync(formData)
      }
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save agent')
    }
  }

  const toggleTool = (toolId: string) => {
    setFormData((prev) => ({
      ...prev,
      tool_ids: prev.tool_ids.includes(toolId)
        ? prev.tool_ids.filter((id) => id !== toolId)
        : [...prev.tool_ids, toolId],
    }))
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">
            {agent ? 'Edit Agent' : 'Create Agent'}
          </h2>
        </div>

        <div className="p-6 overflow-y-auto max-h-[60vh] space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Name</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="my_agent"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">Description</label>
            <textarea
              value={formData.description}
              onChange={(e) => setFormData({ ...formData, description: e.target.value })}
              rows={3}
              className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Describe what this agent does and its capabilities..."
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Tools</label>
            {toolsData?.items.length === 0 ? (
              <p className="text-sm text-gray-500">No tools available. Create tools first.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto border border-gray-200 rounded-lg p-3">
                {toolsData?.items.map((tool) => (
                  <label
                    key={tool.id}
                    className="flex items-start space-x-3 cursor-pointer hover:bg-gray-50 p-2 rounded"
                  >
                    <input
                      type="checkbox"
                      checked={formData.tool_ids.includes(tool.id)}
                      onChange={() => toggleTool(tool.id)}
                      className="mt-1"
                    />
                    <div>
                      <p className="font-medium text-gray-900">{tool.name}</p>
                      <p className="text-sm text-gray-500">{tool.description}</p>
                    </div>
                  </label>
                ))}
              </div>
            )}
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-700">
              System Prompt (Optional)
            </label>
            <textarea
              value={formData.system_prompt || ''}
              onChange={(e) =>
                setFormData({ ...formData, system_prompt: e.target.value || undefined })
              }
              rows={4}
              className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Custom system prompt for this agent..."
            />
            <p className="mt-1 text-sm text-gray-500">
              Leave empty to use the default prompt based on agent name and description.
            </p>
          </div>

          {error && (
            <div className="p-3 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-gray-200 flex justify-end space-x-3">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-700 hover:text-gray-900"
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={!formData.name || !formData.description || createAgent.isPending || updateAgent.isPending}
            className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
          >
            {createAgent.isPending || updateAgent.isPending ? 'Saving...' : 'Save Agent'}
          </button>
        </div>
      </div>
    </div>
  )
}
