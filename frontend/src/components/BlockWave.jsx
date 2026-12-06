// Faint background grid of block outlines. A wave of lit edges sweeps right to left:
// green when a new block arrives, blue when the live dot is clicked (docs/design.md).
//
// Performance: the grid is drawn once as an SVG image (one element, not hundreds).
// A wave is a soft-edged band that slides across the page revealing a "lit" copy of
// the same image. Only `transform` animates, which the browser hands to the GPU
// compositor: no per-frame style recalculation or repainting, so the wave stays
// smooth even while the page is busy loading new block data.
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { onWave, triggerWave } from "../lib/wave"
import { useMetrics } from "../lib/metrics"

const HEIGHT = 1180
const SIZES = [34, 50, 66, 82, 42, 58]
const MAX_WAVES = { replay: 4, block: 2 } // overlapping waves allowed per kind

const reducedMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches

// Read an "r, g, b" token from tokens.css, so colours stay defined in one place.
const token = name => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

function gridSvg(width, count, stroke, fill) {
  const colW = width / count
  let rects = ""
  for (let i = 0; i < count; i++) {
    const x = (i * colW + 4.5).toFixed(1)
    const w = (colW - 9).toFixed(1)
    let y = (i * 37) % 48
    let k = i
    while (y < HEIGHT) {
      const h = SIZES[k % SIZES.length]
      rects += `<rect x="${x}" y="${y + 0.5}" width="${w}" height="${h - 1}" rx="4"/>`
      y += h + 8
      k += 5
    }
  }
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${HEIGHT}">` +
    `<g fill="${fill}" stroke="${stroke}" stroke-width="1">${rects}</g></svg>`
  return `url("data:image/svg+xml,${encodeURIComponent(svg)}")`
}

function buildArt(width) {
  const count = width <= 720 ? 12 : 30
  const wave = token("--wave-rgb") || "127, 160, 192"
  const event = token("--event-rgb") || "111, 165, 138"
  return {
    base: gridSvg(width, count, `rgba(${wave}, 0.06)`, "none"),
    replay: gridSvg(width, count, `rgba(${wave}, 0.48)`, `rgba(${wave}, 0.05)`),
    block: gridSvg(width, count, `rgba(${event}, 0.66)`, `rgba(${event}, 0.06)`),
  }
}

export default function BlockWave() {
  const ref = useRef(null)
  const nextId = useRef(0)
  const [width, setWidth] = useState(0)
  const [waves, setWaves] = useState([])
  const { blockSeq } = useMetrics()

  // Redraw the grid only when the width actually changes (debounced).
  useEffect(() => {
    const el = ref.current
    let timer
    const ro = new ResizeObserver(([entry]) => {
      clearTimeout(timer)
      timer = setTimeout(() => setWidth(Math.round(entry.contentRect.width)), 150)
    })
    ro.observe(el)
    return () => {
      ro.disconnect()
      clearTimeout(timer)
    }
  }, [])

  const art = useMemo(() => (width > 0 ? buildArt(width) : null), [width])

  useEffect(
    () =>
      onWave(kind => {
        if (reducedMotion()) return
        const id = nextId.current++
        setWaves(ws => {
          const same = ws.filter(w => w.kind === kind)
          const drop = same.length >= MAX_WAVES[kind] ? same[0].id : null
          return [...ws.filter(w => w.id !== drop), { id, kind }]
        })
      }),
    []
  )

  useEffect(() => {
    if (blockSeq > 0) triggerWave("block")
  }, [blockSeq])

  const remove = useCallback(id => setWaves(ws => ws.filter(w => w.id !== id)), [])

  return (
    <div
      ref={ref}
      className="block-wave"
      aria-hidden="true"
      style={width ? { "--wave-w": `${width}px` } : undefined}
    >
      {art && <div className="block-wave-base" style={{ backgroundImage: art.base }} />}
      {art &&
        waves.map(w => (
          <div
            key={w.id}
            className={`block-wave-band is-${w.kind}`}
            onAnimationEnd={e => e.target === e.currentTarget && remove(w.id)}
          >
            <div className="block-wave-lit" style={{ backgroundImage: art[w.kind] }} />
          </div>
        ))}
    </div>
  )
}
