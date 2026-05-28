import { useState, useEffect, useRef } from 'react'
import MessageBubble from './MessageBubble'

const SUGGESTIONS = [
  { label: 'Equity Thesis',     text: 'Generate an equity thesis for NVIDIA' },
  { label: 'Pair Trade',        text: 'Give me a semiconductor sector pair trade' },
  { label: 'Catalysts',         text: "What are Apple's key catalysts for the next 6 months?" },
  { label: 'Market View',       text: 'What are the biggest macro risks for tech stocks right now?' },
]

export default function ChatInterface({ sessionId, onSessionCreated, onMessageSent }) {
  const [messages, setMessages]   = useState([])
  const [input, setInput]         = useState('')
  const [loading, setLoading]     = useState(false)
  const [sessionTitle, setTitle]  = useState('')
  const bottomRef   = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    if (sessionId) {
      fetch(`/api/sessions/${sessionId}`)
        .then((r) => r.json())
        .then((data) => {
          setMessages(data.messages || [])
          setTitle(data.title || '')
        })
        .catch(console.error)
    } else {
      setMessages([])
      setTitle('')
    }
  }, [sessionId])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  const send = async (text) => {
    if (!text.trim() || loading) return

    // Optimistically add user message
    setMessages((prev) => [
      ...prev,
      { id: crypto.randomUUID(), role: 'user', content: text, created_at: new Date().toISOString() },
    ])
    setInput('')
    if (textareaRef.current) textareaRef.current.style.height = 'auto'
    setLoading(true)

    // Add placeholder assistant message — starts empty (shows typing dots)
    const placeholderId = crypto.randomUUID()
    setMessages((prev) => [
      ...prev,
      { id: placeholderId, role: 'assistant', content: '', created_at: new Date().toISOString() },
    ])

    try {
      const res = await fetch('/api/chat/stream', {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ session_id: sessionId || undefined, message: text }),
      })

      if (!res.ok) throw new Error(await res.text())

      const reader  = res.body.getReader()
      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() // keep any incomplete line

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue
          const raw = line.slice(6).trim()
          if (!raw) continue

          let event
          try { event = JSON.parse(raw) } catch { continue }

          switch (event.type) {
            case 'token':
              setMessages((prev) => prev.map((m) =>
                m.id === placeholderId ? { ...m, content: m.content + event.content } : m
              ))
              break

            case 'structured':
              // Research card appears immediately when structured data is ready
              setMessages((prev) => prev.map((m) =>
                m.id === placeholderId
                  ? { ...m, intent: event.output_type, research_output: event.data }
                  : m
              ))
              break

            case 'done':
              // Swap placeholder id for the real persisted message id
              setMessages((prev) => prev.map((m) =>
                m.id === placeholderId
                  ? { ...m, id: event.message_id, intent: event.intent }
                  : m
              ))
              if (!sessionId) onSessionCreated(event.session_id)
              onMessageSent()
              break

            case 'error':
              setMessages((prev) => prev.map((m) =>
                m.id === placeholderId
                  ? { ...m, content: `Error: ${event.message}` }
                  : m
              ))
              break
          }
        }
      }
    } catch (err) {
      console.error(err)
      setMessages((prev) => prev.map((m) =>
        m.id === placeholderId
          ? { ...m, content: 'Sorry, something went wrong. Please check the backend logs and try again.' }
          : m
      ))
    } finally {
      setLoading(false)
    }
  }

  const onKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send(input)
    }
  }

  const onTextChange = (e) => {
    setInput(e.target.value)
    e.target.style.height = 'auto'
    e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
  }

  return (
    <div className="chat-area">
      <div className="chat-header">
        <h2>{sessionTitle || 'Benevolo Finance'}</h2>
      </div>

      <div className="msgs">
        {messages.length === 0 && !loading ? (
          <div className="welcome">
            <div className="welcome-icon">📈</div>
            <h1>Benevolo Finance</h1>
            <p>
              Your AI-powered buy-side research analyst. Generate equity theses,
              long/short pair trades, and catalyst forecasts — institutional quality, instantly.
            </p>
            <div className="suggestions">
              {SUGGESTIONS.map((s, i) => (
                <button key={i} className="sugg" onClick={() => send(s.text)}>
                  <div className="sugg-label">{s.label}</div>
                  {s.text}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => (
            <MessageBubble
              key={m.id}
              message={m}
              isStreaming={loading && idx === messages.length - 1 && m.role === 'assistant'}
            />
          ))
        )}
        <div ref={bottomRef} />
      </div>

      <div className="input-area">
        <div className="input-wrap">
          <textarea
            ref={textareaRef}
            className="chat-input"
            value={input}
            onChange={onTextChange}
            onKeyDown={onKeyDown}
            placeholder="Ask about equities, pair trades, catalysts…"
            rows={1}
          />
          <button
            className="send-btn"
            onClick={() => send(input)}
            disabled={!input.trim() || loading}
          >
            ↑
          </button>
        </div>
      </div>
    </div>
  )
}
