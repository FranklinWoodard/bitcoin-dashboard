// Single-stroke trend line, no axes (design.md). Decorative: the number beside it carries the meaning.
export default function Sparkline({ points }) {
  if (!points || points.length < 2) return null
  const W = 500
  const H = 80
  const pad = 2
  const t0 = points[0].t
  const t1 = points[points.length - 1].t
  const vs = points.map(p => p.v)
  const min = Math.min(...vs)
  const span = Math.max(...vs) - min || 1
  const coords = points
    .map(p => {
      const x = ((p.t - t0) / (t1 - t0 || 1)) * W
      const y = H - pad - ((p.v - min) / span) * (H - pad * 2)
      return `${x.toFixed(1)},${y.toFixed(1)}`
    })
    .join(" ")
  return (
    <svg className="sparkline" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" aria-hidden="true">
      <polyline points={coords} />
    </svg>
  )
}
