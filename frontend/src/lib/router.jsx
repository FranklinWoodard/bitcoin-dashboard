// Minimal History API router. Enough for a handful of routes; swap for
// react-router if routing needs grow (nested layouts, loaders, etc.).
import { useEffect, useState } from "react"

const listeners = new Set()

export function navigate(to) {
  if (to === window.location.pathname) return
  window.history.pushState({}, "", to)
  window.scrollTo(0, 0)
  listeners.forEach(fn => fn())
}

export function usePath() {
  const [path, setPath] = useState(window.location.pathname)
  useEffect(() => {
    const update = () => setPath(window.location.pathname)
    listeners.add(update)
    window.addEventListener("popstate", update)
    return () => {
      listeners.delete(update)
      window.removeEventListener("popstate", update)
    }
  }, [])
  return path
}

// Match a path against patterns like "/articles/:slug".
// Returns { route, params } for the first match, or null.
export function matchRoute(path, routes) {
  const clean = path.replace(/\/+$/, "") || "/"
  for (const route of routes) {
    const names = []
    const pattern = route.path.replace(/:([a-zA-Z]+)/g, (_, name) => {
      names.push(name)
      return "([^/]+)"
    })
    const m = clean.match(new RegExp(`^${pattern}$`))
    if (m) {
      const params = Object.fromEntries(names.map((n, i) => [n, decodeURIComponent(m[i + 1])]))
      return { route, params }
    }
  }
  return null
}

export function Link({ to, children, ...rest }) {
  const onClick = e => {
    if (e.defaultPrevented || e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    navigate(to)
  }
  return <a href={to} onClick={onClick} {...rest}>{children}</a>
}
