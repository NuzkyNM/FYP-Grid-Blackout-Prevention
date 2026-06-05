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
        kwargs.pop('quantization_config', None)
        super(SafeDense, self).__init__(units=units, **kwargs)

    @classmethod
    def from_config(cls, config):
        config.pop('quantization_config', None)
        return cls(**config)

custom_objects = {'Dense': SafeDense}

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))
from simulation.grid_gym_env import GridBlackoutEnv

print("\n👑 Waking up the Multi-Agent Super Controller (PHASE 4: 14-BUS TELEMETRY)...")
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
# 3. INITIALIZE THE GRID & CONTROL FILES
# ==========================================
env = GridBlackoutEnv()
reset_result = env.reset()
obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

os.makedirs('live_data', exist_ok=True)
control_file = 'live_data/control.json'

# Expanded Control Dictionary for Advanced Controls
with open(control_file, 'w') as f:
    json.dump({"inject_fault": False, "target_bus": "ALL", "manual_load": 1.0}, f)

print("\n🚀 ALL SYSTEMS LIVE. COMMENCING ENDLESS GRID MONITORING...")
print("Press Ctrl+C to stop the simulation.")
print("="*115)
print(f"| {'STEP':<4} | {'PREDICTED LOAD':<15} | {'RL ACTION':<15} | {'VOLTAGE':<10} | {'AI DIAGNOSIS':<35} |")
print("="*115)

# ==========================================
# 4. THE LIVE CONTROL LOOP (ENDLESS)
# ==========================================
step = 0
fault_timer = 0
active_target_bus = "ALL"

while True: 
    step += 1
    time.sleep(1.5) 
    
    # --- 💥 READ DASHBOARD BUTTON (Advanced Command Bridge) ---
    try:
        with open(control_file, 'r') as f:
            control_data = json.load(f)
            
        if control_data.get("inject_fault") == True:
            active_target_bus = control_data.get("target_bus", "ALL")
            manual_load = float(control_data.get("manual_load", 1.0))
            
            print("="*115)
            if active_target_bus == "ALL":
                print(f"⚡💥 MANUAL OVERRIDE: GLOBAL LIGHTNING STRIKE INJECTED (Load Multiplier: {manual_load}x) 💥⚡")
            else:
                print(f"⚡💥 MANUAL OVERRIDE: TARGETED STRIKE ON BUS {active_target_bus} (Load Multiplier: {manual_load}x) 💥⚡")
            print("="*115)
            
            fault_timer = 3 
            
            # ⚙️ Apply Manual Load Surge to Physics Engine
            if manual_load != 1.0:
                env.net.load['p_mw'] *= manual_load
                env.net.load['q_mvar'] *= manual_load
            
            # Instantly reset the file so it doesn't loop forever
            with open(control_file, 'w') as f:
                json.dump({"inject_fault": False, "target_bus": "ALL", "manual_load": 1.0}, f)
    except Exception:
        pass 
        
    # --- 💥 APPLY THE FAULT (Global or Targeted) ---
    if fault_timer > 0:
        drop_amount = 0.15 if fault_timer == 3 else 0.10
        obs = np.array(obs) # Ensure it's a numpy array
        
        if active_target_bus == "ALL":
            obs = obs - drop_amount # Global drop
        else:
            try:
                bus_idx = int(active_target_bus)
                obs[bus_idx] -= (drop_amount + 0.15) # Heavier localized drop
            except:
                obs = obs - drop_amount # Fallback to global if parsing fails
                
        fault_timer -= 1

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
    
    # Dashboard logic
    if min_voltage < 0.90:
        dash_status = "Unstable"
    elif min_voltage < 0.95:
        dash_status = "Warning"
    else:
        dash_status = "Stable"

    # --- PHASE 3: DIAGNOSIS (DNN) ---
    simulated_current = 10.0 if min_voltage > 0.95 else 35.0 
    simulated_power = 2.0 if min_voltage > 0.95 else 6.5
    simulated_freq = 50.0 if min_voltage > 0.95 else 48.2
    
    sensor_input = np.array([[min_voltage, simulated_current, simulated_power, simulated_freq]])
    sensor_scaled = fault_scaler.transform(sensor_input)
    fault_pred = fault_model.predict(sensor_scaled, verbose=0)
    fault_type_idx = np.argmax(fault_pred)
    diagnosis = fault_encoder.inverse_transform([fault_type_idx])[0]

    v_display = f"{'⚠️ ' if min_voltage < 0.95 else ''}{min_voltage:.2f} PU"
    diag_display = f"{'🟢 HEALTHY' if dash_status == 'Stable' else '❌ CRITICAL'}: {diagnosis}"
    action_texts = ["Maintain", "Shed 5%", "Shed 10%", "EMERGENCY 20%"]
    act_str = action_texts[action_val] if action_val < len(action_texts) else "Unknown"

    print(f"| {step:<4} | {predicted_mw:>8.2f} MW    | {act_str:<15} | {v_display:<10} | {diag_display:<35} |")

    # ==========================================
    # 5. 📡 EXPORT TO WEB DASHBOARD (Now with 14 Buses!)
    # ==========================================
    sensor_data = {
        "step": step,
        "timestamp": time.strftime("%H:%M:%S"),
        "load_mw": round(predicted_mw, 2),
        "voltage_pu": round(float(min_voltage), 4),
        "status": dash_status,
        "bus_voltages": [round(float(v), 4) for v in obs] # ⬅️ NEW: Exporting all 14 nodes!
    }
    with open('live_data/sensor_readings.json', 'w') as f:
        json.dump(sensor_data, f)
        
    pred_data = {
        "step": step,
        "predicted_load_mw": round(predicted_mw * (1.15 if fault_timer > 0 else 1.02), 2)
    }
    with open('live_data/prediction.json', 'w') as f:
        json.dump(pred_data, f)

    next_input = np.array([[[predicted_scaled[0][0]]]])
    current_window = np.append(current_window[:, 1:, :], next_input, axis=1)
    
    obs = next_obs # Update observation for next loop

    # --- 🔄 AUTO-RESET LOGIC ---
    if done:
        print("="*115)
        print("🔄 SYSTEM AUTO-RESET: Simulation episode complete or critical collapse occurred.")
        print("🛠️ Virtual maintenance crews have restored the grid to a healthy baseline.")
        print("="*115)
        reset_result = env.reset()
        obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result
        fault_timer = 0
        current_window = normalized_data[-24:].reshape(1, 24, 1)