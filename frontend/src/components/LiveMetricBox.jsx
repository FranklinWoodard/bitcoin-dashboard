// A live figure embedded in an article via {{metric:name}}. Links back to the dashboard.
import { Link } from "../lib/router"
import { useMetrics } from "../lib/metrics"
import { VIEWS } from "../lib/views"
import { fmtTime } from "../lib/format"

export default function LiveMetricBox({ id }) {
  const { metrics } = useMetrics()
  const spec = VIEWS[id]
  if (!spec) return null
  const m = metrics[id]
  const v = m.data ? spec.view(m.data) : null

  return (
    <aside className="card live-box">
      <div className="live-box-body">
        <span className="label">{m.stale ? "Stale" : "Live"} · {spec.label}</span>
        <div className="metric-value-row">
          <span className="metric-value">{v ? v.value : "—"}</span>
          {v?.unit && <span className="metric-unit">{v.unit}</span>}
        </div>
        {(v?.sub || m.updatedAt) && (
          <span className="metric-sub">{v?.sub ?? `Updated ${fmtTime(m.updatedAt)}`}</span>
        )}
      </div>
      <Link to="/network">See all network data →</Link>
    </aside>
  )
}
