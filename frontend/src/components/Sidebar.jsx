import { useNavigate, useLocation } from 'react-router-dom'

const NAV = [
  { path: '/',          icon: '📤', label: 'Upload & Analyze' },
  { path: '/dashboard', icon: '📊', label: 'Dashboard' },
  { path: '/history',   icon: '📅', label: 'History' },
  { path: '/chat',      icon: '💬', label: 'Follow-Up Chat' },
  { path: '/diet',      icon: '🥗', label: 'Diet Recommendations' },
  { path: '/trends',    icon: '📈', label: 'Health Trends' },
]

export default function Sidebar({ currentReport }) {
  const navigate  = useNavigate()
  const { pathname } = useLocation()

  const score = currentReport?.risk?.score ?? null
  const level = currentReport?.risk?.level ?? ''
  const scoreColor = score === null ? '#94a3b8'
    : score >= 70 ? '#22c55e' : score >= 40 ? '#eab308' : '#ef4444'

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">🩸</div>
        <div className="sidebar-logo-name">IntelliBlood</div>
        <div className="sidebar-logo-sub">AI Blood Test Analyzer</div>
      </div>

      <hr className="sidebar-divider" />

      {/* Nav */}
      <nav style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
        {NAV.map(({ path, icon, label }) => (
          <button
            key={path}
            className={`nav-item ${pathname === path ? 'active' : ''}`}
            onClick={() => navigate(path)}
          >
            <span>{icon}</span>
            <span>{label}</span>
          </button>
        ))}
      </nav>

      {/* Footer */}
      <div className="sidebar-footer">
        <hr className="sidebar-divider" />

        <div className="api-status-ok">
          <span>●</span> API Connected
        </div>

        {score !== null && (
          <div className="score-pill" style={{ marginTop: 12 }}>
            <div className="score-pill-label">Current Report</div>
            <div className="score-pill-num" style={{ color: scoreColor }}>
              {Math.round(score)}/100
            </div>
            <div className="score-pill-lvl">{level}</div>
          </div>
        )}

        <div className="sidebar-disclaimer">
          ⚠️ For educational use only.<br />Not a substitute for medical advice.
        </div>
      </div>
    </aside>
  )
}
