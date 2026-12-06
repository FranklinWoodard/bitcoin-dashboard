// Tiny pub-sub for the background block wave.
// kind: "block" (green, a new block arrived) | "replay" (blue, the live-dot easter egg).
const listeners = new Set()

export function triggerWave(kind) {
  listeners.forEach(fn => fn(kind))
}

export function onWave(fn) {
  listeners.add(fn)
  return () => listeners.delete(fn)
}
