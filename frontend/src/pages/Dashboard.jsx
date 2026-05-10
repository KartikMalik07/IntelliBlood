import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  LayoutDashboard, FlaskConical, BarChart2,
  FileText, BookOpen, Lightbulb, Download,
  Inbox, Upload,
} from 'lucide-react'
import GaugeChart from '../components/GaugeChart.jsx'
import ParameterTable from '../components/ParameterTable.jsx'
import ParameterChart from '../components/ParameterChart.jsx'
import { API_BASE } from '../lib/api.js'

function MarkdownProse({ text }) {
  const html = (text || '')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/^#{1,3}\s(.+)$/gm, '<h3>$1</h3>')
    .replace(/\n\n/g, '</p><p>')
    .replace(/\n/g, '<br />')
  return <div className="prose" dangerouslySetInnerHTML={{ __html: `<p>${html}</p>` }} />
}

const TABS = [
  { id: 'params',   label: 'Parameters',      icon: FlaskConical },
  { id: 'chart',    label: 'Charts',           icon: BarChart2 },
  { id: 'analysis', label: 'Analysis',         icon: FileText },
  { id: 'research', label: 'Research',         icon: BookOpen },
  { id: 'recs',     label: 'Recommendations',  icon: Lightbulb },
]

export default function Dashboard({ currentReport, setCurrentReport }) {
  const navigate = useNavigate()
  const [activeTab, setActiveTab] = useState('params')

  if (!currentReport) {
    return (
      <div>
        <h1 className="page-title">Analysis Dashboard</h1>
        <div className="empty-state">
          <div className="empty-icon-wrap"><Inbox size={40} strokeWidth={1.5} color="#475569" /></div>
          <p className="empty-text">No analysis loaded.<br />Go to <strong style={{ color: '#63b3ed' }}>Upload &amp; Analyze</strong> to get started.</p>
          <button className="btn btn-secondary" onClick={() => navigate('/')} style={{ marginTop: 20, display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <Upload size={15} /> Upload a Report
          </button>
        </div>
      </div>
    )
  }

  const { patient_info: pi, parameters: params, risk, pipeline } = currentReport
  const score = risk?.score ?? 0
  const level = risk?.level ?? ''

  const counts = { normal: 0, borderline: 0, abnormal: 0, unknown: 0 }
  ;(params || []).forEach(p => { counts[p.status || 'unknown'] = (counts[p.status || 'unknown'] || 0) + 1 })

  function handleDownloadPDF() {
    window.open(`${API_BASE}/api/reports/${currentReport.report_id}/pdf`, '_blank')
  }

  return (
    <div>
      {/* Header */}
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: 24, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 className="page-title" style={{ marginBottom: 4 }}>Analysis Dashboard</h1>
          {pi?.name && <p className="page-subtitle" style={{ marginBottom: 0 }}>Patient: <strong>{pi.name}</strong>{pi.age && ` · ${pi.age} yrs`}{pi.sex && ` · ${pi.sex}`}</p>}
        </div>
        <button className="btn btn-secondary" onClick={handleDownloadPDF} style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          <Download size={15} /> Export PDF
        </button>
      </div>

      {/* Gauge + stat row */}
      <div className="grid-2" style={{ marginBottom: 20 }}>
        <div className="card" style={{ display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
          <GaugeChart score={score} level={level} size={180} />
        </div>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
          {[
            { label: 'Normal',     value: counts.normal,     color: '#22c55e' },
            { label: 'Borderline', value: counts.borderline, color: '#eab308' },
            { label: 'Abnormal',   value: counts.abnormal,   color: '#ef4444' },
            { label: 'Unknown',    value: counts.unknown,    color: '#64748b' },
          ].map(({ label, value, color }) => (
            <div key={label} className="card" style={{ textAlign: 'center', padding: '16px 12px' }}>
              <div style={{ fontSize: '2rem', fontWeight: 800, color, lineHeight: 1 }}>{value}</div>
              <div style={{ fontSize: '0.72rem', color: '#94a3b8', marginTop: 6, textTransform: 'uppercase', letterSpacing: '0.06em' }}>{label}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Tab strip */}
      <div className="tabs" style={{ marginBottom: 16 }}>
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            className={`tab ${activeTab === id ? 'active' : ''}`}
            onClick={() => setActiveTab(id)}
            style={{ display: 'flex', alignItems: 'center', gap: 6 }}
          >
            <Icon size={14} strokeWidth={2} />{label}
          </button>
        ))}
      </div>

      {activeTab === 'params'   && <ParameterTable parameters={params || []} />}
      {activeTab === 'chart'    && <ParameterChart parameters={params || []} />}
      {activeTab === 'analysis' && <div className="card"><MarkdownProse text={pipeline?.analyst} /></div>}
      {activeTab === 'research' && <div className="card"><MarkdownProse text={pipeline?.researcher} /></div>}
      {activeTab === 'recs'     && <div className="card"><MarkdownProse text={pipeline?.advisor} /></div>}
    </div>
  )
}
