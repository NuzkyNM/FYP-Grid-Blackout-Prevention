import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from sklearn.preprocessing import MinMaxScaler
import os

print("🚀 Starting Member B Week 5 Task: LSTM Setup")

# ==========================================
# 1. LOAD THE DATA
# ==========================================
# We assume you have a CSV file from Phase 1. 
# If not, the script will generate dummy data to prove the AI builds correctly.
data_path = 'data/simulation_data.csv'

if os.path.exists(data_path):
    print(f"✅ Found data at {data_path}")
    df = pd.read_csv(data_path)
else:
    print(f"⚠️ {data_path} not found. Generating dummy grid data for setup...")
    os.makedirs('data', exist_ok=True)
    # Generate 1000 rows of fake load (MW) and voltage (p.u.) data
    df = pd.DataFrame({
        'load_mw': np.random.uniform(10, 50, 1000),
        'voltage_pu': np.random.uniform(0.9, 1.05, 1000)
    })
    df.to_csv(data_path, index=False)

# We will train the AI to predict 'load_mw'
data_values = df[['load_mw']].values

# ==========================================
# 2. PREPROCESS & SPLIT DATA (Train/Test)
# ==========================================
print("📊 Scaling and Splitting Data...")
# Neural networks work best with numbers between 0 and 1
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data_values)

# Create sequences (LSTM needs historical context. e.g., look at last 5 steps to predict the next)
SEQ_LENGTH = 5
X, y = [], []
for i in range(len(scaled_data) - SEQ_LENGTH):
    X.append(scaled_data[i:(i + SEQ_LENGTH)])
    y.append(scaled_data[i + SEQ_LENGTH])

X = np.array(X)
y = np.array(y)

# SPLIT: 80% for Training, 20% for Testing
split_index = int(len(X) * 0.8)
X_train, X_test = X[:split_index], X[split_index:]
y_train, y_test = y[:split_index], y[split_index:]

print(f"✅ Data Split Complete!")
print(f"   -> Training samples: {len(X_train)}")
print(f"   -> Testing samples: {len(X_test)}")

# ==========================================
# 3. BUILD THE BASIC LSTM MODEL
# ==========================================
print("\n🧠 Building the LSTM Neural Network...")

model = Sequential([
    # First LSTM Layer
    LSTM(50, return_sequences=True, input_shape=(SEQ_LENGTH, 1)),
    Dropout(0.2), # Prevents overfitting
    
    # Second LSTM Layer
    LSTM(50, return_sequences=False),
    Dropout(0.2),
    
    # Output Layer (Predicts 1 future value)
    Dense(25),
    Dense(1)
])

# Compile the model (Mean Squared Error is used for predicting numbers)
model.compile(optimizer='adam', loss='mean_squared_error')

# Display the architecture
model.summary()
print("\n✅ Member B Week 5 Task Complete: Model Built Successfully!")

# (Optional) Quick test run to prove it works
print("\n⏳ Running a quick 1-epoch test to verify compilation...")
model.fit(X_train, y_train, batch_size=32, epochs=1, validation_data=(X_test, y_test))
print("🎉 Test run finished. The AI is ready for full training in Week 6!")