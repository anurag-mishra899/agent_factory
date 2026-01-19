import { useState } from 'react'
import { useCreateTool, useUpdateTool } from '../../hooks/useTools'
import { Tool, ToolCreate } from '../../services/api'

interface ToolWizardProps {
  tool: Tool | null
  onClose: () => void
}

type Step = 1 | 2 | 3 | 4

export default function ToolWizard({ tool, onClose }: ToolWizardProps) {
  const [step, setStep] = useState<Step>(1)
  const [formData, setFormData] = useState<ToolCreate>({
    name: tool?.name || '',
    description: tool?.description || '',
    parameters_schema: tool?.parameters_schema || { properties: {}, required: [] },
    implementation: tool?.implementation || 'def execute(**kwargs):\n    # Your implementation here\n    return "result"',
  })
  const [error, setError] = useState<string | null>(null)

  const createTool = useCreateTool()
  const updateTool = useUpdateTool()

  const handleSubmit = async () => {
    setError(null)
    try {
      if (tool) {
        await updateTool.mutateAsync({ id: tool.id, data: formData })
      } else {
        await createTool.mutateAsync(formData)
      }
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to save tool')
    }
  }

  const stepTitles = ['Name & Description', 'Parameters', 'Implementation', 'Review']

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg shadow-xl w-full max-w-2xl max-h-[90vh] overflow-hidden">
        <div className="px-6 py-4 border-b border-gray-200">
          <h2 className="text-lg font-semibold text-gray-900">
            {tool ? 'Edit Tool' : 'Create Tool'}
          </h2>
          <div className="flex mt-4 space-x-2">
            {[1, 2, 3, 4].map((s) => (
              <div
                key={s}
                className={`flex-1 h-1 rounded-full ${
                  s <= step ? 'bg-blue-600' : 'bg-gray-200'
                }`}
              />
            ))}
          </div>
          <p className="text-sm text-gray-500 mt-2">
            Step {step}: {stepTitles[step - 1]}
          </p>
        </div>

        <div className="p-6 overflow-y-auto max-h-[60vh]">
          {step === 1 && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">Name</label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="my_tool"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700">Description</label>
                <textarea
                  value={formData.description}
                  onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                  rows={3}
                  className="mt-1 block w-full rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Describe what this tool does..."
                />
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Parameters Schema (JSON)
                </label>
                <textarea
                  value={JSON.stringify(formData.parameters_schema, null, 2)}
                  onChange={(e) => {
                    try {
                      const schema = JSON.parse(e.target.value)
                      setFormData({ ...formData, parameters_schema: schema })
                      setError(null)
                    } catch {
                      setError('Invalid JSON')
                    }
                  }}
                  rows={10}
                  className="mt-1 block w-full font-mono text-sm rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <p className="text-sm text-gray-500">
                Define parameters using JSON Schema format with "properties" and "required" fields.
              </p>
            </div>
          )}

          {step === 3 && (
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700">
                  Implementation (Python)
                </label>
                <textarea
                  value={formData.implementation}
                  onChange={(e) => setFormData({ ...formData, implementation: e.target.value })}
                  rows={15}
                  className="mt-1 block w-full font-mono text-sm rounded-lg border border-gray-300 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <p className="text-sm text-gray-500">
                Define an "execute" function that takes keyword arguments matching your parameters.
              </p>
            </div>
          )}

          {step === 4 && (
            <div className="space-y-4">
              <div className="bg-gray-50 rounded-lg p-4">
                <h3 className="font-medium text-gray-900">{formData.name}</h3>
                <p className="text-sm text-gray-600 mt-1">{formData.description}</p>
              </div>
              <div>
                <h4 className="text-sm font-medium text-gray-700">Parameters</h4>
                <pre className="mt-1 p-3 bg-gray-50 rounded-lg text-sm overflow-x-auto">
                  {JSON.stringify(formData.parameters_schema, null, 2)}
                </pre>
              </div>
              <div>
                <h4 className="text-sm font-medium text-gray-700">Implementation</h4>
                <pre className="mt-1 p-3 bg-gray-50 rounded-lg text-sm overflow-x-auto">
                  {formData.implementation}
                </pre>
              </div>
            </div>
          )}

          {error && (
            <div className="mt-4 p-3 bg-red-50 text-red-700 text-sm rounded-lg">{error}</div>
          )}
        </div>

        <div className="px-6 py-4 border-t border-gray-200 flex justify-between">
          <button
            onClick={onClose}
            className="px-4 py-2 text-gray-700 hover:text-gray-900"
          >
            Cancel
          </button>
          <div className="flex space-x-3">
            {step > 1 && (
              <button
                onClick={() => setStep((step - 1) as Step)}
                className="px-4 py-2 border border-gray-300 rounded-lg hover:bg-gray-50"
              >
                Back
              </button>
            )}
            {step < 4 ? (
              <button
                onClick={() => setStep((step + 1) as Step)}
                disabled={step === 1 && (!formData.name || !formData.description)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
              >
                Next
              </button>
            ) : (
              <button
                onClick={handleSubmit}
                disabled={createTool.isPending || updateTool.isPending}
                className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 disabled:opacity-50"
              >
                {createTool.isPending || updateTool.isPending ? 'Saving...' : 'Save Tool'}
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
