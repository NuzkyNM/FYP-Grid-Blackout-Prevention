
import time
import json
import os
import numpy as np
import pandapower as pp
import grid_env  # Imports your Week 3 logic

def run_stream(interval=2):
    print(f"--- 📡 STARTING VIRTUAL IOT STREAM (Updates every {interval}s) ---")
    print("Press Ctrl+C to stop the stream.\n")

    net = grid_env.create_grid()
    step = 0
    
    # Fault state tracking
    fault_active_counter = 0 
    FAULT_DURATION = 5  # Fault lasts for 5 steps (10 seconds)

    if not os.path.exists('live_data'):
        os.makedirs('live_data')

    try:
        while True:
            # --- A. Load Profile ---
            load_factor = grid_env.get_load_profile(step)
            net.load['p_mw'] = net.load['p_mw'] * load_factor

            # --- B. Smart Fault Injection ---
            # If fault is already active, count down
            if fault_active_counter > 0:
                fault_active_counter -= 1
                net.line.loc[1, 'in_service'] = False # Keep line broken
                is_fault = 1
                print(f"⚠️  Fault Active! Remaining steps: {fault_active_counter}")
                
            # If no fault, small chance to start one
            elif step > 10 and np.random.rand() < 0.05:
                fault_active_counter = FAULT_DURATION
                net.line.loc[1, 'in_service'] = False
                is_fault = 1
                print(f"💥 FAULT INJECTED at Step {step}!")
            
            # Normal operation
            else:
                net.line.loc[1, 'in_service'] = True
                is_fault = 0

            # --- C. Physics Calculation ---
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

            # --- D. Atomic Broadcast (Safe Write) ---
            data_packet = {
                "step": step,
                "timestamp": time.strftime("%H:%M:%S"),
                "load_mw": round(total_load, 2),
                "voltage_pu": round(avg_voltage, 4),
                "status": status,
                "fault": is_fault
            }

            # Write to temp file first, then rename (Atomic operation)
            temp_file = 'live_data/sensor_readings.tmp'
            final_file = 'live_data/sensor_readings.json'
            
            with open(temp_file, 'w') as f:
                json.dump(data_packet, f)
            
            # This instant rename prevents "half-written" file errors in the AI reader
            os.replace(temp_file, final_file)

            print(f"Step {step} | Time: {data_packet['timestamp']} | Load: {data_packet['load_mw']} MW | Volt: {data_packet['voltage_pu']} | {status}")

            step += 1
            time.sleep(interval)

    except KeyboardInterrupt:
        print("\n🛑 Stream stopped by user.")

if __name__ == "__main__":
    run_stream()