"""
streamlit_app.py
─────────────────────────────────────────────────────────────────────────────
Supply Chain Control Tower — Conversational AI Interface
Powered by IBM watsonx.ai · Meta LLaMA 3 70B

Run:  streamlit run streamlit_app.py
─────────────────────────────────────────────────────────────────────────────
"""

import time
from datetime import datetime

import pandas as pd
import streamlit as st

from db_manager import execute_query, get_dashboard_stats
from pipeline import run_pipeline

# ─── Page Config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="SCCT | AI Control Tower",
    page_icon="🔭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Fonts ── */
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;600;700&family=Inter:wght@300;400;500;600&display=swap');

/* ── Root palette ── */
:root {
    --bg-0:      #060d1f;
    --bg-1:      #0b1628;
    --bg-2:      #0f1f35;
    --bg-3:      #162840;
    --radar:     #00ff9d;
    --radar-dim: #00cc7a;
    --amber:     #ffb347;
    --red:       #ff4455;
    --blue:      #4db8ff;
    --muted:     #4a6f9c;
    --text:      #e8f4ff;
    --text-2:    #8fb8d8;
    --border:    #1e3a5f;
}

/* ── Base overrides ── */
.stApp                          { background: var(--bg-0) !important; }
.stSidebar                      { background: var(--bg-1) !important; border-right: 1px solid var(--border); }
.stTabs [data-baseweb="tab-list"]{ background: var(--bg-1); border-radius: 8px; padding: 4px; }
.stTabs [data-baseweb="tab"]     { color: var(--text-2); font-family: 'JetBrains Mono', monospace; font-size: 0.82rem; }
.stTabs [aria-selected="true"]   { color: var(--radar) !important; border-bottom: 2px solid var(--radar) !important; }
.stTextInput > div > div         { background: var(--bg-2) !important; border: 1px solid var(--border) !important;
                                   color: var(--text) !important; font-family: 'Inter', sans-serif; border-radius: 8px; }
.stButton > button               { background: transparent; border: 1px solid var(--radar); color: var(--radar);
                                   font-family: 'JetBrains Mono', monospace; font-size: 0.78rem;
                                   border-radius: 6px; padding: 4px 14px; transition: all .2s; }
.stButton > button:hover         { background: var(--radar); color: var(--bg-0); }
div[data-testid="stExpander"]    { background: var(--bg-2); border: 1px solid var(--border); border-radius: 8px; }
.stDataFrame                     { background: var(--bg-2); }

/* ── Header ── */
.scct-header { 
    display: flex; align-items: center; gap: 16px;
    border-bottom: 1px solid var(--border); padding-bottom: 16px; margin-bottom: 20px;
}
.scct-logo   { font-size: 2.2rem; }
.scct-title  { 
    font-family: 'JetBrains Mono', monospace; font-size: 1.3rem; font-weight: 700;
    color: var(--radar); letter-spacing: 0.06em;
}
.scct-sub    {
    font-family: 'Inter', sans-serif; font-size: 0.78rem;
    color: var(--text-2); margin-top: 2px;
}
.live-dot    {
    display: inline-block; width: 8px; height: 8px;
    background: var(--radar); border-radius: 50%;
    box-shadow: 0 0 6px var(--radar);
    animation: pulse 1.8s ease-in-out infinite;
    margin-right: 6px;
}
@keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:.4;transform:scale(0.85)} }

/* ── Metric cards ── */
.metric-card {
    background: var(--bg-2); border: 1px solid var(--border); border-radius: 10px;
    padding: 12px 16px; margin-bottom: 10px;
}
.metric-label { font-family: 'JetBrains Mono', monospace; font-size: 0.68rem; color: var(--muted); text-transform: uppercase; letter-spacing:.08em; }
.metric-value { font-family: 'JetBrains Mono', monospace; font-size: 1.6rem; font-weight: 700; color: var(--text); margin-top: 2px; }
.metric-value.danger  { color: var(--red); }
.metric-value.warning { color: var(--amber); }
.metric-value.ok      { color: var(--radar); }

/* ── Chat bubbles ── */
.msg-user {
    display: flex; justify-content: flex-end; margin: 12px 0;
}
.msg-user .bubble {
    background: var(--bg-3); border: 1px solid var(--border);
    border-radius: 16px 16px 4px 16px;
    padding: 12px 16px; max-width: 72%;
    font-family: 'Inter', sans-serif; font-size: 0.9rem; color: var(--text);
    line-height: 1.55;
}
.msg-ai {
    display: flex; gap: 12px; margin: 12px 0; align-items: flex-start;
}
.ai-avatar {
    width: 32px; height: 32px; border-radius: 50%;
    background: linear-gradient(135deg, #00ff9d22, #4db8ff22);
    border: 1px solid var(--radar); display:flex; align-items:center; justify-content:center;
    font-size: 0.9rem; flex-shrink: 0;
}
.msg-ai .bubble {
    background: var(--bg-2); border: 1px solid var(--border);
    border-radius: 4px 16px 16px 16px;
    padding: 14px 18px; flex: 1;
    font-family: 'Inter', sans-serif; font-size: 0.88rem; color: var(--text);
    line-height: 1.65;
}
.msg-meta { font-family: 'JetBrains Mono', monospace; font-size: 0.66rem; color: var(--muted); margin-top: 6px; }

/* ── Mode badge ── */
.mode-badge {
    display: inline-block; font-size: 0.64rem; font-family: 'JetBrains Mono', monospace;
    padding: 2px 8px; border-radius: 4px; margin-left: 8px; vertical-align: middle;
}
.mode-full         { background: #00ff9d22; color: var(--radar); border: 1px solid var(--radar-dim); }
.mode-consultation { background: #ffb34722; color: var(--amber); border: 1px solid var(--amber); }
.mode-error        { background: #ff445522; color: var(--red);   border: 1px solid var(--red); }

/* ── Quick query buttons ── */
.quick-section { 
    font-family: 'JetBrains Mono', monospace; font-size: 0.68rem;
    color: var(--muted); text-transform: uppercase; letter-spacing:.08em;
    margin: 16px 0 8px;
}

/* ── Alert list ── */
.alert-item {
    background: var(--bg-2); border-left: 3px solid var(--red);
    border-radius: 0 8px 8px 0; padding: 8px 12px; margin-bottom: 6px;
    font-family: 'Inter', sans-serif; font-size: 0.78rem; color: var(--text-2);
}
.alert-item.warning { border-left-color: var(--amber); }
.alert-item b { color: var(--text); }

/* ── Separator ── */
.scct-sep { border: none; border-top: 1px solid var(--border); margin: 16px 0; }
</style>
""", unsafe_allow_html=True)


# ─── Session State Defaults ───────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []

if "pending_query" not in st.session_state:
    st.session_state.pending_query = ""


# ─── Helpers ──────────────────────────────────────────────────────────────────

def timestamp_now() -> str:
    return datetime.now().strftime("%H:%M:%S")


def render_dataframe(df: pd.DataFrame, highlight_col: str = None,
                     low_thresh: float = None, high_thresh: float = None):
    """Renders a styled DataFrame with optional row highlighting."""
    if df.empty:
        st.caption("No data returned.")
        return

    def _row_color(row):
        styles = [""] * len(row)
        if highlight_col and highlight_col in row.index:
            val = row[highlight_col]
            if low_thresh is not None and val < low_thresh:
                return ["background-color: #ff445511; color: #ff8888"] * len(row)
            elif high_thresh is not None and val > high_thresh:
                return ["background-color: #ffb34711; color: #ffd080"] * len(row)
        return styles

    if highlight_col:
        styled = df.style.apply(_row_color, axis=1)
        st.dataframe(styled, use_container_width=True, hide_index=True)
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)


# ─── Sidebar ──────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("""
    <div class="scct-header" style="padding-bottom:12px; margin-bottom:14px;">
        <span class="scct-logo">🔭</span>
        <div>
            <div class="scct-title" style="font-size:1.05rem;">SCCT</div>
            <div class="scct-sub">Control Tower</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Live metrics
    try:
        stats = get_dashboard_stats()
        st.markdown('<div class="quick-section">📡 Live Metrics</div>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            critical_class = "danger" if stats["critical_stock"] > 0 else "ok"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Critical Stock</div>
                <div class="metric-value {critical_class}">{stats['critical_stock']}</div>
            </div>""", unsafe_allow_html=True)

        with col2:
            delay_class = "warning" if stats["delayed_shipments"] > 0 else "ok"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">Delayed</div>
                <div class="metric-value {delay_class}">{stats['delayed_shipments']}</div>
            </div>""", unsafe_allow_html=True)

        col3, col4 = st.columns(2)
        with col3:
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">SKUs</div>
                <div class="metric-value ok">{stats['total_skus']}</div>
            </div>""", unsafe_allow_html=True)

        with col4:
            risk_class = "danger" if stats["high_risk_suppliers"] >= 3 else "warning"
            st.markdown(f"""
            <div class="metric-card">
                <div class="metric-label">High-Risk Sup.</div>
                <div class="metric-value {risk_class}">{stats['high_risk_suppliers']}</div>
            </div>""", unsafe_allow_html=True)

    except Exception as e:
        st.warning(f"Could not load metrics: {e}")

    st.markdown('<hr class="scct-sep">', unsafe_allow_html=True)

    # Quick query shortcuts
    st.markdown('<div class="quick-section">⚡ Quick Queries</div>', unsafe_allow_html=True)

    QUICK_QUERIES = [
        "Which items are below safety stock in Kolkata?",
        "Show all delayed shipments and their reasons",
        "List suppliers with risk score above 60",
        "What is the battery pack supply risk and how to resolve it?",
        "Which warehouses have the most critical stockouts?",
        "Show shipments arriving in the next 3 days",
        "What are the highest unit cost items below safety stock?",
        "Analyze the overall supply chain risk and recommend actions",
    ]

    for q in QUICK_QUERIES:
        label = q[:40] + "…" if len(q) > 40 else q
        if st.button(label, key=f"quick_{hash(q)}", use_container_width=True):
            st.session_state.pending_query = q

    st.markdown('<hr class="scct-sep">', unsafe_allow_html=True)

    # Clear chat
    if st.button("🗑  Clear Chat", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    st.markdown(
        '<div style="font-family:JetBrains Mono,monospace;font-size:0.63rem;'
        'color:#4a6f9c;margin-top:12px;text-align:center;">'
        'IBM watsonx.ai · LLaMA 3 70B<br>EU-DE Region · SQLite Mock DB</div>',
        unsafe_allow_html=True
    )


# ─── Main Area ────────────────────────────────────────────────────────────────

# Header
st.markdown("""
<div class="scct-header">
    <span class="scct-logo" style="font-size:2.4rem;">🔭</span>
    <div>
        <div class="scct-title">SUPPLY CHAIN CONTROL TOWER</div>
        <div class="scct-sub">
            <span class="live-dot"></span>
            AI Assistant · IBM watsonx.ai · Meta LLaMA 3 70B Instruct
        </div>
    </div>
</div>
""", unsafe_allow_html=True)

# Tabs
tab_chat, tab_inventory, tab_shipments, tab_suppliers, tab_alerts = st.tabs([
    "💬  Chat", "📦  Inventory", "🚢  Shipments", "🏭  Supplier Risk", "🚨  Alerts"
])


# ─── Tab: Chat ────────────────────────────────────────────────────────────────
with tab_chat:

    # Message history
    chat_container = st.container()
    with chat_container:
        if not st.session_state.messages:
            st.markdown("""
            <div style="text-align:center; padding: 40px 0; color: #4a6f9c;
                        font-family: JetBrains Mono, monospace; font-size: 0.82rem;">
                <div style="font-size:2rem; margin-bottom:12px;">🔭</div>
                <div>Control Tower is online.</div>
                <div style="margin-top:4px; font-size:0.72rem;">
                    Ask about inventory, shipments, or supplier risk.
                </div>
            </div>
            """, unsafe_allow_html=True)

        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(f"""
                <div class="msg-user">
                    <div>
                        <div class="bubble">{msg["content"]}</div>
                        <div class="msg-meta" style="text-align:right;">{msg.get("time","")}</div>
                    </div>
                </div>""", unsafe_allow_html=True)

            else:
                mode     = msg.get("mode", "full")
                mode_cls = {"full": "mode-full", "consultation": "mode-consultation"}.get(mode, "mode-error")
                mode_lbl = {"full": "DB + AI", "consultation": "AI Advisory"}.get(mode, "Error")

                st.markdown(f"""
                <div class="msg-ai">
                    <div class="ai-avatar">🤖</div>
                    <div>
                        <div class="bubble">{msg["content"]}
                        </div>
                        <div class="msg-meta">
                            {msg.get("time","")} · {msg.get("elapsed","")}&nbsp;
                            <span class="mode-badge {mode_cls}">{mode_lbl}</span>
                        </div>
                    </div>
                </div>""", unsafe_allow_html=True)

                # Expandable SQL query
                if msg.get("sql_query") and not msg["sql_query"].startswith("["):
                    with st.expander("🔍 Generated SQL Query", expanded=False):
                        st.code(msg["sql_query"], language="sql")

                # Expandable data table
                if msg.get("data_table") is not None:
                    label = f"📊 Data Results · {msg.get('data_summary', '')}"
                    with st.expander(label, expanded=False):
                        if msg["data_table"]:
                            df = pd.DataFrame(msg["data_table"])
                            render_dataframe(df)
                        else:
                            st.caption("Query returned 0 records.")

                # Error notice
                if msg.get("error"):
                    st.warning(f"⚠️ Note: {msg['error']}", icon="⚠️")

    # Input row
    st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
    col_input, col_send = st.columns([5, 1])

    with col_input:
        default_val = st.session_state.pop("pending_query", "") or ""
        user_input = st.text_input(
            label="Query",
            value=default_val,
            placeholder="e.g.  Which items are below safety stock in Kolkata?",
            label_visibility="collapsed",
            key="chat_input",
        )

    with col_send:
        send_clicked = st.button("SEND →", use_container_width=True, type="primary")

    # ── Process query ──────────────────────────────────────────────────────────
    should_send = send_clicked or (user_input and user_input.endswith("\n"))
    query_to_run = user_input.strip()

    if should_send and query_to_run:
        ts = timestamp_now()

        # Add user message
        st.session_state.messages.append({
            "role":    "user",
            "content": query_to_run,
            "time":    ts,
        })

        # Run pipeline with spinner
        with st.spinner("Querying database and generating analysis…"):
            result = run_pipeline(query_to_run)

        # Add AI response
        st.session_state.messages.append({
            "role":         "ai",
            "content":      result["response"],
            "sql_query":    result.get("sql_query"),
            "data_table":   result.get("data_table"),
            "data_summary": result.get("data_summary"),
            "error":        result.get("error"),
            "mode":         result.get("mode", "full"),
            "time":         timestamp_now(),
            "elapsed":      f"{result.get('elapsed_sec', 0):.1f}s",
        })

        st.rerun()


# ─── Tab: Inventory ───────────────────────────────────────────────────────────
with tab_inventory:
    st.markdown("#### 📦 Inventory Status")
    st.caption("Red rows = below safety stock · Orange rows = within 20% of threshold")

    try:
        df_inv = execute_query(
            "SELECT sku_id, product_name, warehouse_loc, "
            "stock_on_hand, safety_stock, unit_cost_usd "
            "FROM inventory_status ORDER BY warehouse_loc, product_name"
        )

        # Add a derived column for status
        def _stock_status(row):
            if row["stock_on_hand"] < row["safety_stock"]:
                return "🔴 CRITICAL"
            elif row["stock_on_hand"] < row["safety_stock"] * 1.2:
                return "🟡 LOW"
            elif row["stock_on_hand"] > row["safety_stock"] * 8:
                return "🔵 OVERSTOCK"
            return "🟢 OK"

        df_inv["status"] = df_inv.apply(_stock_status, axis=1)

        # Warehouse filter
        warehouses = ["All"] + sorted(df_inv["warehouse_loc"].unique().tolist())
        wh = st.selectbox("Filter by Warehouse", warehouses, key="wh_filter")
        if wh != "All":
            df_inv = df_inv[df_inv["warehouse_loc"] == wh]

        render_dataframe(
            df_inv.rename(columns={
                "sku_id": "SKU", "product_name": "Product", "warehouse_loc": "Warehouse",
                "stock_on_hand": "On Hand", "safety_stock": "Safety Stock",
                "unit_cost_usd": "Unit Cost (USD)", "status": "Status"
            }),
            highlight_col="On Hand",
        )

        # Summary stats
        col_a, col_b, col_c = st.columns(3)
        with col_a:
            n_critical = int((df_inv["stock_on_hand"] < df_inv["safety_stock"]).sum())
            st.metric("Critical SKUs", n_critical, delta=f"{n_critical} need reorder", delta_color="inverse")
        with col_b:
            total_val = (df_inv["stock_on_hand"] * df_inv["unit_cost_usd"]).sum()
            st.metric("Total Inventory Value", f"${total_val:,.0f}")
        with col_c:
            n_overstock = int((df_inv["stock_on_hand"] > df_inv["safety_stock"] * 8).sum())
            st.metric("Overstocked SKUs", n_overstock)

    except Exception as e:
        st.error(f"Error loading inventory: {e}")


# ─── Tab: Shipments ───────────────────────────────────────────────────────────
with tab_shipments:
    st.markdown("#### 🚢 Active Shipments")
    st.caption("Live transit and delay tracking across all carriers")

    try:
        df_sh = execute_query(
            "SELECT shipment_id, origin, destination, carrier, status, eta, "
            "COALESCE(delay_reason, '—') AS delay_reason "
            "FROM shipments "
            "ORDER BY CASE status WHEN 'Delayed' THEN 1 WHEN 'Processing' THEN 2 "
            "WHEN 'In Transit' THEN 3 ELSE 4 END, eta"
        )

        # Status filter
        statuses = ["All"] + sorted(df_sh["status"].unique().tolist())
        st_filter = st.selectbox("Filter by Status", statuses, key="status_filter")
        if st_filter != "All":
            df_sh = df_sh[df_sh["status"] == st_filter]

        # Status emoji
        STATUS_ICONS = {"Delayed": "🔴", "In Transit": "🟡", "Processing": "🔵", "Delivered": "🟢"}
        df_sh["status"] = df_sh["status"].apply(lambda s: f"{STATUS_ICONS.get(s, '⚪')} {s}")

        render_dataframe(df_sh.rename(columns={
            "shipment_id": "Shipment ID", "origin": "Origin", "destination": "Destination",
            "carrier": "Carrier", "status": "Status", "eta": "ETA", "delay_reason": "Delay Reason"
        }))

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            n_delayed = len(execute_query("SELECT shipment_id FROM shipments WHERE status = 'Delayed'"))
            st.metric("Delayed", n_delayed, delta_color="inverse", delta=f"of {len(df_sh)} total")
        with col_b:
            n_transit = len(execute_query("SELECT shipment_id FROM shipments WHERE status = 'In Transit'"))
            st.metric("In Transit", n_transit)
        with col_c:
            n_processing = len(execute_query("SELECT shipment_id FROM shipments WHERE status = 'Processing'"))
            st.metric("Processing", n_processing)

    except Exception as e:
        st.error(f"Error loading shipments: {e}")


# ─── Tab: Supplier Risk ───────────────────────────────────────────────────────
with tab_suppliers:
    st.markdown("#### 🏭 Supplier Risk Assessment")
    st.caption("Risk score 0–100 · Higher = riskier · Threshold: 60 = High Risk, 75 = Critical")

    try:
        df_sup = execute_query(
            "SELECT supplier_id, supplier_name, risk_score, lead_time_days, status "
            "FROM supplier_risk ORDER BY risk_score DESC"
        )

        # Risk tier
        def _risk_tier(score):
            if score >= 75: return "🔴 Critical"
            if score >= 60: return "🟠 High"
            if score >= 40: return "🟡 Moderate"
            return "🟢 Low"

        df_sup["risk_tier"] = df_sup["risk_score"].apply(_risk_tier)

        render_dataframe(
            df_sup.rename(columns={
                "supplier_id": "Supplier ID", "supplier_name": "Name",
                "risk_score": "Risk Score", "lead_time_days": "Lead Time (days)",
                "status": "Status", "risk_tier": "Risk Tier"
            }),
            highlight_col="Risk Score",
            high_thresh=60
        )

        col_a, col_b, col_c = st.columns(3)
        with col_a:
            n_critical = int((df_sup["risk_score"] >= 75).sum())
            st.metric("Critical Risk", n_critical, delta_color="inverse")
        with col_b:
            avg_lead = round(df_sup["lead_time_days"].mean(), 1)
            st.metric("Avg Lead Time", f"{avg_lead} days")
        with col_c:
            avg_risk = round(df_sup["risk_score"].mean(), 1)
            st.metric("Portfolio Risk Score", avg_risk)

    except Exception as e:
        st.error(f"Error loading suppliers: {e}")


# ─── Tab: Alerts ──────────────────────────────────────────────────────────────
with tab_alerts:
    st.markdown("#### 🚨 Active Alerts")
    st.caption("Consolidated critical events requiring immediate attention")

    try:
        # Low stock
        st.markdown("##### 📦 Inventory Below Safety Stock")
        df_low = execute_query(
            "SELECT sku_id, product_name, warehouse_loc, stock_on_hand, safety_stock, "
            "(safety_stock - stock_on_hand) AS shortfall_units "
            "FROM inventory_status WHERE stock_on_hand < safety_stock ORDER BY shortfall_units DESC"
        )
        if df_low.empty:
            st.success("No inventory alerts. All SKUs above safety threshold.")
        else:
            for _, row in df_low.iterrows():
                st.markdown(f"""
                <div class="alert-item">
                    <b>{row['product_name']}</b> · {row['sku_id']} · {row['warehouse_loc']}<br>
                    On Hand: {row['stock_on_hand']} | Safety Stock: {row['safety_stock']} |
                    <span style="color:#ff4455">Shortfall: {row['shortfall_units']} units</span>
                </div>""", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # Delayed shipments
        st.markdown("##### 🚢 Delayed Shipments")
        df_del = execute_query(
            "SELECT shipment_id, origin, destination, carrier, eta, delay_reason "
            "FROM shipments WHERE status = 'Delayed' ORDER BY eta"
        )
        if df_del.empty:
            st.success("No shipment delays detected.")
        else:
            for _, row in df_del.iterrows():
                st.markdown(f"""
                <div class="alert-item warning">
                    <b>{row['shipment_id']}</b> · {row['origin']} → {row['destination']} · {row['carrier']}<br>
                    ETA: {row['eta']} |
                    <span style="color:#ffb347">Reason: {row['delay_reason'] or 'Unknown'}</span>
                </div>""", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        # High risk suppliers
        st.markdown("##### 🏭 High-Risk Suppliers")
        df_risk = execute_query(
            "SELECT supplier_id, supplier_name, risk_score, lead_time_days, status "
            "FROM supplier_risk WHERE risk_score > 60 ORDER BY risk_score DESC"
        )
        if df_risk.empty:
            st.success("No high-risk supplier alerts.")
        else:
            for _, row in df_risk.iterrows():
                tier_color = "#ff4455" if row['risk_score'] >= 75 else "#ffb347"
                st.markdown(f"""
                <div class="alert-item {''}">
                    <b>{row['supplier_name']}</b> · {row['supplier_id']} · {row['status']}<br>
                    <span style="color:{tier_color}">Risk Score: {row['risk_score']}</span> |
                    Lead Time: {row['lead_time_days']} days
                </div>""", unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Error loading alerts: {e}")
