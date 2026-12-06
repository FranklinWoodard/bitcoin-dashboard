// One shared poller for all live metrics, exposed through context so the
// header and every page read the same values without polling twice.
import { createContext, useContext, useEffect, useRef, useState } from "react"
import { getJSON } from "./api"

// key: frontend name. path: backend endpoint. history: name used by /api/{name}/history.
export const METRICS = {
  hashrate:   { path: "/api/hashrate",         history: "hashrate",         every: 60_000 },
  difficulty: { path: "/api/miningdifficulty", history: "miningdifficulty", every: 300_000 },
  adjustment: { path: "/api/difficulty",       history: "difficulty",       every: 60_000 },
  height:     { path: "/api/blockheight",      history: "blockheight",      every: 30_000 },
  nodes:      { path: "/api/nodes",            history: "nodes",            every: 600_000 },
  supply:     { path: "/api/supply",           history: "supply",           every: 600_000 },
}

const MetricsContext = createContext(null)

const initial = Object.fromEntries(
  Object.keys(METRICS).map(k => [k, { data: null, updatedAt: null, stale: false, error: null }])
)

export function MetricsProvider({ children }) {
  const [state, setState] = useState(initial)
  const [newBlock, setNewBlock] = useState(false)
  const lastHeight = useRef(null)

  useEffect(() => {
    let cancelled = false
    let pulseTimer

    const load = async key => {
      try {
        const data = await getJSON(METRICS[key].path)
        if (cancelled) return
        // Backend marks a hard-coded fallback with `cached: true`: not live data.
        const fallback = data?.cached === true
        setState(s => ({
          ...s,
          [key]: {
            data,
            updatedAt: fallback ? s[key].updatedAt : Date.now(),
            stale: fallback,
            error: null,
            fallback,
          },
        }))
        if (key === "height") {
          const h = data.blockHeight
          if (lastHeight.current !== null && h !== lastHeight.current) {
            setNewBlock(true)
            clearTimeout(pulseTimer)
            pulseTimer = setTimeout(() => setNewBlock(false), 2000)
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
    <MetricsContext.Provider value={{ metrics: state, newBlock }}>
      {children}
    </MetricsContext.Provider>
  )
}

export function useMetrics() {
  const ctx = useContext(MetricsContext)
  if (!ctx) throw new Error("useMetrics must be used inside MetricsProvider")
  return ctx
}
