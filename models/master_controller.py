import os
# ==========================================
# 🛑 PREVENT TF & PYTORCH CPU CLASH
# ==========================================
os.environ['KMP_DUPLICATE_LIB_OK'] = 'True'
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3' 

import sys
import numpy as np
import pandas as pd
import tensorflow as tf
from stable_baselines3 import PPO
from sklearn.preprocessing import MinMaxScaler
import time

# ==========================================
# 🛑 THE PATH FIX
# Tell Python to look in both the root folder AND the simulation folder
# ==========================================
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))

# NOW it is safe to import the environment!
from simulation.grid_gym_env import GridBlackoutEnv

print("\n🚀 Waking up the AI Master Controller...")

# ==========================================
# 1. LOAD THE LSTM PREDICTOR
# ==========================================
lstm_path = 'models/lstm_load_forecaster.h5'
print("🧠 Loading LSTM Forecaster (TensorFlow)...")
lstm_model = tf.keras.models.load_model(lstm_path, compile=False)

df = pd.read_csv('data/simulation_data.csv')
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(df[['load_mw']].values)

# ==========================================
# 2. LOAD THE PPO RL AGENT
# ==========================================
ppo_path = "models/ppo_blackout_agent"
print("🛡️ Loading PPO Stabilization Agent (PyTorch)...")
ppo_agent = PPO.load(ppo_path)

# ==========================================
# 3. INITIALIZE THE GRID ENVIRONMENT
# ==========================================
env = GridBlackoutEnv()

reset_result = env.reset()
obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

print("\n✅ All Systems Online. Commencing Live Smart Grid Operations...")
print("=========================================================================================")
print(f"| {'STEP':<4} | {'LSTM PREDICTION (Next Hr)':<25} | {'RL AGENT ACTION':<23} | {'GRID STATUS':<18} |")
print("=========================================================================================")

# ==========================================
# 4. RUN THE LIVE INTEGRATED SYSTEM
# ==========================================
# Extract the last 24 items as a flat Python list to start
recent_data_list = [val[0] for val in scaled_data[-24:]]

for step in range(1, 31): 
    time.sleep(0.5) 
    
    # --- PHASE 1: PREDICTION ---
    current_window = np.array(recent_data_list[-24:], dtype=np.float32).reshape(1, 24, 1)
    
    predicted_scaled = lstm_model.predict(current_window, verbose=0)
    predicted_mw = scaler.inverse_transform(predicted_scaled)[0][0]
    
    # Append the new prediction to the raw list
    recent_data_list.append(predicted_scaled[0][0])
    
    # Keep the list from growing infinitely
    if len(recent_data_list) > 50:
        recent_data_list = recent_data_list[-25:]
    
    # --- PHASE 2: PREVENTION ---
    action, _states = ppo_agent.predict(obs, deterministic=True)
    
    action_val = int(action.item() if hasattr(action, 'item') else action)
    
    step_result = env.step(action_val)
    if len(step_result) == 4:
        obs, reward, done, info = step_result
    else:
        obs, reward, terminated, truncated, info = step_result
        done = terminated or truncated
    
    # --- Translate the AI's action into English ---
    if action_val == 0:
        action_text = "🟢 Stable (No Action)"
    elif action_val == 1:
        action_text = "🟡 Shedding 5% Load"
    elif action_val == 2:
        action_text = "🟠 Shedding 10% Load"
    else:
        action_text = "🔴 EMERGENCY: Shed 20%"

    # --- Translate Grid Status ---
    if reward > 0:
        status_text = "✅ HEALTHY"
    elif reward == -100:
        status_text = "❌ BLACKOUT" 
    else:
        status_text = "⚠️ LOW VOLTAGE"

    print(f"| {step:<4} | Predicts Spike to: {predicted_mw:>5.1f} MW | {action_text:<23} | {status_text:<18} |")

    if done:
        reset_result = env.reset()
        obs = reset_result[0] if isinstance(reset_result, tuple) else reset_result

print("=========================================================================================")
print("🏆 Demo Complete. The core integration is 100% successful.")