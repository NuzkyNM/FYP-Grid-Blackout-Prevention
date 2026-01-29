import time
import json
import os
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import load_model
import pandas as pd
from sklearn.preprocessing import MinMaxScaler

# Load your trained model
MODEL_PATH = 'models/lstm_load_forecaster.h5'
print(f"Loading AI Model from {MODEL_PATH}...")

# --- THE FIX ---
# compile=False is crucial here to avoid the 'mse' deserialization error
try:
    model = load_model(MODEL_PATH, compile=False)
except Exception as e:
    print(f"Error loading model: {e}")
    exit()

# We need a buffer to store the last 5 steps (because LSTM needs 5 past steps to predict 1 future step)
history_buffer = [] 
SEQ_LENGTH = 5

def predict_live():
    print("--- 🧠 AI FORECASTER IS LISTENING ---")
    print("Waiting for live data from simulation...")

    last_step_read = -1

    while True:
        try:
            # 1. Read the Live JSON file (Virtual IoT)
            file_path = 'live_data/current_status.json'
            
            if os.path.exists(file_path):
                # Try-catch for reading JSON to handle potential write-conflicts
                try:
                    with open(file_path, 'r') as f:
                        data = json.load(f)
                except json.JSONDecodeError:
                    time.sleep(0.1)
                    continue
                
                # Only process if it's a NEW step
                current_step = data['step']
                if current_step != last_step_read:
                    
                    # 2. Extract Data
                    raw_load = data['total_load_mw']
                    raw_volt = data['avg_voltage_pu']
                    
                    # Add to history
                    # Simple normalization based on your simulation range (approx)
                    norm_load = raw_load / 300.0  # Approx max load
                    norm_volt = raw_volt / 1.1    # Approx max voltage
                    
                    history_buffer.append([norm_load, norm_volt])
                    
                    # Keep only the last 5 steps
                    if len(history_buffer) > SEQ_LENGTH:
                        history_buffer.pop(0)

                    # 3. Predict (Only if we have enough history)
                    if len(history_buffer) == SEQ_LENGTH:
                        # Reshape for the model
                        input_seq = np.array([x[0] for x in history_buffer]).reshape(1, SEQ_LENGTH, 1)
                        
                        prediction = model.predict(input_seq, verbose=0)
                        predicted_load_norm = prediction[0][0]
                        predicted_load_mw = predicted_load_norm * 300.0
                        
                        print(f"Step {current_step}: Current Load={raw_load} MW | 🔮 Predicted Next={predicted_load_mw:.2f} MW")
                        
                        # (Optional) Save prediction
                        pred_data = {"step": current_step, "predicted_load": predicted_load_mw}
                        if not os.path.exists('live_data'):
                            os.makedirs('live_data')
                        with open('live_data/prediction.json', 'w') as pf:
                            json.dump(pred_data, pf)

                    last_step_read = current_step
            
            time.sleep(0.5) # Check twice a second

        except Exception as e:
            print(f"Error in prediction loop: {e}")
            time.sleep(1)

if __name__ == "__main__":
    predict_live()