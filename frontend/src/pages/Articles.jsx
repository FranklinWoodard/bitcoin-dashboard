import ArticleCard from "../components/ArticleCard"
import { useArticles } from "../lib/articles"

export default function Articles() {
  const { data, loading, error } = useArticles()

  return (
    <div className="container">
      <section className="hero">
        <p className="kicker">Bitcoin in the Wild</p>
        <h1>Articles</h1>
        <p>Short, sourced pieces on how Bitcoin works and how people actually use it.</p>
      </section>
      <section className="metrics">
        {loading && <p className="empty">Loading…</p>}
        {error && <p className="empty">Articles are unavailable right now.</p>}
        {data && data.length === 0 && <p className="empty">No articles yet.</p>}
        {data && data.length > 0 && (
          <div className="grid grid-3">
            {data.map(a => <ArticleCard key={a.slug} article={a} />)}
          </div>
        )}
      </section>
    </div>
  )
}
