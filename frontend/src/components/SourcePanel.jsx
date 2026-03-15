// SourcePanel.jsx
export function SourcePanel({ sources, onClose }) {
  const toolIcon = { "Document": "📄", "Web Search": "🌐", "Database": "🗄️" }
  const toolColor = { "Document": "#A78BFA", "Web Search": "#00D4FF", "Database": "#FB923C" }

  return (
    <div style={{
      width: "300px", background: "#0D1421",
      borderLeft: "1px solid rgba(255,255,255,0.06)",
      display: "flex", flexDirection: "column", flexShrink: 0
    }}>
      <div style={{
        padding: "16px", borderBottom: "1px solid rgba(255,255,255,0.06)",
        display: "flex", justifyContent: "space-between", alignItems: "center"
      }}>
        <div style={{ fontSize: "11px", color: "#64748B", letterSpacing: "0.15em" }}>
          SOURCES · {sources.length}
        </div>
        <button onClick={onClose} style={{
          background: "none", border: "none", color: "#475569",
          cursor: "pointer", fontSize: "16px", lineHeight: 1
        }}>×</button>
      </div>
      <div style={{ flex: 1, overflowY: "auto", padding: "12px" }}>
        {sources.map((s, i) => (
          <div key={i} style={{
            marginBottom: "10px", padding: "10px 12px",
            background: "rgba(255,255,255,0.03)",
            border: `1px solid rgba(255,255,255,0.06)`,
            borderLeft: `3px solid ${toolColor[s.tool] || "#475569"}`,
            borderRadius: "6px"
          }}>
            <div style={{
              fontSize: "10px", fontWeight: 600, marginBottom: "5px",
              color: toolColor[s.tool] || "#64748B"
            }}>
              {toolIcon[s.tool] || "•"} {s.tool}
            </div>
            <div style={{ fontSize: "11px", color: "#94A3B8", lineHeight: 1.6 }}>
              {s.content}
            </div>
            {s.metadata?.url && (
              <a href={s.metadata.url} target="_blank" rel="noopener noreferrer"
                style={{ fontSize: "10px", color: "#00D4FF", display: "block", marginTop: "5px" }}>
                {s.metadata.url.slice(0, 40)}...
              </a>
            )}
            {s.metadata?.source && (
              <div style={{ fontSize: "10px", color: "#475569", marginTop: "4px" }}>
                📄 {s.metadata.source}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

export default SourcePanel
