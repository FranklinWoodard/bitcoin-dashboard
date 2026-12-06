import { useEffect, useRef } from "react"

export default function ExplainerModal({ explainer, onClose }) {
  const closeRef = useRef(null)

  const isOpen = Boolean(explainer)

  useEffect(() => {
    if (isOpen) closeRef.current?.focus()
  }, [isOpen])

  useEffect(() => {
    if (!isOpen) return
    const onKey = e => e.key === "Escape" && onClose()
    document.addEventListener("keydown", onKey)
    return () => document.removeEventListener("keydown", onKey)
  }, [isOpen, onClose])

  if (!explainer) return null
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="card modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="explainer-title"
        onClick={e => e.stopPropagation()}
      >
        <div className="modal-head">
          <h2 id="explainer-title">{explainer.title}</h2>
          <button ref={closeRef} className="icon-button" onClick={onClose} aria-label="Close">×</button>
        </div>
        {(explainer.paragraphs ?? [explainer.body]).map((t, i) => <p key={i}>{t}</p>)}
        {explainer.note && <p className="modal-note">{explainer.note}</p>}
      </div>
    </div>
  )
}
