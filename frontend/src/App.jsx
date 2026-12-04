import { useState, useEffect, useRef } from "react"

const API = "http://127.0.0.1:8000"

const TOOLTIPS = {
  hashrate: {
    title: "What is Hashrate?",
    body: "Bitcoin is secured by physics. Every 10 minutes, miners worldwide burn real electricity competing to add the next block of transactions. There are no shortcuts \u2014 only raw computation. The energy securing this network rivals the power consumption of entire countries, and over 40% comes from renewable sources. To rewrite Bitcoin's history, an attacker would need to outpace this entire global effort simultaneously. The cost makes it practically impossible. Honesty isn't enforced by law \u2014 it's enforced by math."
  },
  nodes: {
    title: "What is a Node?",
    body: "No company runs Bitcoin. No government controls it. Over 20,000 full nodes \u2014 run by individuals around the world who believe in financial sovereignty \u2014 each hold a complete copy of every transaction ever made. Every node independently enforces the same rules. There's no headquarters to raid, no CEO to pressure, no server to shut down. The network exists because individuals choose to run it. That's not a bug \u2014 it's the point."
  },
  immutability: {
    title: "Why can't history be rewritten?",
    body: "Every block in Bitcoin's history contains a fingerprint of the block before it. Alter a single past transaction and the fingerprint breaks \u2014 invalidating every block that followed, requiring an impossible amount of recomputation to fix. The result: Bitcoin is a permanent, transparent record of truth. No bank can freeze it. No government can quietly edit it. No corporation can reverse it. Hundreds of thousands of blocks. Over 15 years. Zero reversals."
  }
}

function MetricCard({ title, value, sub, error, updatedAt, stale, onInfo }) {
  return (
    <div style={{
      background: "#EBDAC3",
      color: "#2C3A2A",
      borderRadius: "14px",
      padding: "22px 24px",
      display: "flex",
      flexDirection: "column",
      gap: "6px",
      position: "relative",
      boxShadow: "0 2px 8px rgba(44,58,42,0.08)"
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <p style={{ margin: 0, fontSize: "12px", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.06em", color: "#5A6B58" }}>{title}</p>
        <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
          {stale && <span style={{ fontSize: "11px", color: "#A67C52" }}>stale</span>}
          {onInfo && (
            <button
              onClick={onInfo}
              style={{
                background: "#BCD6AC",
                border: "none",
                borderRadius: "50%",
                width: "22px",
                height: "22px",
                fontSize: "12px",
                fontWeight: 700,
                color: "#2C3A2A",
                cursor: "pointer",
                display: "flex",
                alignItems: "center",
                justifyContent: "center"
              }}
              aria-label="More info"
            >
              i
            </button>
          )}
        </div>
      </div>
      {error ? (
        <p style={{ fontSize: "15px", color: "#9B4D3A", margin: 0 }}>{error}</p>
      ) : (
        <>
          <p style={{ fontSize: "28px", fontWeight: 700, margin: "4px 0 0", color: "#1E2A1C" }}>{value ?? "Loading..."}</p>
          {sub && <p style={{ color: "#5A6B58", margin: 0, fontSize: "13px" }}>{sub}</p>}
          {updatedAt && (
            <p style={{ color: "#7A8A78", margin: "6px 0 0", fontSize: "11px" }}>
              {new Date(updatedAt).toLocaleTimeString()}
            </p>
          )}
        </>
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
        background: "rgba(44,58,42,0.45)",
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
          background: "#F7F1E8",
          color: "#2C3A2A",
          borderRadius: "16px",
          padding: "28px 32px",
          maxWidth: "480px",
          width: "100%",
          boxShadow: "0 12px 40px rgba(0,0,0,0.15)"
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "12px" }}>
          <h2 style={{ margin: 0, fontSize: "20px", fontWeight: 700 }}>{tooltip.title}</h2>
          <button
            onClick={onClose}
            style={{
              background: "transparent",
              border: "none",
              fontSize: "22px",
              cursor: "pointer",
              color: "#5A6B58",
              lineHeight: 1
            }}
          >
            \u00d7
          </button>
        </div>
        <p style={{ margin: 0, fontSize: "15px", lineHeight: 1.55, color: "#3D4C3B" }}>{tooltip.body}</p>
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
      background: "#F4EDE3",
      minHeight: "100vh",
      color: "#2C3A2A",
      padding: "40px 32px",
      fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif"
    }}>
      <h1 style={{ fontSize: "32px", fontWeight: 700, margin: "0 0 6px", color: "#1E2A1C" }}>
        Bitcoin Network
      </h1>
      <p style={{ color: "#5A6B58", margin: "0 0 36px", fontSize: "15px" }}>
        Live data from the Bitcoin blockchain
      </p>

      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(280px, 1fr))",
        gap: "18px"
      }}>
        <MetricCard
          title="Hashrate"
          value={hashrate}
          error={errors.hashrate}
          updatedAt={updated.hashrate}
          stale={stale.hashrate}
          onInfo={() => setActiveTooltip(TOOLTIPS.hashrate)}
        />
        <MetricCard
          title="Mining Difficulty"
          value={miningDifficulty}
          error={errors.mining}
          updatedAt={updated.mining}
          stale={stale.mining}
        />
        <MetricCard
          title="Next Difficulty Adjustment"
          value={difficulty?.change}
          sub={difficulty?.sub}
          error={errors.difficulty}
          updatedAt={updated.difficulty}
          stale={stale.difficulty}
        />
        <MetricCard
          title="Block Height"
          value={blockHeight}
          error={errors.block}
          updatedAt={updated.block}
          stale={stale.block}
          onInfo={() => setActiveTooltip(TOOLTIPS.immutability)}
        />
        <MetricCard
          title="Node Count"
          value={nodes}
          error={errors.nodes}
          updatedAt={updated.nodes}
          stale={stale.nodes}
          onInfo={() => setActiveTooltip(TOOLTIPS.nodes)}
        />
        <MetricCard
          title="Circulating Supply"
          value={supply?.value}
          sub={supply?.sub}
          error={errors.supply}
          updatedAt={updated.supply}
          stale={stale.supply}
        />
      </div>

      <TooltipModal tooltip={activeTooltip} onClose={() => setActiveTooltip(null)} />
    </div>
  )
}
