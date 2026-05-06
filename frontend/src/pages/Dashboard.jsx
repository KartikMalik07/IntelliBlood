import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import GaugeChart from '../components/GaugeChart.jsx'
import ParameterTable from '../components/ParameterTable.jsx'
import ParameterChart from '../components/ParameterChart.jsx'
import { API_BASE } from '../lib/api.js'

function MarkdownProse({ text }) {
  // Lightweight markdown → HTML: bold, headers, lists
  const html = (text || '')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/^#{1,3}\s(.+)$/gm, '<h3>$1</h3>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br />')
  return <div className="prose" dangerouslySetInnerHTML={{ __html: `<p>${html}</p>` }} />
}

const TABS = [
  { id: 'params',    label: '🧪 Parameters' },
  { id: 'chart',     label: '📈 Charts' },
  { id: 'analysis',  label: '🔬 Analysis' },
  { id: 'research',  label: '📚 Research' },
  { id: 'recs',      label: '💡 Recommendations' },
]

export default function Dashboard({ currentReport, setCurrentReport }) {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('params')

  if (!currentReport) {
    return (
      <div>
        <h1 className="page-title">📊 Analysis Dashboard</h1>
        <div className="empty-state">
          <div className="empty-icon">📭</div>
          <p className="empty-text">No analysis loaded.<br />Go to <strong style={{ color: '#63b3ed' }}>Upload &amp; Analyze</strong> to get started.</p>
          <button className="btn btn-secondary" onClick={() => navigate('/')} style={{ marginTop: 20 }}>
            📤 Upload a Report
          </button>
        </div>
      </div>
    )
  }

  const { patient_info: pi, parameters: params, risk, pipeline } = currentReport
  const score = risk?.score ?? 0
  const level = risk?.level ?? ''

  // Parameter status counts
  const counts = { normal: 0, borderline: 0, abnormal: 0, unknown: 0 }
  ;(params || []).forEach(p => { counts[p.status || 'unknown'] = (counts[p.status || 'unknown'] || 0) + 1 })

  function handleDownloadPDF() {
    window.open(`${API_BASE}/api/reports/${currentReport.report_id}/pdf`, '_blank')
  }

  return (
    <div>
      <h1 className="page-title">📊 Analysis Dashboard</h1>

      {/* ── Patient Info + Gauge ─────────────────────────────────────────── */}
      <div className="grid-2" style={{ marginBottom: 24 }}>
        <div className="card" style={{ margin: 0 }}>
          <div style={{ color: '#63b3ed', fontWeight: 700, fontSize: '1rem', marginBottom: 12 }}>👤 Patient Information</div>
          <table style={{ fontSize: '0.88rem', borderCollapse: 'collapse', width: '100%' }}>
            <tbody>
              {[
                ['Name', pi?.name || '—'],
                ['Age', pi?.age ?? '—'],
                ['Sex', pi?.sex || '—'],
                ['Symptoms', pi?.symptoms || 'None reported'],
                ['Medications', pi?.medications || 'None reported'],
              ].map(([k, v]) => (
                <tr key={k}>
                  <td style={{ color: '#94a3b8', paddingRight: 12, paddingBottom: 6, fontWeight: 600, whiteSpace: 'nowrap' }}>{k}:</td>
                  <td style={{ color: '#e2e8f0', paddingBottom: 6 }}>{v}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div style={{ color: '#475569', fontSize: '0.75rem', marginTop: 8 }}>
            Report #{currentReport.report_id}
          </div>
        </div>

        <div className="card" style={{ margin: 0, display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <GaugeChart score={score} level={level} />
        </div>
      </div>

      {/* ── Metric Summary ────────────────────────────────────────────────── */}
      <div className="metric-grid">
        {[
          { status: 'normal',     label: 'Normal',     icon: '✅', color: '#22c55e' },
          { status: 'borderline', label: 'Borderline', icon: '⚠️', color: '#eab308' },
          { status: 'abnormal',   label: 'Abnormal',   icon: '🔴', color: '#ef4444' },
          { status: 'unknown',    label: 'Unknown',    icon: '❓', color: '#64748b' },
        ].map(({ status, label, icon, color }) => (
          <div key={status} className={`metric-card metric-${status}`}>
            <div className="metric-number" style={{ color }}>{counts[status]}</div>
            <div className="metric-label">{icon} {label}</div>
          </div>
        ))}
      </div>

      {/* ── Tabs ──────────────────────────────────────────────────────────── */}
      <div className="tabs">
        {TABS.map(t => (
          <button
            key={t.id}
            className={`tab ${activeTab === t.id ? 'active' : ''}`}
            onClick={() => setActiveTab(t.id)}
            id={`tab-${t.id}`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {activeTab === 'params' && (
        <ParameterTable parameters={params || []} />
      )}

      {activeTab === 'chart' && (
        <ParameterChart parameters={params || []} systems={risk?.systems || {}} />
      )}

      {activeTab === 'analysis' && (
        <div className="card"><MarkdownProse text={pipeline?.analyst} /></div>
      )}

      {activeTab === 'research' && (
        <div className="card"><MarkdownProse text={pipeline?.researcher} /></div>
      )}

      {activeTab === 'recs' && (
        <div className="card"><MarkdownProse text={pipeline?.advisor} /></div>
      )}

      {/* ── Download PDF ─────────────────────────────────────────────────── */}
      <hr className="divider" />
      <button className="btn btn-primary" onClick={handleDownloadPDF} id="download-pdf-btn">
        📥 &nbsp; Download PDF Report
      </button>
    </div>
  )
}
