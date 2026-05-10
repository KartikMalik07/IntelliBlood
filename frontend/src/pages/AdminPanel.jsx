import { useEffect, useState } from 'react'
import axios from 'axios'
import { useAuth } from '../contexts/AuthContext.jsx'
import { API_BASE } from '../lib/api.js'
import {
  Users, FileText, Activity, AlertOctagon,
  ShieldCheck, Trash2, Files, BarChart2,
} from 'lucide-react'

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="admin-stat-card">
      <div className="admin-stat-icon"><Icon size={24} color={color} strokeWidth={2} /></div>
      <div className="admin-stat-value" style={{ color }}>{value}</div>
      <div className="admin-stat-label">{label}</div>
    </div>
  )
}

function Avatar({ name, size = 30 }) {
  const colors = ['#3b82f6','#8b5cf6','#ec4899','#f97316','#22c55e','#06b6d4']
  const color  = colors[(name?.charCodeAt(0) || 0) % colors.length]
  return (
    <div style={{
      width: size, height: size, borderRadius: '50%', background: color,
      display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
      fontWeight: 700, fontSize: size * 0.42, color: '#fff', flexShrink: 0,
    }}>
      {(name || '?')[0].toUpperCase()}
    </div>
  )
}

export default function AdminPanel() {
  const { user } = useAuth()
  const [stats,    setStats]    = useState(null)
  const [users,    setUsers]    = useState([])
  const [reports,  setReports]  = useState([])
  const [tab,      setTab]      = useState('users')
  const [deleting, setDeleting] = useState(null)

  useEffect(() => {
    axios.get(`${API_BASE}/api/admin/stats`).then(r  => setStats(r.data))
    axios.get(`${API_BASE}/api/admin/users`).then(r  => setUsers(r.data.users))
    axios.get(`${API_BASE}/api/admin/reports`).then(r => setReports(r.data.reports))
  }, [])

  async function deleteUser(id) {
    if (!confirm('Delete this user? Their reports will be kept but unlinked.')) return
    setDeleting(id)
    try {
      await axios.delete(`${API_BASE}/api/admin/users/${id}`)
      setUsers(u => u.filter(x => x.id !== id))
    } finally { setDeleting(null) }
  }

  const riskColor = s => s >= 70 ? '#22c55e' : s >= 40 ? '#eab308' : '#ef4444'

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
        <ShieldCheck size={22} color="#a78bfa" strokeWidth={2} />
        <h1 className="page-title" style={{ margin: 0 }}>Admin Panel</h1>
      </div>
      <p className="page-subtitle">Logged in as <strong style={{ color: '#63b3ed' }}>{user?.name}</strong> · Administrator</p>

      {/* Stats */}
      {stats && (
        <div className="admin-stats-grid">
          <StatCard icon={Users}        label="Total Users"   value={stats.users}             color="#63b3ed" />
          <StatCard icon={Files}        label="Total Reports" value={stats.reports}            color="#a78bfa" />
          <StatCard icon={Activity}     label="Avg Score"     value={`${stats.avg_score}/100`} color="#22c55e" />
          <StatCard icon={AlertOctagon} label="Critical"      value={stats.critical}           color="#ef4444" />
        </div>
      )}

      {/* Tabs */}
      <div className="tabs" style={{ marginBottom: 16 }}>
        <button className={`tab ${tab==='users'   ? 'active':''}`} onClick={() => setTab('users')}   id="admin-tab-users"
          style={{ display:'flex', alignItems:'center', gap:6 }}>
          <Users size={14} /> Users ({users.length})
        </button>
        <button className={`tab ${tab==='reports' ? 'active':''}`} onClick={() => setTab('reports')} id="admin-tab-reports"
          style={{ display:'flex', alignItems:'center', gap:6 }}>
          <FileText size={14} /> Reports ({reports.length})
        </button>
      </div>

      {/* Users Table */}
      {tab === 'users' && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          {users.length === 0
            ? <div style={{ padding: 32, textAlign: 'center', color: '#64748b' }}>No users yet.</div>
            : (
              <div style={{ overflowX: 'auto' }}>
                <table className="admin-table">
                  <thead>
                    <tr><th>User</th><th>Email</th><th>Role</th><th>Reports</th><th>Joined</th><th></th></tr>
                  </thead>
                  <tbody>
                    {users.map(u => (
                      <tr key={u.id}>
                        <td><div style={{ display:'flex', alignItems:'center', gap:10 }}><Avatar name={u.name} /><span style={{ fontWeight:600 }}>{u.name}</span></div></td>
                        <td style={{ color:'#94a3b8', fontSize:'0.85rem' }}>{u.email}</td>
                        <td><span className={`role-badge role-${u.role}`}>{u.role}</span></td>
                        <td style={{ textAlign:'center', fontWeight:600 }}>{u.report_count}</td>
                        <td style={{ color:'#64748b', fontSize:'0.8rem' }}>{u.created_at?.slice(0,10)}</td>
                        <td>
                          {u.id !== user?.id && (
                            <button className="btn btn-danger"
                              style={{ padding:'5px 12px', fontSize:'0.78rem', display:'flex', alignItems:'center', gap:5 }}
                              onClick={() => deleteUser(u.id)} disabled={deleting === u.id}
                              id={`delete-user-${u.id}`}>
                              {deleting === u.id ? <span className="btn-spinner" style={{ width:12, height:12 }} /> : <Trash2 size={13} />}
                              {deleting !== u.id && 'Delete'}
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
        </div>
      )}

      {/* Reports Table */}
      {tab === 'reports' && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          {reports.length === 0
            ? <div style={{ padding:32, textAlign:'center', color:'#64748b' }}>No reports yet.</div>
            : (
              <div style={{ overflowX: 'auto' }}>
                <table className="admin-table">
                  <thead>
                    <tr><th>ID</th><th>Patient</th><th>User</th><th>Score</th><th>Level</th><th>Date</th></tr>
                  </thead>
                  <tbody>
                    {reports.map(r => (
                      <tr key={r.id}>
                        <td style={{ color:'#64748b', fontSize:'0.8rem' }}>#{r.id}</td>
                        <td style={{ fontWeight:600 }}>{r.patient_name || '—'}</td>
                        <td style={{ color:'#94a3b8', fontSize:'0.82rem' }}>{r.user_name || 'Unclaimed'}</td>
                        <td><span style={{ fontWeight:700, color:riskColor(r.risk_score||0) }}>{Math.round(r.risk_score||0)}</span></td>
                        <td style={{ color:'#94a3b8', fontSize:'0.82rem' }}>{r.risk_level || '—'}</td>
                        <td style={{ color:'#64748b', fontSize:'0.8rem' }}>{r.created_at?.slice(0,10)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
        </div>
      )}
    </div>
  )
}
