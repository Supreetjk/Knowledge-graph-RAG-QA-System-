import streamlit as st
import requests

BACKEND = "http://localhost:8000"

st.set_page_config(page_title="Ingest — KG-RAG", page_icon="📤", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
*,*::before,*::after{font-family:'Inter',sans-serif !important}
.stApp{background:linear-gradient(135deg,#06060f 0%,#0a0a1a 60%,#080816 100%)}
[data-testid="stSidebar"]{
    background:linear-gradient(180deg,#0d0d20 0%,#100d1f 100%);
    border-right:1px solid #1e1b4b;
}
.stButton>button{
    background:linear-gradient(135deg,#7c3aed,#06b6d4);
    color:#fff;border:none;border-radius:10px;font-weight:600;
    transition:all .25s ease;
}
.stButton>button:hover{
    transform:translateY(-2px);
    box-shadow:0 6px 24px rgba(124,58,237,.45);
}
.stTextArea textarea{
    background:rgba(255,255,255,.04) !important;
    border:1px solid rgba(124,58,237,.3) !important;
    border-radius:10px !important;color:#e2e8f0 !important;
}
[data-testid="stFileUploader"]{
    border:2px dashed rgba(124,58,237,.4);
    border-radius:14px;padding:10px;
    background:rgba(124,58,237,.04);
}
.stat-card{
    background:rgba(124,58,237,.1);
    border:1px solid rgba(124,58,237,.25);
    border-radius:14px;padding:20px;text-align:center;
}
::-webkit-scrollbar{width:5px}
::-webkit-scrollbar-thumb{background:#7c3aed;border-radius:3px}
</style>
""", unsafe_allow_html=True)

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='padding:10px 0 24px'>
    <h1 style='background:linear-gradient(135deg,#06b6d4,#7c3aed);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent;
               font-size:2rem;font-weight:800;margin:0'>📤 Document Ingestion</h1>
    <p style='color:#64748b;font-size:.88rem;margin:4px 0 0'>
        Upload documents to build your Knowledge Graph and Vector Search index
    </p>
</div>
""", unsafe_allow_html=True)

# ── Tabs: file vs text ────────────────────────────────────────────────────────
tab_file, tab_text = st.tabs(["📁 Upload File", "✏️ Paste Text"])

with tab_file:
    uploaded = st.file_uploader(
        "Drop your document here",
        type=["pdf", "docx", "txt"],
        help="Supports PDF, DOCX, and plain-text files",
    )

    if uploaded:
        st.markdown(f"""
        <div style='background:rgba(6,182,212,.08);border:1px solid rgba(6,182,212,.25);
                    border-radius:12px;padding:14px 18px;margin:12px 0;font-size:.85rem'>
            📄 &nbsp;<b style='color:#22d3ee'>{uploaded.name}</b>
            &nbsp;|&nbsp; {uploaded.size:,} bytes
        </div>
        """, unsafe_allow_html=True)

        if st.button("🚀 Ingest File", key="ingest_file", use_container_width=True):
            with st.spinner("Processing document… this may take a minute"):
                try:
                    resp = requests.post(
                        f"{BACKEND}/api/ingest",
                        files={"file": (uploaded.name, uploaded.getvalue(), uploaded.type)},
                        timeout=300,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success(data["message"])
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"""
                            <div class='stat-card'>
                                <div style='font-size:2rem;font-weight:800;color:#c4b5fd'>
                                    {data['chunks_processed']}
                                </div>
                                <div style='color:#94a3b8;font-size:.82rem;margin-top:4px'>
                                    Chunks indexed
                                </div>
                            </div>""", unsafe_allow_html=True)
                        with col2:
                            st.markdown(f"""
                            <div class='stat-card'>
                                <div style='font-size:2rem;font-weight:800;color:#22d3ee'>
                                    {data['entities_extracted']}
                                </div>
                                <div style='color:#94a3b8;font-size:.82rem;margin-top:4px'>
                                    Entities extracted
                                </div>
                            </div>""", unsafe_allow_html=True)
                    else:
                        st.error(f"Error: {resp.json().get('detail', resp.text)}")
                except requests.exceptions.ConnectionError:
                    st.error("❌ Cannot reach the backend. Make sure FastAPI is running.")
                except Exception as e:
                    st.error(f"❌ {e}")

with tab_text:
    raw_text = st.text_area(
        "Paste your text here",
        height=250,
        placeholder="Paste any text content you want to add to the knowledge base…",
    )

    if st.button("🚀 Ingest Text", key="ingest_text", use_container_width=True):
        if raw_text.strip():
            with st.spinner("Processing text…"):
                try:
                    resp = requests.post(
                        f"{BACKEND}/api/ingest",
                        data={"text": raw_text},
                        timeout=300,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        st.success(data["message"])
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown(f"""
                            <div class='stat-card'>
                                <div style='font-size:2rem;font-weight:800;color:#c4b5fd'>
                                    {data['chunks_processed']}
                                </div>
                                <div style='color:#94a3b8;font-size:.82rem;margin-top:4px'>Chunks indexed</div>
                            </div>""", unsafe_allow_html=True)
                        with col2:
                            st.markdown(f"""
                            <div class='stat-card'>
                                <div style='font-size:2rem;font-weight:800;color:#22d3ee'>
                                    {data['entities_extracted']}
                                </div>
                                <div style='color:#94a3b8;font-size:.82rem;margin-top:4px'>Entities extracted</div>
                            </div>""", unsafe_allow_html=True)
                    else:
                        st.error(f"Error: {resp.json().get('detail', resp.text)}")
                except Exception as e:
                    st.error(f"❌ {e}")
        else:
            st.warning("Please paste some text first.")

# ── Tips ──────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown("""
<div style='background:rgba(6,182,212,.06);border:1px solid rgba(6,182,212,.15);
            border-radius:14px;padding:20px;margin-top:10px'>
    <h4 style='color:#22d3ee;margin:0 0 12px'>💡 Tips</h4>
    <ul style='color:#94a3b8;font-size:.85rem;margin:0;padding-left:18px;line-height:2'>
        <li>Ingest multiple documents to build a richer knowledge graph</li>
        <li>PDF and DOCX files are parsed automatically</li>
        <li>Entities are extracted every other chunk to conserve API quota</li>
        <li>After ingestion, head to <b style='color:#c4b5fd'>Chat</b> to ask questions</li>
        <li>Use <b style='color:#c4b5fd'>Graph Explorer</b> to visualize extracted knowledge</li>
    </ul>
</div>
""", unsafe_allow_html=True)
