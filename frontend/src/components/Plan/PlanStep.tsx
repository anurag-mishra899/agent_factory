interface PlanStepProps {
  index: number
  task: string
  agentName: string
  reasoning: string
}

export default function PlanStep({ index, task, agentName, reasoning }: PlanStepProps) {
  return (
    <div className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm">
      <div className="flex items-start space-x-3">
        <div className="flex-shrink-0 w-8 h-8 bg-blue-100 text-blue-700 rounded-full flex items-center justify-center font-semibold">
          {index + 1}
        </div>
        <div className="flex-1 min-w-0">
          <h3 className="font-medium text-gray-900">{task}</h3>
          <div className="mt-2 flex items-center space-x-2">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
              {agentName}
            </span>
          </div>
          <p className="mt-2 text-sm text-gray-600">{reasoning}</p>
        </div>
      </div>
    </div>
  )
}
