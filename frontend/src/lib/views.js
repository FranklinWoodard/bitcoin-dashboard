// Turns raw backend payloads into what a card displays.
import { fmtFixed, fmtInt, fmtSigned } from "./format"

export const CAP = 21_000_000
// The real cap: halvings round down to whole satoshis, so issuance ends just under 21M.
export const CAP_SATS = 2_099_999_997_690_000
const SATS = 100_000_000

export const VIEWS = {
  hashrate: {
    label: "Hashrate",
    view: d => ({ value: fmtFixed(d.hashrate / 1e18, 1), unit: "EH/s" }),
  },
  difficulty: {
    label: "Mining difficulty",
    view: d => ({ value: fmtFixed(d.difficulty / 1e12, 2), unit: "T" }),
  },
  adjustment: {
    label: "Next adjustment",
    view: d => {
      const days = d.estimatedRetargetDate ? (d.estimatedRetargetDate - Date.now()) / 86_400_000 : null
      const when = days !== null && days > 0 ? ` · ~${fmtFixed(days, 1)} days` : ""
      return {
        value: fmtSigned(d.difficulty),
        unit: "%",
        sub: `~${fmtInt(d.remainingBlocks)} blocks remaining${when}`,
      }
    },
  },
  height: {
    label: "Block height",
    view: d => ({ value: fmtInt(d.blockHeight), unit: "" }),
  },
  nodes: {
    label: "Reachable nodes",
    view: d => ({ value: fmtInt(d.nodeCount), unit: "" }),
  },
  supply: {
    label: "Circulating supply",
    view: d => {
      // basis "protocol_schedule" = calculated from block height (#20); otherwise CoinGecko's estimate.
      const schedule = d.basis === "protocol_schedule"
      const issuedSats = typeof d.issuedSats === "number" ? d.issuedSats : Math.round(d.circulatingSupply * SATS)
      return {
        value: fmtInt(issuedSats / SATS),
        unit: "BTC",
        percent: (issuedSats / CAP_SATS) * 100,
        remaining: (CAP_SATS - issuedSats) / SATS,
        label: schedule ? "Issued supply" : "Circulating supply",
        context: schedule ? "per protocol schedule" : "CoinGecko estimate",
      }
    },
  },
}
