import { useState, useEffect, useRef } from "react"

const API = "http://127.0.0.1:8000"

const TOOLTIPS = {
  hashrate: {
    title: "What is Hashrate?",
    body: "Bitcoin is secured by physics. Every 10 minutes, miners worldwide burn real electricity competing to add the next block of transactions. There are no shortcuts \u2014 only raw computation. The energy securing this network rivals the power consumption of entire countries, and over 40% comes from renewable sources. To rewrite Bitcoin's history, an attacker would need to outpace this entire global effort simultaneously. The cost makes it practically impossible. Honesty isn't enforced by law \u2014 it's enforced by math."
  },
  mining: {
    title: "How does difficulty work?",
    body: "Mining difficulty automatically adjusts every 2,016 blocks (roughly every two weeks) to keep the average time between blocks at about 10 minutes. When more miners join and blocks arrive faster, difficulty rises. When miners leave and blocks slow down, difficulty falls. The network stays predictable no matter how many people are mining."
  },
  difficulty: {
    title: "Why does the next adjustment matter?",
    body: "The upcoming difficulty change shows the network correcting itself in real time. A positive adjustment means hashrate has been rising; a negative one means it has been falling. Either way, the protocol is steering block times back toward 10 minutes. This self-correcting mechanism is one of the clearest signs of a healthy, adaptive system."
  },
  immutability: {
    title: "Why can't history be rewritten?",
    body: "Every block in Bitcoin's history contains a fingerprint of the block before it. Alter a single past transaction and the fingerprint breaks \u2014 invalidating every block that followed, requiring an impossible amount of recomputation to fix. The result: Bitcoin is a permanent, transparent record of truth. No bank can freeze it. No government can quietly edit it. No corporation can reverse it. Hundreds of thousands of blocks. Over 15 years. Zero reversals."
  },
  nodes: {
    title: "What is a Node?",
    body: "No company runs Bitcoin. No government controls it. Over 20,000 full nodes \u2014 run by individuals around the world who believe in financial sovereignty \u2014 each hold a complete copy of every transaction ever made. Every node independently enforces the same rules. There's no headquarters to raid, no CEO to pressure, no server to shut down. The network exists because individuals choose to run it. That's not a bug \u2014 it's the point."
  },
  supply: {
    title: "Why is the supply fixed?",
    body: "Bitcoin has a hard cap of 21 million coins. No central bank, government, or company can create more. New coins are issued only as a reward to miners, and that reward halves roughly every four years. The last bitcoin will be mined around the year 2140. The circulating supply you see is the amount that has already been issued; the rest is still locked in the protocol."
  }
}

function MetricCard({ title, value, sub, error, updatedAt, stale, tooltipTitle, onInfo }) {
  return (
    <div style={{
      background: "#2C352B",
      color: "#EBDAC3",
      borderRadius: "14px",
      padding: "24px 20px",
      display: "flex",
      flexDirection: "column",
      gap: "8px",
      alignItems: "center",
      textAlign: "center",
      position: "relative",
      boxShadow: "0 4px 16px rgba(0,0,0,0.25)"
    }}>
      <p style={{ margin: 0, fontSize: "11px", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.08em", color: "#BCD6AC" }}>{title}</p>
      {error ? (
        <p style={{ fontSize: "15px", color: "#E8B4A0", margin: 0 }}>{error}</p>
      ) : (
        <>
          <p style={{ fontSize: "32px", fontWeight: 700, margin: "6px 0 0", color: "#F7F1E8" }}>{value ?? "Loading..."}</p>
          {sub && <p style={{ color: "#C9B8A0", margin: 0, fontSize: "13px" }}>{sub}</p>}
          {updatedAt && (
            <p style={{ color: "#8A9A88", margin: "4px 0 0", fontSize: "11px" }}>
              {new Date(updatedAt).toLocaleTimeString()}
            </p>
          )}
        </>
      )}
      {stale && <span style={{ fontSize: "11px", color: "#D4A574", marginTop: "2px" }}>stale</span>}
      {tooltipTitle && (
        <button
          onClick={onInfo}
          style={{
            marginTop: "10px",
            background: "transparent",
            border: "none",
            color: "#F7F1E8",
            fontSize: "13px",
            fontWeight: 700,
            cursor: "pointer",
            textDecoration: "underline",
            textUnderlineOffset: "3px",
            padding: 0
          }}
        >
          {tooltipTitle}
        </button>
      )}
    </div>
  )
}

function TooltipModal({ tooltip, onClose }) {
  if (!tooltip) return null
  return (
    <div
      onClick={onClose}
      style={{
        position: "fixed",
        inset: 0,
        background: "rgba(20,24,19,0.75)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        zIndex: 1000,
        padding: "20px"
      }}
    >
      <div
        onClick={e => e.stopPropagation()}
        style={{
          background: "#2C352B",
          color: "#EBDAC3",
          borderRadius: "16px",
          padding: "28px 32px",
          maxWidth: "480px",
          width: "100%",
          boxShadow: "0 16px 48px rgba(0,0,0,0.4)",
          textAlign: "left"
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "14px" }}>
          <h2 style={{ margin: 0, fontSize: "20px", fontWeight: 700, color: "#F7F1E8" }}>{tooltip.title}</h2>
          <button
            onClick={onClose}
            style={{
              background: "transparent",
              border: "none",
              fontSize: "24px",
              cursor: "pointer",
              color: "#8A9A88",
              lineHeight: 1,
              padding: 0
            }}
            aria-label="Close"
          >
            \u00d7
          </button>
        </div>
        <p style={{ margin: 0, fontSize: "15px", lineHeight: 1.6, color: "#EBDAC3" }}>{tooltip.body}</p>
      </div>
    </div>
  )
}

export default function App() {
  const [hashrate, setHashrate] = useState(null)
  const [miningDifficulty, setMiningDifficulty] = useState(null)
  const [difficulty, setDifficulty] = useState(null)
  const [blockHeight, setBlockHeight] = useState(null)
  const [nodes, setNodes] = useState(null)
  const [supply, setSupply] = useState(null)
  const [errors, setErrors] = useState({})
  const [updated, setUpdated] = useState({})
  const [stale, setStale] = useState({})
  const [activeTooltip, setActiveTooltip] = useState(null)
  const prevBlockHeight = useRef(null)

  const fetchMetric = async (path, setter, formatter, key) => {
    try {
      const res = await fetch(`${API}${path}`)
      if (!res.ok) throw new Error(`HTTP ${res.status}`)
      const data = await res.json()
      const value = formatter(data)
      setter(value)
      setUpdated(prev => ({ ...prev, [key]: Date.now() }))
      setStale(prev => ({ ...prev, [key]: false }))
      setErrors(prev => ({ ...prev, [key]: null }))
      return value
    } catch (e) {
      setStale(prev => ({ ...prev, [key]: true }))
      setErrors(prev => ({ ...prev, [key]: "Unavailable" }))
      console.error(path, e)
      return null
    }
  }

  useEffect(() => {
    const load = async () => {
      await fetchMetric("/api/hashrate", setHashrate, d => (d.hashrate / 1e18).toFixed(1) + " EH/s", "hashrate")
      await fetchMetric("/api/miningdifficulty", setMiningDifficulty, d => (d.difficulty / 1e12).toFixed(2) + " T", "mining")
      await fetchMetric("/api/difficulty", setDifficulty, d => ({
        change: (d.difficulty >= 0 ? "+" : "") + d.difficulty.toFixed(2) + "%",
        sub: `~${d.remainingBlocks} blocks remaining`
      }), "difficulty")
      const height = await fetchMetric("/api/blockheight", setBlockHeight, d => d.blockHeight.toLocaleString(), "block")
      if (height) prevBlockHeight.current = height
      await fetchMetric("/api/nodes", setNodes, d => d.nodeCount.toLocaleString(), "nodes")
      await fetchMetric("/api/supply", setSupply, d => ({
        value: Math.floor(d.circulatingSupply).toLocaleString() + " BTC",
        sub: d.percentMined + "% of 21,000,000 mined"
      }), "supply")
    }
    load()

    const intervals = [
      setInterval(() => fetchMetric("/api/hashrate", setHashrate, d => (d.hashrate / 1e18).toFixed(1) + " EH/s", "hashrate"), 60_000),
      setInterval(() => fetchMetric("/api/miningdifficulty", setMiningDifficulty, d => (d.difficulty / 1e12).toFixed(2) + " T", "mining"), 300_000),
      setInterval(() => fetchMetric("/api/difficulty", setDifficulty, d => ({
        change: (d.difficulty >= 0 ? "+" : "") + d.difficulty.toFixed(2) + "%",
        sub: `~${d.remainingBlocks} blocks remaining`
      }), "difficulty"), 60_000),
      setInterval(async () => {
        const newHeight = await fetchMetric("/api/blockheight", setBlockHeight, d => d.blockHeight.toLocaleString(), "block")
        if (newHeight && prevBlockHeight.current && newHeight !== prevBlockHeight.current) {
          console.log("New block:", newHeight)
        }
        if (newHeight) prevBlockHeight.current = newHeight
      }, 30_000),
      setInterval(() => fetchMetric("/api/nodes", setNodes, d => d.nodeCount.toLocaleString(), "nodes"), 600_000),
      setInterval(() => fetchMetric("/api/supply", setSupply, d => ({
        value: Math.floor(d.circulatingSupply).toLocaleString() + " BTC",
        sub: d.percentMined + "% of 21,000,000 mined"
      }), "supply"), 600_000),
    ]

    return () => intervals.forEach(clearInterval)
  }, [])

  return (
    <div style={{
      background: "#1C231B",
      minHeight: "100vh",
      color: "#EBDAC3",
      padding: "40px 32px",
      fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    }}>
      <h1 style={{ fontSize: "32px", fontWeight: 700, margin: "0 0 6px", color: "#F7F1E8", textAlign: "center" }}>
        Bitcoin Network
      </h1>
      <p style={{ color: "#BCD6AC", margin: "0 0 36px", fontSize: "15px", textAlign: "center" }}>
        Live data from the Bitcoin blockchain
      </p>

      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(3, 1fr)",
        gap: "20px",
        maxWidth: "1100px",
        margin: "0 auto"
      }}>
        <MetricCard
          title="Hashrate"
          value={hashrate}
          error={errors.hashrate}
          updatedAt={updated.hashrate}
          stale={stale.hashrate}
          tooltipTitle={TOOLTIPS.hashrate.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.hashrate)}
        />
        <MetricCard
          title="Mining Difficulty"
          value={miningDifficulty}
          error={errors.mining}
          updatedAt={updated.mining}
          stale={stale.mining}
          tooltipTitle={TOOLTIPS.mining.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.mining)}
        />
        <MetricCard
          title="Next Difficulty Adjustment"
          value={difficulty?.change}
          sub={difficulty?.sub}
          error={errors.difficulty}
          updatedAt={updated.difficulty}
          stale={stale.difficulty}
          tooltipTitle={TOOLTIPS.difficulty.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.difficulty)}
        />
        <MetricCard
          title="Block Height"
          value={blockHeight}
          error={errors.block}
          updatedAt={updated.block}
          stale={stale.block}
          tooltipTitle={TOOLTIPS.immutability.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.immutability)}
        />
        <MetricCard
          title="Node Count"
          value={nodes}
          error={errors.nodes}
          updatedAt={updated.nodes}
          stale={stale.nodes}
          tooltipTitle={TOOLTIPS.nodes.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.nodes)}
        />
        <MetricCard
          title="Circulating Supply"
          value={supply?.value}
          sub={supply?.sub}
          error={errors.supply}
          updatedAt={updated.supply}
          stale={stale.supply}
          tooltipTitle={TOOLTIPS.supply.title}
          onInfo={() => setActiveTooltip(TOOLTIPS.supply)}
        />
      </div>

      <TooltipModal tooltip={activeTooltip} onClose={() => setActiveTooltip(null)} />
    </div>
  )
}
