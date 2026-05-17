import os
import sys
import time
import numpy as np
import pandas as pd
import joblib
import warnings

# ==========================================
# 🛑 PREVENT TF & PYTORCH CPU CLASH & VERSION ERRORS
# ==========================================
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3' 
warnings.filterwarnings('ignore')

import tensorflow as tf
from stable_baselines3 import PPO
from sklearn.preprocessing import MinMaxScaler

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
time.sleep(1)

# ==========================================
# 1. LOAD THE THREE AI BRAINS
# ==========================================
try:
    print("🧠 Loading LSTM Forecaster (Demand Prediction)...")
    lstm_model = tf.keras.models.load_model('models/lstm_load_forecaster.h5', compile=False)
    
    print("🛡️ Loading PPO Agent (Blackout Prevention)...")
    ppo_agent = PPO.load("models/ppo_blackout_agent")
    
    print("🔍 Loading Fault Classifier (Diagnostic Expert)...")
    fault_model = tf.keras.models.load_model(
        'models/fault_classifier.h5', 
        compile=False, 
        custom_objects=custom_objects
    )
    fault_scaler = joblib.load('models/fault_scaler.pkl')
    fault_encoder = joblib.load('models/fault_encoder.pkl')
except Exception as e:
    print(f"❌ ERROR: Missing a model file. Did you put all 5 files in the right folders? \nDetails: {e}")
    sys.exit()

# ==========================================
# 2. LOAD HISTORICAL DATA TO SEED LSTM
# ==========================================
try:
    df = pd.read_csv('data/competition_training_data.csv')
    
    # Scale exactly like we did in Colab training
    scaling_factor = 300.0 / df['PJM_Load'].max()
    scaled_physics_data = (df['PJM_Load'] * scaling_factor).values.reshape(-1, 1)
    
    load_scaler = MinMaxScaler(feature_range=(0, 1))
    normalized_data = load_scaler.fit_transform(scaled_physics_data)
    
    # Grab the last 24 hours of data to jumpstart the AI memory
    current_window = normalized_data[-24:].reshape(1, 24, 1)
except Exception as e:
    print(f"❌ ERROR: Could not load 'competition_training_data.csv' in the data/ folder. \nDetails: {e}")
    sys.exit()

# ==========================================
# 3. INITIALIZE THE GRID
# ==========================================
env = GridBlackoutEnv()
reset_result = env.reset()
obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

print("\n🚀 ALL SYSTEMS LIVE. COMMENCING INTELLIGENT GRID MONITORING...")
print("="*115)
print(f"| {'STEP':<4} | {'PREDICTED LOAD':<15} | {'RL ACTION':<15} | {'VOLTAGE':<10} | {'AI DIAGNOSIS':<35} |")
print("="*115)

# ==========================================
# 4. THE LIVE CONTROL LOOP
# ==========================================
for step in range(1, 25): 
    time.sleep(1.5) 
    
    # --- PHASE 1: PREDICTION (LSTM) ---
    predicted_scaled = lstm_model.predict(current_window, verbose=0)
    pred_scaled_down = load_scaler.inverse_transform(predicted_scaled)[0][0]
    predicted_mw = pred_scaled_down / scaling_factor
    
    # --- PHASE 2: PREVENTION (PPO) ---
    action, _ = ppo_agent.predict(obs, deterministic=True)
    action_val = int(action.item() if hasattr(action, 'item') else action)
    
    step_result = env.step(action_val)
    if len(step_result) == 4:
        obs, reward, done, info = step_result
    else:
        obs, reward, terminated, truncated, info = step_result
        done = terminated or truncated

    min_voltage = np.min(obs)

    # --- PHASE 3: DIAGNOSIS (Fault Classifier) ---
    # Construct exact 4 features expected by our new DNN: Voltage, Current, Power, Frequency
    simulated_current = 10.0 if min_voltage > 0.95 else 25.0
    simulated_power = 2.0 if min_voltage > 0.95 else 5.0
    simulated_freq = 50.0 if min_voltage > 0.95 else 49.5
    
    sensor_input = np.array([[min_voltage, simulated_current, simulated_power, simulated_freq]])
    sensor_scaled = fault_scaler.transform(sensor_input)
    fault_pred = fault_model.predict(sensor_scaled, verbose=0)
    fault_type_idx = np.argmax(fault_pred)
    
    # Translate math back to English automatically
    diagnosis = fault_encoder.inverse_transform([fault_type_idx])[0]

    # Dashboard color logic
    if min_voltage < 0.90:
        v_display = f"⚠️ {min_voltage:.2f} PU"
        diag_display = f"❌ CRITICAL: {diagnosis}"
    elif min_voltage < 0.95:
        v_display = f"⚠️ {min_voltage:.2f} PU"
        diag_display = f"🔴 WARNING: {diagnosis}"
    else:
        v_display = f"{min_voltage:.2f} PU"
        diag_display = f"🟢 HEALTHY: {diagnosis}"

    # Translate RL Action
    action_texts = ["Maintain", "Shed 5%", "Shed 10%", "EMERGENCY 20%"]
    act_str = action_texts[action_val] if action_val < len(action_texts) else "Unknown"

    # --- PRINT THE MASTER DASHBOARD ---
    print(f"| {step:<4} | {predicted_mw:>8.2f} MW    | {act_str:<15} | {v_display:<10} | {diag_display:<35} |")

    # Update the sliding window for the next hour
    next_input = np.array([[[predicted_scaled[0][0]]]])
    current_window = np.append(current_window[:, 1:, :], next_input, axis=1)

    if done:
        print("-" * 115)
        print("🛑 SIMULATION TERMINATED: Critical Grid Instability.")
        break

if not done:
    print("="*115)
    print("🏆 MISSION ACCOMPLISHED. SYSTEM INTEGRATION COMPLETE.")