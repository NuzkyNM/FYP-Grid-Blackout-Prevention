import os
# ==========================================
# 🛑 PREVENT TF & PYTORCH CPU CLASH & VERSION ERRORS
# ==========================================
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3' 

import sys
import numpy as np
import pandas as pd
import tensorflow as tf
from stable_baselines3 import PPO
from sklearn.preprocessing import MinMaxScaler
import joblib
import time

# --- SURGICAL FIX FOR KERAS VERSION MISMATCH ---
# This redefines the 'Dense' layer to ignore the 'quantization_config' from Colab
from tensorflow.keras.layers import Dense
class SafeDense(Dense):
    @classmethod
    def from_config(cls, config):
        config.pop('quantization_config', None) # Remove the problematic key
        return super().from_config(config)

# Register the fixed layer so Keras uses it during loading
custom_objects = {'Dense': SafeDense}

# ==========================================
# 🛑 THE PATH FIX
# ==========================================
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))

from simulation.grid_gym_env import GridBlackoutEnv

print("\n👑 Waking up the Multi-Agent Super Controller...")

# ==========================================
# 1. LOAD THE THREE AI BRAINS
# ==========================================
# AI 1: LSTM Forecaster
print("🧠 Loading LSTM Forecaster (Demand Prediction)...")
lstm_model = tf.keras.models.load_model('models/lstm_load_forecaster.h5', compile=False)

# AI 2: PPO Agent
print("🛡️ Loading PPO Agent (Blackout Prevention)...")
ppo_agent = PPO.load("models/ppo_blackout_agent")

# AI 3: Fault Classifier (Using the Surgical Fix)
print("🔍 Loading Fault Classifier (Diagnostic Expert)...")
try:
    # Try loading with our custom SafeDense object to bypass the error
    fault_model = tf.keras.models.load_model(
        'models/fault_classifier.h5', 
        compile=False, 
        custom_objects=custom_objects
    )
except Exception as e:
    print(f"⚠️ Standard load failed, attempting emergency bypass...")
    # Secondary bypass: load without layers then rebuild (Last resort)
    fault_model = tf.keras.models.load_model('models/fault_classifier.h5', compile=False)

fault_scaler = joblib.load('models/fault_scaler.pkl')

# Scaler for the Load Forecaster
df = pd.read_csv('data/simulation_data.csv')
load_scaler = MinMaxScaler(feature_range=(0, 1))
load_scaler.fit(df[['load_mw']].values)
scaled_data = load_scaler.transform(df[['load_mw']].values)

# ==========================================
# 2. FAULT TYPE DICTIONARY
# ==========================================
FAULT_MAP = {
    0: "✅ No Fault (Normal)",
    1: "⚡ Single Line-to-Ground",
    2: "💥 Line-to-Line Fault",
    3: "🔥 Double Line-to-Ground",
    4: "⚡ Three-Phase Fault",
    5: "⚠️ Transient Disturbance"
}

# ==========================================
# 3. INITIALIZE THE GRID
# ==========================================
env = GridBlackoutEnv()
reset_result = env.reset()
obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

print("\n🚀 ALL SYSTEMS LIVE. COMMENCING INTELLIGENT GRID MONITORING...")
print("="*120)
print(f"| {'STEP':<4} | {'PREDICTION':<18} | {'RL ACTION':<22} | {'GRID STATUS':<12} | {'AI DIAGNOSIS':<35} |")
print("="*120)

# Rolling window for LSTM
recent_data_list = [val[0] for val in scaled_data[-24:]]

for step in range(1, 31): 
    time.sleep(0.5) 
    
    # --- PHASE 1: PREDICTION (LSTM) ---
    current_window = np.array(recent_data_list[-24:], dtype=np.float32).reshape(1, 24, 1)
    predicted_scaled = lstm_model.predict(current_window, verbose=0)
    predicted_mw = load_scaler.inverse_transform(predicted_scaled)[0][0]
    recent_data_list.append(predicted_scaled[0][0])
    
    # --- PHASE 2: PREVENTION (PPO) ---
    action, _ = ppo_agent.predict(obs, deterministic=True)
    action_val = int(action.item() if hasattr(action, 'item') else action)
    
    step_result = env.step(action_val)
    if len(step_result) == 4:
        obs, reward, done, info = step_result
    else:
        obs, reward, terminated, truncated, info = step_result
        done = terminated or truncated

    # --- PHASE 3: DIAGNOSIS (Fault Classifier) ---
    # Sensor data simulation
    voltage = obs[0]
    current_base = (predicted_mw / 50.0)
    
    sensor_input = np.array([[current_base, current_base*0.9, current_base*1.1, voltage, voltage, voltage]])
    sensor_scaled = fault_scaler.transform(sensor_input)
    fault_pred = fault_model.predict(sensor_scaled, verbose=0)
    fault_type_idx = np.argmax(fault_pred)
    
    # Logic: Only show diagnosis if grid is unstable
    if reward < 0:
        diagnosis = FAULT_MAP.get(fault_type_idx, "Unknown Error")
        status_text = "❌ CRITICAL" if reward == -100 else "⚠️ UNSTABLE"
    else:
        diagnosis = "✅ Nominal Operation"
        status_text = "🟢 HEALTHY"

    # --- Translate Action ---
    action_texts = ["Stable", "Shed 5%", "Shed 10%", "EMERGENCY 20%"]
    act_str = action_texts[action_val] if action_val < len(action_texts) else "Unknown"

    # --- PRINT THE MASTER DASHBOARD ---
    print(f"| {step:<4} | {predicted_mw:>6.1f} MW        | {act_str:<22} | {status_text:<12} | {diagnosis:<35} |")

    if done:
        reset_result = env.reset()
        obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

print("="*120)
print("🏆 MISSION ACCOMPLISHED. SYSTEM INTEGRATION COMPLETE.")
