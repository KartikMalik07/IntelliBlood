import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, Cell, ResponsiveContainer,
  PieChart, Pie, Legend,
} from 'recharts'

const STATUS_COLORS = {
  normal:     '#22c55e',
  borderline: '#eab308',
  abnormal:   '#ef4444',
  unknown:    '#64748b',
}

const PIE_COLORS = ['#ef4444','#eab308','#63b3ed','#7c3aed','#22c55e','#f59e0b','#8b5cf6','#06b6d4']

function CustomTooltip({ active, payload }) {
  if (!active || !payload?.length) return null
  const d = payload[0].payload
  return (
    <div style={{
      background: '#1e293b', border: '1px solid rgba(99,179,237,0.3)',
      borderRadius: 8, padding: '10px 14px', fontSize: '0.82rem', color: '#e2e8f0'
    }}>
      <strong>{d.name}</strong><br />
      Value: <span style={{ color: STATUS_COLORS[d.status] }}>{d.value}</span> {d.unit}<br />
      Range: {d.ref_low !== undefined ? `${d.ref_low} – ${d.ref_high ?? '∞'}` : '—'}
    </div>
  )
}

export default function ParameterChart({ parameters, systems }) {
  // Only params with numeric values and reference ranges
  const chartData = (parameters || [])
    .filter(p => p.value_num !== null && p.value_num !== undefined && p.ref_low !== undefined)
    .slice(0, 20)
    .map(p => ({
      name:     (p.name || '').slice(0, 22),
      value:    p.value_num,
      ref_low:  p.ref_low,
      ref_high: p.ref_high,
      unit:     p.unit || '',
      status:   p.status || 'unknown',
      // Normalise value to % of reference midpoint so bars are comparable
      pct: p.ref_high
        ? Math.round((p.value_num / ((p.ref_low + p.ref_high) / 2)) * 100)
        : 100,
    }))

  // Pie chart: system issue distribution
  const pieData = Object.entries(systems || {})
    .map(([name, s]) => ({
      name: name.charAt(0).toUpperCase() + name.slice(1),
      value: s.abnormal + s.borderline,
    }))
    .filter(d => d.value > 0)

  if (chartData.length === 0) {
    return (
      <div className="card" style={{ color: '#64748b', textAlign: 'center' }}>
        Not enough numeric data to visualize. Make sure reference ranges are included in your report.
      </div>
    )
  }

  return (
    <div>
      {/* ── Bar Chart: value vs reference ─────────────────────────────────── */}
      <div className="card" style={{ marginBottom: 20 }}>
        <div style={{ color: '#63b3ed', fontWeight: 700, marginBottom: 16 }}>
          📊 Parameter Values vs Reference Ranges
        </div>
        <div className="alert alert-info" style={{ fontSize: '0.78rem', marginBottom: 16 }}>
          💡 Dashed line = reference midpoint (100%). Bars show your value relative to that midpoint.
        </div>
        <ResponsiveContainer width="100%" height={Math.max(280, chartData.length * 34)}>
          <BarChart data={chartData} layout="vertical" margin={{ left: 10, right: 50, top: 4, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={false} />
            <XAxis
              type="number" domain={[0, 200]}
              tickFormatter={v => `${v}%`}
              tick={{ fill: '#94a3b8', fontSize: 11 }}
              axisLine={{ stroke: '#334155' }} tickLine={false}
            />
            <YAxis
              type="category" dataKey="name" width={130}
              tick={{ fill: '#e2e8f0', fontSize: 11 }}
              axisLine={false} tickLine={false}
            />
            <Tooltip content={<CustomTooltip />} cursor={{ fill: 'rgba(99,179,237,0.06)' }} />
            <ReferenceLine x={100} stroke="#63b3ed" strokeDasharray="4 3" strokeWidth={1.5} />
            <Bar dataKey="pct" radius={[0, 4, 4, 0]} maxBarSize={18}>
              {chartData.map((entry, i) => (
                <Cell key={i} fill={STATUS_COLORS[entry.status]} fillOpacity={0.85} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* ── Pie Chart: system breakdown ────────────────────────────────────── */}
      {pieData.length > 0 && (
        <div className="card">
          <div style={{ color: '#63b3ed', fontWeight: 700, marginBottom: 16 }}>
            🫀 Issue Distribution by Body System
          </div>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={pieData}
                cx="50%" cy="50%"
                innerRadius={70} outerRadius={110}
                paddingAngle={3}
                dataKey="value"
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                labelLine={{ stroke: '#475569' }}
              >
                {pieData.map((_, i) => (
                  <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />
                ))}
              </Pie>
              <Legend
                formatter={v => <span style={{ color: '#94a3b8', fontSize: '0.8rem' }}>{v}</span>}
              />
              <Tooltip
                contentStyle={{ background: '#1e293b', border: '1px solid rgba(99,179,237,0.3)', borderRadius: 8 }}
                labelStyle={{ color: '#e2e8f0' }}
                itemStyle={{ color: '#94a3b8' }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  )
}
