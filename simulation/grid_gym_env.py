import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandapower as pp
import pandapower.networks as pn

class GridBlackoutEnv(gym.Env):
    def __init__(self):
        super(GridBlackoutEnv, self).__init__()
        self.observation_space = spaces.Box(low=0.0, high=2.0, shape=(14,), dtype=np.float32)
        self.action_space = spaces.Discrete(4)
        self.max_steps = 24
        # We don't need to manually define the RNG here anymore.
        # Gymnasium handles it automatically behind the scenes!

    def reset(self, seed=None, options=None):
        # This single line handles all the seeding correctly for the modern Gymnasium API
        super().reset(seed=seed)
            
        self.step_count = 0
        self.net = pn.case14()
        
        # Start the day with slight variance
        stress_factor = self.np_random.uniform(1.05, 1.15)
        self.net.load['p_mw'] *= stress_factor
        self.net.load['q_mvar'] *= stress_factor 
        
        try:
            pp.runpp(self.net, numba=False)
            obs = self.net.res_bus.vm_pu.values.astype(np.float32)
        except:
            obs = np.ones(14, dtype=np.float32)

        return obs, {}

    def step(self, action):
        self.step_count += 1
        
        # 1. AI Load Shedding Decision
        shed_multipliers = [1.0, 0.95, 0.90, 0.80]
        self.net.load['p_mw'] *= shed_multipliers[action]
        self.net.load['q_mvar'] *= shed_multipliers[action]

        # 2. STATISTICAL WEATHER VARIANCE
        # 70% chance the load spikes (Heatwave), 30% chance it drops (Cooling)
        # Replaced .rand() with .random() to match the modern numpy API
        if self.np_random.random() > 0.30:
            surge = self.np_random.uniform(1.02, 1.06)
        else:
            surge = self.np_random.uniform(0.95, 0.99)
            
        self.net.load['p_mw'] *= surge
        self.net.load['q_mvar'] *= surge

        # 3. "BLACK SWAN" HARDWARE FAILURE
        # 8% chance of a catastrophic line break at hour 14.
        if self.step_count == 14 and self.np_random.random() < 0.08:
            self.net.line.at[0, 'in_service'] = False

        # 4. Calculate Physics
        try:
            pp.runpp(self.net, numba=False)
            voltages = self.net.res_bus.vm_pu.values
            min_voltage = np.min(voltages)
            obs = voltages.astype(np.float32)
        except:
            # Grid collapse (Power flow did not converge)
            obs = np.zeros(14, dtype=np.float32)
            min_voltage = 0.0

        # 5. Reward Logic
        if min_voltage < 0.90:
            reward = -100 # BLACKOUT
            done = True
        elif min_voltage < 0.95:
            reward = -10 # WARNING/UNSTABLE
            done = False
        else:
            reward = 1 # HEALTHY
            done = False

        if self.step_count >= self.max_steps:
            done = True

        return obs, reward, done, False, {}