import streamlit as st
import pandas as pd
import json
import os
import time
import plotly.graph_objects as go

# 1. Page Configuration
st.set_page_config(
    page_title="AI Smart Grid Dashboard",
    page_icon="⚡",
    layout="wide"
)

# Custom Premium Styling
st.markdown("""
    <style>
    .main { background-color: #0e1117; }
    [data-testid="stMetricValue"] { font-size: 24px; }
    .stMetric {
        background-color: #1e2130;
        padding: 10px;
        border-radius: 8px;
        border: 1px solid #3e4150;
        margin-bottom: 10px;
    }
    .status-card {
        padding: 15px;
        border-radius: 10px;
        margin-bottom: 20px;
        text-align: center;
    }
    /* Style for the scrollable log container */
    .log-container {
        background-color: #161b22;
        padding: 10px;
        border-radius: 5px;
        border: 1px solid #30363d;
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

# --- FETCH DATA ---
data = get_live_data()
prediction = get_ai_prediction()

# Update history and logs if new data arrives
if data:
    if not st.session_state.steps or data['step'] != st.session_state.steps[-1]:
        st.session_state.steps.append(data['step'])
        st.session_state.load_history.append(data['load_mw'])
        
        # Create a detailed log entry
        log_entry = f"[{data['timestamp']}] Step {data['step']}: {data['load_mw']} MW | {data['status']}"
        st.session_state.logs.insert(0, log_entry) # Put newest at top
        
        if prediction:
            st.session_state.pred_history.append(prediction['predicted_load_mw'])
        else:
            st.session_state.pred_history.append(None)

    # Limit history to prevent browser slowdown
    if len(st.session_state.steps) > 50:
        st.session_state.steps.pop(0)
        st.session_state.load_history.pop(0)
        st.session_state.pred_history.pop(0)

    if len(st.session_state.logs) > 50:
        st.session_state.logs.pop()

# --- SIDEBAR: LIVE GRID ANALYTICS ---
st.sidebar.header("📊 Live Grid Analytics")

if data:
    # 1. Health Card
    status_color = "#2ecc71" if data['status'] == "Stable" else "#e74c3c"
    st.sidebar.markdown(f"""
        <div class="status-card" style="background-color: {status_color}22; border: 2px solid {status_color};">
            <h3 style="color: {status_color}; margin:0;">{data['status'].upper()}</h3>
            <p style="margin:0; font-size: 0.8em; color: #ccc;">SYSTEM STATE</p>
        </div>
    """, unsafe_allow_html=True)

    # 2. Metadata Section
    st.sidebar.markdown("### 🕒 Simulation Details")
    col_a, col_b = st.sidebar.columns(2)
    col_a.metric("Step", data['step'])
    col_b.metric("Time", data['timestamp'])
    
    # 3. Electrical Parameters
    st.sidebar.markdown("### ⚡ Electrical Parameters")
    st.sidebar.metric("Current Load", f"{data['load_mw']} MW")
    st.sidebar.metric("Avg Voltage", f"{data['voltage_pu']:.4f} p.u.")
    
    if prediction:
        diff = prediction['predicted_load_mw'] - data['load_mw']
        st.sidebar.metric(
            "AI Forecast (Next)", 
            f"{prediction['predicted_load_mw']:.2f} MW", 
            delta=f"{diff:.2f} MW",
            delta_color="inverse"
        )

    # 4. Critical Fault Warning
    if data.get('fault', 0) == 1:
        st.sidebar.error("🚨 FAULT DETECTED: Line 1 Inactive")
else:
    st.sidebar.warning("⏳ Waiting for Simulation/Predictor data...")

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
        
        fig.update_layout(
            template="plotly_dark",
            xaxis_title="Step Number",
            yaxis_title="Load (MW)",
            margin=dict(l=0, r=0, t=30, b=0),
            height=500,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig, use_container_width=True, key="main_chart")
    else:
        st.info("Gathering data points to build trend graph...")

with col_side:
    st.subheader("🔔 AI Insights")
    if prediction and prediction['predicted_load_mw'] > 200:
        st.error("🚨 BLACKOUT RISK: Predicted load exceeds capacity!")
    elif data and data['status'] != "Stable":
        st.warning("⚠️ VOLTAGE DROP: Check line stability.")
    else:
        st.success("Stable Ops")
        
    st.markdown("---")
    
    # --- IMPROVED ACTIVITY LOG WITH SCROLLBAR ---
    st.subheader("📝 Activity Log")
    # Using a container with a fixed height to create a scrollbar
    with st.container(height=400):
        if st.session_state.logs:
            for log in st.session_state.logs:
                st.caption(f"• {log}")
        else:
            st.caption("No logs available yet.")

# --- AUTO-REFRESH LOGIC ---
time.sleep(1)
st.rerun()