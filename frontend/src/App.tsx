import { useState } from 'react'
import Header from './components/Layout/Header'
import Sidebar from './components/Layout/Sidebar'
import ChatContainer from './components/Chat/ChatContainer'
import ToolList from './components/Registry/ToolList'
import AgentList from './components/Registry/AgentList'

type View = 'chat' | 'tools' | 'agents'

function App() {
  const [view, setView] = useState<View>('chat')

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      <Header />
      <div className="flex flex-1 overflow-hidden">
        <Sidebar currentView={view} onViewChange={setView} />
        <main className="flex-1 overflow-auto p-4">
          {view === 'chat' && <ChatContainer />}
          {view === 'tools' && <ToolList />}
          {view === 'agents' && <AgentList />}
        </main>
      </div>
    </div>
  )
}

export default App
