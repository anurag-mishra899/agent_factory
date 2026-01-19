import { useEffect } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { agentsApi, Agent } from '../../services/api'
import { useRegistryStore } from '../../stores/registryStore'
import AgentWizard from './AgentWizard'

export default function AgentList() {
  const queryClient = useQueryClient()
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['agents'],
    queryFn: agentsApi.list,
  })

  const deleteAgent = useMutation({
    mutationFn: (id: string) => agentsApi.delete(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })

  const { isAgentWizardOpen, openAgentWizard, closeAgentWizard, setAgents, selectAgent, selectedAgent } =
    useRegistryStore()

  useEffect(() => {
    if (data?.items) {
      setAgents(data.items)
    }
  }, [data, setAgents])

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this agent?')) return
    await deleteAgent.mutateAsync(id)
  }

  const handleEdit = (agent: Agent) => {
    selectAgent(agent)
    openAgentWizard()
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading agents...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-red-50 text-red-700 p-4 rounded-lg">
        Failed to load agents: {(error as Error).message}
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Agents</h2>
        <button
          onClick={() => {
            selectAgent(null)
            openAgentWizard()
          }}
          className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700"
        >
          Add Agent
        </button>
      </div>

      {data?.items.length === 0 ? (
        <div className="p-8 text-center text-gray-500">
          No agents registered yet. Click "Add Agent" to create one.
        </div>
      ) : (
        <div className="divide-y divide-gray-200">
          {data?.items.map((agent) => (
            <div key={agent.id} className="p-4 hover:bg-gray-50">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-medium text-gray-900">{agent.name}</h3>
                  <p className="text-sm text-gray-600 mt-1">{agent.description}</p>
                  <div className="flex items-center space-x-2 mt-2">
                    <span className="text-xs text-gray-500">
                      {agent.tool_ids.length} tool{agent.tool_ids.length !== 1 ? 's' : ''}
                    </span>
                    {agent.system_prompt && (
                      <span className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-gray-100 text-gray-600">
                        Custom prompt
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-400 mt-2">
                    Created: {new Date(agent.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex space-x-2">
                  <button
                    onClick={() => handleEdit(agent)}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDelete(agent.id)}
                    className="text-sm text-red-600 hover:text-red-800"
                  >
                    Delete
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {isAgentWizardOpen && (
        <AgentWizard
          agent={selectedAgent}
          onClose={() => {
            closeAgentWizard()
            refetch()
          }}
        />
      )}
    </div>
  )
}
