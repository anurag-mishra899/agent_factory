import { useEffect } from 'react'
import { useTools, useDeleteTool } from '../../hooks/useTools'
import { useRegistryStore } from '../../stores/registryStore'
import ToolWizard from './ToolWizard'

export default function ToolList() {
  const { data, isLoading, error, refetch } = useTools()
  const deleteTool = useDeleteTool()
  const { isToolWizardOpen, openToolWizard, closeToolWizard, setTools, selectTool, selectedTool } =
    useRegistryStore()

  useEffect(() => {
    if (data?.items) {
      setTools(data.items)
    }
  }, [data, setTools])

  const handleDelete = async (id: string) => {
    if (!confirm('Are you sure you want to delete this tool?')) return
    await deleteTool.mutateAsync(id)
  }

  const handleEdit = (tool: NonNullable<typeof data>['items'][0]) => {
    selectTool(tool)
    openToolWizard()
  }

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-gray-500">Loading tools...</div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="bg-red-50 text-red-700 p-4 rounded-lg">
        Failed to load tools: {error.message}
      </div>
    )
  }

  return (
    <div className="bg-white rounded-lg shadow">
      <div className="px-4 py-3 border-b border-gray-200 flex items-center justify-between">
        <h2 className="text-lg font-semibold text-gray-900">Tools</h2>
        <button
          onClick={() => {
            selectTool(null)
            openToolWizard()
          }}
          className="px-3 py-1.5 bg-blue-600 text-white text-sm rounded-lg hover:bg-blue-700"
        >
          Add Tool
        </button>
      </div>

      {data?.items.length === 0 ? (
        <div className="p-8 text-center text-gray-500">
          No tools registered yet. Click "Add Tool" to create one.
        </div>
      ) : (
        <div className="divide-y divide-gray-200">
          {data?.items.map((tool) => (
            <div key={tool.id} className="p-4 hover:bg-gray-50">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="font-medium text-gray-900">{tool.name}</h3>
                  <p className="text-sm text-gray-600 mt-1">{tool.description}</p>
                  <p className="text-xs text-gray-400 mt-2">
                    Created: {new Date(tool.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex space-x-2">
                  <button
                    onClick={() => handleEdit(tool)}
                    className="text-sm text-blue-600 hover:text-blue-800"
                  >
                    Edit
                  </button>
                  <button
                    onClick={() => handleDelete(tool.id)}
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

      {isToolWizardOpen && (
        <ToolWizard
          tool={selectedTool}
          onClose={() => {
            closeToolWizard()
            refetch()
          }}
        />
      )}
    </div>
  )
}
