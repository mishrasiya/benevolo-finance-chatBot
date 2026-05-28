import { useState, useEffect } from 'react'
import SessionSidebar from './components/SessionSidebar'
import ChatInterface from './components/ChatInterface'

export default function App() {
  const [currentSession, setCurrentSession] = useState(null)
  const [sessions, setSessions] = useState([])
  const [tick, setTick] = useState(0)

  const refresh = () => setTick((t) => t + 1)

  useEffect(() => {
    fetch('/api/sessions')
      .then((r) => r.json())
      .then(setSessions)
      .catch(console.error)
  }, [tick])

  const handleDeleteSession = async (id) => {
    await fetch(`/api/sessions/${id}`, { method: 'DELETE' })
    if (currentSession === id) setCurrentSession(null)
    refresh()
  }

  return (
    <div className="app">
      <SessionSidebar
        sessions={sessions}
        currentSession={currentSession}
        onSelectSession={setCurrentSession}
        onNewSession={() => setCurrentSession(null)}
        onDeleteSession={handleDeleteSession}
      />
      <ChatInterface
        sessionId={currentSession}
        onSessionCreated={(id) => { setCurrentSession(id); refresh() }}
        onMessageSent={refresh}
      />
    </div>
  )
}
