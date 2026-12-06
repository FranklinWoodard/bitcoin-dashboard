// Faint background grid of block outlines. A wave of lit edges sweeps right to left:
// green when a new block arrives, blue when the live dot is clicked (docs/design.md).
//
// Performance: the grid is static DOM drawn once. A wave only animates CSS custom
// properties on ~30 column elements for ~1.5s; no per-frame JS, no layout work.
// Up to 4 blue + 2 green waves can overlap; each uses its own property (--g0..3, --n0..1).
import { useEffect, useMemo, useRef, useState } from "react"
import { onWave, triggerWave } from "../lib/wave"
import { useMetrics } from "../lib/metrics"

const HEIGHT = 1180
const SIZES = [34, 50, 66, 82, 42, 58]
const SLOTS = { replay: ["g0", "g1", "g2", "g3"], block: ["n0", "n1"] }

function buildColumns(count) {
  return Array.from({ length: count }, (_, i) => {
    const rects = []
    let y = (i * 37) % 48
    let k = i
    while (y < HEIGHT) {
      const h = SIZES[k % SIZES.length]
      rects.push({ top: y, h })
      y += h + 8
      k += 5
    }
    return rects
  })
}

function useColumnCount() {
  const query = "(max-width: 720px)"
  const [narrow, setNarrow] = useState(() => window.matchMedia(query).matches)
  useEffect(() => {
    const mq = window.matchMedia(query)
    const update = () => setNarrow(mq.matches)
    mq.addEventListener("change", update)
    return () => mq.removeEventListener("change", update)
  }, [])
  return narrow ? 12 : 30
}

export default function BlockWave() {
  const count = useColumnCount()
  const columns = useMemo(() => buildColumns(count), [count])
  const { blockSeq } = useMetrics()
  // One entry per slot: animation name, alternating a/b so re-triggering restarts it.
  const [anims, setAnims] = useState({ g0: "", g1: "", g2: "", g3: "", n0: "", n1: "" })
  const next = useRef({ replay: 0, block: 0 })

  useEffect(
    () =>
      onWave(kind => {
        const slots = SLOTS[kind]
        const slot = slots[next.current[kind]++ % slots.length]
        setAnims(a => ({ ...a, [slot]: a[slot] === `${slot}a` ? `${slot}b` : `${slot}a` }))
      }),
    []
  )

  useEffect(() => {
    if (blockSeq > 0) triggerWave("block")
  }, [blockSeq])

  return (
    <div className="block-wave" aria-hidden="true">
      {columns.map((rects, i) => {
        const delay = ((count - 1 - i) * (1.05 / count)).toFixed(3)
        const animation = Object.entries(anims)
          .map(([slot, name]) =>
            name ? `${name} ${slot[0] === "n" ? "1.8s" : "1.5s"} ease-out ${delay}s both` : "none"
          )
          .join(", ")
        return (
          <div
            key={i}
            className="block-wave-col"
            style={{ left: `calc(${i} * 100% / ${count} + 4px)`, width: `calc(100% / ${count} - 8px)`, animation }}
          >
            {rects.map((r, j) => (
              <div key={j} className="block-wave-rect" style={{ top: r.top, height: r.h }} />
            ))}
          </div>
        )
      })}
    </div>
  )
}
