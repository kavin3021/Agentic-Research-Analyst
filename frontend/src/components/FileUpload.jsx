import { useState, useRef } from "react"

export function FileUpload({ onUpload }) {
  const [status, setStatus] = useState(null)
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef()

  const handleFile = async (file) => {
    if (!file) return
    setStatus({ type: "loading", text: `Uploading ${file.name}...` })
    try {
      const data = await onUpload(file)
      setStatus({ type: "success", text: `✅ ${data.chunks_stored} chunks indexed` })
      setTimeout(() => setStatus(null), 3000)
    } catch (err) {
      setStatus({ type: "error", text: `❌ ${err.message}` })
    }
  }

  return (
    <div>
      <div style={{ fontSize: "9px", color: "#475569", letterSpacing: "0.15em", marginBottom: "8px" }}>
        UPLOAD DOCUMENT
      </div>
      <div
        onClick={() => inputRef.current?.click()}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={e => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]) }}
        style={{
          border: `1px dashed ${dragging ? "#A78BFA" : "rgba(255,255,255,0.12)"}`,
          borderRadius: "8px", padding: "14px", cursor: "pointer", textAlign: "center",
          background: dragging ? "rgba(167,139,250,0.05)" : "transparent",
          transition: "all 0.2s"
        }}>
        <div style={{ fontSize: "20px", marginBottom: "4px" }}>📄</div>
        <div style={{ fontSize: "11px", color: "#475569" }}>
          Drop PDF / TXT / MD
        </div>
        <div style={{ fontSize: "10px", color: "#334155", marginTop: "2px" }}>or click to browse</div>
      </div>
      <input ref={inputRef} type="file" accept=".pdf,.txt,.md,.csv"
        style={{ display: "none" }} onChange={e => handleFile(e.target.files[0])} />
      {status && (
        <div style={{
          marginTop: "8px", padding: "6px 10px", borderRadius: "6px", fontSize: "10px",
          background: status.type === "success" ? "rgba(52,211,153,0.1)" :
                      status.type === "error" ? "rgba(248,113,113,0.1)" : "rgba(255,255,255,0.05)",
          color: status.type === "success" ? "#34D399" :
                 status.type === "error" ? "#F87171" : "#64748B",
          border: `1px solid ${status.type === "success" ? "rgba(52,211,153,0.2)" : "rgba(255,255,255,0.06)"}`
        }}>
          {status.text}
        </div>
      )}
    </div>
  )
}

export function ThinkingTrace({ thinking }) {
  const [open, setOpen] = useState(false)
  if (!thinking) return null

  return (
    <div>
      <div style={{ fontSize: "9px", color: "#475569", letterSpacing: "0.15em", marginBottom: "8px" }}>
        CLAUDE THINKING
      </div>
      <div style={{
        background: "rgba(167,139,250,0.05)",
        border: "1px solid rgba(167,139,250,0.15)",
        borderRadius: "8px", overflow: "hidden"
      }}>
        <button onClick={() => setOpen(!open)} style={{
          width: "100%", background: "none", border: "none", padding: "8px 10px",
          display: "flex", justifyContent: "space-between", alignItems: "center",
          cursor: "pointer", color: "#A78BFA", fontSize: "11px"
        }}>
          <span>🧠 Extended Thinking</span>
          <span style={{ fontSize: "9px", color: "#475569" }}>
            {thinking.token_count} tokens {open ? "▲" : "▼"}
          </span>
        </button>
        {open && (
          <div style={{
            padding: "8px 10px", borderTop: "1px solid rgba(167,139,250,0.1)",
            fontSize: "10px", color: "#64748B", lineHeight: 1.7,
            maxHeight: "200px", overflowY: "auto", whiteSpace: "pre-wrap"
          }}>
            {thinking.content}
          </div>
        )}
      </div>
    </div>
  )
}

export default FileUpload
