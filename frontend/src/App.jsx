import { useState, useEffect } from "react"

const API = "http://127.0.0.1:8000"

function MetricCard({ title, value, sub, error }) {
  return (
    <div style={{
      background: "#1a1a1a",
      borderRadius: "12px",
      padding: "24px",
      display: "flex",
      flexDirection: "column",
      gap: "8px"
    }}>
      <p style={{ color: "#888", margin: 0, fontSize: "13px", textTransform: "uppercase", letterSpacing: "0.05em" }}>{title}</p>
      {error ? (
        <p style={{ fontSize: "14px", color: "#f87171", margin: 0 }}>{error}</p>
      ) : (
        <>
          <p style={{ fontSize: "26px", fontWeight: "bold", margin: 0 }}>{value ?? "Loading..."}</p>
          {sub && <p style={{ color: "#666", margin: 0, fontSize: "13px" }}>{sub}</p>}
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

  useEffect(() => {
    const fetchMetric = async (path, setter, formatter) => {
      try {
        const res = await fetch(`${API}${path}`)
        if (!res.ok) throw new Error(`HTTP ${res.status}`)
        const data = await res.json()
        setter(formatter(data))
      } catch (e) {
        setErrors(prev => ({ ...prev, [path]: "Unavailable" }))
        console.error(path, e)
      }
    }

    fetchMetric("/api/hashrate", setHashrate, d => (d.hashrate / 1e18).toFixed(1) + " EH/s")
    fetchMetric("/api/miningdifficulty", setMiningDifficulty, d => (d.difficulty / 1e12).toFixed(2) + " T")
    fetchMetric("/api/difficulty", setDifficulty, d => ({
      change: (d.difficulty >= 0 ? "+" : "") + d.difficulty.toFixed(2) + "%",
      sub: `~${d.remainingBlocks} blocks remaining`
    }))
    fetchMetric("/api/blockheight", setBlockHeight, d => d.blockHeight.toLocaleString())
    fetchMetric("/api/nodes", setNodes, d => d.nodeCount.toLocaleString())
    fetchMetric("/api/supply", setSupply, d => ({
      value: Math.floor(d.circulatingSupply).toLocaleString() + " BTC",
      sub: d.percentMined + "% of 21,000,000 mined"
    }))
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
        <MetricCard title="Hashrate" value={hashrate} error={errors["/api/hashrate"]} />
        <MetricCard title="Mining Difficulty" value={miningDifficulty} error={errors["/api/miningdifficulty"]} />
        <MetricCard
          title="Next Difficulty Adjustment"
          value={difficulty?.change}
          sub={difficulty?.sub}
          error={errors["/api/difficulty"]}
        />
        <MetricCard title="Block Height" value={blockHeight} error={errors["/api/blockheight"]} />
        <MetricCard title="Node Count" value={nodes} error={errors["/api/nodes"]} />
        <MetricCard
          title="Circulating Supply"
          value={supply?.value}
          sub={supply?.sub}
          error={errors["/api/supply"]}
        />
      </div>
    </div>
  )
}
