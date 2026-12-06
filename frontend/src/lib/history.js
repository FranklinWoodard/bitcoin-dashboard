// 30-day history for sparklines (backend: GET /api/{metric}/history?days=30, issue #5).
// Returns null until data exists; callers render nothing rather than fake data.
import { useEffect, useState } from "react"
import { getJSON } from "./api"

const DAY = 86_400

export function useHistory(name, days = 30) {
  const [points, setPoints] = useState(null)

  useEffect(() => {
    const ctrl = new AbortController()
    getJSON(`/api/${name}/history?days=${days}`, { signal: ctrl.signal })
      .then(rows => setPoints(Array.isArray(rows) && rows.length >= 2 ? rows : null))
      .catch(() => setPoints(null)) // 404 until #5 lands, or network error
    return () => ctrl.abort()
  }, [name, days])

  return points
}

// Percent change across the window, only if the history really spans it
// (at least 90% of the requested days). Otherwise null: no claim is made.
export function changeOver(points, days = 30) {
  if (!points) return null
  const first = points[0]
  const last = points[points.length - 1]
  if (last.t - first.t < days * DAY * 0.9 || !first.v) return null
  return ((last.v - first.v) / first.v) * 100
}
