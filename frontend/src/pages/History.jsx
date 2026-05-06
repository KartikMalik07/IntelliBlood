import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { API_BASE } from '../lib/api.js'

export default function History({ setCurrentReport }) {
  const navigate = useNavigate()
  const [reports, setReports] = useState([])
  const [loading, setLoading] = useState(true)
  const [deletingId, setDeletingId] = useState(null)

  async function fetchReports() {
    try {
      const { data } = await axios.get(`${API_BASE}/api/reports`)
      setReports(data.reports || [])
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchReports() }, [])

  async function loadReport(id) {
    try {
      const { data } = await axios.get(`${API_BASE}/api/reports/${id}`)
      setCurrentReport({
        report_id:    data.id,
        patient_info: {
          name:        data.patient_name || '',
          age:         data.patient_age,
          sex:         data.patient_sex || '',
          symptoms:    data.symptoms || '',
          medications: data.medications || '',
        },
        pipeline: {
          analyst:    data.analysis_text || '',
          researcher: '',
          advisor:    data.recommendations || '',
        },
        parameters: data.parameters || [],
        risk: {
          score:   data.risk_score || 0,
          level:   data.risk_level || '',
          systems: {},
        },
      })
      navigate('/dashboard')
    } catch (e) {
      console.error(e)
    }
  }

  async function deleteReport(id) {
    setDeletingId(id)
    try {
      await axios.delete(`${API_BASE}/api/reports/${id}`)
      setReports(r => r.filter(x => x.id !== id))
    } catch (e) {
      console.error(e)
    } finally {
      setDeletingId(null)
    }
  }

  return (
    <div>
      <h1 className="page-title">📅 Report History</h1>
      <p className="page-subtitle">All previously analyzed reports stored locally on this device.</p>

      {loading && (
        <div className="card" style={{ textAlign: 'center', color: '#94a3b8' }}>
          Loading reports…
        </div>
      )}

      {!loading && reports.length === 0 && (
        <div className="empty-state">
          <div className="empty-icon">📭</div>
          <p className="empty-text">No reports yet.<br />Upload and analyze a report to see it here.</p>
        </div>
      )}

      {reports.map(r => {
        const score = r.risk_score || 0
        const level = r.risk_level || '—'
        const color = score >= 70 ? '#22c55e' : score >= 40 ? '#eab308' : '#ef4444'

        return (
          <div className="history-card" key={r.id} id={`report-card-${r.id}`}>
            {/* Info */}
            <div>
              <div style={{ fontWeight: 700, color: '#e2e8f0', marginBottom: 4 }}>
                {r.patient_name ? `👤 ${r.patient_name}` : '🩸 Anonymous'}
                <span style={{ color: '#64748b', fontWeight: 400, fontSize: '0.8rem', marginLeft: 10 }}>
                  #{r.id} · {r.created_at}
                </span>
              </div>
              <div style={{ color: '#94a3b8', fontSize: '0.82rem' }}>
                Age: {r.patient_age || '—'} &nbsp;·&nbsp; Sex: {r.patient_sex || '—'}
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
                style={{ padding: '7px 16px', fontSize: '0.8rem' }}
                onClick={() => loadReport(r.id)}
                id={`load-report-${r.id}`}
              >
                Load
              </button>
              <button
                className="btn btn-danger"
                style={{ padding: '7px 16px', fontSize: '0.8rem' }}
                onClick={() => deleteReport(r.id)}
                disabled={deletingId === r.id}
                id={`delete-report-${r.id}`}
              >
                {deletingId === r.id ? '…' : 'Delete'}
              </button>
            </div>
          </div>
        )
      })}
    </div>
  )
}
