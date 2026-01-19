interface ApprovalButtonsProps {
  onApprove: () => void
  onReject: () => void
}

export default function ApprovalButtons({ onApprove, onReject }: ApprovalButtonsProps) {
  return (
    <div className="mt-6 flex justify-end space-x-3">
      <button
        onClick={onReject}
        className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-gray-500 focus:ring-offset-2"
      >
        Reject Plan
      </button>
      <button
        onClick={onApprove}
        className="px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 focus:outline-none focus:ring-2 focus:ring-green-500 focus:ring-offset-2"
      >
        Approve & Execute
      </button>
    </div>
  )
}
