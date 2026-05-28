import ReactMarkdown from 'react-markdown'
import ResearchCard from './ResearchCard'

const INTENT_LABELS = {
  equity_thesis:     'Equity Thesis',
  pair_trade:        'Pair Trade',
  catalyst_forecast: 'Catalyst Forecast',
  general:           'General',
}

export default function MessageBubble({ message, isStreaming = false }) {
  const isUser = message.role === 'user'
  const time = new Date(message.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  const showTyping = !isUser && isStreaming && !message.content

  return (
    <div className={`msg ${message.role}`}>
      <div className="avatar">{isUser ? 'U' : 'B'}</div>
      <div className="msg-body">
        <div className="bubble">
          {isUser ? (
            <p>{message.content}</p>
          ) : showTyping ? (
            <div className="typing">
              <div className="dot" /><div className="dot" /><div className="dot" />
            </div>
          ) : (
            <ReactMarkdown>{message.content}</ReactMarkdown>
          )}
        </div>

        {!isUser && message.research_output && message.intent && (
          <ResearchCard type={message.intent} data={message.research_output} />
        )}

        <div className="msg-meta">
          <span>{time}</span>
          {!isUser && message.intent && message.intent !== 'general' && (
            <span className={`intent-pill ip-${message.intent}`}>
              {INTENT_LABELS[message.intent]}
            </span>
          )}
        </div>
      </div>
    </div>
  )
}
