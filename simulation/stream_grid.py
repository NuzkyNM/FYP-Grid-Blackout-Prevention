import time
import json
import os
import numpy as np
import pandapower as pp
import grid_env  # Your Phase 1 grid setup
from datetime import datetime

print("🚀 Starting Endless Live Grid Simulation...")

# 1. Setup Data Folders (use 'live_data' at project root, not 'data/live_data')
os.makedirs('live_data', exist_ok=True)
json_path = 'live_data/sensor_readings.json'
full_log_path = 'live_data/full_log.json'

# 2. Initialize Grid
net = grid_env.create_grid()
base_load = net.load['p_mw'].copy()  # Remember the normal healthy loads
step = 0

# Load existing full log if present (to continue appending)
if os.path.exists(full_log_path):
    try:
        with open(full_log_path, 'r') as f:
            full_log = json.load(f)
    except (json.JSONDecodeError, IOError):
        full_log = []
else:
    full_log = []

while True:
    step += 1
    cycle_step = step % 60  # This makes the behavior loop every 60 steps!

    # ==========================================
    # 🌟 THE ENDLESS STORYLINE (Loops every 60 steps)
    # ==========================================
    
    if cycle_step < 20:
        # PHASE 1: Normal Operation (Wavy, realistic data)
        net.line['in_service'] = True
        # Fluctuate load randomly by +/- 5%
        net.load['p_mw'] = base_load * np.random.uniform(0.95, 1.05)
        status = "Stable"
        
    elif cycle_step < 30:
        # PHASE 2: Danger Zone (Load starts spiking up)
        net.load['p_mw'] = base_load * np.random.uniform(1.2, 1.8)
        status = "Warning: High Demand"
        
    elif cycle_step < 40:
        # PHASE 3: Massive Fault! (Lines break, Load goes extreme)
        net.line.loc[1, 'in_service'] = False  # Break Line 1
        net.line.loc[2, 'in_service'] = False  # Break Line 2
        net.load['p_mw'] = base_load * 3.5     # 350% Load Spike to force a crash!
        status = "CRITICAL FAULT"
        
    else:
        # PHASE 4: Healing & Recovery
        net.line['in_service'] = True          # Repair lines
        net.load['p_mw'] = base_load * 0.5     # Slowly bring power back online (50%)
        status = "Recovering"

    # ==========================================
    # ⚡ RUN PHYSICS & EXPORT DATA
    # ==========================================
    try:
        pp.runpp(net)
        total_load = net.res_load.p_mw.sum()
        avg_voltage = net.res_bus.vm_pu.mean()
        
        # Override status if voltage drops dangerously low
        if avg_voltage < 0.95:
            status = "Unstable (Low Voltage)"
            
        # Get bus voltages as list
        bus_voltages = net.res_bus.vm_pu.tolist()
            
    except pp.LoadflowNotConverged:
        # Total Blackout! Physics Engine Crashed
        total_load = 0.0
        avg_voltage = 0.0
        status = "BLACKOUT"
        bus_voltages = [0.0] * len(net.bus)  # placeholder

    # ==========================================
    # 📝 PREPARE LOG ENTRY
    # ==========================================
    current_date = datetime.now().strftime("%Y-%m-%d")
    current_time = time.strftime("%H:%M:%S")
    
    # Determine affected buses (voltage < 0.95)
    affected_buses = [str(i) for i, v in enumerate(bus_voltages) if v < 0.95]
    affected_buses_str = ", ".join(affected_buses) if affected_buses else "None"

    # ==========================================
    # 💾 SAVE CURRENT DATA PACKET (for real-time dashboard)
    # ==========================================
    data_packet = {
        "step": step,
        "timestamp": current_time,
        "load_mw": round(float(total_load), 2),           # key used by dashboard
        "voltage_pu": round(float(avg_voltage), 4),      # key used by dashboard
        "status": status,
        "bus_voltages": [round(v, 4) for v in bus_voltages],  # added for affected buses
        "lines_inactive": net.line[~net.line['in_service']].index.tolist()
    }

    with open(json_path, 'w') as f:
        json.dump(data_packet, f)

    # ==========================================
    # 📋 APPEND TO FULL LOG (for Activity Log history)
    # ==========================================
    log_entry = {
        "Date": current_date,
        "Time": current_time,
        "Step": str(step),
        "Load (MW)": round(float(total_load), 2),
        "Affected Bus(es)": affected_buses_str,
        "Status": status
    }

    full_log.append(log_entry)
    # Keep only last 2000 entries to avoid huge file
    if len(full_log) > 2000:
        full_log = full_log[-2000:]

    with open(full_log_path, 'w') as f:
        json.dump(full_log, f, indent=2)

    # Print to terminal so you can see it working
    print(f"Step {step:03d} | Load: {total_load:05.1f} MW | Volt: {avg_voltage:.4f} p.u. | {status}")
    
    time.sleep(2)  # Wait 2 seconds before the next step