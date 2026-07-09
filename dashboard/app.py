import streamlit as st
import pandas as pd
import json
import os
import time
import plotly.graph_objects as go
import base64
import streamlit.components.v1 as components

# 1. Page Configuration
st.set_page_config(
    page_title="AI Smart Grid Command Center",
    page_icon="⚡",
    layout="wide"
)

# --- CACHE THE AUDIO FILE ---
# This prevents lag! It loads the file into memory once instead of reading the hard drive every time.
@st.cache_data
def load_audio_base64():
    try:
        with open("fault_alarm.wav", "rb") as f:
            audio_data = f.read()
            return base64.b64encode(audio_data).decode('utf-8')
    except FileNotFoundError:
        return None

AUDIO_BASE64 = load_audio_base64()

# Custom Premium Styling (Added pulsing animation for critical alerts)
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
    /* Hide index column in dataframes for a cleaner look */
    .stDataFrame {
        border-radius: 8px;
        overflow: hidden;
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
if 'alarm_triggered' not in st.session_state:
    st.session_state.alarm_triggered = False

# Ensure logs are formatted as dictionaries for the new table update
if st.session_state.logs and isinstance(st.session_state.logs[0], str):
    st.session_state.logs = [] # Reset if using the old string format

# --- FETCH DATA ---
data = get_live_data()
prediction = get_ai_prediction()

# Update history and logs if new data arrives
if data:
    # 🔄 REBOOT DETECTOR (Fixes the start-up glitch spike!)
    # If the new step is smaller than the last recorded step, the backend was restarted. Wipe the graph!
    if st.session_state.steps and data['step'] < st.session_state.steps[-1]:
        st.session_state.steps = []
        st.session_state.load_history = []
        st.session_state.pred_history = []
        st.session_state.logs = []
        st.session_state.alarm_triggered = False

    if not st.session_state.steps or data['step'] != st.session_state.steps[-1]:
        st.session_state.steps.append(data['step'])
        st.session_state.load_history.append(data['load_mw'])
        
        # Determine current date
        current_date = time.strftime("%Y-%m-%d")
        
        # Scan for affected buses (Voltage dropping below 0.95 PU means Warning/Unstable)
        affected_buses = "None"
        if "bus_voltages" in data:
            affected = [str(i) for i, v in enumerate(data['bus_voltages']) if v < 0.95]
            if affected:
                affected_buses = ", ".join(affected)
        
        # 📝 NEW TABLE LOGIC: Added Date and Affected Bus(es)
        log_entry = {
            "Date": current_date,
            "Time": data['timestamp'],
            "Step": str(data['step']),
            "Load (MW)": data['load_mw'],
            "Affected Bus(es)": affected_buses,
            "Status": data['status']
        }
        st.session_state.logs.insert(0, log_entry) 
        
        # 💰 ECONOMIC LOGIC
        if data['status'] == "Unstable":
            st.session_state.blackouts_prevented += 1
            st.session_state.money_saved += (data['load_mw'] * 500)
            
        if prediction:
            st.session_state.pred_history.append(prediction['predicted_load_mw'])
        else:
            st.session_state.pred_history.append(None)

    # Keep a slightly larger history for the scrollable table
    if len(st.session_state.steps) > 50:
        st.session_state.steps.pop(0)
        st.session_state.load_history.pop(0)
        st.session_state.pred_history.pop(0)
    if len(st.session_state.logs) > 200: # Store up to 200 logs for searching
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
        # 🔍 DYNAMIC ZOOM FIX: Calculate tight boundaries to make small differences huge!
        all_y_values = st.session_state.load_history + [v for v in st.session_state.pred_history if v is not None]
        if all_y_values:
            y_min = min(all_y_values) - 500
            y_max = max(max(all_y_values) + 500, 39000) # Ensures the red capacity line is always visible with some padding
            dynamic_y_range = [y_min, y_max]
        else:
            dynamic_y_range = [25000, 45000]

        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=st.session_state.steps, 
            y=st.session_state.load_history, 
            name='Actual Load', 
            line=dict(color='#00d1ff', width=3),
            fill='tozeroy',
            fillcolor='rgba(0, 209, 255, 0.1)'
        ))
        fig.add_trace(go.Scatter(
            x=st.session_state.steps, 
            y=st.session_state.pred_history, 
            name='AI Forecast', 
            line=dict(color='#ff4b4b', width=2, dash='dot')
        ))
        
        fig.add_hline(y=38000, line_dash="dash", line_color="red", annotation_text="Max Grid Capacity (38,000 MW)")
        
        fig.update_layout(
            template="plotly_dark",
            xaxis_title="Simulation Step",
            yaxis_title="Load Demand (MW)",
            yaxis_range=dynamic_y_range, # 🔍 FULLY DYNAMIC Y-AXIS ENABLED HERE!
            margin=dict(l=0, r=0, t=40, b=0), # Increased top margin slightly
            height=350,
            # 🔧 FIX: Moved legend to the TOP LEFT (x=0) so it doesn't collide with the tool menu on the right!
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
        )
        st.plotly_chart(fig, use_container_width=True, key="main_chart")
    else:
        st.info("Gathering data points to build trend graph...")

    # ==========================================
    # 🌟 14-BUS TELEMETRY MAP
    # ==========================================
    st.subheader("📡 14-Bus Node Telemetry")
    if data and "bus_voltages" in data:
        # Create 2 rows of 7 columns to show all 14 buses neatly
        bus_cols = st.columns(7)
        for i, volt in enumerate(data['bus_voltages']):
            col_idx = i % 7
            
            # Determine Color based on voltage stability
            if volt >= 0.95:
                bg_color, text_color = "rgba(46, 204, 113, 0.2)", "#2ecc71" # Green
            elif volt >= 0.90:
                bg_color, text_color = "rgba(241, 196, 15, 0.2)", "#f1c40f" # Yellow
            else:
                bg_color, text_color = "rgba(231, 76, 60, 0.2)", "#e74c3c"  # Red
                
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
    # ⏸️ PAUSE/RESUME TOGGLE FOR FULLSCREEN
    st.subheader("⏱️ Display Controls")
    auto_refresh = st.toggle("🟢 Live Auto-Refresh", value=True, help="Disable this to freeze the dashboard so you can view the graph in Fullscreen without interruptions!")
    st.markdown("---")

    st.subheader("🎛️ Manual Override")
    
    # ⚙️ ADVANCED CONTROLS (Targeted strikes & Load scaling)
    with st.expander("⚙️ Advanced Configuration", expanded=False):
        bus_options = ["ALL"] + [str(i) for i in range(14)]
        selected_bus = st.selectbox("🎯 Target Bus (Fault Inject):", bus_options, help="Select a specific bus to target, or 'ALL' for a global network drop.")
        
        load_multiplier = st.slider("🔋 Manual Load Multiplier:", min_value=0.5, max_value=2.0, value=1.0, step=0.1, help="Artificially increase or decrease the physical load demand.")
    
    # ⚡ THE BIG RED BUTTON ⚡
    button_label = f"⚡ INJECT STRIKE ({selected_bus})" if selected_bus != "ALL" else "⚡ INJECT GLOBAL STRIKE"
    if st.button(button_label, type="primary", use_container_width=True):
        os.makedirs('live_data', exist_ok=True)
        # Send the advanced dictionary payload to the backend
        with open('live_data/control.json', 'w') as f:
            json.dump({
                "inject_fault": True, 
                "target_bus": selected_bus, 
                "manual_load": load_multiplier
            }, f)
        st.toast(f"⚡ Strike Initiated on {selected_bus}! Check telemetry...", icon="🚨")
        
    st.markdown("---")

    st.subheader("🔔 System Health")

    # 🛡️ THE BULLETPROOF FIX: We create 3 permanent, fixed "slots" on the screen.
    # This completely stops Streamlit from duplicating or ghosting elements!
    warning_slot = st.empty()
    status_slot = st.empty()
    audio_slot = st.empty()

    # 1. 🚨 Manage the Warning
    if prediction and prediction['predicted_load_mw'] > 38000 and data and data['status'] == "Unstable":
        warning_slot.error("🚨 AI WARNING: Predicted load approaching critical capacity!")
    else:
        warning_slot.empty()

    # 2. 🟢 Manage the Status Card
    if data:
        css_class = "critical-pulse" if data['status'] == "Unstable" else ""
        bg_color = "#2ecc71" if data['status'] == "Stable" else ("#f1c40f" if data['status'] == "Warning" else "#e74c3c")
        
        status_slot.markdown(f"""
            <div class="status-card {css_class}" style="background-color: {bg_color}22; border: 2px solid {bg_color};">
                <h2 style="color: {bg_color}; margin:0;">{data['status'].upper()}</h2>
                <p style="margin:0; font-size: 0.9em; color: #ccc;">Avg Voltage: {data['voltage_pu']:.4f} p.u.</p>
            </div>
        """, unsafe_allow_html=True)
        
    # 3. 🔊 Manage the Audio Alarm
    if data and data['status'] == "Unstable":
        if not st.session_state.alarm_triggered:
            if AUDIO_BASE64:
                with audio_slot:
                    components.html(
                        f"""
                        <script>
                            try {{
                                var alarm = new window.parent.Audio('data:audio/wav;base64,{AUDIO_BASE64}');
                                alarm.play();
                            }} catch (e) {{
                                var fallback = new Audio('data:audio/wav;base64,{AUDIO_BASE64}');
                                fallback.play();
                            }}
                        </script>
                        """,
                        width=0, height=0
                    )
            st.session_state.alarm_triggered = True
    else:
        # When stable/warning, reset the trigger and CLEAR the audio slot
        st.session_state.alarm_triggered = False
        audio_slot.empty()

# ==========================================
# 📝 NEW INTERACTIVE ACTIVITY LOG TABLE (Moved outside columns for FULL WIDTH!)
# ==========================================
st.markdown("---")
st.subheader("📋 Activity Log")

if st.session_state.logs:
    # Convert our list of dictionaries into a Pandas DataFrame
    df_logs = pd.DataFrame(st.session_state.logs)
    
    # 🔍 Add the Search Bar
    search_query = st.text_input("🔍 Search Logs (Filter by Date, Time, Step, Affected Bus, Status, etc.)", placeholder="e.g., 'Unstable', 'Bus 4', '2026-07-09'").strip()
    
    # Filter the DataFrame if the user typed something
    if search_query:
        # Check if the search query is in ANY of the columns
        mask = df_logs.apply(lambda row: row.astype(str).str.contains(search_query, case=False).any(), axis=1)
        display_df = df_logs[mask]
    else:
        display_df = df_logs
        
    # Function to color code rows based on the "Status"
    def highlight_status(row):
        if row['Status'] == 'Unstable':
            return ['background-color: rgba(231, 76, 60, 0.3); color: #ff4b4b'] * len(row)
        elif row['Status'] == 'Warning':
            return ['color: #f1c40f'] * len(row)
        else:
            return ['color: #8b949e'] * len(row)

    # Render the interactive dataframe spanning the FULL width of the page
    st.dataframe(
        display_df.style.apply(highlight_status, axis=1),
        use_container_width=True,
        height=250, # This height forces the scrollbar to appear!
        hide_index=True
    )
else:
    st.caption("No logs available yet.")

# --- AUTO-REFRESH LOGIC ---
if auto_refresh:
    time.sleep(1)
    st.rerun()