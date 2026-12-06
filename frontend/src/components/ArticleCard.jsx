import { Link } from "../lib/router"
import { categoryLabel } from "../lib/articles"
import { fmtDate, readingMinutes } from "../lib/format"

export default function ArticleCard({ article }) {
  const minutes = readingMinutes(article.body)
  const meta = [minutes && `${minutes} min read`, fmtDate(article.published)].filter(Boolean).join(" · ")
  return (
    <Link to={`/articles/${article.slug}`} className="card article-card">
      <span className="article-tag">{categoryLabel(article.category)}</span>
      <h3 className="article-card-title">{article.title}</h3>
      {article.summary && <p className="article-card-dek">{article.summary}</p>}
      {meta && <span className="article-card-meta">{meta}</span>}
    </Link>
  )
}
