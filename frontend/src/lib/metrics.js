// One shared poller for all live metrics, exposed through context so the
// header and every page read the same values without polling twice.
import { createContext, useContext } from "react"

// key: frontend name. path: backend endpoint. history: name used by /api/{name}/history.
export const METRICS = {
  hashrate:   { path: "/api/hashrate",         history: "hashrate",         every: 60_000 },
  difficulty: { path: "/api/miningdifficulty", history: "miningdifficulty", every: 300_000 },
  adjustment: { path: "/api/difficulty",       history: "difficulty",       every: 60_000 },
  height:     { path: "/api/blockheight",      history: "blockheight",      every: 30_000 },
  nodes:      { path: "/api/nodes",            history: "nodes",            every: 600_000 },
  supply:     { path: "/api/supply",           history: "supply",           every: 600_000 },
}

export const MetricsContext = createContext(null)

export function useMetrics() {
  const ctx = useContext(MetricsContext)
  if (!ctx) throw new Error("useMetrics must be used inside MetricsProvider")
  return ctx
}
