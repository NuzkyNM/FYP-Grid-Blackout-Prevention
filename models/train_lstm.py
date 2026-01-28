import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
import os

# Configuration
LOOKBACK_WINDOW = 5  # How many past hours the AI looks at
EPOCHS = 20          # How many times it studies the data
BATCH_SIZE = 16      # How many samples it processes at once

def create_sequences(dataset, lookback):
    """
    Converts data into 3D sequences for LSTM:
    [Samples, TimeSteps, Features]
    """
    X, y = [], []
    # We loop through the data, taking slices of 'lookback' length
    for i in range(len(dataset) - lookback):
        # Input features (Load & Voltage) for steps t-5 to t
        X.append(dataset[i : i+lookback, :-1]) 
        # Target (Next Load) for step t+1
        y.append(dataset[i+lookback, -1]) 
    return np.array(X), np.array(y)

def train_model():
    print("--- [Member B] Starting AI Training ---")
    
    # 1. Load Processed Data
    data_path = 'data/processed_train_data.csv'
    if not os.path.exists(data_path):
        print("❌ Error: Processed data not found. Run process_data.py first!")
        return

    df = pd.read_csv(data_path)
    data_values = df.values # Convert to numpy array

    # 2. Create Sequences
    X, y = create_sequences(data_values, LOOKBACK_WINDOW)
    
    print(f"Input Shape: {X.shape} (Samples, Lookback, Features)")
    
    # 3. Build the LSTM Architecture
    model = Sequential([
        # Layer 1: LSTM with 50 memory units
        LSTM(50, activation='relu', input_shape=(LOOKBACK_WINDOW, X.shape[2]), return_sequences=False),
        # Layer 2: Dropout to prevent over-memorizing (overfitting)
        Dropout(0.2),
        # Layer 3: Output layer (Predicts 1 value: the next load)
        Dense(1)
    ])
    
    model.compile(optimizer='adam', loss='mse') # MSE = Mean Squared Error

    # 4. Train the Model
    print("Training in progress... please wait.")
    history = model.fit(X, y, epochs=EPOCHS, batch_size=BATCH_SIZE, verbose=1)

    # 5. Save the Trained Brain
    if not os.path.exists('models'):
        os.makedirs('models')
    
    model.save('models/lstm_load_forecaster.h5')
    print("\n✅ AI Model successfully saved to 'models/lstm_load_forecaster.h5'")

if __name__ == "__main__":
    train_model()