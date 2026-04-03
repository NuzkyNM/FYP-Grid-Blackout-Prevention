import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from sklearn.preprocessing import MinMaxScaler
import os

print("🚀 Starting Member B Week 6 Task: Full LSTM Training")

# ==========================================
# 1. LOAD THE DATA
# ==========================================
data_path = 'data/simulation_data.csv'

if not os.path.exists(data_path):
    print(f"⚠️ {data_path} not found! Please run the simulation to generate data.")
    exit()

print(f"✅ Found data at {data_path}")
df = pd.read_csv(data_path)
data_values = df[['load_mw']].values

# ==========================================
# 2. PREPROCESS & SPLIT DATA
# ==========================================
print("📊 Scaling Data and Setting 24-Step Lookback...")
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data_values)

# WEEK 6 UPGRADE: Look back at 24 steps to predict the next 1
SEQ_LENGTH = 24 
X, y = [], []
for i in range(len(scaled_data) - SEQ_LENGTH):
    X.append(scaled_data[i:(i + SEQ_LENGTH)])
    y.append(scaled_data[i + SEQ_LENGTH])

X = np.array(X)
y = np.array(y)

split_index = int(len(X) * 0.8)
X_train, X_test = X[:split_index], X[split_index:]
y_train, y_test = y[:split_index], y[split_index:]

# ==========================================
# 3. BUILD THE LSTM MODEL
# ==========================================
print("🧠 Building the LSTM Neural Network...")
model = Sequential([
    LSTM(50, return_sequences=True, input_shape=(SEQ_LENGTH, 1)),
    Dropout(0.2),
    LSTM(50, return_sequences=False),
    Dropout(0.2),
    Dense(25),
    Dense(1)
])

model.compile(optimizer='adam', loss='mean_squared_error')

# ==========================================
# 4. FULL TRAINING LOOP (WEEK 6)
# ==========================================
print("\n⏳ Starting Full AI Training (50 Epochs). This might take a minute or two...")
history = model.fit(
    X_train, y_train, 
    batch_size=32, 
    epochs=50, 
    validation_data=(X_test, y_test),
    verbose=1 # Shows the live progress bar in terminal
)

# ==========================================
# 5. EXPORT THE BRAIN
# ==========================================
model_save_path = 'models/lstm_load_forecaster.h5'
model.save(model_save_path)
print(f"\n🏆 Training Complete! The AI brain has been saved to: {model_save_path}")
print("✅ Member B Week 6 Task is 100% DONE!")