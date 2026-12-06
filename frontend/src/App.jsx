import { useEffect } from "react"
import { usePath, matchRoute } from "./lib/router"
import MetricsProvider from "./components/MetricsProvider"
import Header from "./components/Header"
import Footer from "./components/Footer"
import Home from "./pages/Home"
import Network from "./pages/Network"
import Articles from "./pages/Articles"
import Article from "./pages/Article"
import About from "./pages/About"
import NotFound from "./pages/NotFound"

// Routes: docs/architecture.md → Site structure.
const ROUTES = [
  { path: "/", page: Home, title: "Bitcoin, measured" },
  { path: "/network", page: Network, title: "Network" },
  { path: "/articles", page: Articles, title: "Articles" },
  { path: "/articles/:slug", page: Article, title: "Article" },
  { path: "/about", page: About, title: "About" },
]

export default function App() {
  const path = usePath()
  const match = matchRoute(path, ROUTES)
  const Page = match?.route.page ?? NotFound
  const title = match?.route.title ?? "Not found"

  useEffect(() => {
    document.title = `${title} · Franklin Woodard`
  }, [title])

  return (
    <MetricsProvider>
      <Header path={path} />
      <main>
        <Page key={path} {...(match?.params ?? {})} />
      </main>
      <Footer />
    </MetricsProvider>
  )
}
