import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { Clock, Inbox, Eye, Trash2, User, ChevronRight } from 'lucide-react'
import { API_BASE } from '../lib/api.js'

export default function History({ setCurrentReport }) {
  const navigate = useNavigate()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [deletingId, setDeletingId] = useState(null)

  useEffect(() => { fetchReports() }, [])

  async function fetchReports() {
    try {
      const { data } = await axios.get(`${API_BASE}/api/reports`)
      setReports(data.reports || [])
    } catch (e) { console.error(e) }
    finally { setLoading(false) }
  }

  async function loadReport(id) {
    try {
      const { data } = await axios.get(`${API_BASE}/api/reports/${id}`)
      setCurrentReport({
        report_id:    data.id,
        patient_info: { name: data.patient_name || '', age: data.patient_age, sex: data.patient_sex || '', symptoms: data.symptoms || '', medications: data.medications || '' },
        pipeline:     { analyst: data.analysis_text || '', researcher: '', advisor: data.recommendations || '' },
        parameters:   data.parameters || [],
        risk:         { score: data.risk_score || 0, level: data.risk_level || '', systems: {} },
      })
      navigate('/dashboard')
    } catch (e) { console.error(e) }
  }

  async function deleteReport(id) {
    setDeletingId(id)
    try {
      await axios.delete(`${API_BASE}/api/reports/${id}`)
      setReports(r => r.filter(x => x.id !== id))
    } catch (e) { console.error(e) }
    finally { setDeletingId(null) }
  }

  const riskColor = s => s >= 70 ? '#22c55e' : s >= 40 ? '#eab308' : '#ef4444'

  return (
    <div>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
        <Clock size={22} color="#63b3ed" strokeWidth={2} />
        <h1 className="page-title" style={{ margin: 0 }}>Report History</h1>
      </div>
      <p className="page-subtitle">All your previously analyzed reports.</p>

      {loading && (
        <div className="card" style={{ textAlign: 'center', color: '#94a3b8', padding: 32 }}>
          <div className="btn-spinner" style={{ margin: '0 auto 10px', width: 24, height: 24 }} />
          Loading reports…
        </div>
      )}

      {!loading && reports.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon-wrap"><Inbox size={40} strokeWidth={1.5} color="#475569" /></div>
          <p className="empty-text">No reports yet.<br />Upload and analyze a report to see it here.</p>
        </div>
      )}

      <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
        {reports.map(r => {
          const score = r.risk_score || 0
          const level = r.risk_level || '—'
          const color = riskColor(score)

          return (
            <div className="history-card" key={r.id} id={`report-card-${r.id}`}>
              {/* Info */}
              <div style={{ display: 'flex', alignItems: 'flex-start', gap: 12 }}>
                <div style={{
                  width: 38, height: 38, borderRadius: '50%',
                  background: 'rgba(99,179,237,0.12)', border: '1px solid rgba(99,179,237,0.2)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0,
                }}>
                  <User size={16} color="#63b3ed" />
                </div>
                <div>
                  <div style={{ fontWeight: 700, color: '#e2e8f0', marginBottom: 3 }}>
                    {r.patient_name || 'Anonymous Patient'}
                    <span style={{ color: '#64748b', fontWeight: 400, fontSize: '0.78rem', marginLeft: 8 }}>
                      #{r.id} · {r.created_at?.slice(0, 10)}
                    </span>
                  </div>
                  <div style={{ color: '#94a3b8', fontSize: '0.8rem' }}>
                    {r.patient_age ? `${r.patient_age} yrs` : '—'} · {r.patient_sex || '—'}
                  </div>
                </div>
              </div>

              {/* Score */}
              <div className="history-score">
                <div className="history-score-num" style={{ color }}>{Math.round(score)}</div>
                <div className="history-score-lvl">{level}</div>
              </div>

              {/* Actions */}
              <div className="history-actions">
                <button
                  className="btn btn-secondary"
                  style={{ padding: '7px 14px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                  onClick={() => loadReport(r.id)}
                  id={`load-report-${r.id}`}
                >
                  <Eye size={13} /> View
                </button>
                <button
                  className="btn btn-danger"
                  style={{ padding: '7px 14px', fontSize: '0.8rem', display: 'flex', alignItems: 'center', gap: 6 }}
                  onClick={() => deleteReport(r.id)}
                  disabled={deletingId === r.id}
                  id={`delete-report-${r.id}`}
                >
                  {deletingId === r.id
                    ? <span className="btn-spinner" style={{ width: 13, height: 13 }} />
                    : <Trash2 size={13} />}
                  {deletingId === r.id ? '' : 'Delete'}
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
