import pandapower as pp
import pandapower.networks as nw
import pandas as pd
import numpy as np
import os

def create_grid():
    # Load the standard IEEE 14-bus system
    net = nw.case14()
    return net

def get_load_profile(step):
    """
    Returns a load multiplier based on the time of day.
    """
    hour = step % 24
    if 0 <= hour < 7:  # Night
        return np.random.uniform(0.6, 0.8)
    elif 18 <= hour < 22:  # Peak Evening
        return np.random.uniform(1.1, 1.3)
    else:  # Normal Day
        return np.random.uniform(0.9, 1.1)

def run_simulation(steps=24, fault_time=None):
    """
    Runs the simulation loop.
    steps: How many hours to simulate.
    fault_time: The specific step (hour) to break a line.
    """
    net = create_grid()
    results = []

    print(f"Starting simulation for {steps} steps...")
    if fault_time:
        print(f"⚠️  WARNING: Fault scheduled at Step {fault_time}")

    for i in range(steps):
        # --- 1. Apply Dynamic Load (From Step 2) ---
        load_factor = get_load_profile(i)
        net.load['p_mw'] = net.load['p_mw'] * load_factor
        
        # --- 2. Inject Fault (Step 3 Logic) ---
        # If the current step matches our scheduled fault time...
        if fault_time is not None and i == fault_time:
            print(f"⚡ FAULT INJECTED at Step {i}: Disconnecting Line 1")
            
            # This is the Pandapower command to "cut" the line.
            # We select Line index 1 and set its service status to False.
            net.line.loc[1, 'in_service'] = False 

        try:
            # --- 3. Run Power Flow ---
            pp.runpp(net)
            
            # --- 4. Collect Data ---
            avg_voltage = net.res_bus.vm_pu.mean()
            total_load = net.res_load.p_mw.sum()
            
            # --- 5. Determine Grid Status ---
            status = "Stable"
            # If voltage drops below 0.90 p.u., it's a critical drop/instability
            if avg_voltage < 0.90:
                status = "Unstable"
            
            results.append({
                "step": i,
                "hour": i % 24,
                "load_factor": round(load_factor, 2),
                "total_load_mw": round(total_load, 2),
                "avg_voltage_pu": round(avg_voltage, 4),
                "status": status,
                # We record if the fault is active (1) or not (0) for the AI to see
                "fault_active": 1 if (fault_time is not None and i >= fault_time) else 0
            })
            
        except pp.LoadflowNotConverged:
            # If the fault is too severe, the math fails (Blackout).
            # We must catch this error so the script doesn't crash.
            print(f"❌ BLACKOUT detected at Step {i}!")
            results.append({
                "step": i,
                "hour": i % 24,
                "load_factor": 0,
                "total_load_mw": 0,
                "avg_voltage_pu": 0,
                "status": "Blackout",
                "fault_active": 1
            })

    return pd.DataFrame(results)

if __name__ == "__main__":
    # Test Run: Simulate 48 hours, with a fault occurring at Hour 35
    df = run_simulation(steps=48, fault_time=35)
    
    # Save the data for Member B (Data Analyst)
    if not os.path.exists('data'):
        os.makedirs('data')
    df.to_csv('data/grid_simulation_fault.csv', index=False)
    
    print("\n--- Simulation Complete ---")
    # Show the data around the fault time to verify it worked
    print(df.iloc[33:40])