import streamlit as st
import requests

BACKEND = "http://localhost:8000"

st.set_page_config(
    page_title="KG-RAG QA System",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

*, *::before, *::after { font-family: 'Inter', sans-serif !important; }

/* App background */
.stApp { background: linear-gradient(135deg,#06060f 0%,#0a0a1a 60%,#080816 100%); }

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#0d0d20 0%,#100d1f 100%);
    border-right: 1px solid #1e1b4b;
}

/* Metric cards */
[data-testid="metric-container"] {
    background: rgba(124,58,237,0.08);
    border: 1px solid rgba(124,58,237,0.25);
    border-radius: 12px;
    padding: 14px 18px;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg,#7c3aed,#06b6d4);
    color: #fff;
    border: none;
    border-radius: 10px;
    font-weight: 600;
    letter-spacing: 0.03em;
    transition: all .25s ease;
}
.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 24px rgba(124,58,237,0.45);
    filter: brightness(1.1);
}

/* Input fields */
.stTextInput > div > div > input,
.stTextArea textarea {
    background: rgba(255,255,255,0.04) !important;
    border: 1px solid rgba(124,58,237,0.3) !important;
    border-radius: 10px !important;
    color: #e2e8f0 !important;
}

/* File uploader */
[data-testid="stFileUploader"] {
    border: 2px dashed rgba(124,58,237,0.4);
    border-radius: 14px;
    padding: 8px;
    background: rgba(124,58,237,0.04);
}

/* Expanders */
details { border: 1px solid rgba(124,58,237,0.2) !important; border-radius: 10px !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0a0a1a; }
::-webkit-scrollbar-thumb { background: #7c3aed; border-radius: 3px; }

/* Success / error alerts */
.stAlert { border-radius: 10px !important; }

div[data-testid="stStatusWidget"] { visibility: hidden; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='text-align:center;padding:20px 0 10px'>
        <div style='font-size:2.8rem;'>🧠</div>
        <h2 style='background:linear-gradient(135deg,#7c3aed,#06b6d4);
                   -webkit-background-clip:text;-webkit-text-fill-color:transparent;
                   margin:4px 0;font-size:1.25rem;font-weight:800;letter-spacing:-.01em'>
            KG-RAG QA System
        </h2>
        <p style='color:#64748b;font-size:.75rem;margin:0'>
            Knowledge Graph + Vector RAG
        </p>
    </div>
    <hr style='border-color:#1e1b4b;margin:10px 0 20px'>
    """, unsafe_allow_html=True)

    # ── System status
    st.markdown("#### 🖥️ System Status")
    try:
        resp = requests.get(f"{BACKEND}/api/health", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            neo4j   = data.get("neo4j", {})
            chroma  = data.get("chromadb", {})

            col1, col2 = st.columns(2)
            col1.metric("Neo4j",    "🟢 ON" if neo4j.get("connected") else "🔴 OFF")
            col2.metric("ChromaDB", "🟢 ON" if chroma.get("connected") else "🔴 OFF")

            st.markdown(f"""
            <div style='background:rgba(124,58,237,.08);border:1px solid rgba(124,58,237,.2);
                        border-radius:10px;padding:12px;margin-top:10px;font-size:.82rem;color:#94a3b8'>
                📊 &nbsp;<b style='color:#c4b5fd'>{neo4j.get('nodes',0)}</b> nodes &nbsp;|&nbsp;
                <b style='color:#c4b5fd'>{neo4j.get('relationships',0)}</b> relationships<br>
                🗂️ &nbsp;<b style='color:#22d3ee'>{chroma.get('total_chunks',0)}</b> document chunks
            </div>
            """, unsafe_allow_html=True)
        else:
            st.error("Backend not reachable")
    except Exception:
        st.warning("⚠️ Backend offline — start FastAPI first.")

    st.markdown("""
    <hr style='border-color:#1e1b4b;margin:20px 0 14px'>
    <p style='color:#475569;font-size:.72rem;text-align:center'>
        Navigate using the <b>pages</b> above ↑<br>
        Powered by Gemini · Neo4j · ChromaDB
    </p>
    """, unsafe_allow_html=True)


# ── Home page ─────────────────────────────────────────────────────────────────
st.markdown("""
<div style='text-align:center;padding:60px 20px 30px'>
    <div style='font-size:5rem;'>🧠</div>
    <h1 style='background:linear-gradient(135deg,#7c3aed 0%,#06b6d4 100%);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent;
               font-size:3rem;font-weight:800;margin:10px 0'>
        Knowledge Graph RAG QA
    </h1>
    <p style='color:#94a3b8;font-size:1.15rem;max-width:600px;margin:0 auto'>
        Ask questions powered by a hybrid retrieval pipeline combining
        <span style='color:#c4b5fd;font-weight:600'>Neo4j Knowledge Graph</span>
        and
        <span style='color:#22d3ee;font-weight:600'>ChromaDB Vector Search</span>,
        answered by <span style='color:#a78bfa;font-weight:600'>Google Gemini</span>.
    </p>
</div>
""", unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)
with col1:
    st.markdown("""
    <div style='background:rgba(124,58,237,.1);border:1px solid rgba(124,58,237,.3);
                border-radius:16px;padding:24px;text-align:center;height:200px;
                display:flex;flex-direction:column;justify-content:center'>
        <div style='font-size:2.5rem'>💬</div>
        <h3 style='color:#c4b5fd;margin:8px 0 4px'>Chat</h3>
        <p style='color:#64748b;font-size:.85rem;margin:0'>
            Ask questions and get AI answers backed by your documents and knowledge graph
        </p>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown("""
    <div style='background:rgba(6,182,212,.08);border:1px solid rgba(6,182,212,.25);
                border-radius:16px;padding:24px;text-align:center;height:200px;
                display:flex;flex-direction:column;justify-content:center'>
        <div style='font-size:2.5rem'>📤</div>
        <h3 style='color:#22d3ee;margin:8px 0 4px'>Ingest</h3>
        <p style='color:#64748b;font-size:.85rem;margin:0'>
            Upload PDF, DOCX, or TXT documents to enrich the knowledge base
        </p>
    </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown("""
    <div style='background:rgba(16,185,129,.08);border:1px solid rgba(16,185,129,.25);
                border-radius:16px;padding:24px;text-align:center;height:200px;
                display:flex;flex-direction:column;justify-content:center'>
        <div style='font-size:2.5rem'>🕸️</div>
        <h3 style='color:#34d399;margin:8px 0 4px'>Graph Explorer</h3>
        <p style='color:#64748b;font-size:.85rem;margin:0'>
            Visualize the knowledge graph — entities and their relationships
        </p>
    </div>
    """, unsafe_allow_html=True)

st.markdown("""
<p style='text-align:center;color:#334155;font-size:.8rem;margin-top:50px'>
    Use the sidebar navigation to switch between pages
</p>
""", unsafe_allow_html=True)
