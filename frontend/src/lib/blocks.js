// Recent blocks for the chain strip (backend: GET /api/blocks/recent, issue #12).
// Refetches whenever a new block is seen. Returns null until the endpoint exists,
// so the strip simply doesn't render rather than showing placeholder data.
import { useEffect, useState } from "react"
import { getJSON } from "./api"

export const MAX_BLOCK_WEIGHT = 4_000_000
export const SATS = 100_000_000

export function useRecentBlocks(blockSeq, limit = 8) {
  const [state, setState] = useState({ blocks: null, stale: false, updatedAt: null, shifts: 0 })

  useEffect(() => {
    const ctrl = new AbortController()
    getJSON(`/api/blocks/recent?limit=${limit}`, { signal: ctrl.signal })
      .then(d => {
        if (!Array.isArray(d?.blocks) || d.blocks.length === 0) return
        setState(prev => {
          const prevTip = prev.blocks?.[prev.blocks.length - 1]?.height
          const tip = d.blocks[d.blocks.length - 1].height
          return {
            blocks: d.blocks,
            stale: d.stale === true,
            updatedAt: typeof d.updated === "number" ? d.updated * 1000 : Date.now(),
            // Count tip advances so the row can play its shift-left animation.
            shifts: prevTip !== undefined && tip > prevTip ? prev.shifts + 1 : prev.shifts,
          }
        })
      })
      .catch(e => {
        if (e.name === "AbortError") return
        setState(prev => ({ ...prev, stale: prev.blocks !== null }))
      })
    return () => ctrl.abort()
  }, [blockSeq, limit])

  return state
}

export const fmtInterval = seconds => {
  // null: the previous block's time isn't known, so no interval is claimed.
  if (seconds === null || seconds === undefined) return "—"
  const sign = seconds < 0 ? "−" : "+"
  const s = Math.abs(seconds)
  return `${sign}${Math.floor(s / 60)}m ${String(s % 60).padStart(2, "0")}s`
}

export const fullness = weight => Math.min(100, (weight / MAX_BLOCK_WEIGHT) * 100)
