export const fmtInt = n => Math.floor(n).toLocaleString("en-US")

export const fmtFixed = (n, digits) =>
  n.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits })

// Signed percent with a true minus sign: "+1.20%" / "−6.37%".
export const fmtSigned = (n, digits = 2) =>
  `${n >= 0 ? "+" : "−"}${fmtFixed(Math.abs(n), digits)}`

// Neutral direction arrow (no red/green, design.md).
export const arrow = n => (n > 0 ? "↑" : n < 0 ? "↓" : "→")

export const fmtTime = ms => new Date(ms).toLocaleTimeString()

export const fmtDate = iso => {
  if (!iso) return null
  const d = new Date(iso)
  return Number.isNaN(d.getTime())
    ? iso
    : d.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" })
}

export const readingMinutes = text =>
  text ? Math.max(1, Math.round(text.split(/\s+/).length / 230)) : null
