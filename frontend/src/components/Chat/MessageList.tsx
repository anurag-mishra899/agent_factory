import { useEffect, useRef } from 'react'
import { Message } from '../../stores/chatStore'
import { StreamEvent } from '../../services/stream'
import MarkdownRenderer from './MarkdownRenderer'
import ExecutionDetails from '../Progress/ExecutionDetails'

interface MessageListProps {
  messages: Message[]
  isLoading?: boolean
  currentEvents?: StreamEvent[]
  currentPlan?: Array<{ task: string; agent_name: string; reasoning: string }> | null
}

export default function MessageList({
  messages,
  isLoading = false,
  currentEvents = [],
  currentPlan = null,
}: MessageListProps) {
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isLoading, currentEvents.length])

  if (messages.length === 0 && !isLoading) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-500">
        <div className="text-center">
          <p className="text-lg font-medium">Welcome to Agent Factory</p>
          <p className="text-sm mt-1">Send a message to start orchestrating agents</p>
        </div>
      </div>
    )
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.map((message) => (
        <div key={message.id} className="space-y-2">
          {/* User message */}
          {message.role === 'user' && (
            <div className="flex justify-end">
              <div className="max-w-[80%] rounded-lg px-4 py-3 bg-blue-600 text-white">
                <p className="whitespace-pre-wrap">{message.content}</p>
                <p className="text-xs mt-2 opacity-70">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            </div>
          )}

          {/* System message */}
          {message.role === 'system' && (
            <div className="flex justify-start">
              <div className="max-w-[80%] rounded-lg px-4 py-3 bg-yellow-50 text-yellow-800 border border-yellow-200">
                <MarkdownRenderer content={message.content} className="text-yellow-800" />
                <p className="text-xs mt-2 text-yellow-600">
                  {message.timestamp.toLocaleTimeString()}
                </p>
              </div>
            </div>
          )}

          {/* Assistant message with execution details */}
          {message.role === 'assistant' && (
            <div className="flex justify-start">
              <div className="max-w-[85%] space-y-2">
                {/* Execution Details Dropdown - per message */}
                {message.executionDetails && (
                  message.executionDetails.events.length > 0 || message.executionDetails.plan
                ) && (
                  <ExecutionDetails
                    events={message.executionDetails.events}
                    plan={message.executionDetails.plan}
                    isStreaming={false}
                  />
                )}

                {/* Response content */}
                <div className="bg-white border border-gray-200 shadow-sm rounded-lg px-4 py-3 text-gray-900">
                  <MarkdownRenderer content={message.content} className="text-gray-900" />
                  <p className="text-xs mt-2 text-gray-400">
                    {message.timestamp.toLocaleTimeString()}
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>
      ))}

      {/* Loading state with current execution details */}
      {isLoading && (
        <div className="flex justify-start">
          <div className="max-w-[85%] space-y-2">
            {/* Show current execution progress */}
            {(currentEvents.length > 0 || currentPlan) && (
              <ExecutionDetails
                events={currentEvents}
                plan={currentPlan}
                isStreaming={true}
              />
            )}

            {/* Loading indicator */}
            <div className="bg-white border border-gray-200 rounded-lg px-4 py-3 shadow-sm">
              <div className="flex items-center space-x-2">
                <div className="flex space-x-1">
                  <span className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" />
                  <span
                    className="w-2 h-2 bg-blue-400 rounded-full animate-bounce"
                    style={{ animationDelay: '0.1s' }}
                  />
                  <span
                    className="w-2 h-2 bg-blue-400 rounded-full animate-bounce"
                    style={{ animationDelay: '0.2s' }}
                  />
                </div>
                <span className="text-sm text-gray-500">
                  {currentEvents.length > 0
                    ? `Processing... (${currentEvents.length} events)`
                    : 'Agents working...'}
                </span>
              </div>
            </div>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  )
}
