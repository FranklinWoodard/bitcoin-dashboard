// "Put it in perspective" pop-ups for metric units. Every figure is calculated
// from the live value; outside constants are cited in constants.js.
import { WORLD_POPULATION, WORLD_POPULATION_SOURCE } from "./constants"
import { fmtFixed } from "../lib/format"

const YEAR = 365.25 * 86_400
const SUP = { "-": "⁻", 0: "⁰", 1: "¹", 2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶", 7: "⁷", 8: "⁸", 9: "⁹" }

// Round to 2 significant figures: 3757 → "3,800"; 6.23e23 → "620,000,…,000".
export function round2(n) {
  if (!Number.isFinite(n) || n <= 0) return "0"
  const e = Math.floor(Math.log10(n))
  if (e < 2) return fmtFixed(n, 0)
  const lead = Math.round(n / 10 ** (e - 1)) // two significant digits (may round up to 100)
  return (BigInt(lead) * 10n ** BigInt(e - 1)).toLocaleString("en-US")
}

// 6.23e23 → "6.2 × 10²³"
export function sci(n) {
  let e = Math.floor(Math.log10(n))
  let m = n / 10 ** e
  if (m >= 9.95) { m = 1; e += 1 }
  return `${fmtFixed(m, 1)} × 10${String(e).split("").map(c => SUP[c]).join("")}`
}

export const PERSPECTIVE = {
  hashrate: {
    unit: "EH/s",
    build: d => {
      const ehs = d.hashrate / 1e18
      const years = d.hashrate / WORLD_POPULATION / YEAR
      return {
        title: `What does ${fmtFixed(ehs, 1)} EH/s mean?`,
        paragraphs: [
          `1 EH/s (exahash per second) is a billion billion (10¹⁸) guesses per second. Right now the network is making about ${fmtFixed(ehs, 0)} of those every second, searching for the next valid block.`,
          `If every person on Earth made one guess per second, it would take them about ${round2(years)} years to match what the network does in a single second.`,
        ],
        note: `Calculated live from the current hashrate. World population ≈ ${fmtFixed(WORLD_POPULATION / 1e9, 1)} billion (${WORLD_POPULATION_SOURCE}).`,
      }
    },
  },
  difficulty: {
    unit: "T",
    build: d => {
      const expected = d.difficulty * 2 ** 32
      return {
        title: `What does ${fmtFixed(d.difficulty / 1e12, 2)} T mean?`,
        paragraphs: [
          `Difficulty ${fmtFixed(d.difficulty / 1e12, 2)} trillion means a miner needs about ${sci(expected)} guesses, on average, to find one valid block.`,
          `Any single guess has roughly a 1 in ${round2(expected)} chance of winning. Miners make up for the odds with volume: see the hashrate.`,
        ],
        note: "Calculated live: expected guesses per block = difficulty × 2³².",
      }
    },
  },
}
