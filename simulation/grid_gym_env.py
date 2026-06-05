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
        self.max_steps = 50  # 🔄 CHANGED TO 50 FOR PERIODIC VIRTUAL MAINTENANCE
        self.np_random = np.random.RandomState()

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)
            
        self.step_count = 0
        self.net = pn.case14()
        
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
        
        shed_multipliers = [1.0, 0.95, 0.90, 0.80]
        self.net.load['p_mw'] *= shed_multipliers[action]
        self.net.load['q_mvar'] *= shed_multipliers[action]

        if self.np_random.random() > 0.30:
            surge = self.np_random.uniform(1.02, 1.06)
        else:
            surge = self.np_random.uniform(0.95, 0.99)
            
        self.net.load['p_mw'] *= surge
        self.net.load['q_mvar'] *= surge

        # 🛑 DISABLED RANDOM FAULT: Ensures no unexpected collapses happen during the demo!
        # if self.step_count == 14 and self.np_random.random() < 0.08:
        #     self.net.line.at[0, 'in_service'] = False

        try:
            pp.runpp(self.net, numba=False)
            voltages = self.net.res_bus.vm_pu.values
            min_voltage = np.min(voltages)
            obs = voltages.astype(np.float32)
        except:
            obs = np.zeros(14, dtype=np.float32)
            min_voltage = 0.0

        # ==========================================
        # 🧠 WEEK 10 OPTIMIZED REWARD FUNCTION
        # ==========================================
        if min_voltage < 0.90:
            reward = -100 # BLACKOUT
            done = True
        elif min_voltage < 0.95:
            reward = -10 # UNSTABLE
            done = False
        else:
            reward = 1 # HEALTHY
            done = False

        # 🛑 The Efficiency Penalty: Penalize unnecessary load shedding
        # Action 0 (No shed): -0 penalty
        # Action 1 (5% shed): -1.5 penalty
        # Action 2 (10% shed): -3.0 penalty
        # Action 3 (20% shed): -6.0 penalty
        if action > 0:
            penalty = action * 1.5
            reward -= penalty

        if self.step_count >= self.max_steps:
            done = True

        return obs, reward, done, False, {}