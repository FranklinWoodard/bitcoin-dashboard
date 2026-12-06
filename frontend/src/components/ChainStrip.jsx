// The last 8 blocks, oldest left, newest right (docs/design.md → Chain strip).
import { useState } from "react"
import { useMetrics } from "../lib/metrics"
import { useRecentBlocks, fmtInterval, fullness, SATS } from "../lib/blocks"
import { fmtFixed, fmtInt, fmtTime } from "../lib/format"

export default function ChainStrip() {
  const { blockSeq } = useMetrics()
  const { blocks, stale, updatedAt, shifts } = useRecentBlocks(blockSeq)
  // null = follow the newest block; a height = the user picked that block.
  const [picked, setPicked] = useState(null)

  if (!blocks) return null

  const tip = blocks[blocks.length - 1]
  const selected = blocks.find(b => b.height === picked) ?? tip
  const shiftClass = shifts > 0 ? (shifts % 2 ? " shift-a" : " shift-b") : ""

  return (
    <section className="chain" aria-label="Most recent blocks">
      <div className="chain-head">
        <span className="label">The chain, live · last {blocks.length} blocks</span>
        <span className="chain-note">Blocks average 10 minutes apart, but almost never arrive on schedule.</span>
      </div>

      <div className="chain-scroll">
        <div className={`chain-row${shiftClass}`} style={{ "--count": blocks.length }}>
          {blocks.map(b => {
            const fill = fullness(b.weight)
            const isTip = b.height === tip.height
            const isSel = b.height === selected.height
            return (
              <button
                key={b.height}
                type="button"
                className={`chain-tile${isSel ? " is-selected" : ""}`}
                onClick={() => setPicked(isTip ? null : b.height)}
                aria-pressed={isSel}
                aria-label={`Block ${fmtInt(b.height)}${isTip ? ", latest" : ""}`}
              >
                <span className="chain-fill" style={{ height: `${fill}%` }} />
                <span className="chain-top">
                  <span>{fmtInterval(b.interval)}</span>
                  {isTip && <span className="chain-latest">Latest</span>}
                </span>
                <span className="chain-mid">
                  <span className="chain-height">{fmtInt(b.height)}</span>
                  <span className="chain-caption">block height</span>
                </span>
                <span className="chain-bottom">{fmtInt(b.tx_count)} tx · {fmtFixed(fill, 1)}% full</span>
              </button>
            )
          })}
        </div>
      </div>

      <BlockDetail block={selected} stale={stale} updatedAt={updatedAt} />
    </section>
  )
}

function BlockDetail({ block, stale, updatedAt }) {
  const fees = block.fees_sats / SATS
  const subsidy = block.subsidy_sats / SATS
  const subsidyPct = (block.subsidy_sats / (block.subsidy_sats + block.fees_sats || 1)) * 100

  return (
    <div className="card chain-detail">
      <div>
        <span className="label">Block</span>
        <p className="chain-detail-value num">{fmtInt(block.height)}</p>
        <p className="chain-detail-sub">found by {block.pool?.name ?? "Unknown"} at {fmtTime(block.timestamp * 1000)}</p>
      </div>
      <div>
        <span className="label">Size</span>
        <p className="chain-detail-value num">{fmtInt(block.tx_count)} transactions</p>
        <p className="chain-detail-sub">{fmtFixed(fullness(block.weight), 1)}% of maximum block weight</p>
      </div>
      <div className="chain-detail-reward">
        <span className="label">Miner’s reward</span>
        <div className="reward-bar" role="img" aria-label={`${fmtFixed(subsidy, 3)} BTC new coins and ${fmtFixed(fees, 4)} BTC fees`}>
          <span className="reward-subsidy" style={{ width: `${subsidyPct}%` }} />
          <span className="reward-fees" />
        </div>
        <div className="reward-legend">
          <span>{fmtFixed(subsidy, 3)} BTC new coins</span>
          <span>{fmtFixed(fees, 4)} BTC fees</span>
        </div>
      </div>
      {block.interval < 0 && (
        <p className="chain-detail-note">
          This block’s timestamp is earlier than the one before it. Miners set timestamps themselves, and the rules
          allow some leeway, so they aren’t always in order.
        </p>
      )}
      {stale && updatedAt && (
        <p className="chain-detail-note">Stale: couldn’t refresh blocks. Showing data from {fmtTime(updatedAt)}.</p>
      )}
    </div>
  )
}
