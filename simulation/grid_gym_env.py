import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandapower as pp
import grid_env  # Imports your existing Phase 1 physics

class GridBlackoutEnv(gym.Env):
    """
    Custom Environment following the Gymnasium interface.
    The RL agent learns to shed load to keep the grid voltage stable.
    """
    metadata = {'render.modes': ['human']}

    def __init__(self):
        super(GridBlackoutEnv, self).__init__()
        
        # 1. Setup the Grid using Phase 1 code
        self.net = grid_env.create_grid()
        self.num_buses = len(self.net.bus)
        self.current_step = 0
        
        # 2. Define Action Space
        # 0 = Do Nothing
        # 1 to N = Shed 20% load at a specific load bus
        self.load_indices = self.net.load.bus.values
        self.action_space = spaces.Discrete(len(self.load_indices) + 1)

        # 3. Define Observation Space (Voltages)
        self.observation_space = spaces.Box(
            low=0.0, high=2.0, shape=(self.num_buses,), dtype=np.float32
        )

    def reset(self, seed=None, options=None):
        """Resets the grid to a fresh state."""
        super().reset(seed=seed)
        self.net = grid_env.create_grid()
        self.current_step = 0
        
        try:
            pp.runpp(self.net)
            obs = self.net.res_bus.vm_pu.values.astype(np.float32)
        except:
            obs = np.ones(self.num_buses, dtype=np.float32)
            
        return obs, {}

    def step(self, action):
        """Agent takes an action, environment reacts."""
        self.current_step += 1
        reward = 0
        terminated = False 
        truncated = False  

        # --- A. EXECUTE ACTION ---
        if action > 0:
            bus_index = self.load_indices[action-1]
            load_id = self.net.load[self.net.load.bus == bus_index].index[0]
            current_load = self.net.load.at[load_id, 'p_mw']
            self.net.load.at[load_id, 'p_mw'] = current_load * 0.8 # Shed 20%
            reward -= 0.1  # Small penalty for turning off power

        # --- B. INJECT RANDOM FAULT (At step 10) ---
        if self.current_step == 10: 
            self.net.line.loc[1, 'in_service'] = False

        # --- C. RUN PHYSICS & CALCULATE REWARD ---
        try:
            pp.runpp(self.net)
            voltages = self.net.res_bus.vm_pu.values
            min_voltage = np.min(voltages)
            
            if min_voltage < 0.90:
                reward -= 100 # Huge penalty for Blackout
                terminated = True
            elif min_voltage < 0.95:
                reward -= 5 # Penalty for Unstable Voltage
            else:
                reward += 1 # Positive reward for Stable Grid

        except pp.LoadflowNotConverged:
            voltages = np.zeros(self.num_buses)
            reward -= 100
            terminated = True

        if self.current_step >= 25:
            truncated = True

        return voltages.astype(np.float32), reward, terminated, truncated, {}

# --- TEST SCRIPT ---
if __name__ == "__main__":
    print("--- 🚀 Testing Member A's RL Gym Environment ---")
    env = GridBlackoutEnv()
    obs, _ = env.reset()
    
    print(f"Initial State (Voltages):\n{obs}\n")
    print("Simulating 5 random AI actions...")
    
    for i in range(5):
        action = env.action_space.sample()
        obs, reward, done, _, _ = env.step(action)
        print(f"Step {i+1} | Action: {action} | Reward: {reward:.2f} | GameOver: {done}")
        if done: break
    print("\n✅ Member A Week 5 Task Complete: RL Gym Ready!")