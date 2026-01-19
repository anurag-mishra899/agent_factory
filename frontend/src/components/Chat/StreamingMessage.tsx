interface StreamingMessageProps {
  content: string
}

export default function StreamingMessage({ content }: StreamingMessageProps) {
  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] bg-gray-100 rounded-lg px-4 py-2">
        <p className="whitespace-pre-wrap">{content}</p>
        <span className="inline-block w-2 h-4 bg-gray-400 animate-pulse ml-1" />
      </div>
    </div>
  )
}
