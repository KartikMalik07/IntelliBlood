import { useState, useEffect } from 'react'
import axios from 'axios'
import { API_BASE } from '../lib/api.js'
import { useAuth } from '../contexts/AuthContext.jsx'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, ResponsiveContainer, Label,
} from 'recharts'

const TRACKABLE_PARAMS = [
  { key: 'hemoglobin',  label: 'Hemoglobin',  color: '#ef4444', unit: 'g/dL',  ref: [12, 17.5] },
  { key: 'wbc',         label: 'WBC',          color: '#f97316', unit: 'K/µL',  ref: [4.5, 11]  },
  { key: 'platelets',   label: 'Platelets',    color: '#eab308', unit: 'K/µL',  ref: [150, 400] },
  { key: 'glucose',     label: 'Glucose',      color: '#22c55e', unit: 'mg/dL', ref: [70, 100]  },
  { key: 'cholesterol', label: 'Cholesterol',  color: '#06b6d4', unit: 'mg/dL', ref: [0, 200]   },
  { key: 'creatinine',  label: 'Creatinine',   color: '#8b5cf6', unit: 'mg/dL', ref: [0.6, 1.2] },
  { key: 'tsh',         label: 'TSH',          color: '#ec4899', unit: 'mIU/L', ref: [0.4, 4.0] },
  { key: 'vitamin d',   label: 'Vitamin D',    color: '#f59e0b', unit: 'ng/mL', ref: [30, 100]  },
  { key: 'iron',        label: 'Iron',         color: '#84cc16', unit: 'µg/dL', ref: [60, 170]  },
  { key: 'vitamin b12', label: 'Vitamin B12',  color: '#a78bfa', unit: 'pg/mL', ref: [200, 900] },
  { key: 'hba1c',       label: 'HbA1c',        color: '#fb923c', unit: '%',     ref: [4, 5.7]   },
  { key: 'ldl',         label: 'LDL',          color: '#f43f5e', unit: 'mg/dL', ref: [0, 100]   },
]

const DEFAULT_SELECTED = ['hemoglobin', 'wbc', 'platelets', 'glucose', 'cholesterol']

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  const pt = payload[0]
  return (
    <div style={{
      background: '#1e293b', border: '1px solid rgba(99,179,237,0.3)',
      borderRadius: 8, padding: '8px 14px', fontSize: '0.82rem',
    }}>
      <div style={{ color: '#94a3b8', marginBottom: 4 }}>{label}</div>
      <div style={{ color: pt.color, fontWeight: 700 }}>
        {pt.value != null ? pt.value : 'No data'}
      </div>
    </div>
  )
}

export default function Trends() {
  const { user } = useAuth()
  const [selected, setSelected] = useState(DEFAULT_SELECTED)
  const [data,     setData]     = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [error,    setError]    = useState('')

  async function fetchTrends() {
    setLoading(true); setError(''); setData(null)
    try {
      const paramsStr = selected.join(',')
      const { data: res } = await axios.get(
        `${API_BASE}/api/trends?params=${encodeURIComponent(paramsStr)}`
      )
      setData(res)
    } catch (e) {
      setError(e.response?.data?.detail || e.message)
    } finally { setLoading(false) }
  }

  function toggleParam(key) {
    setSelected(prev =>
      prev.includes(key) ? prev.filter(k => k !== key) : [...prev, key]
    )
  }

  const chartRows = data
    ? data.dates.map((d, i) => {
        const row = { date: d }
        selected.forEach(k => { row[k] = data.series[k]?.[i] ?? null })
        return row
      })
    : []

  return (
    <div>
      <h1 className="page-title">📈 Health Trends</h1>
      <p className="page-subtitle">
        Tracking biomarkers across all your reports over time,
        {user && <> <strong style={{ color: '#63b3ed' }}>{user.name}</strong></>}.
      </p>

      {/* ── Controls ── */}
      <div className="card">
        <div style={{ fontWeight: 700, color: '#63b3ed', marginBottom: 14 }}>
          📋 Select Parameters to Track
        </div>
        <div className="param-checkboxes">
          {TRACKABLE_PARAMS.map(({ key, label, color }) => (
            <label
              key={key}
              className="param-check-label"
              style={selected.includes(key) ? { borderColor: color, color: '#e2e8f0' } : {}}
            >
              <input
                type="checkbox"
                checked={selected.includes(key)}
                onChange={() => toggleParam(key)}
              />
              <span style={{ color: selected.includes(key) ? color : undefined }}>{label}</span>
            </label>
          ))}
        </div>
        <button
          className="btn btn-secondary"
          onClick={fetchTrends}
          disabled={loading || selected.length === 0}
          id="load-trends-btn"
          style={{ marginTop: 8 }}
        >
          {loading ? '⏳ Loading…' : '📊 Load My Trends'}
        </button>
      </div>

      {error && <div className="alert alert-error">❌ {error}</div>}

      {/* ── Charts ── */}
      {data && (
        <>
          {chartRows.length < 2 ? (
            <div className="card trend-not-enough">
              <div style={{ fontSize: '2.5rem', marginBottom: 12 }}>📊</div>
              <div style={{ fontWeight: 600 }}>Only <strong>{chartRows.length}</strong> report found.</div>
              <div style={{ marginTop: 8, color: '#475569', fontSize: '0.85rem' }}>
                Upload at least 2 reports to see trends over time.
              </div>
            </div>
          ) : (
            selected.map(paramKey => {
              const meta = TRACKABLE_PARAMS.find(p => p.key === paramKey)
              if (!meta) return null
              const hasData = chartRows.some(r => r[paramKey] != null)
              if (!hasData) return null

              return (
                <div key={paramKey} className="card trend-chart-card">
                  <div style={{ fontWeight: 700, color: meta.color, marginBottom: 16 }}>
                    {meta.label}
                    <span style={{ color: '#64748b', fontWeight: 400, fontSize: '0.78rem', marginLeft: 8 }}>
                      ({meta.unit}) · Normal: {meta.ref[0]}–{meta.ref[1]}
                    </span>
                  </div>
                  <ResponsiveContainer width="100%" height={200}>
                    <LineChart data={chartRows} margin={{ left: 0, right: 20, top: 8, bottom: 8 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tick={{ fill: '#94a3b8', fontSize: 11 }}
                        axisLine={{ stroke: '#334155' }} tickLine={false} />
                      <YAxis tick={{ fill: '#94a3b8', fontSize: 11 }}
                        axisLine={false} tickLine={false} width={50} />
                      <Tooltip content={<CustomTooltip />} />
                      <ReferenceLine y={meta.ref[0]} stroke={meta.color} strokeDasharray="4 3" strokeOpacity={0.4}>
                        <Label value="Low" position="right" fill={meta.color} fontSize={10} opacity={0.6} />
                      </ReferenceLine>
                      <ReferenceLine y={meta.ref[1]} stroke={meta.color} strokeDasharray="4 3" strokeOpacity={0.4}>
                        <Label value="High" position="right" fill={meta.color} fontSize={10} opacity={0.6} />
                      </ReferenceLine>
                      <Line type="monotone" dataKey={paramKey} stroke={meta.color} strokeWidth={2.5}
                        dot={{ r: 5, fill: meta.color, strokeWidth: 2, stroke: '#0f172a' }}
                        activeDot={{ r: 7 }} connectNulls={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )
            })
          )}
        </>
      )}
    </div>
  )
}
