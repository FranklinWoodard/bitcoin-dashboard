import { useState, useEffect, useRef } from "react"

const API = "http://127.0.0.1:8000"

function MetricCard({ title, value, sub, error, updatedAt, stale }) {
  return (
    <div style={{
      background: "#1a1a1a",
      borderRadius: "12px",
      padding: "24px",
      display: "flex",
      flexDirection: "column",
      gap: "8px",
      position: "relative"
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <p style={{ color: "#888", margin: 0, fontSize: "13px", textTransform: "uppercase", letterSpacing: "0.05em" }}>{title}</p>
        {stale && <span style={{ fontSize: "11px", color: "#fbbf24" }}>stale</span>}
      </div>
      {error ? (
        <p style={{ fontSize: "14px", color: "#f87171", margin: 0 }}>{error}</p>
      ) : (
        <>
          <p style={{ fontSize: "26px", fontWeight: "bold", margin: 0 }}>{value ?? "Loading..."}</p>
          {sub && <p style={{ color: "#666", margin: 0, fontSize: "13px" }}>{sub}</p>}
          {updatedAt && (
            <p style={{ color: "#444", margin: 0, fontSize: "11px", marginTop: "4px" }}>
              {new Date(updatedAt).toLocaleTimeString()}
            </p>
          )}
        </>
      )}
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

  // Initial load + polling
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

    // Poll intervals (ms)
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
          // New block detected – ready for pulse animation later
          console.log("New block:", newHeight)
          // TODO: trigger pulse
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
      background: "#0a0a0a",
      minHeight: "100vh",
      color: "white",
      padding: "48px",
      fontFamily: "-apple-system, BlinkMacSystemFont, sans-serif"
    }}>
      <h1 style={{ fontSize: "28px", fontWeight: "700", marginBottom: "8px" }}>
        Bitcoin Network
      </h1>
      <p style={{ color: "#666", marginBottom: "40px", fontSize: "14px" }}>
        Live data from the Bitcoin blockchain
      </p>

      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(260px, 1fr))",
        gap: "16px"
      }}>
        <MetricCard title="Hashrate" value={hashrate} error={errors.hashrate} updatedAt={updated.hashrate} stale={stale.hashrate} />
        <MetricCard title="Mining Difficulty" value={miningDifficulty} error={errors.mining} updatedAt={updated.mining} stale={stale.mining} />
        <MetricCard
          title="Next Difficulty Adjustment"
          value={difficulty?.change}
          sub={difficulty?.sub}
          error={errors.difficulty}
          updatedAt={updated.difficulty}
          stale={stale.difficulty}
        />
        <MetricCard title="Block Height" value={blockHeight} error={errors.block} updatedAt={updated.block} stale={stale.block} />
        <MetricCard title="Node Count" value={nodes} error={errors.nodes} updatedAt={updated.nodes} stale={stale.nodes} />
        <MetricCard
          title="Circulating Supply"
          value={supply?.value}
          sub={supply?.sub}
          error={errors.supply}
          updatedAt={updated.supply}
          stale={stale.supply}
        />
      </div>
    </div>
  )
}
