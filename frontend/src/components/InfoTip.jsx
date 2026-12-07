// Small ⓘ button that opens a short explainer popover. Click to toggle; closes on
// Esc, an outside click, or when another InfoTip opens. Works the same on touch.
import { useEffect, useId, useRef, useState } from "react"

const OPEN_EVENT = "infotip:open"

export default function InfoTip({ title, body, align = "start" }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)
  const id = useId()

  useEffect(() => {
    if (!open) return
    window.dispatchEvent(new CustomEvent(OPEN_EVENT, { detail: id }))
    const onOther = e => e.detail !== id && setOpen(false)
    const onKey = e => e.key === "Escape" && setOpen(false)
    const onClick = e => ref.current && !ref.current.contains(e.target) && setOpen(false)
    window.addEventListener(OPEN_EVENT, onOther)
    document.addEventListener("keydown", onKey)
    document.addEventListener("pointerdown", onClick)
    return () => {
      window.removeEventListener(OPEN_EVENT, onOther)
      document.removeEventListener("keydown", onKey)
      document.removeEventListener("pointerdown", onClick)
    }
  }, [open, id])

  return (
    <span className="infotip" ref={ref}>
      <button
        type="button"
        className="infotip-button"
        aria-expanded={open}
        aria-controls={id}
        aria-label={`About: ${title}`}
        onClick={() => setOpen(o => !o)}
      >
        i
      </button>
      {open && (
        <span id={id} role="note" className={`infotip-pop infotip-pop--${align}`}>
          <strong>{title}</strong>
          <span>{body}</span>
        </span>
      )}
    </span>
  )
}
