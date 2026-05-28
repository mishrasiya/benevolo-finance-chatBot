export default function SessionSidebar({ sessions, currentSession, onSelectSession, onNewSession, onDeleteSession }) {
  return (
    <aside className="sidebar">
      <div className="sidebar-header">
        <div className="logo">
          <div className="logo-icon">B</div>
          <div>
            <div className="logo-name">Benevolo Finance</div>
            <div className="logo-sub">Research Platform</div>
          </div>
        </div>
        <button className="new-btn" onClick={onNewSession}>+ New Research</button>
      </div>

      <div className="sessions">
        {sessions.map((s) => (
          <div
            key={s.id}
            className={`s-item ${currentSession === s.id ? 'active' : ''}`}
            onClick={() => onSelectSession(s.id)}
          >
            <span className="s-title">{s.title || 'Untitled Research'}</span>
            <button
              className="del-btn"
              title="Delete"
              onClick={(e) => { e.stopPropagation(); onDeleteSession(s.id) }}
            >
              ×
            </button>
          </div>
        ))}
      </div>
    </aside>
  )
}
