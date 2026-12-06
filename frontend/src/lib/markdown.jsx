// Minimal Markdown → React elements for article bodies. Builds elements only
// (no innerHTML), so article text can't inject markup.
// Supports: ## / ### headings, paragraphs, - and 1. lists, > quotes,
// **bold**, *italic*, [links](https://…), and a line `{{metric:name}}`
// that renders a live metric box via the `renderMetric` callback.

const INLINE = /(\*\*[^*]+\*\*|\*[^*]+\*|\[[^\]]+\]\([^)\s]+\))/g

function inline(text, keyBase) {
  return text.split(INLINE).filter(Boolean).map((part, i) => {
    const key = `${keyBase}-${i}`
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={key}>{part.slice(2, -2)}</strong>
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) return <em key={key}>{part.slice(1, -1)}</em>
    const link = part.match(/^\[([^\]]+)\]\(([^)\s]+)\)$/)
    if (link) {
      const href = /^https?:\/\//.test(link[2]) || link[2].startsWith("/") ? link[2] : "#"
      const external = href.startsWith("http")
      return (
        <a key={key} href={href} {...(external ? { target: "_blank", rel: "noopener noreferrer" } : {})}>
          {link[1]}
        </a>
      )
    }
    return part
  })
}

export function Markdown({ source, renderMetric }) {
  if (!source) return null
  const blocks = source.replace(/\r\n/g, "\n").split(/\n{2,}/)

  return blocks.map((raw, i) => {
    const block = raw.trim()
    const key = `b${i}`
    if (!block) return null

    const metric = block.match(/^\{\{metric:([a-z]+)\}\}$/)
    if (metric) return renderMetric ? <div key={key}>{renderMetric(metric[1])}</div> : null

    if (block.startsWith("### ")) return <h3 key={key}>{inline(block.slice(4), key)}</h3>
    if (block.startsWith("## ")) return <h2 key={key}>{inline(block.slice(3), key)}</h2>

    const lines = block.split("\n")
    if (lines.every(l => l.startsWith(">"))) {
      const text = lines.map(l => l.replace(/^>\s?/, "")).join(" ")
      return <blockquote key={key}><p>{inline(text, key)}</p></blockquote>
    }
    if (lines.every(l => /^[-*]\s/.test(l))) {
      return <ul key={key}>{lines.map((l, j) => <li key={j}>{inline(l.slice(2), `${key}-${j}`)}</li>)}</ul>
    }
    if (lines.every(l => /^\d+\.\s/.test(l))) {
      return <ol key={key}>{lines.map((l, j) => <li key={j}>{inline(l.replace(/^\d+\.\s/, ""), `${key}-${j}`)}</li>)}</ol>
    }
    return <p key={key}>{inline(lines.join(" "), key)}</p>
  })
}
