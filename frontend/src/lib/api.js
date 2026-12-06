// All network access goes through our backend (AGENTS.md rule 1).
export const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000"

export async function getJSON(path, { signal } = {}) {
  const res = await fetch(`${API_BASE}${path}`, { signal })
  if (!res.ok) {
    const err = new Error(`HTTP ${res.status}`)
    err.status = res.status
    throw err
  }
  return res.json()
}
