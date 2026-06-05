import streamlit as st
import pandas as pd
import json
import os
import time
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(
    page_title="AI Smart Grid Command Center",
    page_icon="⚡",
    layout="wide"
)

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
    .log-container {
        background-color: #161b22;
        padding: 15px;
        border-radius: 8px;
        border: 1px solid #30363d;
        height: 280px;
        overflow-y: auto;
        font-family: monospace;
    }
    .node-card {
        border-radius: 8px;
        padding: 10px;
        text-align: center;
        margin-bottom: 10px;
        font-weight: bold;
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

# --- FETCH DATA ---
data = get_live_data()
prediction = get_ai_prediction()

# Update history and logs if new data arrives
if data:
    if not st.session_state.steps or data['step'] != st.session_state.steps[-1]:
        st.session_state.steps.append(data['step'])
        st.session_state.load_history.append(data['load_mw'])
        
        log_entry = f"[{data['timestamp']}] Step {data['step']}: {data['load_mw']} MW | {data['status']}"
        st.session_state.logs.insert(0, log_entry) 
        
        # 💰 ECONOMIC LOGIC
        if data['status'] == "Unstable":
            st.session_state.blackouts_prevented += 1
            st.session_state.money_saved += (data['load_mw'] * 500)
            
        if prediction:
            st.session_state.pred_history.append(prediction['predicted_load_mw'])
        else:
            st.session_state.pred_history.append(None)

    if len(st.session_state.steps) > 50:
        st.session_state.steps.pop(0)
        st.session_state.load_history.pop(0)
        st.session_state.pred_history.pop(0)
    if len(st.session_state.logs) > 50:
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
            margin=dict(l=0, r=0, t=30, b=0),
            height=350,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig, use_container_width=True, key="main_chart")
    else:
        st.info("Gathering data points to build trend graph...")

    # ==========================================
    # 🌟 NEW FEATURE: 14-BUS TELEMETRY MAP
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
    if data:
        css_class = "critical-pulse" if data['status'] == "Unstable" else ""
        bg_color = "#2ecc71" if data['status'] == "Stable" else ("#f1c40f" if data['status'] == "Warning" else "#e74c3c")
        
        st.markdown(f"""
            <div class="status-card {css_class}" style="background-color: {bg_color}22; border: 2px solid {bg_color};">
                <h2 style="color: {bg_color}; margin:0;">{data['status'].upper()}</h2>
                <p style="margin:0; font-size: 0.9em; color: #ccc;">Avg Voltage: {data['voltage_pu']:.4f} p.u.</p>
            </div>
        """, unsafe_allow_html=True)
    
    if prediction and prediction['predicted_load_mw'] > 38000:
        st.error("🚨 AI WARNING: Predicted load approaching critical capacity!")
    
    st.markdown("---")
    
    st.subheader("📝 Activity Log")
    if st.session_state.logs:
        log_html = "<div class='log-container'>"
        for log in st.session_state.logs:
            if "Unstable" in log or "CRITICAL" in log:
                log_html += f"<div style='padding: 3px 0; color:#ff4b4b;'>🔴 <b>{log}</b></div>"
            else:
                log_html += f"<div style='padding: 3px 0; color:#8b949e;'>• {log}</div>"
        log_html += "</div>"
        st.markdown(log_html, unsafe_allow_html=True)
    else:
        st.caption("No logs available yet.")

# --- AUTO-REFRESH LOGIC ---
time.sleep(1)
st.rerun()