import { useState, useEffect, useRef } from 'react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts'

const API_BASE = ''
const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
const MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
]

function ScoreGauge({ score, label, routeLabel, visible }) {
  const [displayScore, setDisplayScore] = useState(0)
  const ref = useRef(null)

  useEffect(() => {
    if (!visible || score == null) return
    let start = 0
    const end = score
    const duration = 1200
    const step = 16
    const inc = (end - start) / (duration / step)
    const timer = setInterval(() => {
      start += inc
      if (start >= end) {
        setDisplayScore(end)
        clearInterval(timer)
      } else {
        setDisplayScore(Math.round(start))
      }
    }, step)
    return () => clearInterval(timer)
  }, [score, visible])

  const color = score >= 80 ? '#22c55e' : score >= 60 ? '#eab308' : score >= 40 ? '#f97316' : '#ef4444'
  const pct = displayScore / 100

  return (
    <div className="animate-fade-in">
      <p className="text-sky-400/90 text-sm font-medium mb-1">{routeLabel}</p>
      <div className="relative w-48 h-48 mx-auto">
        <svg viewBox="0 0 100 100" className="w-full h-full -rotate-90">
          <circle cx="50" cy="50" r="42" fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth="10" />
          <circle
            cx="50" cy="50" r="42"
            fill="none"
            stroke={color}
            strokeWidth="10"
            strokeLinecap="round"
            strokeDasharray={`${pct * 264} 264`}
            className="transition-all duration-300"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-4xl font-bold tabular-nums" style={{ color }}>{displayScore}</span>
          <span className="text-white/70 text-sm">FlightIQ Score</span>
          <span className="text-sm font-medium mt-0.5" style={{ color }}>{label}</span>
        </div>
      </div>
    </div>
  )
}

export default function App() {
  const [options, setOptions] = useState({ carriers: [], airports: [] })
  const [carrier, setCarrier] = useState('')
  const [origin, setOrigin] = useState('')
  const [dest, setDest] = useState('')
  const [dayOfWeek, setDayOfWeek] = useState(3)
  const [month, setMonth] = useState(6)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [result, setResult] = useState(null)
  const [resultsVisible, setResultsVisible] = useState(false)

  useEffect(() => {
    fetch(`${API_BASE}/api/options`)
      .then((r) => r.json())
      .then((data) => {
        setOptions(data)
        if (data.carriers?.length && !carrier) setCarrier(data.carriers[0])
        if (data.airports?.length && !origin) setOrigin(data.airports[0])
        if (data.airports?.length && !dest) setDest(data.airports[data.airports.length - 1] || data.airports[0])
      })
      .catch(() => setError('Could not load options. Is the backend running?'))
  }, [])

  const handleAnalyze = () => {
    setError(null)
    setResult(null)
    setResultsVisible(false)
    setLoading(true)
    fetch(`${API_BASE}/api/predict`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        carrier: carrier || options.carriers?.[0],
        origin: origin || options.airports?.[0],
        dest: dest || options.airports?.[0],
        day_of_week: dayOfWeek,
        dep_hour: 8,
        month,
      }),
    })
      .then((r) => {
        if (!r.ok) throw new Error('Prediction failed')
        return r.json()
      })
      .then((data) => {
        setResult(data)
        setResultsVisible(true)
        setTimeout(() => {
          document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' })
        }, 100)
      })
      .catch(() => setError('Prediction failed. Check backend and try again.'))
      .finally(() => setLoading(false))
  }

  const delayLabel = result?.predicted_delay_minutes
  const delayDisplay =
    delayLabel == null
      ? null
      : delayLabel <= 0
        ? { text: `${Math.abs(Math.round(delayLabel))} min early 🎉`, color: 'text-sky-400' }
        : delayLabel <= 15
          ? { text: 'On Time ✓', color: 'text-green-400' }
          : { text: `+${Math.round(delayLabel)} min delayed`, color: 'text-amber-400' }

  const cancelPct = result?.cancellation_probability != null
    ? (result.cancellation_probability * 100).toFixed(1)
    : null
  const cancelColor =
    cancelPct == null
      ? ''
      : cancelPct < 2
        ? 'text-green-400'
        : cancelPct < 5
          ? 'text-amber-400'
          : 'text-red-400'

  const delayBreakdown = result?.historical_stats
    ? [
        { name: 'Carrier', value: result.historical_stats.carrier_delay_pct * 100, fill: '#38bdf8' },
        { name: 'Weather', value: result.historical_stats.weather_delay_pct * 100, fill: '#0ea5e9' },
        { name: 'ATC (NAS)', value: result.historical_stats.nas_delay_pct * 100, fill: '#6366f1' },
        { name: 'Late Aircraft', value: result.historical_stats.late_aircraft_pct * 100, fill: '#8b5cf6' },
      ].filter((d) => d.value > 0)
    : []

  const complaintTrend = result?.complaint_stats?.monthly_trend
    ? [
        { month: 'Jan', count: result.complaint_stats.monthly_trend[0] },
        { month: 'Feb', count: result.complaint_stats.monthly_trend[1] },
        { month: 'Mar', count: result.complaint_stats.monthly_trend[2] },
        { month: 'Apr', count: result.complaint_stats.monthly_trend[3] },
      ]
    : []

  return (
    <div className="min-h-screen bg-navy">
      {/* Header */}
      <header className="border-b border-white/10 bg-black/20">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center gap-3">
          <span className="text-2xl">✈️</span>
          <div>
            <h1 className="text-xl font-bold text-white">FlightIQ</h1>
            <p className="text-xs text-white/60">Know Before You Go</p>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-8">
        {/* Hero + Search */}
        <section className="mb-12">
          <h2 className="text-3xl font-bold text-white mb-2">Is your flight worth it?</h2>
          <p className="text-white/60 mb-8">Get delay and cancellation predictions plus historical stats.</p>

          <div
            className="rounded-2xl p-6 border border-white/10 shadow-xl"
            style={{ background: 'rgba(255,255,255,0.05)' }}
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4 items-end">
              <div>
                <label className="block text-sm text-white/70 mb-1">Airline</label>
                <select
                  value={carrier}
                  onChange={(e) => setCarrier(e.target.value)}
                  className="w-full rounded-lg bg-white/10 border border-white/20 text-white px-3 py-2 focus:ring-2 focus:ring-sky-500 focus:border-transparent"
                >
                  {options.carriers?.map((c) => (
                    <option key={c} value={c} className="bg-navy-light text-white">{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-white/70 mb-1">From</label>
                <select
                  value={origin}
                  onChange={(e) => setOrigin(e.target.value)}
                  className="w-full rounded-lg bg-white/10 border border-white/20 text-white px-3 py-2 focus:ring-2 focus:ring-sky-500"
                >
                  {options.airports?.map((a) => (
                    <option key={a} value={a} className="bg-navy-light text-white">{a}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-white/70 mb-1">To</label>
                <select
                  value={dest}
                  onChange={(e) => setDest(e.target.value)}
                  className="w-full rounded-lg bg-white/10 border border-white/20 text-white px-3 py-2 focus:ring-2 focus:ring-sky-500"
                >
                  {options.airports?.map((a) => (
                    <option key={a} value={a} className="bg-navy-light text-white">{a}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-white/70 mb-1">Day of week</label>
                <select
                  value={dayOfWeek}
                  onChange={(e) => setDayOfWeek(Number(e.target.value))}
                  className="w-full rounded-lg bg-white/10 border border-white/20 text-white px-3 py-2 focus:ring-2 focus:ring-sky-500"
                >
                  {DAYS.map((d, i) => (
                    <option key={d} value={i + 1} className="bg-navy-light text-white">{d}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-sm text-white/70 mb-1">Month</label>
                <select
                  value={month}
                  onChange={(e) => setMonth(Number(e.target.value))}
                  className="w-full rounded-lg bg-white/10 border border-white/20 text-white px-3 py-2 focus:ring-2 focus:ring-sky-500"
                >
                  {MONTHS.map((m, i) => (
                    <option key={m} value={i + 1} className="bg-navy-light text-white">{m}</option>
                  ))}
                </select>
              </div>
            </div>
            <div className="mt-4">
              <button
                onClick={handleAnalyze}
                disabled={loading}
                className="px-6 py-3 rounded-xl font-semibold text-white bg-sky-500 hover:bg-sky-400 disabled:opacity-50 transition"
              >
                {loading ? 'Analyzing…' : 'Analyze Flight'}
              </button>
            </div>
          </div>

          {error && (
            <div className="mt-4 rounded-xl border border-red-500/50 bg-red-500/10 text-red-300 px-4 py-3">
              {error}
            </div>
          )}
        </section>

        {/* Results */}
        {result && (
          <section id="results" className="animate-fade-in space-y-8">
            {/* Score + route */}
            <div
              className="rounded-2xl p-8 border border-white/10 flex flex-col items-center"
              style={{ background: 'rgba(255,255,255,0.05)' }}
            >
              <ScoreGauge
                score={result.flightiq_score}
                label={result.score_label}
                routeLabel={`${result.complaint_stats?.airline_name || carrier} · ${origin} → ${dest} · ${DAYS[dayOfWeek - 1]} · ${MONTHS[month - 1]}`}
                visible={resultsVisible}
              />
            </div>

            {/* Two prediction cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div
                className="rounded-2xl p-6 border border-white/10"
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                <h3 className="text-sm text-white/70 mb-1">Predicted Arrival Delay</h3>
                <p className={`text-2xl font-bold ${delayDisplay?.color || 'text-white'}`}>
                  {delayDisplay?.text ?? '—'}
                </p>
              </div>
              <div
                className="rounded-2xl p-6 border border-white/10"
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                <h3 className="text-sm text-white/70 mb-1">Cancellation Risk</h3>
                <p className={`text-2xl font-bold ${cancelColor}`}>
                  {cancelPct != null ? `${cancelPct}%` : '—'}
                </p>
              </div>
            </div>

            {/* Stats row */}
            {result.historical_stats && (
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                {[
                  { label: 'On-Time Rate', value: `${(result.historical_stats.on_time_rate * 100).toFixed(0)}%` },
                  { label: 'Avg Delay (route)', value: `${result.historical_stats.avg_delay_this_route} min` },
                  { label: 'Route Distance', value: `${result.historical_stats.avg_distance_miles} mi` },
                  { label: 'Q1 Complaints', value: result.complaint_stats?.q1_total_complaints ?? '—' },
                ].map(({ label, value }) => (
                  <div
                    key={label}
                    className="rounded-xl p-4 border border-white/10"
                    style={{ background: 'rgba(255,255,255,0.05)' }}
                  >
                    <p className="text-xs text-white/60">{label}</p>
                    <p className="text-lg font-semibold text-white">{value}</p>
                  </div>
                ))}
              </div>
            )}

            {/* Delay cause breakdown */}
            {delayBreakdown.length > 0 && (
              <div
                className="rounded-2xl p-6 border border-white/10"
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                <h3 className="text-lg font-semibold text-white mb-4">What&apos;s behind the delays?</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={delayBreakdown} layout="vertical" margin={{ left: 60, right: 20 }}>
                      <XAxis type="number" unit="%" domain={[0, 100]} tick={{ fill: '#9ca3af' }} />
                      <YAxis type="category" dataKey="name" tick={{ fill: '#9ca3af' }} width={60} />
                      <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid rgba(255,255,255,0.1)' }} formatter={(v) => [`${Number(v).toFixed(1)}%`, '']} />
                      <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                        {delayBreakdown.map((entry, i) => (
                          <Cell key={i} fill={entry.fill} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {/* Complaint trend */}
            {complaintTrend.length > 0 && (
              <div
                className="rounded-2xl p-6 border border-white/10"
                style={{ background: 'rgba(255,255,255,0.05)' }}
              >
                <h3 className="text-lg font-semibold text-white mb-4">Passenger Complaints (2024 Q1)</h3>
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={complaintTrend} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
                      <XAxis dataKey="month" tick={{ fill: '#9ca3af' }} />
                      <YAxis tick={{ fill: '#9ca3af' }} />
                      <Tooltip contentStyle={{ background: '#1f2937', border: '1px solid rgba(255,255,255,0.1)' }} />
                      <Bar dataKey="count" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {result.low_data_warning && (
              <div className="rounded-xl border border-amber-500/50 bg-amber-500/10 text-amber-200 px-4 py-3">
                Limited historical data for this route — predictions may be less accurate.
              </div>
            )}
          </section>
        )}
      </main>
    </div>
  )
}
