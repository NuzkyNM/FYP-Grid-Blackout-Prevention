import time
import json
import os
import pandapower as pp
import numpy as np
from datetime import datetime
import grid_env 

def stream_grid_data():
    print("🔌 Starting Supervisor Demo: Grid Streamer...")
    step = 1
    
    # Ensure our data folder exists
    if not os.path.exists('live_data'):
        os.makedirs('live_data')

    while True:
        # 1. Get a fresh grid state every step so we can easily fix it later
        net = grid_env.create_grid()
        
        # Add a tiny bit of random noise so the graph looks "live" and realistic
        noise_factor = np.random.uniform(0.97, 1.03)
        net.load['p_mw'] *= noise_factor
        
        # ==========================================
        # 🎬 THE SUPERVISOR DEMO TIMELINE 🎬
        # ==========================================
        
        # THE CRISIS: Steps 16 to 30
        if 16 <= step <= 30:
            # Severely damage the grid (Disconnect 2 major lines)
            net.line.loc[1, 'in_service'] = False
            net.line.loc[2, 'in_service'] = False
            
            # Spike the load by 60% to force a massive voltage drop
            net.load['p_mw'] *= 1.6 
            
            if step == 16:
                print("\n💥 [DEMO EVENT] Major fault injected! Lines 1 & 2 severed. Load spiked.")
        
        # THE RECOVERY: Step 31
        if step == 31:
            print("\n🛠️ [DEMO EVENT] Grid repaired! Lines restored. Load returning to normal.")

        # ==========================================
        
        # 2. Run Physics Simulation
        try:
            pp.runpp(net)
            voltages = net.res_bus.vm_pu.values
            min_volt = np.min(voltages)
            avg_volt = np.mean(voltages)
            total_load = np.sum(net.res_load.p_mw.values)
            
            # Determine Status for Dashboard
            if min_volt < 0.90:
                status = "Blackout"
            elif min_volt < 0.95:
                status = "Unstable"
            else:
                status = "Stable"
                
        except pp.LoadflowNotConverged:
            # If the grid completely dies (Cascading failure)
            avg_volt = 0.0
            total_load = 0.0
            status = "Blackout"

        # 3. Save Data for Dashboard and AI Predictor
        data = {
            "step": step,
            "timestamp": datetime.now().strftime("%H:%M:%S"),
            "load_mw": round(float(total_load), 2),
            "voltage_pu": round(float(avg_volt), 4),
            "status": status
        }

        # Write data cleanly
        temp_file = 'live_data/sensor_readings_tmp.json'
        final_file = 'live_data/sensor_readings.json'
        
        with open(temp_file, 'w') as f:
            json.dump(data, f)
        os.replace(temp_file, final_file)

        # 4. Terminal Output
        marker = "🔴" if status != "Stable" else "🟢"
        print(f"Step {step:02d} | Time: {data['timestamp']} | Load: {data['load_mw']:>6.2f} MW | Volt: {data['voltage_pu']:.4f} p.u. | {marker} {status}")

        step += 1
        time.sleep(2) # 2 seconds per tick

if __name__ == "__main__":
    stream_grid_data()