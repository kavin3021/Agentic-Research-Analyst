import { useState, useRef, useEffect } from "react"
import ChatWindow from "./components/ChatWindow"
import SourcePanel from "./components/SourcePanel"
import FileUpload from "./components/FileUpload"
import ThinkingTrace from "./components/ThinkingTrace"

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000"

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hello! I'm your Agentic Research Analyst powered by Claude.\n\nI can:\n- 📄 Search your uploaded documents\n- 🌐 Search the live web\n- 🗄️ Query the database\n\nUpload a document or ask me anything!",
      sources: [],
      tools_used: [],
      thinking: null
    }
  ])
  const [loading, setLoading] = useState(false)
  const [activeSources, setActiveSources] = useState([])
  const [activeThinking, setActiveThinking] = useState(null)
  const [sessionId] = useState(() => `session_${Date.now()}`)
  const [uploadedDocs, setUploadedDocs] = useState([])

  const sendMessage = async (query) => {
    if (!query.trim() || loading) return

    const userMsg = { role: "user", content: query }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)

    try {
      const resp = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          query,
          session_id: sessionId,
          enable_thinking: true,
          tools_enabled: ["rag", "web_search", "sql"]
        })
      })

      if (!resp.ok) throw new Error(`Server error: ${resp.status}`)
      const data = await resp.json()

      const assistantMsg = {
        role: "assistant",
        content: data.answer,
        sources: data.sources || [],
        tools_used: data.tools_used || [],
        thinking: data.thinking || null
      }

      setMessages(prev => [...prev, assistantMsg])
      setActiveSources(data.sources || [])
      setActiveThinking(data.thinking || null)

    } catch (err) {
      setMessages(prev => [...prev, {
        role: "assistant",
        content: `❌ Error: ${err.message}. Make sure the backend is running on port 8000.`,
        sources: [], tools_used: [], thinking: null
      }])
    } finally {
      setLoading(false)
    }
  }

  const handleUpload = async (file) => {
    const formData = new FormData()
    formData.append("file", file)
    try {
      const resp = await fetch(`${API_BASE}/api/upload`, { method: "POST", body: formData })
      const data = await resp.json()
      setUploadedDocs(prev => [...prev, { name: data.filename, chunks: data.chunks_stored }])
      return data
    } catch (err) {
      throw new Error(`Upload failed: ${err.message}`)
    }
  }

  return (
    <div style={{
      display: "flex", height: "100vh",
      background: "#0A0F1A", fontFamily: "'IBM Plex Sans', sans-serif",
      overflow: "hidden"
    }}>
      {/* Sidebar */}
      <div style={{
        width: "260px", background: "#0D1421",
        borderRight: "1px solid rgba(255,255,255,0.06)",
        display: "flex", flexDirection: "column", padding: "20px 16px",
        gap: "20px", flexShrink: 0
      }}>
        <div>
          <div style={{ fontSize: "11px", color: "#A78BFA", letterSpacing: "0.2em", fontWeight: 600, marginBottom: "4px" }}>
            AGENTIC RESEARCH
          </div>
          <div style={{ fontSize: "17px", fontWeight: 700, color: "#F1F5F9" }}>
            Analyst
          </div>
          <div style={{ fontSize: "10px", color: "#334155", marginTop: "2px" }}>
            Claude + MCP + RAG + Web
          </div>
        </div>

        <FileUpload onUpload={handleUpload} />

        {uploadedDocs.length > 0 && (
          <div>
            <div style={{ fontSize: "9px", color: "#475569", letterSpacing: "0.15em", marginBottom: "8px" }}>
              UPLOADED DOCUMENTS
            </div>
            {uploadedDocs.map((doc, i) => (
              <div key={i} style={{
                padding: "8px 10px", background: "rgba(52,211,153,0.06)",
                border: "1px solid rgba(52,211,153,0.15)", borderRadius: "6px",
                marginBottom: "6px"
              }}>
                <div style={{ fontSize: "11px", color: "#34D399", fontWeight: 500 }}>📄 {doc.name}</div>
                <div style={{ fontSize: "10px", color: "#475569" }}>{doc.chunks} chunks indexed</div>
              </div>
            ))}
          </div>
        )}

        {activeThinking && (
          <ThinkingTrace thinking={activeThinking} />
        )}

        <div style={{ marginTop: "auto", fontSize: "9px", color: "#1E293B", lineHeight: 1.8 }}>
          <div>🔷 Claude 3.5 Sonnet</div>
          <div>🔷 Extended Thinking</div>
          <div>🔷 Parallel Tool Use</div>
          <div>🔷 MCP Protocol</div>
          <div>🔷 ChromaDB RAG</div>
          <div>🔷 Tavily Search</div>
        </div>
      </div>

      {/* Main chat */}
      <div style={{ flex: 1, display: "flex", flexDirection: "column", minWidth: 0 }}>
        <ChatWindow
          messages={messages}
          loading={loading}
          onSend={sendMessage}
          onSelectSources={setActiveSources}
        />
      </div>

      {/* Source panel */}
      {activeSources.length > 0 && (
        <SourcePanel sources={activeSources} onClose={() => setActiveSources([])} />
      )}
    </div>
  )
}
