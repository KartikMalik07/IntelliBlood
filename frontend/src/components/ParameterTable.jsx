import { useState } from 'react'

const STATUS_COLORS = {
  normal:     '#22c55e',
  borderline: '#eab308',
  abnormal:   '#ef4444',
  unknown:    '#64748b',
}

function StatusBadge({ status }) {
  const s = (status || 'unknown').toLowerCase()
  const icons = { normal: '✅', borderline: '⚠️', abnormal: '🔴', unknown: '❓' }
  return (
    <span className={`badge badge-${s}`}>
      {icons[s] || '❓'} {s.charAt(0).toUpperCase() + s.slice(1)}
    </span>
  )
}

const ALL_STATUSES = ['normal', 'borderline', 'abnormal', 'unknown']

export default function ParameterTable({ parameters }) {
  const [search, setSearch]         = useState('')
  const [activeFilters, setFilters] = useState(['borderline', 'abnormal'])

  if (!parameters || parameters.length === 0) {
    return (
      <div className="card" style={{ color: '#64748b', textAlign: 'center' }}>
        No structured parameters could be extracted from this report.
      </div>
    )
  }

  function toggleFilter(s) {
    setFilters(prev =>
      prev.includes(s) ? prev.filter(x => x !== s) : [...prev, s]
    )
  }

  const filtered = parameters.filter(p => {
    const matchSearch = !search || (p.name || '').toLowerCase().includes(search.toLowerCase())
    const matchFilter = activeFilters.length === 0 || activeFilters.includes(p.status || 'unknown')
    return matchSearch && matchFilter
  })

  return (
    <div>
      {/* Filters */}
      <div className="table-search">
        <input
          className="search-input"
          type="text"
          placeholder="🔍 Search parameters…"
          value={search}
          onChange={e => setSearch(e.target.value)}
          id="param-search"
        />
        <div className="filter-chips">
          {ALL_STATUSES.map(s => (
            <button
              key={s}
              className={`chip ${activeFilters.includes(s) ? `active-${s}` : ''}`}
              onClick={() => toggleFilter(s)}
              id={`filter-${s}`}
            >
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </button>
          ))}
          <button
            className="chip"
            onClick={() => setFilters([])}
            title="Show all"
          >
            All
          </button>
        </div>
      </div>

      {/* Table */}
      <div style={{ overflowX: 'auto' }}>
        <table className="param-table">
          <thead>
            <tr>
              <th>Parameter</th>
              <th>Value</th>
              <th>Unit</th>
              <th>Reference Range</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={5} style={{ textAlign: 'center', color: '#475569', padding: '24px' }}>
                  No parameters match the current filters.
                </td>
              </tr>
            ) : (
              filtered.map((p, i) => (
                <tr key={i}>
                  <td><strong>{p.name}</strong></td>
                  <td style={{ color: STATUS_COLORS[p.status || 'unknown'] }}>{p.value}</td>
                  <td style={{ color: '#94a3b8' }}>{p.unit}</td>
                  <td style={{ color: '#64748b' }}>{p.reference_range || '—'}</td>
                  <td><StatusBadge status={p.status} /></td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div style={{ color: '#475569', fontSize: '0.75rem', marginTop: 10 }}>
        Showing {filtered.length} of {parameters.length} parameters
      </div>
    </div>
  )
}
