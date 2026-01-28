import pandas as pd
import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt
import os

# Configuration
LOOKBACK_WINDOW = 5

def create_sequences(dataset, lookback):
    X, y = [], []
    for i in range(len(dataset) - lookback):
        X.append(dataset[i : i+lookback, :-1]) 
        y.append(dataset[i+lookback, -1]) 
    return np.array(X), np.array(y)

def evaluate():
    print("--- Evaluating Model Performance ---")
    
    # 1. Load Data
    if not os.path.exists('data/processed_train_data.csv'):
        print("Error: data/processed_train_data.csv not found.")
        return
        
    df = pd.read_csv('data/processed_train_data.csv')
    
    # 2. Load Model (With compile=False to avoid MSE error)
    if not os.path.exists('models/lstm_load_forecaster.h5'):
        print("Error: models/lstm_load_forecaster.h5 not found.")
        return

    try:
        # We use compile=False because we are only predicting, not training.
        # This bypasses the 'mse' deserialization error.
        model = tf.keras.models.load_model('models/lstm_load_forecaster.h5', compile=False)
    except Exception as e:
        print(f"Error loading model: {e}")
        return
    
    # 3. Prepare Data
    data_values = df.values
    X, y_true = create_sequences(data_values, LOOKBACK_WINDOW)
    
    # 4. Predict
    print("Generating predictions...")
    y_pred = model.predict(X)
    
    # 5. Plot Results
    plt.figure(figsize=(12, 6))
    plt.plot(y_true[:100], label='Actual Load', color='blue')
    plt.plot(y_pred[:100], label='AI Predicted Load', color='red', linestyle='--')
    plt.title('AI Forecast vs Actual Grid Load (First 100 Hours)')
    plt.xlabel('Time (Hours)')
    plt.ylabel('Normalized Load')
    plt.legend()
    plt.grid(True)
    
    # Save the plot
    if not os.path.exists('results'):
        os.makedirs('results')
    plt.savefig('results/forecast_chart.png')
    print("✅ Graph saved to 'results/forecast_chart.png'. Open it to see your AI in action!")

if __name__ == "__main__":
    evaluate()