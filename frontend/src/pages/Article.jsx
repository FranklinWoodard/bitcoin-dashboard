import Link from "../components/Link"
import { useArticle, categoryLabel } from "../lib/articles"
import { fmtDate, readingMinutes } from "../lib/format"
import { Markdown } from "../lib/markdown"
import LiveMetricBox from "../components/LiveMetricBox"
import NotFound from "./NotFound"

const renderMetric = id => <LiveMetricBox id={id} />

export default function Article({ slug }) {
  const { data: a, loading, error } = useArticle(slug)

  if (loading) return <div className="reader"><p className="empty">Loading…</p></div>
  if (error?.status === 404) return <NotFound />
  if (error || !a) return <div className="reader"><p className="empty">This article is unavailable right now.</p></div>

  const minutes = readingMinutes(a.body)
  const meta = [a.author, fmtDate(a.published), minutes && `${minutes} min read`].filter(Boolean)

  return (
    <article className="reader">
      <Link to="/articles" className="kicker">{categoryLabel(a.category)}</Link>
      <h1>{a.title}</h1>
      {a.summary && <p className="reader-dek">{a.summary}</p>}
      {meta.length > 0 && (
        <div className="reader-meta">{meta.map(m => <span key={m}>{m}</span>)}</div>
      )}
      {a.ai_assisted && (
        <p className="disclosure">Drafted with AI, fact-checked and approved by Franklin Woodard.</p>
      )}
      {a.notes && <p className="disclosure">{a.notes}</p>}

      {a.why_it_mattered && (
        <div className="card summary-box">
          <span className="label">Why it matters</span>
          <p>{a.why_it_mattered}</p>
        </div>
      )}

      <div className="prose">
        <Markdown source={a.body} renderMetric={renderMetric} />
      </div>

      {Array.isArray(a.sources) && a.sources.length > 0 && (
        <section className="sources">
          <h2 className="label">Sources</h2>
          <ol>
            {a.sources.map((s, i) => (
              <li key={i}>
                {s.url ? <a href={s.url} target="_blank" rel="noopener noreferrer">{s.title ?? s.url}</a> : s.title}
              </li>
            ))}
          </ol>
        </section>
      )}
    </article>
  )
}
