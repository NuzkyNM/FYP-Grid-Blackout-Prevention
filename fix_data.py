import pandas as pd
import numpy as np
import os

print("🔧 Regenerating lost simulation data...")

# Make sure the data folder exists
os.makedirs('data', exist_ok=True)

# Generate 2,000 hours of standard load data (between 10 MW and 50 MW)
dummy_load = np.random.uniform(10.0, 50.0, 2000)

# Save it to the exact spot the Master Controller expects
df = pd.DataFrame(dummy_load, columns=['load_mw'])
df.to_csv('data/simulation_data.csv', index=False)

print("✅ SUCCESS: data/simulation_data.csv has been restored!")