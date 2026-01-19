interface AgentActivityProps {
  eventsCount: number
  isActive: boolean
}

export default function AgentActivity({ eventsCount, isActive }: AgentActivityProps) {
  return (
    <div className="bg-gray-50 rounded-lg p-3">
      <h4 className="text-sm font-medium text-gray-700 mb-2">Activity</h4>
      <div className="space-y-2">
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Events processed</span>
          <span className="font-medium text-gray-900">{eventsCount}</span>
        </div>
        <div className="flex items-center justify-between text-sm">
          <span className="text-gray-600">Status</span>
          <span className={`font-medium ${isActive ? 'text-blue-600' : 'text-gray-500'}`}>
            {isActive ? 'Active' : 'Idle'}
          </span>
        </div>
      </div>

      {isActive && (
        <div className="mt-3">
          <div className="h-1 bg-gray-200 rounded-full overflow-hidden">
            <div className="h-full bg-blue-600 rounded-full animate-pulse w-1/2" />
          </div>
        </div>
      )}
    </div>
  )
}
