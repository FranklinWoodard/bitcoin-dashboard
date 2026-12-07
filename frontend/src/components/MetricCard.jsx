import { useCallback, useMemo, useState } from "react"
import { useMetrics, METRICS } from "../lib/metrics"
import { useHistory, changeOver } from "../lib/history"
import { VIEWS } from "../lib/views"
import { arrow, fmtFixed, fmtInt, fmtSigned, fmtTime } from "../lib/format"
import { EXPLAINERS } from "../content/explainers"
import { PERSPECTIVE } from "../content/perspective"
import Sparkline from "./Sparkline"
import ExplainerModal from "./ExplainerModal"

// variant: "primary" (large, with sparkline or supply bar) | "secondary" (compact)
export default function MetricCard({ id, variant = "secondary" }) {
  const { metrics, newBlock } = useMetrics()
  const m = metrics[id]
  const spec = VIEWS[id]
  const history = useHistory(METRICS[id].history)
  // null | "explainer" | "perspective"
  const [open, setOpen] = useState(null)
  const close = useCallback(() => setOpen(null), [])

  const v = m.data ? spec.view(m.data) : null
  // A 30-day change is meaningful for levels (hashrate, difficulty, nodes), not for counters or forecasts.
  const change = ["hashrate", "difficulty", "nodes"].includes(id) ? changeOver(history) : null
  const explainer = EXPLAINERS[id]
  const perspective = PERSPECTIVE[id]
  const modal = useMemo(() => {
    if (open === "explainer") return explainer
    if (open === "perspective" && m.data) return perspective.build(m.data)
    return null
  }, [open, explainer, perspective, m.data])
  const primary = variant === "primary"

  let sub = v?.sub
  if (change !== null) sub = `${arrow(change)} ${fmtSigned(change, 1)}% vs 30 days ago`
  if (m.fallback) sub = "Source unavailable — showing the last known value"

  return (
    <article className={`card metric metric--${variant}`}>
      <div className="metric-top">
        <span className="label">{v?.label ?? spec.label}</span>
        {primary && id === "supply" && v?.context && <span className="metric-context">{v.context}</span>}
        {primary && id !== "supply" && history && <span className="metric-context">30 days</span>}
      </div>

      {m.error && !v ? (
        <p className="metric-error">Unavailable right now. Retrying.</p>
      ) : (
        <>
          <div className="metric-value-row">
            <span className={`metric-value${v ? "" : " metric-loading"}`}>{v ? v.value : "—"}</span>
            {v?.unit && perspective ? (
              <button type="button" className="metric-unit unit-button" onClick={() => setOpen("perspective")}
                aria-label={`${v.unit}: put this number in perspective`}>
                {v.unit}
              </button>
            ) : (
              v?.unit && <span className="metric-unit">{v.unit}</span>
            )}
            {primary && sub && id !== "supply" && <span className="metric-sub">{sub}</span>}
          </div>

          {!primary && sub && (
            <span className={`metric-sub${id === "height" && newBlock ? " pulse" : ""}`}>{sub}</span>
          )}

          {id === "supply" && primary && v ? (
            <div>
              <div className="supply-track" role="img" aria-label={`${fmtFixed(v.percent, 2)}% of the 21 million cap issued`}>
                <div className="supply-fill" style={{ width: `${v.percent}%` }} />
              </div>
              <div className={`supply-legend${newBlock ? " pulse" : ""}`}>
                <span>{fmtFixed(v.percent, 2)}% issued</span>
                <span>{fmtInt(v.remaining)} left to mine</span>
              </div>
            </div>
          ) : (
            <Sparkline points={history} />
          )}
        </>
      )}

      <div className="metric-foot">
        <button className="link-button" onClick={() => setOpen("explainer")}>{explainer.title} →</button>
        {m.updatedAt && (
          <time className={m.stale ? "is-stale" : ""} dateTime={new Date(m.updatedAt).toISOString()}>
            {m.stale ? "Stale · " : "Updated "}{fmtTime(m.updatedAt)}
          </time>
        )}
      </div>

      <ExplainerModal explainer={modal} onClose={close} />
    </article>
  )
}
