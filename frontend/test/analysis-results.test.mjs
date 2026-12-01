import assert from 'node:assert/strict'
import { after, before, test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { createServer } from 'vite'

let server, QueryResult, InvestigationResult, Table
before(async () => {
  server = await createServer({ server: { middlewareMode: true, hmr: false }, optimizeDeps: { noDiscovery: true, include: [] }, appType: 'custom' })
  const analysis = await server.ssrLoadModule('/src/Analysis.tsx')
  QueryResult = analysis.QueryResult
  InvestigationResult = analysis.InvestigationResult
  Table = (await server.ssrLoadModule('/src/ui.tsx')).Table
})
after(async () => { await server?.close() })

const render = (component, props) => renderToStaticMarkup(createElement(component, props))
const query = { request_id: 'one-run', status: 'ok', answer: 'Results are available.', evidence: {}, mode: 'model', timing_ms: 8 }

test('a multi-metric result shows each trend on the full monthly axis with separate units', () => {
  const html = render(QueryResult, { result: {
    ...query,
    table: [
      { month: '2018-01-01', item_revenue: 700, order_count: 10, aov: 70 },
      { month: '2018-02-01', item_revenue: 0, order_count: 0, aov: null },
      { month: '2018-03-01', item_revenue: 802, order_count: 8, aov: 100.25 },
    ],
    charts: [
      { type: 'line', x: 'month', y: 'item_revenue', unit: 'BRL' },
      { type: 'line', x: 'month', y: 'order_count', unit: 'orders' },
      { type: 'line', x: 'month', y: 'aov', unit: 'BRL/order' },
    ],
  } })
  assert.equal((html.match(/role="img"/g) ?? []).length, 3)
  assert.match(html, /Average order value \(BRL\/order\)/)
  assert.match(html, /Orders \(orders\)|>Orders<\/h4>/)
  assert.equal((html.match(/>2018-02<\/text>/g) ?? []).length, 3)
  assert.equal((html.match(/tabindex="0"/g) ?? []).length, 3)
  const segments = [...html.matchAll(/<polyline points="([^"]+)"/g)].map(match => match[1].split(' ').length)
  assert.deepEqual(segments, [3, 3, 1, 1])
  assert.match(html, /aria-pressed="false">Table<\/button>/)
})

test('both delivery comparisons are shown with one export and the same run ID', () => {
  const comparison = {
    status: 'completed', groups: [{ group: 'late', n: 100, negative: 20, rate: 0.2 }, { group: 'on_time', n: 150, negative: 15, rate: 0.1 }],
    risk_difference: 0.1, ci95: [0.02, 0.18], test: 'pearson_chi2', p_value: 0.041,
    exclusions: { no_valid_review: 5 }, limitations: ['Observational comparison only.'], snapshot_id: 'olist-v2',
  }
  const investigations = [
    { ...comparison, grain: 'timestamp', sql: 'SELECT 1 AS timestamp_evidence' },
    { ...comparison, grain: 'day', sql: 'SELECT 2 AS day_evidence' },
  ]
  const html = render(QueryResult, { result: { ...query, table: [], investigations } })
  assert.match(html, /<h3[^>]*>Timestamp comparison<\/h3>/)
  assert.match(html, /<h3[^>]*>Calendar-day comparison<\/h3>/)
  assert.equal((html.match(/95% confidence interval/g) ?? []).length, 2)
  assert.match(html, /2\.0 to 18\.0 percentage points/)
  assert.match(html, /SELECT 1 AS timestamp_evidence/)
  assert.match(html, /SELECT 2 AS day_evidence/)
  assert.equal((html.match(/Export result/g) ?? []).length, 1)
  assert.equal((html.match(/one-run/g) ?? []).length, 3)

  const legacy = render(InvestigationResult, { result: { ...investigations[0], request_id: 'old-run' }, grain: 'timestamp' })
  assert.match(legacy, /<h2>Timestamp comparison<\/h2>/)
  assert.equal((legacy.match(/Export result/g) ?? []).length, 1)
})

test('result metadata formats fractions, percentages, and rates without changing the result rows', () => {
  const rows = [{ aov: 13.125, share: 0.177891, low_rating_pct: 15.25, delta: -2.75, quantity: 1234 }]
  const units = { aov: 'BRL/order', share: 'fraction', low_rating_pct: '%', delta: 'percentage points', quantity: 'items' }
  const html = render(Table, { rows, units })
  assert.match(html, /Average order value \(BRL\/order\)/)
  assert.match(html, />13\.13<\/td>/)
  assert.match(html, />17\.79%<\/td>/)
  assert.match(html, />15\.25%<\/td>/)
  assert.match(html, />-2\.75<\/td>/)
  assert.match(html, />1,234<\/td>/)
  assert.equal(rows[0].share, 0.177891)
})

test('mixed-measure comparisons format each row using its declared unit', () => {
  const rows = [
    { measure: 'item revenue', unit: 'BRL', previous_value: 149.1, latest_value: 200, change: 50.9 },
    { measure: 'purchase frequency', unit: 'orders / buyer', previous_value: 1.23, latest_value: 1.2334, change: 0.0034 },
    { measure: 'buyers', unit: 'buyers', previous_value: 1234, latest_value: 1235, change: 1 },
  ]
  const html = render(Table, { rows })
  assert.match(html, />149\.10<\/td>/)
  assert.match(html, />200\.00<\/td>/)
  assert.match(html, />0\.0034<\/td>/)
  assert.match(html, />1,234<\/td>/)
  assert.equal(rows[1].change, 0.0034)
})

test('a saved record with one legacy chart still offers chart and table views', () => {
  const html = render(QueryResult, { result: {
    ...query,
    table: [{ month: '2018-01-01', item_revenue: 7 }],
    chart: { type: 'line', x: 'month', y: 'item_revenue' },
  } })
  assert.equal((html.match(/role="img"/g) ?? []).length, 1)
  assert.match(html, /Item revenue \(BRL\) trend/)
  assert.match(html, /aria-pressed="false">Table<\/button>/)
})

test('a placeholder answer is replaced by the key figures of a single-row result', () => {
  const html = render(QueryResult, { result: {
    ...query, answer: '已返回 1 行分析结果。', evidence: { language: 'zh', units: { canceled_orders: 'orders' } },
    table: [{ total_orders: 99441, delivered_orders: 96478, canceled_orders: 625, cancel_rate: 0.0063, first_observed: '2016-09-04' }],
  } })
  assert.doesNotMatch(html, /已返回 1 行分析结果/)
  assert.match(html, /class="headline-figures"/)
  assert.match(html, /Orders in scope<\/dt><dd>99,441</)
  assert.match(html, /Canceled orders<\/dt><dd>625</)
  assert.doesNotMatch(html, /Cancel rate<\/dt>/)
})

test('a ranked result names its leading row in the headline', () => {
  const html = render(QueryResult, { result: {
    ...query, answer: 'Returned 2 rows for the requested analysis.', evidence: { units: { share: 'fraction' } },
    table: [{ state: 'SP', order_count: 23335, share: 0.4421 }, { state: 'RJ', order_count: 6342, share: 0.1202 }],
  } })
  assert.doesNotMatch(html, /Returned 2 rows/)
  assert.match(html, /Top result · SP/)
  assert.match(html, /Orders<\/dt><dd>23,335</)
  assert.match(html, /44\.21%/)
})

test('monthly series and written answers keep the original answer without a headline', () => {
  const monthly = render(QueryResult, { result: {
    ...query, answer: 'Returned 2 rows for the requested analysis.',
    table: [{ month: '2018-01-01', order_count: 10 }, { month: '2018-02-01', order_count: 12 }],
  } })
  assert.doesNotMatch(monthly, /headline-figures/)
  assert.match(monthly, /Returned 2 rows/)
  const written = render(QueryResult, { result: { ...query, answer: 'Item revenue was BRL 10.00.', table: [{ item_revenue: 10 }] } })
  assert.match(written, /Item revenue was BRL 10\.00\./)
  assert.match(written, /headline-figures/)
})

test('tables show thousands separators and month labels instead of raw values', () => {
  const html = render(Table, { rows: [{ month: '2018-07-01', total_orders: 6292, cancel_rate: 0.006516211 }] })
  assert.match(html, /<td>2018-07<\/td>/)
  assert.match(html, /<td>6,292<\/td>/)
  assert.match(html, /<td>0\.0065<\/td>/)
})

test('an inclusive end date is sent as the next day', async () => {
  const { exclusiveEnd } = await server.ssrLoadModule('/src/Analysis.tsx')
  assert.equal(exclusiveEnd('2018-01-31'), '2018-02-01')
  assert.equal(exclusiveEnd('2016-12-31'), '2017-01-01')
  assert.equal(exclusiveEnd('2016-02-28'), '2016-02-29')
  assert.equal(exclusiveEnd(''), undefined)
})

test('a request for data the dataset does not hold is labelled as unavailable, not as a clarification', () => {
  const gap = render(QueryResult, { result: { ...query, status: 'clarification_required', table: [],
    answer: '退款率缺可归因的退款记录及计算分母。', evidence: { clarification_reasons: ['refunds_unavailable', 'margin_unavailable'] } } })
  assert.match(gap, /Data not available/)
  const vague = render(QueryResult, { result: { ...query, status: 'clarification_required', table: [],
    answer: '请指定下单日期范围。', evidence: { clarification_reasons: ['ambiguous_period'] } } })
  assert.match(vague, /Clarification needed/)
})
