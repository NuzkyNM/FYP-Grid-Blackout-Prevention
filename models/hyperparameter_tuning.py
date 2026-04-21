import pandas as pd
import numpy as np
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import LSTM, Dense, Dropout
from tensorflow.keras.optimizers import Adam
from sklearn.preprocessing import MinMaxScaler
import keras_tuner as kt

print("🚀 Starting Automated Hyperparameter Optimization...")

# 1. Prepare Data
df = pd.read_csv('data/simulation_data.csv')
scaler = MinMaxScaler(feature_range=(0, 1))
scaled_data = scaler.fit_transform(df[['load_mw']].values)

SEQ_LENGTH = 24
X, y = [], []
for i in range(len(scaled_data) - SEQ_LENGTH):
    X.append(scaled_data[i:(i + SEQ_LENGTH)])
    y.append(scaled_data[i + SEQ_LENGTH])

X, y = np.array(X), np.array(y)
split_index = int(len(X) * 0.8)
X_train, X_test = X[:split_index], X[split_index:]
y_train, y_test = y[:split_index], y[split_index:]

# 2. Define the Tuning Function
def build_model(hp):
    model = Sequential()
    
    # Let the Tuner test different neuron counts (32, 64, or 96)
    model.add(LSTM(
        units=hp.Int('units_layer_1', min_value=32, max_value=96, step=32),
        return_sequences=True,
        input_shape=(SEQ_LENGTH, 1)
    ))
    
    # Let the Tuner test different dropout rates (0.1 to 0.3)
    model.add(Dropout(hp.Float('dropout_1', min_value=0.1, max_value=0.3, step=0.1)))
    
    model.add(LSTM(
        units=hp.Int('units_layer_2', min_value=16, max_value=64, step=16),
        return_sequences=False
    ))
    model.add(Dropout(hp.Float('dropout_2', min_value=0.1, max_value=0.3, step=0.1)))
    
    model.add(Dense(25, activation='relu'))
    model.add(Dense(1))
    
    # Let the Tuner test different Learning Rates for the Adam Optimizer
    learning_rate = hp.Choice('learning_rate', values=[1e-2, 1e-3, 1e-4])
    
    model.compile(optimizer=Adam(learning_rate=learning_rate), loss='mean_squared_error')
    return model

# 3. Setup the Keras Tuner (RandomSearch)
tuner = kt.RandomSearch(
    build_model,
    objective='val_loss',
    max_trials=5, # It will test 5 completely different architectures
    executions_per_trial=1,
    directory='models/tuning_dir',
    project_name='lstm_grid_optimization'
)

# 4. Execute the Search
print("⏳ Commencing Grid Search. Testing 5 different neural architectures...")
tuner.search(X_train, y_train, epochs=10, validation_data=(X_test, y_test), verbose=1)

# 5. Extract the Winner
best_hps = tuner.get_best_hyperparameters(num_trials=1)[0]

print("\n=======================================")
print("🏆 OPTIMIZATION COMPLETE - BEST ARCHITECTURE FOUND")
print("=======================================")
print(f"- Optimal Layer 1 Neurons: {best_hps.get('units_layer_1')}")
print(f"- Optimal Layer 2 Neurons: {best_hps.get('units_layer_2')}")
print(f"- Optimal Learning Rate:   {best_hps.get('learning_rate')}")
print("=======================================")
print("If these numbers are vastly different from Week 6, update train_lstm.py and retrain!")
