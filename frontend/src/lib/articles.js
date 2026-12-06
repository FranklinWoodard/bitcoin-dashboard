// Article data (backend: GET /api/articles, GET /api/articles/{slug}; schema agreed in PR #3).
import { useEffect, useState } from "react"
import { getJSON } from "./api"

// Accept `id` until the backend rename to `slug` lands.
const normalize = a => ({ ...a, slug: a.slug ?? a.id })

function useFetch(path, map) {
  const [state, setState] = useState({ data: null, loading: true, error: null })
  useEffect(() => {
    const ctrl = new AbortController()
    getJSON(path, { signal: ctrl.signal })
      .then(d => setState({ data: map(d), loading: false, error: null }))
      .catch(e => {
        if (e.name !== "AbortError") setState({ data: null, loading: false, error: e })
      })
    return () => ctrl.abort()
  }, [path, map])
  return state
}

const mapList = d => (Array.isArray(d) ? d.map(normalize) : [])

export const useArticles = () => useFetch("/api/articles", mapList)
export const useArticle = slug => useFetch(`/api/articles/${encodeURIComponent(slug)}`, normalize)

export const CATEGORY_LABELS = {
  explainer: "Explainer",
  "in-the-wild": "In the wild",
  skeptic: "Skeptic’s corner",
}
export const categoryLabel = c => CATEGORY_LABELS[c] ?? c ?? "Article"
