import MetricCard from "./MetricCard"

// Two primary cards over four secondary ones (docs/design.md).
export default function MetricsGrid() {
  return (
    <>
      <section className="grid grid-2 metrics" aria-label="Key network metrics">
        <MetricCard id="hashrate" variant="primary" />
        <MetricCard id="supply" variant="primary" />
      </section>
      <section className="grid grid-4" aria-label="More network metrics">
        <MetricCard id="difficulty" />
        <MetricCard id="adjustment" />
        <MetricCard id="height" />
        <MetricCard id="nodes" />
      </section>
    </>
  )
}
