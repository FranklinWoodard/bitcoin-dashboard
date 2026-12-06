import Link from "./Link"
import { useMetrics } from "../lib/metrics"
import { fmtInt } from "../lib/format"
import { triggerWave } from "../lib/wave"

const NAV = [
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
        {/* Hidden extra: the live indicator replays the block wave. Client-only, spam-friendly. */}
        <button type="button" className="live" onClick={() => triggerWave("replay")} aria-label="Replay the block wave">
          <span className={`live-dot ${live ? "is-live" : "is-stale"}`} aria-hidden="true" />
          <span className="num">
            {h.data ? `${live ? "Live" : "Reconnecting"} · block ${fmtInt(h.data.blockHeight)}` : "Connecting…"}
          </span>
        </button>
      </div>
    </header>
  )
}
