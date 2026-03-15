import { useState, useRef, useEffect } from "react"
import ReactMarkdown from "react-markdown"

const TOOL_COLORS = {
  rag_search: { bg: "rgba(167,139,250,0.15)", border: "#A78BFA", label: "📄 Document" },
  web_search: { bg: "rgba(0,212,255,0.12)", border: "#00D4FF", label: "🌐 Web Search" },
  sql_query: { bg: "rgba(251,146,60,0.12)", border: "#FB923C", label: "🗄️ Database" },
}

function ToolBadge({ tool }) {
  const style = TOOL_COLORS[tool] || { bg: "rgba(255,255,255,0.08)", border: "#475569", label: tool }
  return (
    <span style={{
      display: "inline-flex", alignItems: "center", gap: "4px",
      padding: "2px 8px", borderRadius: "4px", fontSize: "10px", fontWeight: 600,
      background: style.bg, border: `1px solid ${style.border}`,
      color: style.border, marginRight: "6px"
    }}>
      {style.label}
    </span>
  )
}

function Message({ msg, onSelectSources }) {
  const isUser = msg.role === "user"
  return (
    <div style={{
      display: "flex", justifyContent: isUser ? "flex-end" : "flex-start",
      marginBottom: "20px", padding: "0 24px"
    }}>
      {!isUser && (
        <div style={{
          width: "30px", height: "30px", borderRadius: "50%", flexShrink: 0,
          background: "linear-gradient(135deg, #A78BFA, #00D4FF)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontSize: "13px", marginRight: "10px", marginTop: "2px"
        }}>◈</div>
      )}
      <div style={{ maxWidth: "75%", minWidth: "80px" }}>
        <div style={{
          background: isUser ? "rgba(167,139,250,0.15)" : "rgba(255,255,255,0.04)",
          border: isUser ? "1px solid rgba(167,139,250,0.3)" : "1px solid rgba(255,255,255,0.07)",
          borderRadius: isUser ? "16px 16px 4px 16px" : "4px 16px 16px 16px",
          padding: "12px 16px", color: "#E2E8F0", fontSize: "14px", lineHeight: 1.7
        }}>
          {isUser ? (
            <span>{msg.content}</span>
          ) : (
            <div style={{ "& h1,h2,h3": { color: "#A78BFA" } }}>
              <ReactMarkdown>{msg.content}</ReactMarkdown>
            </div>
          )}
        </div>
        {msg.tools_used?.length > 0 && (
          <div style={{ marginTop: "6px", display: "flex", alignItems: "center", flexWrap: "wrap", gap: "4px" }}>
            {msg.tools_used.map(t => <ToolBadge key={t} tool={t} />)}
            {msg.sources?.length > 0 && (
              <button onClick={() => onSelectSources(msg.sources)} style={{
                background: "none", border: "1px solid rgba(255,255,255,0.1)",
                color: "#64748B", fontSize: "10px", borderRadius: "4px",
                padding: "2px 8px", cursor: "pointer"
              }}>
                {msg.sources.length} sources →
              </button>
            )}
          </div>
        )}
      </div>
    </div>
  )
}

function TypingIndicator() {
  return (
    <div style={{ padding: "0 24px 20px", display: "flex", alignItems: "center", gap: "10px" }}>
      <div style={{
        width: "30px", height: "30px", borderRadius: "50%",
        background: "linear-gradient(135deg, #A78BFA, #00D4FF)",
        display: "flex", alignItems: "center", justifyContent: "center", fontSize: "13px"
      }}>◈</div>
      <div style={{
        display: "flex", gap: "5px", padding: "10px 14px",
        background: "rgba(255,255,255,0.04)", borderRadius: "4px 12px 12px 12px",
        border: "1px solid rgba(255,255,255,0.07)"
      }}>
        {[0, 1, 2].map(i => (
          <div key={i} style={{
            width: "6px", height: "6px", borderRadius: "50%",
            background: "#A78BFA", opacity: 0.8,
            animation: `bounce 1.2s ease-in-out ${i * 0.2}s infinite`
          }} />
        ))}
      </div>
      <span style={{ fontSize: "11px", color: "#475569" }}>Claude is thinking...</span>
      <style>{`@keyframes bounce { 0%,60%,100%{transform:translateY(0)} 30%{transform:translateY(-6px)} }`}</style>
    </div>
  )
}

export default function ChatWindow({ messages, loading, onSend, onSelectSources }) {
  const [input, setInput] = useState("")
  const bottomRef = useRef(null)

  useEffect(() => { bottomRef.current?.scrollIntoView({ behavior: "smooth" }) }, [messages, loading])

  const handleSubmit = () => {
    if (input.trim()) { onSend(input.trim()); setInput("") }
  }

  const suggestions = [
    "Search the web for latest AI trends in 2025",
    "What documents have I uploaded?",
    "Query the market data from the database",
    "Compare TCS and Cognizant based on web search"
  ]

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Messages */}
      <div style={{ flex: 1, overflowY: "auto", paddingTop: "24px" }}>
        {messages.map((msg, i) => (
          <Message key={i} msg={msg} onSelectSources={onSelectSources} />
        ))}
        {loading && <TypingIndicator />}
        <div ref={bottomRef} />
      </div>

      {/* Suggestions */}
      {messages.length === 1 && (
        <div style={{ padding: "0 24px 12px", display: "flex", flexWrap: "wrap", gap: "8px" }}>
          {suggestions.map((s, i) => (
            <button key={i} onClick={() => onSend(s)} style={{
              background: "rgba(255,255,255,0.03)", border: "1px solid rgba(255,255,255,0.08)",
              color: "#64748B", fontSize: "11px", borderRadius: "20px", padding: "6px 12px",
              cursor: "pointer", transition: "all 0.2s"
            }}>
              {s}
            </button>
          ))}
        </div>
      )}

      {/* Input */}
      <div style={{
        padding: "16px 24px", borderTop: "1px solid rgba(255,255,255,0.06)",
        background: "rgba(255,255,255,0.01)"
      }}>
        <div style={{
          display: "flex", gap: "10px", alignItems: "flex-end",
          background: "rgba(255,255,255,0.04)", border: "1px solid rgba(255,255,255,0.1)",
          borderRadius: "12px", padding: "10px 14px"
        }}>
          <textarea
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSubmit() } }}
            placeholder="Ask anything... (Shift+Enter for new line)"
            rows={1}
            style={{
              flex: 1, background: "none", border: "none", outline: "none",
              color: "#E2E8F0", fontSize: "14px", resize: "none", lineHeight: 1.5,
              fontFamily: "inherit", maxHeight: "120px"
            }}
          />
          <button
            onClick={handleSubmit}
            disabled={loading || !input.trim()}
            style={{
              width: "34px", height: "34px", borderRadius: "8px", border: "none",
              background: loading || !input.trim() ? "rgba(255,255,255,0.05)" : "linear-gradient(135deg, #A78BFA, #00D4FF)",
              color: "white", cursor: loading || !input.trim() ? "not-allowed" : "pointer",
              fontSize: "16px", display: "flex", alignItems: "center", justifyContent: "center",
              flexShrink: 0
            }}>
            ↑
          </button>
        </div>
      </div>
    </div>
  )
}
