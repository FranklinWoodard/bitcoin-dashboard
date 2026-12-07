import { useEffect, useRef, useState } from "react"
import { getJSON } from "../lib/api"
import { METRICS, MetricsContext } from "../lib/metrics"

// Metrics derived from the block height; refetched on every new block.
const PER_BLOCK = ["supply", "adjustment"]

const initial = Object.fromEntries(
  Object.keys(METRICS).map(k => [k, { data: null, updatedAt: null, stale: false, error: null }])
)

// Polls every metric on its own interval and shares the results via context.
export default function MetricsProvider({ children }) {
  const [state, setState] = useState(initial)
  const [newBlock, setNewBlock] = useState(false)
  // Increments once per new block: the single trigger for the strip, the green wave and the supply pulse.
  const [blockSeq, setBlockSeq] = useState(0)
  const lastHeight = useRef(null)

  useEffect(() => {
    let cancelled = false
    let pulseTimer

    const load = async key => {
      try {
        const data = await getJSON(METRICS[key].path)
        if (cancelled) return
        // The backend may serve its last known value with `stale: true` when the
        // upstream source is down, and an `updated` time (unix seconds) for when the
        // value was actually read. Show that time, not when we received it.
        const fallback = data?.stale === true
        const readAt = typeof data?.updated === "number" ? data.updated * 1000 : null
        setState(s => ({
          ...s,
          [key]: {
            data,
            updatedAt: readAt ?? (fallback ? s[key].updatedAt : Date.now()),
            stale: fallback,
            error: null,
            fallback,
          },
        }))
        if (key === "height") {
          const h = data.blockHeight
          if (lastHeight.current !== null && h !== lastHeight.current) {
            setNewBlock(true)
            setBlockSeq(n => n + 1)
            clearTimeout(pulseTimer)
            pulseTimer = setTimeout(() => setNewBlock(false), 2000)
            // Figures that change with every block are refreshed now instead of
            // waiting for their own (slower) poll.
            PER_BLOCK.forEach(load)
          }
          lastHeight.current = h
        }
      } catch (e) {
        if (cancelled) return
        console.error(METRICS[key].path, e)
        setState(s => ({ ...s, [key]: { ...s[key], stale: true, error: "Unavailable" } }))
      }
    }

    const timers = Object.entries(METRICS).map(([key, m]) => {
      load(key)
      return setInterval(() => load(key), m.every)
    })

    return () => {
      cancelled = true
      timers.forEach(clearInterval)
      clearTimeout(pulseTimer)
    }
  }, [])

  return (
    <MetricsContext.Provider value={{ metrics: state, newBlock, blockSeq }}>
      {children}
    </MetricsContext.Provider>
  )
}
