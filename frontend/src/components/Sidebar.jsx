import { useNavigate, useLocation } from 'react-router-dom'
import { useAuth } from '../contexts/AuthContext.jsx'
import {
  Upload, LayoutDashboard, Clock, MessageSquare,
  Salad, TrendingUp, ShieldCheck, Activity,
  LogOut, ChevronRight,
} from 'lucide-react'

const NAV = [
  { path: '/',          icon: Upload,          label: 'Upload & Analyze' },
  { path: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { path: '/history',   icon: Clock,           label: 'Report History' },
  { path: '/chat',      icon: MessageSquare,   label: 'Follow-Up Chat' },
  { path: '/diet',      icon: Salad,           label: 'Diet Plan' },
  { path: '/trends',    icon: TrendingUp,      label: 'Health Trends' },
]

function Avatar({ name, size = 34 }) {
  const colors = ['#3b82f6','#8b5cf6','#ec4899','#f97316','#22c55e','#06b6d4']
  const color  = colors[(name?.charCodeAt(0) || 0) % colors.length]
  return (
    <div style={{
      width: size, height: size, borderRadius: '50%', background: color,
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      fontWeight: 700, fontSize: size * 0.42, color: '#fff', flexShrink: 0,
      letterSpacing: '-0.01em',
    }}>
      {(name || '?')[0].toUpperCase()}
    </div>
  )
}

export default function Sidebar({ currentReport }) {
  const navigate     = useNavigate()
  const { pathname } = useLocation()
  const { user, logout, isAdmin } = useAuth()

  const score      = currentReport?.risk?.score ?? null
  const level      = currentReport?.risk?.level ?? ''
  const scoreColor = score === null ? '#94a3b8'
    : score >= 70 ? '#22c55e' : score >= 40 ? '#eab308' : '#ef4444'

  function handleLogout() {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <aside className="sidebar">
      {/* Logo */}
      <div className="sidebar-logo">
        <div style={{
          width: 44, height: 44, borderRadius: 14,
          background: 'linear-gradient(135deg, #2563eb, #7c3aed)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          margin: '0 auto 10px',
          boxShadow: '0 6px 20px rgba(37,99,235,0.35)',
        }}>
          <Activity size={22} color="#fff" strokeWidth={2.5} />
        </div>
        <div className="sidebar-logo-name">IntelliBlood</div>
        <div className="sidebar-logo-sub">AI Blood Test Analyzer</div>
      </div>

      <hr className="sidebar-divider" style={{ borderColor: 'rgba(96,165,250,0.1)' }} />

      {/* Nav */}
      <nav style={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        {NAV.map(({ path, icon: Icon, label }) => {
          const active = pathname === path
          return (
            <button
              key={path}
              className={`nav-item ${active ? 'active' : ''}`}
              onClick={() => navigate(path)}
            >
              <Icon size={16} strokeWidth={active ? 2.5 : 2} />
              <span>{label}</span>
              {active && <ChevronRight size={14} style={{ marginLeft: 'auto', opacity: 0.5 }} />}
            </button>
          )
        })}

        {isAdmin && (
          <>
            <hr className="sidebar-divider" style={{ margin: '8px 0 6px' }} />
            <button
              className={`nav-item nav-item-admin ${pathname === '/admin' ? 'active' : ''}`}
              onClick={() => navigate('/admin')}
            >
              <ShieldCheck size={16} strokeWidth={2} />
              <span>Admin Panel</span>
            </button>
          </>
        )}
      </nav>

      {/* Footer */}
      <div className="sidebar-footer">
        {score !== null && (
          <>
            <hr className="sidebar-divider" />
            <div className="score-pill">
              <div className="score-pill-label">Current Report Score</div>
              <div className="score-pill-num" style={{ color: scoreColor }}>
                {Math.round(score)}/100
              </div>
              <div className="score-pill-lvl">{level}</div>
            </div>
          </>
        )}

        <hr className="sidebar-divider" />

        {/* User widget */}
        {user && (
          <div className="sidebar-user">
            <Avatar name={user.name} />
            <div className="sidebar-user-info">
              <div className="sidebar-user-name">{user.name}</div>
              <div className="sidebar-user-role">{user.role}</div>
            </div>
            <button
              className="sidebar-logout-btn"
              onClick={handleLogout}
              title="Sign out"
              id="logout-btn"
            >
              <LogOut size={15} />
            </button>
          </div>
        )}

        <div className="sidebar-disclaimer">
          For informational purposes only.<br />Always consult a healthcare professional.
        </div>
      </div>
    </aside>
  )
}
