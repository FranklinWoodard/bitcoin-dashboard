import Link from "../components/Link"

export default function NotFound() {
  return (
    <div className="container">
      <section className="hero">
        <p className="kicker">404</p>
        <h1>Page not found</h1>
        <p>That address doesn’t exist here. <Link to="/">Back to the live network</Link>.</p>
      </section>
    </div>
  )
}
