import pandapower as pp
import pandapower.networks as nw
import pandas as pd
import numpy as np
import os

def create_grid():
    # Load the standard IEEE 14-bus system
    net = nw.case14()
    return net

def run_simulation(steps=24):
    """
    Runs a simulation for 'steps' hours.
    It randomly fluctuates the load to mimic real usage patterns.
    """
    net = create_grid()
    
    # Store results here
    results = []

    print(f"Starting simulation for {steps} steps...")

    for i in range(steps):
        # 1. Randomly fluctuate the load (simulate people turning on/off lights)
        # We multiply the original load by a random factor between 0.8 (low) and 1.2 (high)
        random_factor = np.random.uniform(0.8, 1.2)
        net.load['p_mw'] = net.load['p_mw'] * random_factor
        
        try:
            # 2. Run Power Flow
            pp.runpp(net)
            
            # 3. Capture Data (Average Voltage and Total Load)
            # vm_pu is Voltage Magnitude per unit. p_mw is Active Power in MW.
            avg_voltage = net.res_bus.vm_pu.mean()
            total_load = net.res_load.p_mw.sum()
            
            # 4. Check for "Blackout" condition (Voltage too low)
            status = "Stable"
            if avg_voltage < 0.95:
                status = "Unstable"
            
            results.append({
                "step": i,
                "total_load_mw": total_load,
                "avg_voltage_pu": avg_voltage,
                "status": status
            })
            
        except pp.LoadflowNotConverged:
            # This happens if the grid crashes completely
            results.append({
                "step": i,
                "total_load_mw": 0,
                "avg_voltage_pu": 0,
                "status": "Blackout"
            })

    # Create a DataFrame
    df = pd.DataFrame(results)
    return df

if __name__ == "__main__":
    # Run for 24 hours
    simulation_data = run_simulation(24)
    
    # Print sample
    print(simulation_data.head())
    
    # Save to CSV for Member B (Data Analyst)
    # Check if 'data' folder exists, if not create it
    if not os.path.exists('data'):
        os.makedirs('data')
        
    simulation_data.to_csv('data/grid_simulation_results.csv', index=False)
    print("\nData saved to 'data/grid_simulation_results.csv'")