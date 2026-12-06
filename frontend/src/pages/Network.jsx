import MetricsGrid from "../components/MetricsGrid"

export default function Network() {
  return (
    <div className="container">
      <section className="hero">
        <p className="kicker">Network</p>
        <h1>Live network data</h1>
        <p>
          Six readings from the Bitcoin network, refreshed automatically. Each card shows when it was last
          updated; a reading that couldn’t refresh is marked stale.
        </p>
      </section>
      <MetricsGrid />
    </div>
  )
}
