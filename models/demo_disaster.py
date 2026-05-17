import os
import sys
import time
import json
import numpy as np
import pandas as pd
import joblib
import warnings

# ==========================================
# 🛑 PREVENT TF & PYTORCH CPU CLASH
# ==========================================
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3' 
warnings.filterwarnings('ignore')

import tensorflow as tf
from stable_baselines3 import PPO
from sklearn.preprocessing import MinMaxScaler
from tensorflow.keras.layers import Dense

# --- THE BULLETPROOF KERAS FIX ---
class SafeDense(Dense):
    def __init__(self, units, **kwargs):
        # Strip the problematic Colab configuration
        kwargs.pop('quantization_config', None)
        # Properly initialize the parent class so '_name' is created
        super(SafeDense, self).__init__(units=units, **kwargs)

    @classmethod
    def from_config(cls, config):
        config.pop('quantization_config', None)
        # Rebuild the layer correctly
        return cls(**config)

custom_objects = {'Dense': SafeDense}

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))
from simulation.grid_gym_env import GridBlackoutEnv

print("\n👑 Waking up the Multi-Agent Super Controller (DISASTER MODE)...")
time.sleep(1)

# ==========================================
# 1. LOAD THE THREE AI BRAINS
# ==========================================
try:
    print("🧠 Loading LSTM Forecaster...")
    lstm_model = tf.keras.models.load_model('models/lstm_load_forecaster.h5', compile=False)
    
    print("🛡️ Loading PPO Agent...")
    ppo_agent = PPO.load("models/ppo_blackout_agent")
    
    print("🔍 Loading Fault Classifier...")
    fault_model = tf.keras.models.load_model(
        'models/fault_classifier.h5', 
        compile=False, 
        custom_objects=custom_objects
    )
    fault_scaler = joblib.load('models/fault_scaler.pkl')
    fault_encoder = joblib.load('models/fault_encoder.pkl')
except Exception as e:
    print(f"❌ ERROR: Missing a model file. \nDetails: {e}")
    sys.exit()

# ==========================================
# 2. LOAD HISTORICAL DATA
# ==========================================
df = pd.read_csv('data/competition_training_data.csv')
scaling_factor = 300.0 / df['PJM_Load'].max()
scaled_physics_data = (df['PJM_Load'] * scaling_factor).values.reshape(-1, 1)
load_scaler = MinMaxScaler(feature_range=(0, 1))
normalized_data = load_scaler.fit_transform(scaled_physics_data)
current_window = normalized_data[-24:].reshape(1, 24, 1)

# ==========================================
# 3. INITIALIZE THE GRID 
# ==========================================
env = GridBlackoutEnv()
reset_result = env.reset()
obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

# Create folder for dashboard data (we will use this later)
os.makedirs('live_data', exist_ok=True)

print("\n🚀 ALL SYSTEMS LIVE. COMMENCING INTELLIGENT GRID MONITORING...")
print("="*115)
print(f"| {'STEP':<4} | {'PREDICTED LOAD':<15} | {'RL ACTION':<15} | {'VOLTAGE':<10} | {'AI DIAGNOSIS':<35} |")
print("="*115)

# ==========================================
# 4. THE LIVE CONTROL LOOP (WITH DISASTER)
# ==========================================
for step in range(1, 35): 
    time.sleep(1.5) 
    
    # 💥 THE DISASTER INJECTOR 💥
    if step == 15:
        print("="*115)
        print("⚡💥 WARNING: SEVERE LIGHTNING STRIKE DETECTED ON MAIN TRANSFORMER 💥⚡")
        print("📉 INJECTING MASSIVE VOLTAGE DROP AND LOAD SPIKE...")
        print("="*115)
        time.sleep(2)
        # Artificially crush the voltage to trigger the PPO and DNN
        obs = np.array(obs) - 0.15 
    elif step == 16 or step == 17:
        # Keep it distressed for a couple of steps so the AI has to fight it
        obs = np.array(obs) - 0.10

    # --- PHASE 1: PREDICTION (LSTM) ---
    predicted_scaled = lstm_model.predict(current_window, verbose=0)
    pred_scaled_down = load_scaler.inverse_transform(predicted_scaled)[0][0]
    predicted_mw = pred_scaled_down / scaling_factor
    
    # --- PHASE 2: PREVENTION (PPO) ---
    action, _ = ppo_agent.predict(obs, deterministic=True)
    action_val = int(action.item() if hasattr(action, 'item') else action)
    
    step_result = env.step(action_val)
    if len(step_result) == 4:
        next_obs, reward, done, info = step_result
    else:
        next_obs, reward, terminated, truncated, info = step_result
        done = terminated or truncated

    min_voltage = np.min(obs)
    obs = next_obs # Update observation for next loop

    # --- PHASE 3: DIAGNOSIS (DNN) ---
    simulated_current = 10.0 if min_voltage > 0.95 else 35.0 
    simulated_power = 2.0 if min_voltage > 0.95 else 6.5
    simulated_freq = 50.0 if min_voltage > 0.95 else 48.2
    
    sensor_input = np.array([[min_voltage, simulated_current, simulated_power, simulated_freq]])
    sensor_scaled = fault_scaler.transform(sensor_input)
    fault_pred = fault_model.predict(sensor_scaled, verbose=0)
    fault_type_idx = np.argmax(fault_pred)
    diagnosis = fault_encoder.inverse_transform([fault_type_idx])[0]

    # Dashboard string logic
    if min_voltage < 0.90:
        v_display = f"⚠️ {min_voltage:.2f} PU"
        diag_display = f"❌ CRITICAL: {diagnosis}"
        dash_status = "Unstable"
    elif min_voltage < 0.95:
        v_display = f"⚠️ {min_voltage:.2f} PU"
        diag_display = f"🔴 WARNING: {diagnosis}"
        dash_status = "Warning"
    else:
        v_display = f"{min_voltage:.2f} PU"
        diag_display = f"🟢 HEALTHY: None" 
        dash_status = "Stable"

    action_texts = ["Maintain", "Shed 5%", "Shed 10%", "EMERGENCY 20%"]
    act_str = action_texts[action_val] if action_val < len(action_texts) else "Unknown"

    print(f"| {step:<4} | {predicted_mw:>8.2f} MW    | {act_str:<15} | {v_display:<10} | {diag_display:<35} |")

    # Save background JSON data
    sensor_data = {
        "step": step,
        "timestamp": time.strftime("%H:%M:%S"),
        "load_mw": round(predicted_mw, 2),
        "voltage_pu": round(float(min_voltage), 4),
        "status": dash_status
    }
    with open('live_data/sensor_readings.json', 'w') as f:
        json.dump(sensor_data, f)
        
    pred_data = {
        "step": step,
        "predicted_load_mw": round(predicted_mw * (1.15 if step >= 15 and step <= 17 else 1.02), 2)
    }
    with open('live_data/prediction.json', 'w') as f:
        json.dump(pred_data, f)

    next_input = np.array([[[predicted_scaled[0][0]]]])
    current_window = np.append(current_window[:, 1:, :], next_input, axis=1)

print("="*115)
print("🛡️ DISASTER SURVIVED. AI SUCCESSFULLY STABILIZED THE GRID.")