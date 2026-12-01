import { useEffect, useId, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { AlertCircle, Check, ChevronDown, Clipboard, Database, FileSearch, LoaderCircle, RefreshCw } from 'lucide-react'
import { display, label, metricLabel, metricValue, number, unitLabel } from './api'
import type { Row } from './api'

export function PageHead({ title, sub, action }: { title: string; sub?: string; action?: ReactNode }) {
  return <header className="page-head"><div><h1>{title}</h1>{sub && <p>{sub}</p>}</div>{action}</header>
}
export function Pending() {
  return <div className="blank" role="status"><LoaderCircle className="spin" size={22}/>Loading data…</div>
}
export function ErrorBox({ message, retry }: { message: string; retry?: () => void }) {
  return <div className="error" role="alert"><AlertCircle size={19}/><span>{message}</span>{retry && <button className="quiet" onClick={retry}><RefreshCw size={15}/>Retry</button>}</div>
}
export function Empty({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return <div className="empty"><FileSearch size={28}/><strong>{title}</strong>{children && <p>{children}</p>}{action}</div>
}
const measurementColumns = new Set(['previous_value', 'latest_value', 'change'])
function cell(key: string, value: unknown, unit?: string) {
  if (unit) return metricValue(value, unit)
  // Purchase months are stored as their first day; show the month itself.
  if (key === 'month' && typeof value === 'string' && /^\d{4}-\d{2}-01$/.test(value)) return value.slice(0, 7)
  if (typeof value === 'number' && Number.isFinite(value)) return number(value, Number.isInteger(value) ? 0 : 4)
  return metricValue(value, unit)
}
export function Table({ rows, caption = 'Data table', units }: { rows?: Row[]; caption?: string; units?: Record<string, string> }) {
  if (!rows?.length) return <Empty title="No data to display"/>
  const keys = [...new Set(rows.flatMap(r => Object.keys(r)))]
  return <div className="table-scroll" tabIndex={0} role="region" aria-label={caption}><table><caption className="sr-only">{caption}</caption>
    <thead><tr>{keys.map(k => <th key={k} scope="col">{metricLabel(k, units?.[k])}</th>)}</tr></thead>
    <tbody>{rows.map((r, i) => <tr key={i}>{keys.map(k => {
      const unit = measurementColumns.has(k) && typeof r.unit === 'string' ? r.unit : units?.[k]
      return <td key={k}>{cell(k, r[k], unit)}</td>
    })}</tr>)}</tbody>
  </table></div>
}
export function Facts({ value }: { value: unknown }) {
  if (Array.isArray(value)) return value.length ? <ul className="fact-items">{value.map((item, i) => <li key={i}><Facts value={item}/></li>)}</ul> : <div className="fact-value">None</div>
  if (!value || typeof value !== 'object') return <div className="fact-value">{display(value)}</div>
  return <dl className="facts">{Object.entries(value).map(([k, v]) =>
    <div key={k}><dt>{label(k)}</dt><dd>{v !== null && typeof v === 'object' ? <Facts value={v}/> : display(v)}</dd></div>)}</dl>
}
export function Fold({ title, children, open }: { title: string; children: ReactNode; open?: boolean }) {
  return <details className="fold" open={open}><summary>{title}<ChevronDown size={16}/></summary><div className="fold-body">{children}</div></details>
}
export function Sql({ sql }: { sql: unknown }) {
  const [feedback, setFeedback] = useState('')
  if (typeof sql !== 'string' || !sql.trim()) return null
  async function copy() {
    try {
      await navigator.clipboard.writeText(String(sql)); setFeedback('SQL copied')
    } catch { setFeedback('Select the SQL below and copy it.') }
  }
  return <section className="sql"><div><span><Database size={15}/>Executed SQL</span><button className="copy" onClick={copy}>{feedback === 'SQL copied' ? <Check size={15}/> : <Clipboard size={15}/>}Copy SQL</button></div>
    <pre tabIndex={0}>{sql}</pre><span className="copy-message" role="status">{feedback}</span></section>
}
export const chartColors = ['#0071e3', '#3187d9', '#5098d6', '#65a0c9', '#82adbf', '#97b6bd']
export function BarChart({ rows, x, y, formatter = number }: { rows: Row[]; x: string; y: string; formatter?: (n: number) => string }) {
  const valid = rows.filter(r => typeof r[y] === 'number' && Number.isFinite(r[y]))
  if (!valid.length) return <Empty title="No data to chart"/>
  const max = Math.max(1, ...valid.map(r => Math.abs(Number(r[y]))))
  return <ol className="bars">{valid.map((r, i) => <li key={i}><div><span className="rank">{String(i + 1).padStart(2, '0')}</span>
    <span className="category">{display(r[x]).replaceAll('_', ' ')}</span><strong>{formatter(Number(r[y]))}</strong></div>
    <div className="track"><i style={{ width: Math.abs(Number(r[y])) / max * 100 + '%', background: chartColors[Math.min(i, 5)] }}/></div></li>)}</ol>
}
function tick(value: number) {
  return new Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 }).format(value)
}
export function Trend({ rows, x, y, unit }: { rows: Row[]; x: string; y: string; unit: string }) {
  const chart = useRef<HTMLDivElement>(null)
  const uid = useId().replace(/[^a-z0-9]/gi, '')
  const [width, setWidth] = useState(540)
  const [index, setIndex] = useState<number | null>(null)
  useEffect(() => {
    const target = chart.current
    if (!target) return
    const observer = new ResizeObserver(entries => setWidth(Math.max(160, Math.floor(entries[0].contentRect.width))))
    observer.observe(target)
    return () => observer.disconnect()
  }, [])
  const values = rows.map((row, i) => {
    const value = row[y]
    return { x: String(row[x]), y: typeof value === 'number' && Number.isFinite(value) ? value : null, i }
  })
  const numeric = values.flatMap(p => p.y === null ? [] : [p.y])
  if (numeric.length === 0) return <Empty title="No data for this metric"/>
  const bottom = 165, top = 16, left = 40, right = width - 14
  const topValue = Math.max(0, ...numeric)
  const lowValue = Math.min(0, ...numeric)
  const range = Math.max(unit === 'fraction' ? 0.01 : 1, topValue - lowValue)
  const size = 10 ** Math.floor(Math.log10(range / 3))
  const step = Math.ceil(range / 3 / size) * size
  const min = Math.floor(lowValue / step) * step
  const max = Math.max(min + 3 * step, Math.ceil(topValue / step) * step)
  const ticks = Array.from({ length: Math.round((max - min) / step) + 1 }, (_, i) => min + i * step)
  const yPos = (n: number) => bottom - (n - min) / (max - min) * (bottom - top)
  const months = values.map(p => /^(\d{4})-(\d{2})/.exec(p.x))
  const axis = x === 'month' && months.every(m => m !== null)
    ? months.map(m => Number(m![1]) * 12 + Number(m![2])) : values.map(p => p.i)
  const first = Math.min(...axis), last = Math.max(...axis)
  const pos = values.map((p, i) => ({
    ...p, px: first === last ? (right + left) / 2 : left + (axis[i] - first) / (last - first) * (right - left),
    py: p.y === null ? null : yPos(p.y),
  }))
  const segments: (typeof pos)[] = []
  let segment: typeof pos = []
  for (const point of pos) {
    if (point.py === null) {
      segment = []
    } else {
      if (!segment.length) segments.push(segment)
      segment.push(point)
    }
  }
  const active = index === null ? null : pos[Math.min(index, pos.length - 1)]
  const labels = Math.max(2, Math.floor((right - left) / 85))
  const markIndices = new Set(Array.from({length: Math.min(labels, pos.length)}, (_, i) => Math.round(i * (pos.length - 1) / Math.max(1, Math.min(labels, pos.length) - 1))))
  const activeValue = active?.y == null ? 'No data' : (unit ? metricValue(active.y, unit) : number(active.y))
  return <div className="trend" ref={chart}>
    <div className="axis-unit">{unitLabel(unit)}</div>
    <svg viewBox={'0 0 ' + width + ' 196'} style={{ width: '100%', height: 196 }} role="img" tabIndex={0}
      aria-label={metricLabel(y, unit) + ' trend. Use the left and right arrow keys to explore each value.'}
      onFocus={() => setIndex(0)} onBlur={() => setIndex(null)}
      onKeyDown={e => { if (['ArrowRight', 'ArrowLeft'].includes(e.key)) { e.preventDefault(); setIndex(n => Math.max(0, Math.min(pos.length - 1, (n ?? 0) + (e.key === 'ArrowRight' ? 1 : -1)))) } }}
      onPointerMove={e => { const at = e.clientX - e.currentTarget.getBoundingClientRect().left; setIndex(pos.reduce((best, p, i) => Math.abs(p.px - at) < Math.abs(pos[best].px - at) ? i : best, 0)) }}
      onPointerLeave={() => setIndex(null)}>
      <defs><linearGradient id={uid} x1="0" x2="0" y1="0" y2="1"><stop stopColor="#1584ed" stopOpacity=".22"/><stop offset="1" stopColor="#1584ed" stopOpacity=".015"/></linearGradient></defs>
      {ticks.map(v => <g key={v}><line x1={left} x2={right} y1={yPos(v)} y2={yPos(v)} stroke="#dddfe4" strokeDasharray="3 4"/><text x={left - 8} y={yPos(v) + 4} textAnchor="end">{tick(unit === 'fraction' ? v * 100 : v)}</text></g>)}
      {segments.map(points => {
        const line = points.map(p => p.px + ',' + p.py).join(' ')
        return <g key={points[0].i}>
          <polygon points={points[0].px + ',' + bottom + ' ' + line + ' ' + points[points.length - 1].px + ',' + bottom} fill={'url(#' + uid + ')'}/>
          <polyline points={line} fill="none" stroke="#0071e3" strokeWidth="2.8" strokeLinejoin="round" strokeLinecap="round"/>
          {points.filter(p => points.length === 1 || markIndices.has(p.i)).map(p => <circle key={p.i} cx={p.px} cy={p.py ?? undefined} r="3.4" stroke="#0071e3" strokeWidth="2" fill="white"/>)}
        </g>
      })}
      {pos.filter(p => markIndices.has(p.i)).map(p => <text key={p.i} x={p.px} y={188} textAnchor={p === pos[0] ? 'start' : p === pos[pos.length - 1] ? 'end' : 'middle'}>{p.x.slice(0, 7)}</text>)}
      {active && <g><line x1={active.px} x2={active.px} y1={top} y2={bottom} stroke="#579ce4" strokeDasharray="3 4"/>{active.py !== null && <circle cx={active.px} cy={active.py} r="4.8" fill="#0071e3" stroke="white" strokeWidth="2"/>}</g>}
    </svg>
    {active && <div className="chart-tip" role="status">{active.x} · {activeValue}{active.y !== null && unitLabel(unit) !== '%' && ' ' + unit}</div>}
  </div>
}
