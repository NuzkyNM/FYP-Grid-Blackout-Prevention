import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from sklearn.preprocessing import MinMaxScaler
import os

print("🚀 Starting Optimized LSTM Training (Week 7 Tuned Architecture)")

# 1. LOAD THE DATA
data_path = 'data/simulation_data.csv'
if not os.path.exists(data_path):
    print(f"⚠️ {data_path} not found! Please run the simulation to generate data.")
    exit()

df = pd.read_csv(data_path)
data_values = df[['load_mw']].values

# 2. PREPROCESS & SPLIT DATA
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data_values)

SEQ_LENGTH = 24 
X, y = [], []
for i in range(len(scaled_data) - SEQ_LENGTH):
    X.append(scaled_data[i:(i + SEQ_LENGTH)])
    y.append(scaled_data[i + SEQ_LENGTH])

X, y = np.array(X), np.array(y)

split_index = int(len(X) * 0.8)
X_train, X_test = X[:split_index], X[split_index:]
y_train, y_test = y[:split_index], y[split_index:]

# ==========================================
# 3. BUILD THE OPTIMIZED MODEL (Based on KerasTuner Results)
# ==========================================
print("🧠 Building the Tuned Neural Network (64x64 Neurons)...")
model = Sequential([
    # Tuner said Layer 1 should be 64
    LSTM(64, return_sequences=True, input_shape=(SEQ_LENGTH, 1)),
    Dropout(0.2), # From Trial 4
    
    # Tuner said Layer 2 should be 64
    LSTM(64, return_sequences=False),
    Dropout(0.1), # From Trial 4
    
    Dense(25, activation='relu'),
    Dense(1)
])

# Tuner said Learning Rate should be 0.001
optimizer = Adam(learning_rate=0.001)
model.compile(optimizer=optimizer, loss='mean_squared_error')

# 4. FULL TRAINING LOOP
print("\n⏳ Starting Final AI Training (50 Epochs)...")
model.fit(
    X_train, y_train, 
    batch_size=32, 
    epochs=50, 
    validation_data=(X_test, y_test),
    verbose=1
)

# 5. EXPORT THE UPGRADED BRAIN
model_save_path = 'models/lstm_load_forecaster.h5'
model.save(model_save_path)
print(f"\n🏆 Optimization Complete! The UPGRADED AI brain has been saved to: {model_save_path}")
print("✅ Member B Week 7 Task is 100% DONE!")