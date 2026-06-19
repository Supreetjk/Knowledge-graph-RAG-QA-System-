import streamlit as st
import streamlit.components.v1 as components
import requests
from pyvis.network import Network
import tempfile, os

BACKEND = "http://localhost:8000"

st.set_page_config(page_title="Graph — KG-RAG", page_icon="🕸️", layout="wide")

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
.stButton>button:hover{transform:translateY(-2px);box-shadow:0 6px 24px rgba(124,58,237,.45)}
.stat-box{
    background:rgba(124,58,237,.1);
    border:1px solid rgba(124,58,237,.25);
    border-radius:12px;padding:16px;text-align:center;
}
::-webkit-scrollbar{width:5px}
::-webkit-scrollbar-thumb{background:#7c3aed;border-radius:3px}
</style>
""", unsafe_allow_html=True)

# ── Node colour map ───────────────────────────────────────────────────────────
TYPE_COLORS = {
    "PERSON":       "#c4b5fd",
    "ORGANIZATION": "#22d3ee",
    "LOCATION":     "#34d399",
    "CONCEPT":      "#fbbf24",
    "EVENT":        "#f87171",
    "PRODUCT":      "#fb923c",
    "OTHER":        "#94a3b8",
}

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown("""
<div style='padding:10px 0 20px'>
    <h1 style='background:linear-gradient(135deg,#34d399,#06b6d4);
               -webkit-background-clip:text;-webkit-text-fill-color:transparent;
               font-size:2rem;font-weight:800;margin:0'>🕸️ Graph Explorer</h1>
    <p style='color:#64748b;font-size:.88rem;margin:4px 0 0'>
        Interactive knowledge graph — click nodes to explore relationships
    </p>
</div>
""", unsafe_allow_html=True)

# ── Sidebar controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🎛️ Graph Controls")
    limit = st.slider("Max nodes", 20, 300, 100, step=10)

    st.markdown("---")
    st.markdown("### 🎨 Node Legend")
    for label, color in TYPE_COLORS.items():
        st.markdown(
            f"<span style='display:inline-block;width:12px;height:12px;"
            f"border-radius:50%;background:{color};margin-right:8px'></span>"
            f"<span style='color:#cbd5e1;font-size:.82rem'>{label}</span>",
            unsafe_allow_html=True,
        )

    st.markdown("---")
    refresh = st.button("🔄 Refresh Graph", use_container_width=True)

# ── Fetch graph data ──────────────────────────────────────────────────────────
@st.cache_data(ttl=30, show_spinner=False)
def fetch_graph(node_limit: int):
    try:
        r = requests.get(f"{BACKEND}/api/graph", params={"limit": node_limit}, timeout=15)
        if r.status_code == 200:
            return r.json()
    except Exception:
        pass
    return None

if refresh:
    st.cache_data.clear()

data = fetch_graph(limit)

if not data:
    st.warning("⚠️ Could not fetch graph data. Make sure the backend and Neo4j are running.")
    st.stop()

nodes = data.get("nodes", [])
edges = data.get("edges", [])

# ── Stats row ─────────────────────────────────────────────────────────────────
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown(f"""
    <div class='stat-box'>
        <div style='font-size:1.8rem;font-weight:800;color:#c4b5fd'>{data['total_nodes']}</div>
        <div style='color:#94a3b8;font-size:.8rem'>Total Nodes</div>
    </div>""", unsafe_allow_html=True)
with c2:
    st.markdown(f"""
    <div class='stat-box'>
        <div style='font-size:1.8rem;font-weight:800;color:#22d3ee'>{data['total_edges']}</div>
        <div style='color:#94a3b8;font-size:.8rem'>Total Edges</div>
    </div>""", unsafe_allow_html=True)
with c3:
    type_counts = {}
    for n in nodes:
        t = n.get("type", "OTHER")
        type_counts[t] = type_counts.get(t, 0) + 1
    st.markdown(f"""
    <div class='stat-box'>
        <div style='font-size:1.8rem;font-weight:800;color:#34d399'>{len(type_counts)}</div>
        <div style='color:#94a3b8;font-size:.8rem'>Entity Types</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

# ── Build pyvis graph ─────────────────────────────────────────────────────────
if not nodes:
    st.info("📭 No nodes in the graph yet. Ingest some documents first!")
else:
    net = Network(
        height="580px",
        width="100%",
        bgcolor="#0a0a1a",
        font_color="#e2e8f0",
        directed=True,
    )
    net.barnes_hut(gravity=-8000, central_gravity=0.3, spring_length=120)

    node_ids = {n["id"] for n in nodes}

    for node in nodes:
        color = TYPE_COLORS.get(node.get("type", "OTHER"), "#94a3b8")
        net.add_node(
            node["id"],
            label=node["label"],
            title=f"Type: {node.get('type','OTHER')}",
            color={"background": color, "border": "#fff", "highlight": {"background": "#7c3aed", "border": "#fff"}},
            size=18,
            font={"size": 12, "color": "#e2e8f0"},
        )

    for edge in edges:
        if edge["source"] in node_ids and edge["target"] in node_ids:
            net.add_edge(
                edge["source"],
                edge["target"],
                title=edge.get("type", ""),
                label=edge.get("type", ""),
                color={"color": "rgba(124,58,237,0.5)", "highlight": "#7c3aed"},
                arrows="to",
                font={"size": 9, "color": "#64748b"},
            )

    # Save to temp HTML and embed
    with tempfile.NamedTemporaryFile(delete=False, suffix=".html", mode="w", encoding="utf-8") as f:
        net.save_graph(f.name)
        tmp_path = f.name

    with open(tmp_path, "r", encoding="utf-8") as f:
        html_content = f.read()

    os.unlink(tmp_path)

    st.markdown("""
    <div style='border:1px solid rgba(124,58,237,.25);border-radius:16px;overflow:hidden'>
    """, unsafe_allow_html=True)
    components.html(html_content, height=590, scrolling=False)
    st.markdown("</div>", unsafe_allow_html=True)

    # ── Node type breakdown ───────────────────────────────────────────────────
    if type_counts:
        st.markdown("---")
        st.markdown("### 📊 Entity Breakdown")
        cols = st.columns(min(len(type_counts), 4))
        for i, (t, count) in enumerate(sorted(type_counts.items(), key=lambda x: -x[1])):
            with cols[i % len(cols)]:
                color = TYPE_COLORS.get(t, "#94a3b8")
                st.markdown(f"""
                <div style='background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.08);
                            border-radius:10px;padding:12px;text-align:center;margin:4px 0'>
                    <div style='font-size:1.3rem;font-weight:700;color:{color}'>{count}</div>
                    <div style='color:#64748b;font-size:.75rem'>{t}</div>
                </div>""", unsafe_allow_html=True)
