import { useState } from 'react'
import { ArrowDownToLine, ArrowRight, CheckCircle2, CircleAlert, Info, ScanSearch } from 'lucide-react'
import { api, display, errorText, exportJson, metricLabel, metricValue, modeName, number, percent, stateName } from './api'
import type { Answer, Investigation, InvestigationDetails } from './api'
import { MerchantRanking, ProductOutlook } from './SkillResults'
import { BarChart, ErrorBox, Facts, Fold, Sql, Table, Trend } from './ui'

export function DateFields({ start, end, setStart, setEnd, disabled }: { disabled?: boolean; start: string; end: string; setStart: (s: string) => void; setEnd: (s: string) => void }) {
  return <div className="dates"><label>Start date<input type="date" disabled={disabled} value={start} onChange={e => setStart(e.target.value)}/></label><label>End date (inclusive)<input type="date" disabled={disabled} value={end} onChange={e => setEnd(e.target.value)}/></label></div>
}
export const BAD_RANGE = 'Choose an end date on or after the start date.'
// People pick the last day they want included; the API takes the day after (an exclusive end).
export function exclusiveEnd(end: string) {
  if (!end) return undefined
  const day = new Date(end + 'T00:00:00Z')
  day.setUTCDate(day.getUTCDate() + 1)
  return day.toISOString().slice(0, 10)
}
// A clarification whose every reason is a missing data source cannot be fixed by rephrasing.
const dataGap = (result: Answer) => {
  const reasons = result.evidence?.clarification_reasons
  return result.status === 'clarification_required' && Array.isArray(reasons) && reasons.length > 0
    && reasons.every(r => typeof r === 'string' && r.endsWith('_unavailable'))
}
function QueryData({ result }: { result: Answer }) {
  const [view, setView] = useState('chart')
  const explicit = result.charts?.length ? result.charts : null
  const legacy = result.chart
  const charts = explicit ?? (legacy && result.table.some(row => Number.isFinite(row[legacy.y])) ? [legacy] : [])
  const units = { ...Object.fromEntries(charts.flatMap(chart => chart.unit ? [[chart.y, chart.unit]] : [])), ...result.evidence?.units }
  return <><div className="panel-head compact"><h3>Query data</h3>
    {!!charts.length && <div className="seg" role="group" aria-label="Query data view"><button type="button" aria-pressed={view === 'chart'} onClick={() => setView('chart')}>Chart</button><button type="button" aria-pressed={view === 'table'} onClick={() => setView('table')}>Table</button></div>}
  </div>
    {view === 'chart' && charts.length ? charts.map(chart => {
      const unit = chart.unit ?? units[chart.y] ?? (/revenue|aov|value|amount/i.test(chart.y) ? 'BRL' : '')
      return <div key={chart.x + '/' + chart.y}>
        {explicit && <h4>{metricLabel(chart.y, unit)}</h4>}
        {chart.type === 'line'
          ? <Trend rows={result.table} x={chart.x} y={chart.y} unit={unit}/>
          : <BarChart rows={result.table} x={chart.x} y={chart.y}
              formatter={v => explicit ? metricValue(v, unit) : number(v, Number.isInteger(v) ? 0 : 2)}/>}
      </div>
    }) : <Table rows={result.table} caption="Query data" units={units}/>}
  </>
}
// The planner returns this sentence when it has no written conclusion; the key figures say more.
const PLACEHOLDER = /^(已返回 [\d,]+ 行分析结果。|Returned [\d,]+ rows for the requested analysis\.)$/
type Headline = { caption?: string; figures: [string, string][] }
function headline(result: Answer, units: Record<string, string>): Headline | null {
  const row = result.table?.[0]
  if (!row || result.evidence?.skill_id) return null
  const numeric = Object.keys(row).filter(k => typeof row[k] === 'number' && Number.isFinite(row[k]))
  const text = Object.keys(row).filter(k => typeof row[k] === 'string')
  const value = (k: string) => units[k] ? metricValue(row[k], units[k]) : number(row[k], Number.isInteger(row[k]) ? 0 : 2)
  if (!numeric.length) return null
  if (result.table.length === 1) return { figures: numeric.slice(0, 3).map(k => [metricLabel(k), value(k)]) }
  // A time series has no single leading row worth calling out.
  if (!text.length || text.some(k => k === 'month' || /^\d{4}-\d{2}/.test(String(row[k])))) return null
  const first = result.evidence?.language === 'zh' ? '排名第一' : 'Top result'
  return { caption: [first, ...text.slice(0, 2).map(k => String(row[k]))].join(' · '),
    figures: numeric.slice(0, 2).map(k => [metricLabel(k), value(k)]) }
}
export function QueryResult({ result }: { result: Answer }) {
  const { sql, warnings, ...evidence } = result.evidence || {}
  const ok = ['ok', 'success', 'completed'].includes(result.status)
  const comparisons = result.investigations ?? []
  const units = { ...Object.fromEntries((result.charts ?? []).map(c => [c.y, c.unit])), ...(result.evidence?.units ?? {}) }
  const top = ok && !comparisons.length ? headline(result, units) : null
  const showAnswer = !(top && PLACEHOLDER.test(result.answer))
  return <section className="panel result-panel" aria-label="Analysis result"><div className="panel-head"><div className="symbol-heading">{ok ? <CheckCircle2 size={20} className="success-text"/> : <CircleAlert size={20}/>}<h2>Analysis result</h2></div><button className="quiet" onClick={() => exportJson(result, result.request_id)}><ArrowDownToLine size={16}/>Export result</button></div>
    <div className="meta-line"><span className="pill">{dataGap(result) ? 'Data not available' : stateName(result.status)}</span><span>{modeName(result.mode)}</span>{result.mode !== 'skill' && evidence.execution === 'local_skill' && <span>Local analysis skill</span>}<span>{number(result.timing_ms)} ms</span></div>
    {top && <div className="headline" role="status">{top.caption && <p className="headline-caption">{top.caption}</p>}
      <dl className="headline-figures">{top.figures.map(([name, value]) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl></div>}
    {showAnswer && <p className="answer" role={top ? undefined : 'status'} lang={evidence.language === "zh" ? "zh-CN" : "en"}>{result.answer}</p>}
    {Array.isArray(warnings) && warnings.length > 0 && <aside className="reading-notes" aria-label="Interpretation notes"><h3>Reading the result</h3><ul>{warnings.map((item, i) => <li key={i}>{String(item)}</li>)}</ul></aside>}
    {comparisons.length > 0 ? comparisons.map(comparison => <section key={comparison.grain} aria-label={comparisonName(comparison.grain)}>
      <div className="panel-head compact"><h3>{comparisonName(comparison.grain)}</h3><span className="pill">{stateName(comparison.status)}</span></div>
      <InvestigationSummary result={comparison} requestId={comparison.request_id ?? result.request_id}/>
    </section>) : !!result.table?.length && (evidence.skill_id === 'merchant-score' ? <MerchantRanking rows={result.table}/> :
      evidence.skill_id === 'product-trend' ? <ProductOutlook rows={result.table}/> : <QueryData result={result}/>)}
    <Fold title="Query evidence and SQL"><Sql sql={sql}/><Fold title="Metrics, filters, and execution details"><Facts value={{request_id: result.request_id, ...evidence}}/></Fold>
      <a className="report-link" href="#data">Open data reference<ArrowRight size={15}/></a></Fold>
    {evidence.skill_id === 'fulfillment' && <a className="report-link" href="#ask/delivery">Compare review rates using both delivery definitions<ArrowRight size={15}/></a>}
  </section>
}
function pointDifference(n: number | null | undefined) { return n == null ? '—' : number(n * 100, 1) + ' percentage points' }
function comparisonName(grain: string) { return grain === 'day' ? 'Calendar-day comparison' : 'Timestamp comparison' }
function InvestigationSummary({ result, requestId }: { result: InvestigationDetails; requestId: string }) {
  return <>
    <div className="group-cards">{(result.groups || []).map(g => <div key={g.group}><small>{g.group === 'late' ? 'Late deliveries' : 'On-time deliveries'}</small><strong>{percent(g.rate)}</strong><span>{number(g.negative)} negative / {number(g.n)} orders</span></div>)}</div>
    <dl className="stat-list"><div><dt>Difference in negative review rates (late − on time)</dt><dd>{pointDifference(result.risk_difference)}</dd></div><div><dt>95% confidence interval</dt><dd>{result.ci95 && result.ci95.every(n => n != null) ? result.ci95.map(n => number(n * 100, 1)).join(' to ') + ' percentage points' : '—'}</dd></div><div><dt>Statistical test</dt><dd>{result.test === 'pearson_chi2' ? 'Pearson chi-square' : result.test === 'fisher_exact' ? 'Fisher exact test' : display(result.test)}</dd></div><div><dt>p-value</dt><dd>{result.p_value == null ? '—' : result.p_value < .001 ? '< 0.001' : result.p_value.toPrecision(4)}</dd></div></dl>
    <h3>Limitations</h3><Facts value={result.limitations}/>
    {result.review_records && <Fold title="Review-level counts"><p>These counts include each eligible review. An order can have multiple reviews.</p><Facts value={{ 'Reviews': result.review_records.n, 'Negative reviews': result.review_records.negative, rate: percent(result.review_records.rate) }}/><Sql sql={result.review_records_sql}/></Fold>}
    <Fold title="Exclusions and SQL"><Facts value={{ request_id: requestId, snapshot: result.snapshot_id, filters: result.filters }}/><Facts value={result.exclusions}/><Sql sql={result.sql}/>
      {result.exclusions_sql && <Fold title="SQL for exclusion counts"><Sql sql={result.exclusions_sql}/></Fold>}</Fold>
  </>
}
export function InvestigationResult({ result, grain }: { result: Investigation; grain: string }) {
  return <section className="panel result-panel"><div className="panel-head"><div><h2>{comparisonName(grain)}</h2><p>{stateName(result.status)}</p></div><button className="quiet" onClick={() => exportJson(result, result.request_id)}><ArrowDownToLine size={16}/>Export result</button></div>
    <InvestigationSummary result={result} requestId={result.request_id}/>
  </section>
}
export function Investigate() {
  const [grain, setGrain] = useState('timestamp'), [start, setStart] = useState(''), [end, setEnd] = useState('')
  const [result, setResult] = useState<Investigation>(), [usedGrain, setUsedGrain] = useState('timestamp')
  const [error, setError] = useState(''), [busy, setBusy] = useState(false)
  async function run(nextGrain: string) {
    if (busy) return
    if (start && end && start > end) {setError(BAD_RANGE); return}
    setBusy(true); setError(''); setResult(undefined)
    try { setResult(await api<Investigation>('investigation', { start: start || undefined, end: exclusiveEnd(end), grain: nextGrain })); setUsedGrain(nextGrain) }
    catch (err) { setError(errorText(err)) } finally { setBusy(false) }
  }
  return <><div className="tool-heading"><h2>Delivery comparison</h2><p>Compare negative review rates for late and on-time orders, then inspect the confidence interval and exclusions.</p></div><div className="notice"><Info size={18}/>This observational comparison measures association. Other factors may influence both delivery and ratings.</div>
    <form className="panel form-panel" onSubmit={e => { e.preventDefault(); void run(grain) }}><div className="panel-head"><div className="symbol-heading"><span className="icon-tile teal"><ScanSearch size={19}/></span><h2>Sample and comparison</h2></div></div>
    <p className="body-copy">The sample includes delivered orders with a valid rating and both actual and estimated delivery timestamps. Each order contributes its latest eligible review. A score of 1 or 2 is negative.</p>
    <fieldset disabled={busy}><legend>Definition of late</legend><div className="choice-row">{['timestamp', 'day'].map(v => <label key={v}><input type="radio" name="grain" checked={grain === v} onChange={() => { setGrain(v); if (result) void run(v) }}/>{v === 'day' ? 'Calendar day' : 'Exact timestamp'}</label>)}</div></fieldset>
    <p className="field-note">{grain === 'day' ? 'An order is late if it arrives after the estimated calendar date.' : 'An order is late if it arrives after the estimated time, including later on the same day.'}</p><DateFields {...{ start, end, setStart, setEnd }} disabled={busy}/>
    <div className="form-actions"><button className="primary" disabled={busy}><ScanSearch size={16}/>{busy ? 'Calculating…' : 'Run investigation'}</button></div>{busy && <p role="status">Calculating order-level statistics for this comparison…</p>}{error && <ErrorBox message={error}/>}</form>
    {result && <InvestigationResult result={result} grain={usedGrain}/>}</>
}
