import time
import json
import os
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import load_model

# 1. Load the Trained Brain
print("Loading AI Model...")
try:
    # compile=False fixes the 'mse' deserialization error
    model = load_model('models/lstm_load_forecaster.h5', compile=False)
    print("✅ Model Loaded Successfully!")
except Exception as e:
    print(f"❌ Error loading model: {e}")
    exit()

# Configuration
HISTORY_BUFFER = []
SEQ_LENGTH = 5
TARGET_FILE = 'live_data/sensor_readings.json'
LOG_FILE = 'results/live_prediction_log.csv'

# Ensure results folder exists
if not os.path.exists('results'):
    os.makedirs('results')

def start_watching():
    print(f"--- 🧠 AI FORECASTER IS LISTENING ---")
    print(f"Logging predictions to: {LOG_FILE}")
    
    last_step_read = -1

    while True:
        try:
            if os.path.exists(TARGET_FILE):
                try:
                    with open(TARGET_FILE, 'r') as f:
                        data = json.load(f)
                except (json.JSONDecodeError, PermissionError):
                    time.sleep(0.1)
                    continue

                current_step = data.get('step')
                
                if current_step is not None and current_step != last_step_read:
                    # 1. Normalize Data (Ensure these match your training scale!)
                    raw_load = data.get('load_mw')
                    raw_volt = data.get('voltage_pu')
                    
                    norm_load = raw_load / 300.0  # Check: Was your training max 300?
                    norm_volt = raw_volt / 1.1
                    
                    HISTORY_BUFFER.append([norm_load, norm_volt])
                    if len(HISTORY_BUFFER) > SEQ_LENGTH:
                        HISTORY_BUFFER.pop(0)

                    # 2. Predict
                    if len(HISTORY_BUFFER) == SEQ_LENGTH:
                        input_data = np.array(HISTORY_BUFFER).reshape(1, SEQ_LENGTH, 2)
                        prediction = model.predict(input_data, verbose=0)
                        predicted_load_mw = float(prediction[0][0] * 300.0)
                        
                        print(f"Step {current_step}: Actual={raw_load} MW | AI Predicts={predicted_load_mw:.2f} MW")
                        
                        # 3. Save for Dashboard
                        pred_data = {"step": current_step, "predicted_load_mw": predicted_load_mw}
                        with open('live_data/prediction.json', 'w') as pf:
                            json.dump(pred_data, pf)

                        # 4. Save to permanent CSV Log (For your Final Report)
                        log_df = pd.DataFrame([{
                            "step": current_step,
                            "timestamp": data.get('timestamp'),
                            "actual_load": raw_load,
                            "predicted_load": round(predicted_load_mw, 2),
                            "error": round(abs(raw_load - predicted_load_mw), 2)
                        }])
                        
                        # Append to CSV: If file exists, don't write header
                        header = not os.path.exists(LOG_FILE)
                        log_df.to_csv(LOG_FILE, mode='a', index=False, header=header)

                    last_step_read = current_step
            
            time.sleep(0.5)

        except Exception as e:
            print(f"Error loop: {e}")
            time.sleep(1)

if __name__ == "__main__":
    start_watching()