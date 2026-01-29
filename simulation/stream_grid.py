
import time
import json
import os
import numpy as np
import pandapower as pp
import grid_env  # We import your Week 3 work!

def run_stream(interval=2):
    print(f"--- 📡 STARTING VIRTUAL IOT STREAM (Updates every {interval}s) ---")
    print("Press Ctrl+C to stop the stream.\n")

    # 1. Initialize the Grid
    net = grid_env.create_grid()
    step = 0
    
    # Create a folder for live data if it doesn't exist
    if not os.path.exists('live_data'):
        os.makedirs('live_data')

    try:
        while True:
            # --- A. Get Conditions for this "Second" ---
            # We use the step counter to simulate time passing
            load_factor = grid_env.get_load_profile(step)
            
            # Update grid load
            # Note: In a real loop, we reset/update base values. 
            # Here we just apply the factor to the current state for the demo.
            net.load['p_mw'] = net.load['p_mw'] * load_factor

            # --- B. Random Fault Injection (The Chaos) ---
            # 5% chance of a fault happening after step 10
            fault_active = 0
            if step > 10 and np.random.rand() < 0.05:
                net.line.loc[1, 'in_service'] = False
                fault_active = 1
                print(f"⚠️  FAULT INJECTED at Step {step}!")
            else:
                # Auto-repair the line so the stream continues smoothly
                net.line.loc[1, 'in_service'] = True

            # --- C. Run Physics ---
            try:
                pp.runpp(net)
                avg_voltage = net.res_bus.vm_pu.mean()
                total_load = net.res_load.p_mw.sum()
                
                status = "Stable"
                if avg_voltage < 0.90:
                    status = "Unstable"
                    
            except pp.LoadflowNotConverged:
                status = "Blackout"
                avg_voltage = 0.0
                total_load = 0.0

            # --- D. "Broadcast" the Data ---
            # Instead of a CSV, we save a JSON file that overwrites itself.
            # The Dashboard will read this file instantly.
            data_packet = {
                "step": step,
                "timestamp": time.strftime("%H:%M:%S"),
                "load_mw": round(total_load, 2),
                "voltage_pu": round(avg_voltage, 4),
                "status": status,
                "fault": fault_active
            }

            # Save to file (This mimics sending data to a cloud/database)
            with open('live_data/sensor_readings.json', 'w') as f:
                json.dump(data_packet, f)

            # Print to terminal
            print(f"Step {step} | Time: {data_packet['timestamp']} | Load: {data_packet['load_mw']} MW | Volt: {data_packet['voltage_pu']} | {status}")

            # --- E. Wait for next tick ---
            step += 1
            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n🛑 Stream stopped by user.")

if __name__ == "__main__":
    run_stream()