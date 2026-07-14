import streamlit as st
import pandas as pd
import json
import os
import time
import plotly.graph_objects as go
import base64
import streamlit.components.v1 as components
import shutil
from datetime import datetime

# 1. Page Configuration
st.set_page_config(
    page_title="AI Smart Grid Command Center",
    page_icon="⚡",
    layout="wide"
)

# ==========================================
# 🔐 TOKEN-BASED AUTH GATE
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    query_params = st.query_params
    if "token" in query_params and query_params["token"] == "YXV0aGVudGljYXRlZA==":
        st.session_state.authenticated = True
        st.query_params.clear()
        st.rerun()
    else:
        st.title("🔐 Grid Command Center – Login Required")
        st.markdown("Please log in via the **AI Command Center Portal**.")
        st.markdown("---")
        st.markdown("**🔗 Go to:** [AI Command Center Login](http://localhost:5173)")
        st.markdown("---")
        st.caption("If you came from the login portal, click the link above and try again.")
        st.stop()

# ==========================================
# 🎨 THEME MANAGEMENT
# ==========================================
if "theme" not in st.session_state:
    st.session_state.theme = "dark"

# --- CACHE THE AUDIO FILE ---
@st.cache_data
def load_audio_base64():
    try:
        with open("fault_alarm.wav", "rb") as f:
            audio_data = f.read()
            return base64.b64encode(audio_data).decode('utf-8')
    except FileNotFoundError:
        return None

AUDIO_BASE64 = load_audio_base64()

# --- DATA HELPERS ---
def get_live_data():
    try:
        if os.path.exists('live_data/sensor_readings.json'):
            with open('live_data/sensor_readings.json', 'r') as f:
                return json.load(f)
    except Exception:
        return None
    return None

def get_ai_prediction():
    try:
        if os.path.exists('live_data/prediction.json'):
            with open('live_data/prediction.json', 'r') as f:
                return json.load(f)
    except Exception:
        return None
    return None

# --- STATE MANAGEMENT ---
if 'load_history' not in st.session_state:
    st.session_state.load_history = []
if 'pred_history' not in st.session_state:
    st.session_state.pred_history = []
if 'steps' not in st.session_state:
    st.session_state.steps = []
if 'logs' not in st.session_state:
    st.session_state.logs = []
if 'money_saved' not in st.session_state:
    st.session_state.money_saved = 0
if 'blackouts_prevented' not in st.session_state:
    st.session_state.blackouts_prevented = 0
if 'system_reset' not in st.session_state:
    st.session_state.system_reset = False
if 'last_step' not in st.session_state:
    st.session_state.last_step = None

# --- LOAD FULL LOG ---
if not st.session_state.logs and not st.session_state.system_reset:
    full_log_path = 'live_data/full_log.json'
    if os.path.exists(full_log_path):
        try:
            with open(full_log_path, 'r') as f:
                full_log = json.load(f)
            if full_log:
                st.session_state.logs = list(reversed(full_log))
                if full_log:
                    st.session_state.last_step = int(full_log[-1]['Step'])
        except Exception as e:
            st.warning(f"Could not load full log: {e}")

# --- FETCH DATA ---
data = get_live_data()
prediction = get_ai_prediction()

# --- RESET FUNCTION ---
def reset_system():
    st.session_state.load_history = []
    st.session_state.pred_history = []
    st.session_state.steps = []
    st.session_state.logs = []
    st.session_state.money_saved = 0
    st.session_state.blackouts_prevented = 0
    st.session_state.system_reset = True
    st.session_state.last_step = None
    if os.path.exists('live_data/full_log.json'):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_path = f'live_data/full_log_archive_{timestamp}.json'
        shutil.move('live_data/full_log.json', archive_path)
        st.toast("📦 Old logs archived", icon="📦")
    st.toast("🔄 System reset successfully!", icon="✅")
    time.sleep(0.5)
    st.rerun()

# Update history and logs if new data arrives
if data:
    current_step = data['step']
    if not st.session_state.steps or current_step != st.session_state.steps[-1]:
        if st.session_state.system_reset:
            st.session_state.load_history = []
            st.session_state.pred_history = []
            st.session_state.steps = []
            st.session_state.logs = []
            st.session_state.system_reset = False
            st.session_state.money_saved = 0
            st.session_state.blackouts_prevented = 0
        if st.session_state.last_step is not None and current_step <= st.session_state.last_step:
            pass
        else:
            st.session_state.steps.append(current_step)
            st.session_state.load_history.append(data['load_mw'])
            current_date = time.strftime("%Y-%m-%d")
            affected_buses = "None"
            if "bus_voltages" in data:
                affected = [str(i) for i, v in enumerate(data['bus_voltages']) if v < 0.95]
                if affected:
                    affected_buses = ", ".join(affected)
            log_entry = {
                "Date": current_date,
                "Time": data['timestamp'],
                "Step": str(current_step),
                "Load (MW)": data['load_mw'],
                "Affected Bus(es)": affected_buses,
                "Status": data['status']
            }
            st.session_state.logs.insert(0, log_entry) 
            if data['status'] == "Unstable":
                st.session_state.blackouts_prevented += 1
                st.session_state.money_saved += (data['load_mw'] * 500)
            if prediction:
                st.session_state.pred_history.append(prediction['predicted_load_mw'])
            else:
                st.session_state.pred_history.append(None)
            st.session_state.last_step = current_step

    if len(st.session_state.steps) > 50:
        st.session_state.steps.pop(0)
        st.session_state.load_history.pop(0)
        st.session_state.pred_history.pop(0)
    if len(st.session_state.logs) > 200:
        st.session_state.logs.pop()

# ==========================================
# 🎨 THEME CSS
# ==========================================
def get_theme_colors(theme):
    if theme == "dark":
        return {
            "bg": "#0e1117",
            "bg_secondary": "#1a1c22",
            "text": "#ffffff",
            "text_secondary": "#8b949e",
            "border": "rgba(255,255,255,0.06)",
            "border_hover": "rgba(255,255,255,0.15)",
            "card_bg": "rgba(255,255,255,0.03)",
            "metric_bg": "rgba(255,255,255,0.04)",
            "node_bg": "rgba(255,255,255,0.02)",
            "sidebar_bg": "rgba(255,255,255,0.02)",
            "graph_template": "plotly_dark",
            "graph_font_color": "#ffffff",
            "graph_grid_color": "rgba(255,255,255,0.05)",
            "input_bg": "#0e1117",
            "input_border": "rgba(255,255,255,0.1)",
            "input_text": "#ffffff",
            "input_placeholder": "#6b7280",
            "table_header": "#ffffff",
            "table_cell": "#e0e0e0",
            "unstable_bg": "rgba(231, 76, 60, 0.25)",
            "unstable_text": "#ff4b4b",
            "warning_bg": "rgba(241, 196, 15, 0.15)",
            "warning_text": "#f1c40f",
            "stable_text": "#8b949e",
        }
    else:  # light
        return {
            "bg": "#f0f2f6",
            "bg_secondary": "#ffffff",
            "text": "#1e293b",
            "text_secondary": "#475569",
            "border": "rgba(0,0,0,0.08)",
            "border_hover": "rgba(0,0,0,0.15)",
            "card_bg": "rgba(255,255,255,0.8)",
            "metric_bg": "rgba(255,255,255,0.9)",
            "node_bg": "rgba(255,255,255,0.6)",
            "sidebar_bg": "rgba(255,255,255,0.7)",
            "graph_template": "plotly_white",
            "graph_font_color": "#1e293b",
            "graph_grid_color": "rgba(0,0,0,0.08)",
            "input_bg": "#f8fafc",
            "input_border": "rgba(0,0,0,0.1)",
            "input_text": "#1e293b",
            "input_placeholder": "#64748b",
            "table_header": "#1e293b",
            "table_cell": "#1e293b",
            "unstable_bg": "rgba(220, 38, 38, 0.15)",
            "unstable_text": "#b91c1c",
            "warning_bg": "rgba(180, 83, 9, 0.12)",
            "warning_text": "#b45309",
            "stable_text": "#475569",
        }

theme_colors = get_theme_colors(st.session_state.theme)

# ==========================================
# 💪 MAIN CSS (your existing styles)
# ==========================================
st.markdown(f"""
<style>
    /* Global */
    .main {{
        background-color: {theme_colors["bg"]} !important;
    }}
    .block-container {{
        padding-top: 0rem !important;
        padding-bottom: 0.5rem;
    }}
    .stApp {{
        background-color: {theme_colors["bg"]};
    }}
    
    /* Headers */
    h1, h2, h3, .stSubheader {{
        color: {theme_colors["text"]} !important;
    }}
    .stMarkdown p {{
        color: {theme_colors["text"]} !important;
    }}
    .stCaption, caption {{
        color: {theme_colors["text_secondary"]} !important;
    }}
    
    /* Title */
    .main-title {{
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(135deg, #60a5fa, #a78bfa);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        display: inline-block;
        letter-spacing: -0.5px;
        margin: 0;
    }}
    
    /* Header Card */
    .header-card {{
        background: {theme_colors["card_bg"]};
        border: 1px solid {theme_colors["border"]};
        border-radius: 16px;
        padding: 0.8rem 1.5rem;
        margin-top: 80px;
        margin-bottom: 1rem;
        box-shadow: 0 4px 20px rgba(0,0,0,0.15);
        display: flex;
        align-items: center;
        justify-content: space-between;
        transition: all 0.2s;
    }}
    
    /* Metric Cards */
    .metric-card {{
        background: {theme_colors["metric_bg"]};
        border: 1px solid {theme_colors["border"]};
        border-radius: 12px;
        padding: 0.6rem 0.8rem;
        text-align: center;
        transition: all 0.2s;
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }}
    .metric-card:hover {{
        border-color: rgba(96, 165, 250, 0.4);
        box-shadow: 0 0 20px rgba(96, 165, 250, 0.15);
    }}
    .metric-icon {{ font-size: 1.6rem; }}
    .metric-value {{ 
        font-size: 1.6rem; 
        font-weight: 700; 
        color: {theme_colors["text"]}; 
    }}
    .metric-label {{ 
        font-size: 0.7rem; 
        color: {theme_colors["text_secondary"]}; 
        text-transform: uppercase; 
        letter-spacing: 0.5px; 
        margin-top: 2px; 
    }}
    
    /* Status Card */
    .status-card {{
        padding: 16px;
        border-radius: 12px;
        margin-bottom: 12px;
        text-align: center;
        transition: 0.3s;
        background: {theme_colors["card_bg"]};
        border: 1px solid {theme_colors["border"]};
        box-shadow: 0 4px 20px rgba(0,0,0,0.1);
    }}
    .status-card h2 {{
        color: {theme_colors["text"]} !important;
    }}
    @keyframes pulse {{
        0% {{ box-shadow: 0 0 0 0 rgba(231, 76, 60, 0.7); }}
        70% {{ box-shadow: 0 0 0 20px rgba(231, 76, 60, 0); }}
        100% {{ box-shadow: 0 0 0 0 rgba(231, 76, 60, 0); }}
    }}
    .critical-pulse {{
        animation: pulse 1.5s infinite;
        border: 2px solid #e74c3c !important;
        background-color: rgba(231, 76, 60, 0.15) !important;
    }}
    
    /* Buttons */
    .stButton > button {{
        background: linear-gradient(135deg, #3b82f6, #8b5cf6) !important;
        color: white !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.6rem 1.2rem !important;
        font-weight: 700 !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(59, 130, 246, 0.3) !important;
        width: 100% !important;
        letter-spacing: 0.5px;
    }}
    .stButton > button:hover {{
        transform: scale(1.02);
        box-shadow: 0 6px 25px rgba(59, 130, 246, 0.5) !important;
        background: linear-gradient(135deg, #2563eb, #7c3aed) !important;
    }}
    
    /* Reset button */
    .reset-button > button {{
        background: linear-gradient(135deg, #ef4444, #dc2626) !important;
        box-shadow: 0 4px 15px rgba(239, 68, 68, 0.3) !important;
    }}
    .reset-button > button:hover {{
        box-shadow: 0 6px 25px rgba(239, 68, 68, 0.5) !important;
        background: linear-gradient(135deg, #dc2626, #b91c1c) !important;
    }}

    /* =========================================================== */
    /* 🌟 PURPLE GLOW CONTAINERS (Sidebar Grouping)                */
    /* =========================================================== */
    [data-testid="stVerticalBlockBorderWrapper"] {{
        border: 1px solid rgba(139, 92, 246, 0.4) !important;
        box-shadow: 0 0 15px rgba(139, 92, 246, 0.15) !important;
        border-radius: 14px !important;
        background: {theme_colors["sidebar_bg"]} !important;
        padding: 1.2rem !important;
        transition: all 0.3s ease-in-out;
        margin-bottom: 1.2rem !important;
    }}
    [data-testid="stVerticalBlockBorderWrapper"]:hover {{
        border: 1px solid rgba(139, 92, 246, 0.8) !important;
        box-shadow: 0 0 25px rgba(139, 92, 246, 0.35) !important;
    }}
    /* Style the raw HTML H3 headers inside these containers */
    [data-testid="stVerticalBlockBorderWrapper"] h3 {{
        color: {theme_colors["text"]};
        font-size: 1.15rem;
        font-weight: 700;
        margin-top: 0;
        margin-bottom: 1rem;
        border-bottom: 1px solid rgba(139, 92, 246, 0.3);
        padding-bottom: 0.6rem;
    }}
    
    /* Node cards */
    .node-card {{
        border-radius: 10px;
        padding: 8px 4px;
        text-align: center;
        margin-bottom: 6px;
        display: flex;
        flex-direction: column;
        justify-content: center;
        min-height: 80px;
        background: {theme_colors["node_bg"]};
        border: 1px solid {theme_colors["border"]};
        transition: all 0.2s;
    }}
    .node-card:hover {{
        background: rgba(255,255,255,0.06);
    }}
    
    /* Inputs */
    .stTextInput input, .stSelectbox select, .stNumberInput input {{
        background-color: {theme_colors["input_bg"]} !important;
        color: {theme_colors["input_text"]} !important;
        border-color: {theme_colors["input_border"]} !important;
    }}
    .stTextInput input:focus, .stSelectbox select:focus {{
        border-color: #8b5cf6 !important;
        box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.2) !important;
    }}
    
    /* Text Coloring Fixes */
    .stTextInput label, .stSelectbox label, .stSlider label, .stCheckbox label {{
        color: {theme_colors["text"]} !important;
    }}
    .streamlit-expanderHeader, [data-testid="stExpander"] .streamlit-expanderHeader {{
        color: {theme_colors["text"]} !important;
        background: {theme_colors["card_bg"]} !important;
    }}
    .streamlit-expanderContent {{
        color: {theme_colors["text"]} !important;
        background: {theme_colors["card_bg"]} !important;
    }}
    .stCheckbox label .stMarkdown p {{
        color: {theme_colors["text"]} !important;
    }}
    
    /* Dividers & Dataframe */
    hr {{
        border: 0;
        height: 1px;
        background: linear-gradient(90deg, transparent, {theme_colors["border"]}, transparent);
        margin: 0.8rem 0;
    }}
    .stDataFrame {{ border-radius: 10px; overflow: hidden; }}
    .stDataFrame table {{ background: {theme_colors["card_bg"]} !important; }}
    .stDataFrame thead th {{ color: {theme_colors["table_header"]} !important; background: {theme_colors["metric_bg"]} !important; }}
    .stDataFrame tbody td {{ color: {theme_colors["table_cell"]} !important; background: {theme_colors["card_bg"]} !important; }}
</style>
""", unsafe_allow_html=True)

# ============================================================
# 🚀 FINAL FORCE – fix both "Live Auto-Refresh" and "⚙️ Advanced Configuration"
# ============================================================
st.markdown(f"""
<style>
    /* =========================================================== */
    /* 🔥 LIVE AUTO-REFRESH (Checkbox label) – force colour        */
    /* =========================================================== */
    .stCheckbox label,
    .stCheckbox label *,
    .stCheckbox label p,
    .stCheckbox label span,
    .stCheckbox label div,
    .stCheckbox label .stMarkdown,
    .stCheckbox label .stMarkdown p,
    div.stCheckbox label,
    div.stCheckbox label *,
    div.stCheckbox label p,
    div.stCheckbox label span,
    div.stCheckbox label div,
    [data-testid="stCheckbox"] label,
    [data-testid="stCheckbox"] label *,
    [data-testid="stCheckbox"] label p,
    [data-testid="stCheckbox"] label span,
    [data-testid="stCheckbox"] label div {{
        color: {theme_colors["text"]} !important;
    }}

    /* =========================================================== */
    /* ⚙️ ADVANCED CONFIGURATION (Expander header) – force colour  */
    /* =========================================================== */
    .streamlit-expanderHeader,
    .streamlit-expanderHeader *,
    .streamlit-expanderHeader p,
    .streamlit-expanderHeader span,
    .streamlit-expanderHeader div,
    div.streamlit-expanderHeader,
    div.streamlit-expanderHeader *,
    div.streamlit-expanderHeader p,
    div.streamlit-expanderHeader span,
    div.streamlit-expanderHeader div,
    [data-testid="stExpander"] .streamlit-expanderHeader,
    [data-testid="stExpander"] .streamlit-expanderHeader *,
    [data-testid="stExpander"] .streamlit-expanderHeader p,
    [data-testid="stExpander"] .streamlit-expanderHeader span,
    [data-testid="stExpander"] .streamlit-expanderHeader div {{
        color: {theme_colors["text"]} !important;
    }}

    /* Also force when expanded (if the header changes) */
    [data-testid="stExpander"] .streamlit-expanderHeader,
    [data-testid="stExpander"] .streamlit-expanderHeader * {{
        color: {theme_colors["text"]} !important;
    }}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 📊 HEADER CARD
# ==========================================
st.markdown('<div class="header-card">', unsafe_allow_html=True)
col_title, col_toggle = st.columns([4, 1])
with col_title:
    st.markdown("""
    <div style="display: flex; align-items: center; gap: 12px;">
        <span style="font-size: 2rem;">⚡</span>
        <span class="main-title">AI-Powered Grid Blackout Prevention</span>
    </div>
    """, unsafe_allow_html=True)
with col_toggle:
    icon = "🌙" if st.session_state.theme == "dark" else "☀️"
    if st.button(icon, key="theme_toggle", help="Toggle dark/light theme", use_container_width=True):
        st.session_state.theme = "light" if st.session_state.theme == "dark" else "dark"
        st.rerun()
st.markdown('</div>', unsafe_allow_html=True)

# ==========================================
# 📊 TOP ROW: EXECUTIVE METRICS
# ==========================================
col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">⚡</div>
        <div class="metric-value">{data['status'] if data else 'Offline'}</div>
        <div class="metric-label">Grid Status</div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">📊</div>
        <div class="metric-value">{f"{data['load_mw']:,.2f} MW" if data else '0 MW'}</div>
        <div class="metric-label">Current Demand</div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">🛡️</div>
        <div class="metric-value">{st.session_state.blackouts_prevented}</div>
        <div class="metric-label">Collapses Prevented</div>
    </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-icon">💰</div>
        <div class="metric-value">${st.session_state.money_saved:,.0f}</div>
        <div class="metric-label">Economic Loss Avoided</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<hr>", unsafe_allow_html=True)

# ==========================================
# 🖥️ MAIN LAYOUT
# ==========================================
col_main, col_side = st.columns([3, 1], gap="medium")

with col_main:
    st.subheader("📈 Real-Time Load & Prediction Trend")
    if st.session_state.steps:
        y_min = 30000
        y_max = 42000
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=st.session_state.steps,
            y=st.session_state.load_history,
            name='Actual Load',
            line=dict(color='#00d1ff', width=4),
            marker=dict(size=5, color='#00d1ff'),
            fill='tozeroy',
            fillcolor='rgba(0, 209, 255, 0.15)'
        ))
        fig.add_trace(go.Scatter(
            x=st.session_state.steps,
            y=st.session_state.pred_history,
            name='AI Forecast',
            line=dict(color='#ff4b4b', width=3, dash='dot'),
            marker=dict(size=5, color='#ff4b4b')
        ))
        fig.add_hline(y=38000, line_dash="dash", line_color="red", annotation_text="Max Grid Capacity (38,000 MW)")

        font_color = theme_colors["graph_font_color"]
        grid_color = theme_colors["graph_grid_color"]

        fig.update_layout(
            template=theme_colors["graph_template"],
            xaxis_title="Simulation Step",
            yaxis_title="Load Demand (MW)",
            font=dict(color=font_color),
            xaxis=dict(
                title_font=dict(color=font_color),
                tickfont=dict(color=font_color),
                gridcolor=grid_color,
                zeroline=False
            ),
            yaxis=dict(
                title_font=dict(color=font_color),
                tickfont=dict(color=font_color),
                range=[y_min, y_max],
                tickformat=",.0f",
                gridcolor=grid_color,
                zeroline=False
            ),
            margin=dict(l=0, r=0, t=40, b=0),
            height=450,
            legend=dict(
                orientation="h",
                yanchor="bottom",
                y=1.02,
                xanchor="left",
                x=0,
                font=dict(size=12, color=font_color)
            ),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
        )
        st.plotly_chart(fig, use_container_width=True, key="main_chart")
    else:
        st.info("Gathering data points to build trend graph...")

    st.markdown("<hr>", unsafe_allow_html=True)

    # --- TELEMETRY MAP ---
    st.subheader("📡 14-Bus Node Telemetry")
    bus_info = {
        0: {"type": "Slack", "zone": "69 kV"},
        1: {"type": "PV (Gen)", "zone": "69 kV"},
        2: {"type": "PV (Gen)", "zone": "69 kV"},
        3: {"type": "PQ (Load)", "zone": "69 kV"},
        4: {"type": "PQ (Load)", "zone": "69 kV"},
        5: {"type": "PV (Gen)", "zone": "13.8 kV"},
        6: {"type": "PQ (Load)", "zone": "13.8 kV"},
        7: {"type": "PV (Gen)", "zone": "18 kV"},
        8: {"type": "PQ (Load)", "zone": "13.8 kV"},
        9: {"type": "PQ (Load)", "zone": "13.8 kV"},
        10: {"type": "PQ (Load)", "zone": "13.8 kV"},
        11: {"type": "PQ (Load)", "zone": "13.8 kV"},
        12: {"type": "PQ (Load)", "zone": "13.8 kV"},
        13: {"type": "PQ (Load)", "zone": "13.8 kV"}
    }
    if data and "bus_voltages" in data:
        bus_cols = st.columns(7)
        for i, volt in enumerate(data['bus_voltages']):
            col_idx = i % 7
            if volt >= 0.95:
                bg_color, text_color = "rgba(46, 204, 113, 0.15)", "#2ecc71"
            elif volt >= 0.90:
                bg_color, text_color = "rgba(241, 196, 15, 0.15)", "#f1c40f"
            else:
                bg_color, text_color = "rgba(231, 76, 60, 0.15)", "#e74c3c"
            info = bus_info.get(i, {"type": "Unknown", "zone": "Unknown"})
            with bus_cols[col_idx]:
                st.markdown(f"""
                <div class="node-card" style="background-color: {bg_color}; border: 1px solid {text_color};">
                    <span style="color: {text_color}; font-size: 1em; font-weight: 800;">BUS {i}</span>
                    <span style="color: {theme_colors['text_secondary']}; font-size: 0.65em; margin-top: 2px;">{info['type']}</span>
                    <span style="color: {theme_colors['text_secondary']}; font-size: 0.6em; margin-bottom: 3px;">{info['zone']}</span>
                    <span style="color: {theme_colors['text']}; font-size: 1em; font-family: monospace;">{volt:.3f} p.u.</span>
                </div>
                """, unsafe_allow_html=True)
        # Legend
        legend_text_color = theme_colors["text"]
        st.markdown(f"""
        <div style="display: flex; justify-content: center; gap: 30px; margin-top: 8px; padding: 8px; border-radius: 8px; background: {theme_colors['card_bg']}; border: 1px solid {theme_colors['border']};">
            <div style="color: {legend_text_color}; font-size: 0.8em; display: flex; align-items: center; gap: 6px;">
                <div style="width: 10px; height: 10px; border-radius: 50%; background: #2ecc71; box-shadow: 0 0 6px #2ecc71;"></div>
                <span><b>Stable</b> ≥ 0.95</span>
            </div>
            <div style="color: {legend_text_color}; font-size: 0.8em; display: flex; align-items: center; gap: 6px;">
                <div style="width: 10px; height: 10px; border-radius: 50%; background: #f1c40f; box-shadow: 0 0 6px #f1c40f;"></div>
                <span><b>Warning</b> 0.90–0.949</span>
            </div>
            <div style="color: {legend_text_color}; font-size: 0.8em; display: flex; align-items: center; gap: 6px;">
                <div style="width: 10px; height: 10px; border-radius: 50%; background: #e74c3c; box-shadow: 0 0 6px #e74c3c;"></div>
                <span><b>Unstable</b> &lt; 0.90</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.caption("Waiting for telemetry stream...")

# ==========================================
# 📋 SIDEBAR (WITH NEW PURPLE GLOW CONTAINERS)
# ==========================================
with col_side:
    
    # --- BOX 1: Controls ---
    with st.container(border=True):
        st.markdown("<h3>⏱️ Controls</h3>", unsafe_allow_html=True)
        auto_refresh = st.toggle("🟢 Live Auto-Refresh", value=True, help="Disable to freeze the dashboard")

    # --- BOX 2: Manual Override ---
    with st.container(border=True):
        st.markdown("<h3>🎛️ Manual Override</h3>", unsafe_allow_html=True)
        with st.expander("⚙️ Advanced Configuration", expanded=False):
            bus_options = ["ALL"] + [str(i) for i in range(14)]
            selected_bus = st.selectbox("🎯 Target Bus:", bus_options, help="Select a bus or ALL")
            load_multiplier = st.slider("🔋 Load Multiplier:", min_value=0.5, max_value=2.0, value=1.0, step=0.1)
        
        inject_label = f"⚡ INJECT STRIKE ({selected_bus})" if selected_bus != "ALL" else "⚡ INJECT GLOBAL STRIKE"
        if st.button(inject_label, type="primary", use_container_width=True, key="inject_btn"):
            os.makedirs('live_data', exist_ok=True)
            with open('live_data/control.json', 'w') as f:
                json.dump({
                    "inject_fault": True, 
                    "target_bus": selected_bus, 
                    "manual_load": load_multiplier
                }, f)
            st.toast("⚡ Strike Initiated!", icon="🚨")

    # --- BOX 3: System Reset ---
    with st.container(border=True):
        st.markdown("<h3>🔄 System Reset</h3>", unsafe_allow_html=True)
        st.markdown('<div class="reset-button">', unsafe_allow_html=True)
        if st.button("🗑️ RESET & START FRESH", type="primary", use_container_width=True):
            reset_system()
        st.markdown('</div>', unsafe_allow_html=True)
        st.caption("⚠️ Archives logs and starts fresh.")

    # --- BOX 4: System Health ---
    with st.container(border=True):
        st.markdown("<h3>🔔 System Health</h3>", unsafe_allow_html=True)
        warning_slot = st.empty()
        status_slot = st.empty()
        audio_slot = st.empty()

        if prediction and prediction['predicted_load_mw'] > 38000 and data and data['status'] == "Unstable":
            warning_slot.error("🚨 AI WARNING: Predicted load approaching critical capacity!")
        else:
            warning_slot.empty()

        if data:
            css_class = "critical-pulse" if data['status'] == "Unstable" else ""
            bg_color = "#2ecc71" if data['status'] == "Stable" else ("#f1c40f" if data['status'] == "Warning" else "#e74c3c")
            status_slot.markdown(f"""
                <div class="status-card {css_class}" style="background-color: {bg_color}22; border: 2px solid {bg_color};">
                    <h2 style="color: {bg_color}; margin:0; font-size: 1.5rem;">{data['status'].upper()}</h2>
                    <p style="margin:0; font-size: 0.85em; color: {theme_colors['text_secondary']};">Avg Voltage: {data['voltage_pu']:.4f} p.u.</p>
                </div>
            """, unsafe_allow_html=True)

        play_alarm = bool(data and data['status'] == "Unstable" and AUDIO_BASE64 is not None)
        alarm_html = f"""
        <script>
            (function() {{
                var alarm = window._alarmAudio;
                if (!alarm) {{
                    alarm = new Audio('data:audio/wav;base64,{AUDIO_BASE64}');
                    alarm.loop = true;
                    window._alarmAudio = alarm;
                }}
                if ({str(play_alarm).lower()}) {{
                    alarm.play().catch(function(e) {{ console.log("Audio play error:", e); }});
                }} else {{
                    alarm.pause();
                    alarm.currentTime = 0;
                }}
            }})();
        </script>
        """
        if AUDIO_BASE64:
            with audio_slot:
                components.html(alarm_html, height=0)
        else:
            audio_slot.empty()

# ==========================================
# 📋 ACTIVITY LOG
# ==========================================
st.markdown("<hr>", unsafe_allow_html=True)
st.subheader("📋 Activity Log")

if st.session_state.logs:
    df_logs = pd.DataFrame(st.session_state.logs)
    search_query = st.text_input("🔍 Search Logs", placeholder="e.g., 'Unstable', 'Bus 4', '2026-07-09'").strip()
    if search_query:
        mask = df_logs.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)
        display_df = df_logs[mask]
    else:
        display_df = df_logs

    def highlight_status(row):
        if row['Status'] == 'Unstable':
            return [
                f'background-color: {theme_colors["unstable_bg"]}; color: {theme_colors["unstable_text"]}'
            ] * len(row)
        elif row['Status'] == 'Warning':
            return [
                f'background-color: {theme_colors["warning_bg"]}; color: {theme_colors["warning_text"]}'
            ] * len(row)
        else:
            return [f'color: {theme_colors["stable_text"]}'] * len(row)

    styled_df = display_df.style.apply(highlight_status, axis=1)
    styled_df.set_table_styles([
        {'selector': 'thead th', 'props': [('color', theme_colors['table_header']), ('background', theme_colors['metric_bg'])]},
        {'selector': 'tbody td', 'props': [('color', theme_colors['table_cell']), ('background', theme_colors['card_bg'])]},
        {'selector': 'table', 'props': [('background', theme_colors['card_bg'])]}
    ])

    st.dataframe(
        styled_df,
        use_container_width=True,
        height=250,
        hide_index=True
    )
else:
    st.caption("No logs available yet. Click 'RESET & START FRESH' to begin a new simulation.")

# --- AUTO-REFRESH ---
if auto_refresh:
    time.sleep(1)
    st.rerun()