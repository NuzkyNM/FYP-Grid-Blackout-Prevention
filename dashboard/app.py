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
# 🔐 TOKEN-BASED AUTH GATE (connects to React)
# ==========================================
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

# Check for token in URL parameters (only if not already authenticated)
if not st.session_state.authenticated:
    query_params = st.query_params
    
    # The token we expect is base64 of "authenticated" -> "YXV0aGVudGljYXRlZA=="
    if "token" in query_params and query_params["token"] == "YXV0aGVudGljYXRlZA==":
        st.session_state.authenticated = True
        # Clear the token from the URL so it doesn't stay visible
        st.query_params.clear()
        st.rerun()
    else:
        # Show a login screen with a link to the React portal
        st.title("🔐 Grid Command Center – Login Required")
        st.markdown("Please log in via the **AI Command Center Portal**.")
        st.markdown("---")
        st.markdown("**🔗 Go to:** [AI Command Center Login](http://localhost:5173)")
        st.markdown("---")
        st.caption("If you came from the login portal, click the link above and try again.")
        st.stop()   # Prevents the rest of the dashboard from loading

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

# Custom Premium Styling
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    [data-testid="stMetricValue"] { font-size: 24px; font-weight: bold; }
    .status-card {
        padding: 20px;
        border-radius: 12px;
        margin-bottom: 20px;
        text-align: center;
        transition: 0.3s;
    }
    @keyframes pulse {
        0% { box-shadow: 0 0 0 0 rgba(231, 76, 60, 0.7); }
        70% { box-shadow: 0 0 0 20px rgba(231, 76, 60, 0); }
        100% { box-shadow: 0 0 0 0 rgba(231, 76, 60, 0); }
    }
    .critical-pulse {
        animation: pulse 1.5s infinite;
        border: 2px solid #e74c3c !important;
        background-color: rgba(231, 76, 60, 0.2) !important;
    }
    .node-card {
        border-radius: 8px;
        padding: 10px;
        text-align: center;
        margin-bottom: 10px;
        font-weight: bold;
    }
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
    }
    .reset-button {
        background-color: #e74c3c !important;
        color: white !important;
        border: none !important;
        padding: 10px 20px !important;
        border-radius: 8px !important;
        font-weight: bold !important;
        width: 100% !important;
        transition: all 0.3s !important;
    }
    .reset-button:hover {
        background-color: #c0392b !important;
        transform: scale(1.02);
    }
    </style>
    """, unsafe_allow_html=True)

st.title("⚡ AI-Powered Grid Blackout Prevention")
st.markdown("---")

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

# --- LOAD FULL LOG FROM FILE ON INITIAL START ---
if not st.session_state.logs and not st.session_state.system_reset:
    full_log_path = 'live_data/full_log.json'
    if os.path.exists(full_log_path):
        try:
            with open(full_log_path, 'r') as f:
                full_log = json.load(f)
            # Only load if the log is from the current simulation (check timestamp)
            if full_log:
                st.session_state.logs = list(reversed(full_log))
                # Set last_step to the latest step in the log
                if full_log:
                    st.session_state.last_step = int(full_log[-1]['Step'])
        except Exception as e:
            st.warning(f"Could not load full log: {e}")

# --- FETCH DATA ---
data = get_live_data()
prediction = get_ai_prediction()

# --- RESET FUNCTION ---
def reset_system():
    # Clear all session state
    st.session_state.load_history = []
    st.session_state.pred_history = []
    st.session_state.steps = []
    st.session_state.logs = []
    st.session_state.money_saved = 0
    st.session_state.blackouts_prevented = 0
    st.session_state.system_reset = True
    st.session_state.last_step = None
    
    # Archive the old log file (optional)
    if os.path.exists('live_data/full_log.json'):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_path = f'live_data/full_log_archive_{timestamp}.json'
        shutil.move('live_data/full_log.json', archive_path)
        st.toast(f"📦 Old logs archived to {archive_path}", icon="📦")
    
    st.toast("🔄 System reset successfully! Starting fresh...", icon="✅")
    time.sleep(0.5)
    st.rerun()

# Update history and logs if new data arrives
if data:
    current_step = data['step']
    
    # Check if this is a new step (and not a duplicate)
    if not st.session_state.steps or current_step != st.session_state.steps[-1]:
        # If we had a reset and this is the first new data point
        if st.session_state.system_reset:
            # Clear any residual history
            st.session_state.load_history = []
            st.session_state.pred_history = []
            st.session_state.steps = []
            st.session_state.logs = []
            st.session_state.system_reset = False
            st.session_state.money_saved = 0
            st.session_state.blackouts_prevented = 0
        
        # If this step is less than or equal to the last saved step (duplicate from old log), skip
        if st.session_state.last_step is not None and current_step <= st.session_state.last_step:
            # This is old data, skip adding it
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
            
            # Update last_step
            st.session_state.last_step = current_step

    # Keep history sizes manageable
    if len(st.session_state.steps) > 50:
        st.session_state.steps.pop(0)
        st.session_state.load_history.pop(0)
        st.session_state.pred_history.pop(0)
    if len(st.session_state.logs) > 200:
        st.session_state.logs.pop()

# --- TOP ROW: EXECUTIVE METRICS ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Grid Status", data['status'] if data else "Offline")
col2.metric("Current Demand", f"{data['load_mw']} MW" if data else "0 MW")
col3.metric("Grid Collapses Prevented", f"{st.session_state.blackouts_prevented}")
col4.metric("Est. Economic Loss Avoided", f"${st.session_state.money_saved:,.0f}")

st.markdown("---")

# --- MAIN PAGE LAYOUT ---
col_main, col_side = st.columns([3, 1])

with col_main:
    st.subheader("📈 Real-Time Load & Prediction Trend")
    if st.session_state.steps:
        # Fixed y-axis range for big visible spikes
        y_min = 30000
        y_max = 42000

        fig = go.Figure()

        # Actual Load – thick line with markers
        fig.add_trace(go.Scatter(
            x=st.session_state.steps,
            y=st.session_state.load_history,
            name='Actual Load',
            line=dict(color='#00d1ff', width=4),
            marker=dict(size=5, color='#00d1ff'),
            fill='tozeroy',
            fillcolor='rgba(0, 209, 255, 0.15)'
        ))

        # AI Forecast – dashed line with markers
        fig.add_trace(go.Scatter(
            x=st.session_state.steps,
            y=st.session_state.pred_history,
            name='AI Forecast',
            line=dict(color='#ff4b4b', width=3, dash='dot'),
            marker=dict(size=5, color='#ff4b4b')
        ))

        # Red capacity line
        fig.add_hline(y=38000, line_dash="dash", line_color="red", annotation_text="Max Grid Capacity (38,000 MW)")

        # Clean layout
        fig.update_layout(
            template="plotly_dark",
            xaxis_title="Simulation Step",
            yaxis_title="Load Demand (MW)",
            yaxis=dict(
                range=[y_min, y_max],
                tickformat=",.0f",
                gridcolor='rgba(255,255,255,0.05)',
                zeroline=False
            ),
            xaxis=dict(
                gridcolor='rgba(255,255,255,0.05)',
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
                font=dict(size=12)
            ),
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
        )

        st.plotly_chart(fig, use_container_width=True, key="main_chart")
    else:
        st.info("Gathering data points to build trend graph...")

    # ==========================================
    # 🌟 14-BUS TELEMETRY MAP
    # ==========================================
    st.subheader("📡 14-Bus Node Telemetry")
    if data and "bus_voltages" in data:
        bus_cols = st.columns(7)
        for i, volt in enumerate(data['bus_voltages']):
            col_idx = i % 7
            if volt >= 0.95:
                bg_color, text_color = "rgba(46, 204, 113, 0.2)", "#2ecc71"
            elif volt >= 0.90:
                bg_color, text_color = "rgba(241, 196, 15, 0.2)", "#f1c40f"
            else:
                bg_color, text_color = "rgba(231, 76, 60, 0.2)", "#e74c3c"
                
            with bus_cols[col_idx]:
                st.markdown(f"""
                <div class="node-card" style="background-color: {bg_color}; border: 1px solid {text_color};">
                    <span style="color: {text_color}; font-size: 1.1em;">BUS {i}</span><br>
                    <span style="color: #ccc; font-size: 0.9em; font-family: monospace;">{volt:.3f}v</span>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.caption("Waiting for telemetry stream...")

with col_side:
    st.subheader("⏱️ Display Controls")
    auto_refresh = st.toggle("🟢 Live Auto-Refresh", value=True, help="Disable this to freeze the dashboard so you can view the graph in Fullscreen without interruptions!")
    st.markdown("---")

    # ==========================================
    # 🎛️ Manual Override (MOVED UP)
    # ==========================================
    st.subheader("🎛️ Manual Override")
    with st.expander("⚙️ Advanced Configuration", expanded=False):
        bus_options = ["ALL"] + [str(i) for i in range(14)]
        selected_bus = st.selectbox("🎯 Target Bus (Fault Inject):", bus_options, help="Select a specific bus to target, or 'ALL' for a global network drop.")
        load_multiplier = st.slider("🔋 Manual Load Multiplier:", min_value=0.5, max_value=2.0, value=1.0, step=0.1)
    
    button_label = f"⚡ INJECT STRIKE ({selected_bus})" if selected_bus != "ALL" else "⚡ INJECT GLOBAL STRIKE"
    if st.button(button_label, type="primary", use_container_width=True):
        os.makedirs('live_data', exist_ok=True)
        with open('live_data/control.json', 'w') as f:
            json.dump({
                "inject_fault": True, 
                "target_bus": selected_bus, 
                "manual_load": load_multiplier
            }, f)
        st.toast(f"⚡ Strike Initiated on {selected_bus}! Check telemetry...", icon="🚨")
        
    st.markdown("---")

    # ==========================================
    # 🔄 System Reset (MOVED DOWN)
    # ==========================================
    st.subheader("🔄 System Reset")
    if st.button("🗑️ RESET & START FRESH", type="primary", use_container_width=True, help="Clear all history and start from step 1"):
        reset_system()
    st.caption("⚠️ This will archive the current logs and start fresh.")

    st.markdown("---")

    st.subheader("🔔 System Health")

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
                <h2 style="color: {bg_color}; margin:0;">{data['status'].upper()}</h2>
                <p style="margin:0; font-size: 0.9em; color: #ccc;">Avg Voltage: {data['voltage_pu']:.4f} p.u.</p>
            </div>
        """, unsafe_allow_html=True)
        
    # ==========================================
    # 🔊 CONTINUOUS ALARM CONTROL (loop)
    # ==========================================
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
# 📝 ACTIVITY LOG TABLE
# ==========================================
st.markdown("---")
st.subheader("📋 Activity Log")

if st.session_state.logs:
    df_logs = pd.DataFrame(st.session_state.logs)
    
    search_query = st.text_input("🔍 Search Logs (Filter by Date, Time, Step, Affected Bus, Status, etc.)", placeholder="e.g., 'Unstable', 'Bus 4', '2026-07-09'").strip()
    
    if search_query:
        mask = df_logs.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)
        display_df = df_logs[mask]
    else:
        display_df = df_logs
        
    def highlight_status(row):
        if row['Status'] == 'Unstable':
            return ['background-color: rgba(231, 76, 60, 0.3); color: #ff4b4b'] * len(row)
        elif row['Status'] == 'Warning':
            return ['color: #f1c40f'] * len(row)
        else:
            return ['color: #8b949e'] * len(row)

    st.dataframe(
        display_df.style.apply(highlight_status, axis=1),
        use_container_width=True,
        height=250,
        hide_index=True
    )
else:
    st.caption("No logs available yet. Click 'RESET & START FRESH' to begin a new simulation.")

# --- AUTO-REFRESH LOGIC ---
if auto_refresh:
    time.sleep(1)
    st.rerun()