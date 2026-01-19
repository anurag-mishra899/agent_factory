import PlanStep from './PlanStep'
import ApprovalButtons from './ApprovalButtons'

interface PlanStep {
  task: string
  agent_name: string
  reasoning: string
}

interface PlanViewProps {
  plan: PlanStep[]
  onApprove: () => void
  onReject: () => void
}

export default function PlanView({ plan, onApprove, onReject }: PlanViewProps) {
  return (
    <div className="flex-1 overflow-y-auto p-4">
      <div className="max-w-2xl mx-auto">
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-4">
          <h2 className="text-lg font-semibold text-blue-900">Execution Plan</h2>
          <p className="text-sm text-blue-700 mt-1">
            Review the proposed plan before execution. You can approve or reject it.
          </p>
        </div>

        <div className="space-y-3">
          {plan.map((step, index) => (
            <PlanStep
              key={index}
              index={index}
              task={step.task}
              agentName={step.agent_name}
              reasoning={step.reasoning}
            />
          ))}
        </div>

        <ApprovalButtons onApprove={onApprove} onReject={onReject} />
      </div>
    </div>
  )
}
