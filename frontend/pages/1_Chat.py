import streamlit as st
import requests
import time

BACKEND = "http://localhost:8000"

st.set_page_config(page_title="Chat — KG-RAG", page_icon="💬", layout="wide")

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
*, *::before, *::after { font-family:'Inter',sans-serif !important; }
.stApp { background:linear-gradient(135deg,#06060f 0%,#0a0a1a 60%,#080816 100%); }
[data-testid="stSidebar"] {
    background:linear-gradient(180deg,#0d0d20 0%,#100d1f 100%);
    border-right:1px solid #1e1b4b;
}
.stButton > button {
    background:linear-gradient(135deg,#7c3aed,#06b6d4);
    color:#fff;border:none;border-radius:10px;font-weight:600;
    transition:all .25s ease;
}
.stButton > button:hover {
    transform:translateY(-2px);
    box-shadow:0 6px 24px rgba(124,58,237,.45);
}

/* Chat bubbles */
.user-bubble {
    background:linear-gradient(135deg,#7c3aed,#5b21b6);
    color:#fff;border-radius:18px 18px 4px 18px;
    padding:14px 18px;margin:8px 0 8px 60px;
    box-shadow:0 4px 20px rgba(124,58,237,.3);
    font-size:.9rem;line-height:1.6;
}
.ai-bubble {
    background:rgba(255,255,255,.04);
    border:1px solid rgba(124,58,237,.2);
    color:#e2e8f0;border-radius:18px 18px 18px 4px;
    padding:16px 20px;margin:8px 60px 8px 0;
    box-shadow:0 4px 20px rgba(0,0,0,.3);
    font-size:.9rem;line-height:1.8;
}
.role-label {
    font-size:.72rem;font-weight:600;letter-spacing:.06em;
    text-transform:uppercase;margin-bottom:4px;
}
.source-badge {
    display:inline-block;background:rgba(6,182,212,.15);
    border:1px solid rgba(6,182,212,.3);color:#22d3ee;
    border-radius:20px;padding:2px 10px;
    font-size:.72rem;margin:2px 3px;
}
.typing-dot {
    display:inline-block;width:8px;height:8px;border-radius:50%;
    background:#7c3aed;margin:0 2px;
    animation:bounce .8s infinite;
}
.typing-dot:nth-child(2){animation-delay:.15s}
.typing-dot:nth-child(3){animation-delay:.3s}
@keyframes bounce{0%,80%,100%{transform:translateY(0)}40%{transform:translateY(-8px)}}

.stTextInput > div > div > input {
    background:rgba(255,255,255,.04) !important;
    border:1px solid rgba(124,58,237,.3) !important;
    border-radius:12px !important;color:#e2e8f0 !important;
}
::-webkit-scrollbar{width:5px}
::-webkit-scrollbar-thumb{background:#7c3aed;border-radius:3px}
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Retrieval Settings")
    use_graph  = st.toggle("🕸️ Use Knowledge Graph", value=True)
    use_vector = st.toggle("🗂️ Use Vector Search",   value=True)

    st.markdown("---")
    if st.button("🗑️ Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown("---")
    st.markdown("""
    <p style='color:#475569;font-size:.75rem'>
        <b>Graph mode</b> — extracts entities from your question and traverses Neo4j<br><br>
        <b>Vector mode</b> — semantic similarity search across ingested document chunks
    </p>
    """, unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='padding:10px 0 20px'>
    <h1 style='background:linear-gradient(135deg,#7c3aed,#06b6d4);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent;
               font-size:2rem;font-weight:800;margin:0'>💬 Chat</h1>
    <p style='color:#64748b;font-size:.88rem;margin:4px 0 0'>
        Ask anything — powered by Knowledge Graph + Vector RAG
    </p>
</div>
""", unsafe_allow_html=True)

# ── Chat history ──────────────────────────────────────────────────────────────
chat_container = st.container()
with chat_container:
    if not st.session_state.messages:
        st.markdown("""
        <div style='text-align:center;padding:60px 20px;'>
            <div style='font-size:3.5rem;'>💬</div>
            <h3 style='color:#475569;margin:12px 0 6px;font-weight:500'>Start a conversation</h3>
            <p style='color:#334155;font-size:.85rem'>
                Ingest documents first, then ask questions about them.
            </p>
        </div>
        """, unsafe_allow_html=True)

    for msg in st.session_state.messages:
        if msg["role"] == "user":
            st.markdown(f"""
            <div class='role-label' style='color:#a78bfa;text-align:right'>You</div>
            <div class='user-bubble'>{msg['content']}</div>
            """, unsafe_allow_html=True)
        else:
            sources_html = ""
            if msg.get("sources"):
                badges = "".join(f"<span class='source-badge'>{s}</span>" for s in msg["sources"])
                sources_html = f"<div style='margin-top:10px'>{badges}</div>"

            ctx_html = ""
            if msg.get("graph_context"):
                ctx_html += f"""
                <details style='margin-top:8px;font-size:.78rem;'>
                    <summary style='color:#64748b;cursor:pointer'>🕸️ Graph context</summary>
                    <pre style='color:#94a3b8;white-space:pre-wrap;margin-top:6px'>{msg['graph_context']}</pre>
                </details>"""
            if msg.get("vector_context"):
                ctx_html += f"""
                <details style='margin-top:4px;font-size:.78rem'>
                    <summary style='color:#64748b;cursor:pointer'>🗂️ Document context (snippet)</summary>
                    <pre style='color:#94a3b8;white-space:pre-wrap;margin-top:6px'>{msg['vector_context']}</pre>
                </details>"""

            st.markdown(f"""
            <div class='role-label' style='color:#22d3ee'>🧠 Assistant</div>
            <div class='ai-bubble'>
                {msg['content']}
                {sources_html}
                {ctx_html}
            </div>
            """, unsafe_allow_html=True)

# ── Input ─────────────────────────────────────────────────────────────────────
st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
with st.form("chat_form", clear_on_submit=True):
    col1, col2 = st.columns([9, 1])
    with col1:
        question = st.text_input(
            "question",
            placeholder="Ask a question about your documents…",
            label_visibility="collapsed",
        )
    with col2:
        submitted = st.form_submit_button("Send ➤", use_container_width=True)

if submitted and question.strip():
    st.session_state.messages.append({"role": "user", "content": question})

    with st.spinner(""):
        st.markdown("""
        <div style='padding:14px'>
            <span class='typing-dot'></span>
            <span class='typing-dot'></span>
            <span class='typing-dot'></span>
            <span style='color:#64748b;font-size:.8rem;margin-left:8px'>Thinking…</span>
        </div>
        """, unsafe_allow_html=True)
        try:
            resp = requests.post(
                f"{BACKEND}/api/query",
                json={
                    "question": question,
                    "use_graph": use_graph,
                    "use_vector": use_vector,
                },
                timeout=60,
            )
            if resp.status_code == 200:
                data = resp.json()
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": data["answer"],
                    "sources": data.get("sources", []),
                    "graph_context":  data.get("graph_context", ""),
                    "vector_context": data.get("vector_context", ""),
                })
            else:
                detail = resp.json().get("detail", resp.text)
                st.session_state.messages.append({
                    "role": "assistant",
                    "content": f"❌ Error from backend: {detail}",
                })
        except requests.exceptions.ConnectionError:
            st.session_state.messages.append({
                "role": "assistant",
                "content": "❌ Cannot reach the backend. Make sure FastAPI is running on port 8000.",
            })
        except Exception as e:
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"❌ Unexpected error: {e}",
            })

    st.rerun()
