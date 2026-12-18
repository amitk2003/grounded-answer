import { useState } from 'react'

const examples = [
  { name: 'Paraphrase', reference: 'Online customers may return unused goods within 30 calendar days after delivery when they include proof of purchase.', answer: 'Online buyers can send back unused items no later than 30 calendar days after delivery, provided they show a purchase receipt.' },
  { name: 'Subtle contradictions', reference: 'Customers can cancel within 14 calendar days of purchase, but only before the item ships. Final-sale items cannot be canceled. Refunds are issued to the original payment method in 5 business days.', answer: 'Customers can cancel within 14 business days after the item ships; final-sale items may be canceled; refunds are sent within 5 calendar days to any payment method.' },
  { name: 'Mixed claims', reference: 'Eligible residents who submit form X by June 30 may receive one $100 credit. The credit is optional and available once per household.', answer: 'Eligible residents who submit form X by June 30 may receive one $100 credit, and the credit is optional. All households are guaranteed a free credit.' },
]

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '')
const labels = { SUPPORTED: 'Supported', PARTIALLY_SUPPORTED: 'Partially supported', CONTRADICTED: 'Contradicted', UNSUPPORTED_ASSUMPTION: 'Unsupported assumption', NOT_ENOUGH_EVIDENCE: 'Not enough evidence' }

export default function App() {
  const [reference, setReference] = useState('')
  const [answer, setAnswer] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  function chooseExample(example) {
    setReference(example.reference); setAnswer(example.answer); setResult(null); setError('')
  }

  async function checkAnswer(event) {
    event.preventDefault(); setLoading(true); setError(''); setResult(null)
    try {
      const response = await fetch(`${API_URL}/api/verify`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ reference, answer }) })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not check this answer.')
      setResult(data)
    } catch (e) {
      setError(e.message === 'Failed to fetch' ? `Cannot reach the API at ${API_URL}. Start the backend or check VITE_API_URL.` : e.message)
    } finally { setLoading(false) }
  }

  return <main className="shell">
    <header className="topbar"><a className="brand" href="#top"><span className="brand-mark">g.</span> grounded</a><span className="top-note">POLICY ANSWER CHECKER</span></header>
    <section className="hero" id="top"><div className="eyebrow"><span className="dot"/> EVIDENCE, MADE VISIBLE</div><h1>Does the answer<br/><em>hold up?</em></h1><p>Check an answer against its source. Inspect the evidence, consistency rules, and optional local entailment prediction for every claim.</p></section>
    <div className="examples"><span>CHALLENGING EXAMPLES</span>{examples.map(ex => <button key={ex.name} onClick={() => chooseExample(ex)}>{ex.name}<span>↗</span></button>)}</div>
    <form onSubmit={checkAnswer} className="workspace">
      <div className="input-panel"><div className="panel-heading"><span className="number">01</span><label htmlFor="reference">Reference document</label><span className="field-hint">POLICY OR SOURCE</span></div><textarea id="reference" value={reference} onChange={e => setReference(e.target.value)} placeholder="Paste the policy or reference text here..." required /></div>
      <div className="input-panel"><div className="panel-heading"><span className="number">02</span><label htmlFor="answer">AI-generated answer</label><span className="field-hint">CLAIMS TO VERIFY</span></div><textarea id="answer" value={answer} onChange={e => setAnswer(e.target.value)} placeholder="Paste the answer you want to verify..." required /></div>
      <div className="action-row"><span className="privacy-note">No text is sent to an external model API.</span><button className="submit" disabled={loading}>{loading ? <><span className="spinner"/> Checking claims...</> : <>Check this answer <span>→</span></>}</button></div>
    </form>
    {error && <div className="notice error" role="alert"><strong>We could not check that.</strong><span>{error}</span></div>}
    {result && <section className="results" aria-live="polite"><div className="results-head"><div><div className="eyebrow">VERIFICATION REPORT</div><h2>{result.summary.total} {result.summary.total === 1 ? 'claim' : 'claims'} reviewed</h2></div><div className="summary">{Object.entries(labels).filter(([key]) => result.summary[key]).map(([key, label]) => <span key={key} className={`summary-pill ${key.toLowerCase()}`}>{result.summary[key]} {label.toLowerCase()}</span>)}</div></div>
      {result.claims.map((item, index) => <article className="claim" key={`${index}-${item.claim}`}><div className="claim-top"><span className="claim-index">CLAIM {String(index + 1).padStart(2, '0')}</span><span className={`badge ${item.verdict.toLowerCase()}`}><i/>{labels[item.verdict]}</span></div><p className="claim-text">&ldquo;{item.claim}&rdquo;</p><p className="explanation">{item.explanation}</p>
        {item.nli_prediction && <div className="nli"><strong>LOCAL NLI</strong><span>{item.nli_prediction.label}{item.nli_prediction.score !== null ? ` · ${(item.nli_prediction.score * 100).toFixed(1)}%` : ''}</span>{item.nli_prediction.model && <small>{item.nli_prediction.model}</small>}{item.nli_prediction.detail && <small>Unavailable: {item.nli_prediction.detail}</small>}</div>}
        <div className="findings"><span className="evidence-label">RULE CHECKS</span><ul>{item.rule_findings.map((finding, i) => <li key={i}>{finding}</li>)}</ul></div>
        {item.evidence.length > 0 && <div className="evidence"><span className="evidence-label">RELEVANT REFERENCE EVIDENCE</span>{item.evidence.map((quote, i) => <blockquote key={i}>{quote}</blockquote>)}</div>}
      </article>)}</section>}
    <footer><span>Grounded <span className="footer-dot">·</span> Rules plus optional local NLI</span><span>Use results as a review aid, not a final policy decision.</span></footer>
  </main>
}
