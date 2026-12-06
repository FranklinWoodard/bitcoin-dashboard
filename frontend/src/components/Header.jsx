import { Link } from "../lib/router"
import { useMetrics } from "../lib/metrics"
import { fmtInt } from "../lib/format"

const NAV = [
  { to: "/network", label: "Network", match: p => p === "/" || p.startsWith("/network") },
  { to: "/articles", label: "Articles", match: p => p.startsWith("/articles") },
  { to: "/about", label: "About", match: p => p.startsWith("/about") },
]

export default function Header({ path }) {
  const { metrics } = useMetrics()
  const h = metrics.height
  const live = h.data && !h.stale

  return (
    <header className="site-header">
      <div className="container">
        <Link to="/" className="brand" aria-label="Franklin Woodard, home">
          <span className="brand-mark" aria-hidden="true">FW</span>
          <span className="brand-name">Franklin Woodard</span>
        </Link>
        <nav className="nav" aria-label="Main">
          {NAV.map(n => (
            <Link key={n.to} to={n.to} aria-current={n.match(path) ? "page" : undefined}>{n.label}</Link>
          ))}
        </nav>
        <div className="live" aria-live="polite">
          <span className={`live-dot ${live ? "is-live" : "is-stale"}`} aria-hidden="true" />
          <span className="num">
            {h.data ? `${live ? "Live" : "Reconnecting"} · block ${fmtInt(h.data.blockHeight)}` : "Connecting…"}
          </span>
        </div>
      </div>
    </header>
  )
}
