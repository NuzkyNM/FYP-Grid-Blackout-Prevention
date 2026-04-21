import pandas as pd
import numpy as np
import tensorflow as tf
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error
import matplotlib.pyplot as plt
import os

print("🚀 Starting Competition-Grade Model Evaluation...")

# 1. Load Data & Recreate the exact scaling from Week 6
df = pd.read_csv('data/simulation_data.csv')
data_values = df[['load_mw']].values
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(data_values)

SEQ_LENGTH = 24
X, y = [], []
for i in range(len(scaled_data) - SEQ_LENGTH):
    X.append(scaled_data[i:(i + SEQ_LENGTH)])
    y.append(scaled_data[i + SEQ_LENGTH])

X, y = np.array(X), np.array(y)

# Get the Test Set (Last 20% unseen by AI)
split_index = int(len(X) * 0.8)
X_test, y_test = X[split_index:], y[split_index:]

# 2. Load the Model
model_path = 'models/lstm_load_forecaster.h5'
model = tf.keras.models.load_model(model_path)

# 3. Make Predictions
print("🧠 Generating predictions on unseen test data...")
predictions = model.predict(X_test)

# Convert back to real Megawatts
predictions_mw = scaler.inverse_transform(predictions)
actual_mw = scaler.inverse_transform(y_test.reshape(-1, 1))

# 4. Calculate Rigorous Metrics
rmse = np.sqrt(mean_squared_error(actual_mw, predictions_mw))
mae = mean_absolute_error(actual_mw, predictions_mw)

print("\n=======================================")
print(f"📊 PERFORMANCE METRICS (COMPETITION REPORT)")
print("=======================================")
print(f"Root Mean Square Error (RMSE): {rmse:.2f} MW")
print(f"Mean Absolute Error (MAE):     {mae:.2f} MW")
print("=======================================")

# 5. Generate Presentation-Ready Graph
os.makedirs('results', exist_ok=True)
plt.figure(figsize=(14, 6))
plt.plot(actual_mw[:100], label='Actual Grid Load (MW)', color='blue', linewidth=2)
plt.plot(predictions_mw[:100], label='AI Predicted Load (MW)', color='red', linestyle='dashed', linewidth=2)
plt.title('AI Load Forecasting Accuracy (First 100 Test Steps)', fontsize=16, fontweight='bold')
plt.xlabel('Time Steps', fontsize=12)
plt.ylabel('Power Load (MW)', fontsize=12)
plt.legend(loc='upper right', fontsize=12)
plt.grid(True, linestyle='--', alpha=0.7)

chart_path = 'results/evaluation_chart.png'
plt.savefig(chart_path, dpi=300)
print(f"📈 Visual evidence saved for judges at: {chart_path}")
