import { useSessionStore } from '../../stores/sessionStore'

export default function Header() {
  const { sessionCost, sessionTokens } = useSessionStore()

  return (
    <header className="bg-white border-b border-gray-200 px-4 py-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-3">
          <h1 className="text-xl font-semibold text-gray-900">Agent Factory</h1>
          <span className="text-sm text-gray-500">Multi-agent Orchestration</span>
        </div>
        <div className="flex items-center space-x-4">
          <div className="text-sm text-gray-600">
            <span className="font-medium">{sessionTokens.toLocaleString()}</span> tokens
          </div>
          <div className="text-sm text-gray-600">
            <span className="font-medium">${sessionCost.toFixed(4)}</span> cost
          </div>
        </div>
      </div>
    </header>
  )
}
