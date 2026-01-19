interface SidebarProps {
  currentView: 'chat' | 'tools' | 'agents'
  onViewChange: (view: 'chat' | 'tools' | 'agents') => void
}

export default function Sidebar({ currentView, onViewChange }: SidebarProps) {
  const navItems = [
    { id: 'chat' as const, label: 'Chat', icon: '💬' },
    { id: 'tools' as const, label: 'Tools', icon: '🔧' },
    { id: 'agents' as const, label: 'Agents', icon: '🤖' },
  ]

  return (
    <aside className="w-64 bg-white border-r border-gray-200 flex flex-col">
      <nav className="flex-1 p-4 space-y-1">
        {navItems.map((item) => (
          <button
            key={item.id}
            onClick={() => onViewChange(item.id)}
            className={`w-full flex items-center space-x-3 px-3 py-2 rounded-lg text-left transition-colors ${
              currentView === item.id
                ? 'bg-blue-50 text-blue-700'
                : 'text-gray-700 hover:bg-gray-50'
            }`}
          >
            <span>{item.icon}</span>
            <span className="font-medium">{item.label}</span>
          </button>
        ))}
      </nav>
      <div className="p-4 border-t border-gray-200">
        <p className="text-xs text-gray-500">
          Agent Factory v0.1.0
        </p>
      </div>
    </aside>
  )
}
