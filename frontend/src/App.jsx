import { useEffect } from "react"
import { usePath, matchRoute, navigate } from "./lib/router"
import MetricsProvider from "./components/MetricsProvider"
import Header from "./components/Header"
import Footer from "./components/Footer"
import Home from "./pages/Home"
import BlockWave from "./components/BlockWave"
import Articles from "./pages/Articles"
import Article from "./pages/Article"
import About from "./pages/About"
import NotFound from "./pages/NotFound"

// Routes: docs/architecture.md → Site structure.
const ROUTES = [
  { path: "/", page: Home, title: "Bitcoin, measured" },
  { path: "/network", page: Home, title: "Bitcoin, measured" }, // redirected to / below
  { path: "/articles", page: Articles, title: "Articles" },
  { path: "/articles/:slug", page: Article, title: "Article" },
  { path: "/about", page: About, title: "About" },
]

export default function App() {
  const path = usePath()

  // /network was merged into the home page; keep old links working.
  useEffect(() => {
    if (path.replace(/\/+$/, "") === "/network") navigate("/", { replace: true })
  }, [path])

  const match = matchRoute(path, ROUTES)
  const Page = match?.route.page ?? NotFound
  const title = match?.route.title ?? "Not found"

  useEffect(() => {
    document.title = `${title} · Franklin Woodard`
  }, [title])

  return (
    <MetricsProvider>
      <BlockWave />
      <Header path={path} />
      <main>
        <Page key={path} {...(match?.params ?? {})} />
      </main>
      <Footer />
    </MetricsProvider>
  )
}
