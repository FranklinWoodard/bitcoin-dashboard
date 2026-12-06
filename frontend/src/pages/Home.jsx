import MetricsGrid from "../components/MetricsGrid"
import ChainStrip from "../components/ChainStrip"
import ArticleCard from "../components/ArticleCard"
import Link from "../components/Link"
import { useArticles } from "../lib/articles"

export default function Home() {
  const { data: articles } = useArticles()
  const latest = articles?.slice(0, 3) ?? []

  return (
    <div className="container">
      <section className="hero">
        <p className="kicker">The network, right now</p>
        <h1>Bitcoin, measured.</h1>
        <p>
          Bitcoin is a public ledger kept by thousands of independent computers. No company runs it, and
          anyone can check it. The figures below are read live from the network. Each one comes with a
          plain explanation of what it is and why it matters, so you can judge for yourself.
        </p>
      </section>

      <ChainStrip />
      <MetricsGrid />

      {latest.length > 0 && (
        <section className="section">
          <div className="section-head">
            <div>
              <p className="kicker">Bitcoin in the Wild</p>
              <h2>Latest articles</h2>
            </div>
            <Link to="/articles">All articles →</Link>
          </div>
          <div className="grid grid-3">
            {latest.map(a => <ArticleCard key={a.slug} article={a} />)}
          </div>
        </section>
      )}
    </div>
  )
}
