import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { ArrowRight, ArrowUpRight, ChevronRight, CornerDownLeft, Languages } from 'lucide-react'
import { api, errorText, useResource } from './api'
import type { Answer, Config, Skill } from './api'
import { BAD_RANGE, DateFields, Investigate, QueryResult, exclusiveEnd } from './Analysis'
import { ErrorBox, Fold, PageHead } from './ui'

const examples = [
  'How many delivered orders were there in each month of 2017?',
  'What was the item revenue in January 2025?',
  'Which product has been selling best recently?',
  'Is late delivery associated with negative reviews?',
]
// The delivery comparison is a statistical tool, listed with the skills so it has one entry point.
const DELIVERY = { id: 'delivery', title: 'Late delivery & bad reviews' }
// Answers follow the language of the question itself.
export const questionLanguage = (text: string) => /[㐀-鿿]/.test(text) ? 'zh' : 'en'

function SkillDirectory({ skills, selected, busy, choose }: {
  skills: { id: string; title: string }[]; selected: string; busy: boolean; choose: (id: string) => void
}) {
  return <aside className="skill-directory" aria-label="Analysis skills">
    <h2>Analysis skills</h2>
    <div className="desktop-skills">{skills.map(s =>
      <button key={s.id} type="button" aria-pressed={s.id === selected} disabled={busy} onClick={() => choose(s.id)}>
        <span>{s.title}</span><ChevronRight size={15} aria-hidden="true"/>
      </button>
    )}</div>
    <select className="mobile-skills" aria-label="Choose an analysis skill" disabled={busy} value={selected} onChange={e => choose(e.target.value)}>
      <option value="">Choose a skill…</option>{skills.map(s => <option key={s.id} value={s.id}>{s.title}</option>)}
    </select>
  </aside>
}

export function Ask({ config, tool = '' }: { config?: Config; tool?: string }) {
  const catalog = useResource<{skills: Skill[]}>('skills')
  const [selected, setSelected] = useState(tool === 'delivery' ? DELIVERY.id : '')
  const skill = catalog.data?.skills.find(s => s.id === selected)
  const delivery = selected === DELIVERY.id
  const [question, setQuestion] = useState('')
  const [start, setStart] = useState(''), [end, setEnd] = useState('')
  const [result, setResult] = useState<Answer>()
  const [busy, setBusy] = useState(false), [error, setError] = useState('')
  const resultAnchor = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)
  const effectiveQuestion = skill?.question || question.trim()
  useEffect(() => { if (tool === 'delivery') setSelected(DELIVERY.id) }, [tool])
  function choose(id: string) {
    setSelected(id)
    setResult(undefined)
    setError('')
    const hash = id === DELIVERY.id ? '#ask/delivery' : '#ask'
    if (window.location.hash !== hash) window.history.replaceState(window.history.state, '', hash)
  }
  async function submit(event: FormEvent) {
    event.preventDefault()
    if (busy || !effectiveQuestion) return
    if (start && end && start > end) { setError(BAD_RANGE); return }
    setBusy(true)
    setError('')
    setResult(undefined)
    try {
      setResult(await api<Answer>('query', {
        question: effectiveQuestion, skill_id: skill?.id, language: questionLanguage(effectiveQuestion),
        start: start || undefined, end: exclusiveEnd(end),
      }))
    } catch (err) { setError(errorText(err)) }
    finally { setBusy(false) }
  }
  useEffect(() => {
    if (result && resultAnchor.current?.offsetParent) resultAnchor.current.focus()
  }, [result])
  const dates = (start || end) ? 'Purchase dates · ' + (start || 'First purchase') + ' to ' + (end || 'Last purchase') : 'Purchase dates'
  return <div className="ask-workbench">
    <PageHead title="Ask the agent" sub="Ask a business question or choose a skill to analyze the current snapshot."/>
    <div>
      {catalog.error && <ErrorBox message={'Skill library unavailable. ' + catalog.error} retry={catalog.retry}/>}
      <div className="ask-layout">
        {catalog.data && <SkillDirectory skills={[...catalog.data.skills, DELIVERY]} selected={selected} busy={busy} choose={choose}/>}
        <div className="ask-composer">
          {delivery ? <div className="delivery-tool">
            <button type="button" className="back-question" onClick={() => {
              choose('')
              requestAnimationFrame(() => input.current?.focus())
            }}>← Back to custom question</button>
            <Investigate/>
          </div> : <form className="form-panel question-form" onSubmit={submit}>
            {skill ? <div className="skill-sheet">
              <button type="button" className="back-question" disabled={busy} onClick={() => {
                choose('')
                requestAnimationFrame(() => input.current?.focus())
              }}>← Back to custom question</button>
              <h2>{skill.title}</h2><p className="skill-description">{skill.description}</p>
              <dl className="skill-brief"><div><dt>Scope</dt><dd>{skill.scope}</dd></div><div><dt>Question</dt><dd>{skill.question}</dd></div></dl>
              <Fold title="Analysis steps"><ol className="sop-steps">{skill.steps.map((s, i) => <li key={i}>{s}</li>)}</ol>
                {['merchant-score', 'reviews-aftercare'].includes(skill.id) && <a className="report-link" href="https://github.com/xyyang20/E-commerce-operations-agent/blob/main/docs/merchant-scoring.md" target="_blank" rel="noreferrer">Scoring and review methodology<ArrowUpRight size={15}/></a>}
              </Fold>
            </div> : <>
              {result && <button type="button" className="back-question" onClick={() => {
                setQuestion('')
                setResult(undefined)
                setError('')
                requestAnimationFrame(() => input.current?.focus())
              }}>← Back to example questions</button>}
              <h2><label htmlFor="question">Business question</label></h2>
              <textarea id="question" ref={input} placeholder={examples[2]} maxLength={1500} required disabled={busy}
                value={question} onChange={e => setQuestion(e.target.value)}
                onKeyDown={e => { if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') { e.preventDefault(); e.currentTarget.form?.requestSubmit() } }}/>
            </>}
            <Fold title={dates}><DateFields {...{ start, end, setStart, setEnd }} disabled={busy}/></Fold>
            <div className="options-line">
              {skill ? <span className="field-note">{config?.mode === 'model' ? 'Model-planned skill' : config?.mode === 'demo' ? 'Local skill' : 'Analysis skill'} · English</span> :
                <span className="field-note language"><Languages size={16}/>Answers follow the language of your question</span>}
              <button className="primary" disabled={busy || !effectiveQuestion}><CornerDownLeft size={16}/>{busy ? 'Running…' : skill ? 'Run skill' : 'Run analysis'}</button>
            </div>
            {busy && <p role="status">Reading the snapshot…</p>}{error && <ErrorBox message={error}/>}
          </form>}
          {!skill && !delivery && !result && !busy && <section className="examples"><h2>Example questions</h2>
            {config?.mode === 'demo' && <p>These questions and all analysis skills run offline.</p>}
            <div>{examples.map(q => <button key={q} onClick={() => { setQuestion(q); input.current?.focus() }}><span>{q}</span><ArrowRight size={15}/></button>)}</div>
          </section>}
        </div>
      </div>
      {result && !delivery && <div tabIndex={-1} ref={resultAnchor} className="result-anchor" aria-label="Completed analysis"><QueryResult key={result.request_id} result={result}/></div>}
    </div>
  </div>
}
