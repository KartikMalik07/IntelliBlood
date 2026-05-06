/**
 * GaugeChart — SVG gauge drawn manually (no external lib needed).
 * score: 0–100, level: "Excellent" | "Good" | "Fair" | "Poor" | "Critical"
 */
export default function GaugeChart({ score, level }) {
  const pct   = Math.min(Math.max(score, 0), 100) / 100
  const color = score >= 70 ? '#22c55e' : score >= 40 ? '#eab308' : '#ef4444'

  // SVG arc parameters
  const cx = 110, cy = 110, r = 80
  const startAngle = Math.PI       // 180° (left)
  const endAngle   = 0             // 0°   (right)
  const sweepAngle = startAngle - endAngle   // total arc = 180°

  // Arc helpers
  function polarToXY(angle, radius) {
    return {
      x: cx + radius * Math.cos(angle),
      y: cy - radius * Math.sin(angle),
    }
  }

  function describeArc(startA, endA, radius) {
    const s = polarToXY(startA, radius)
    const e = polarToXY(endA, radius)
    const large = startA - endA > Math.PI ? 1 : 0
    return `M ${s.x} ${s.y} A ${radius} ${radius} 0 ${large} 1 ${e.x} ${e.y}`
  }

  // Needle angle: maps [0,1] → [π, 0]
  const needleAngle = Math.PI - pct * Math.PI
  const needleTip = polarToXY(needleAngle, r - 8)

  return (
    <div style={{ textAlign: 'center' }}>
      <svg viewBox="0 0 220 130" style={{ width: '100%', maxWidth: 260, overflow: 'visible' }}>
        {/* Background arc zones */}
        <path d={describeArc(Math.PI, Math.PI * 0.6, r)} stroke="rgba(239,68,68,0.2)"  strokeWidth={18} fill="none" strokeLinecap="round" />
        <path d={describeArc(Math.PI * 0.6, Math.PI * 0.3, r)} stroke="rgba(234,179,8,0.2)"  strokeWidth={18} fill="none" />
        <path d={describeArc(Math.PI * 0.3, 0, r)} stroke="rgba(34,197,94,0.2)"  strokeWidth={18} fill="none" strokeLinecap="round" />

        {/* Value arc */}
        <path
          d={describeArc(Math.PI, needleAngle, r)}
          stroke={color}
          strokeWidth={10}
          fill="none"
          strokeLinecap="round"
          style={{ transition: 'all 0.6s ease' }}
        />

        {/* Needle */}
        <line
          x1={cx} y1={cy}
          x2={needleTip.x} y2={needleTip.y}
          stroke={color} strokeWidth={3} strokeLinecap="round"
          style={{ transition: 'all 0.6s ease' }}
        />
        <circle cx={cx} cy={cy} r={6} fill={color} />

        {/* Score text */}
        <text x={cx} y={cy + 26} textAnchor="middle" fill={color} fontSize={28} fontWeight={800} fontFamily="Inter,sans-serif">
          {Math.round(score)}
        </text>
        <text x={cx} y={cy + 42} textAnchor="middle" fill="#94a3b8" fontSize={10} fontFamily="Inter,sans-serif">
          / 100
        </text>
      </svg>

      <div style={{ color, fontWeight: 700, fontSize: '1.1rem', marginTop: -4 }}>{level}</div>
      <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: 2 }}>Health Score</div>
    </div>
  )
}
