import { useState } from 'react'
import { StreamStatus } from '../../services/stream'
import AgentActivity from './AgentActivity'

interface ProgressHeaderProps {
  status: StreamStatus
  eventsCount: number
}

export default function ProgressHeader({ status, eventsCount }: ProgressHeaderProps) {
  const [expanded, setExpanded] = useState(false)

  const statusConfig = {
    idle: { label: 'Ready', color: 'bg-gray-100 text-gray-700' },
    streaming: { label: 'Processing...', color: 'bg-blue-100 text-blue-700' },
    approval_required: { label: 'Awaiting Approval', color: 'bg-yellow-100 text-yellow-700' },
    done: { label: 'Complete', color: 'bg-green-100 text-green-700' },
    error: { label: 'Error', color: 'bg-red-100 text-red-700' },
  }

  const config = statusConfig[status]

  return (
    <div className="border-b border-gray-200">
      <div
        className="px-4 py-3 flex items-center justify-between cursor-pointer hover:bg-gray-50"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center space-x-3">
          <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${config.color}`}>
            {config.label}
          </span>
          {status === 'streaming' && (
            <span className="text-sm text-gray-500">
              {eventsCount} events processed
            </span>
          )}
        </div>
        <button className="text-gray-400 hover:text-gray-600">
          {expanded ? '▲' : '▼'}
        </button>
      </div>

      {expanded && (
        <div className="px-4 pb-3">
          <AgentActivity eventsCount={eventsCount} isActive={status === 'streaming'} />
        </div>
      )}
    </div>
  )
}
