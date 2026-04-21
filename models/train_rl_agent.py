import os
import sys
import numpy as np
from stable_baselines3 import PPO
from stable_baselines3.common.evaluation import evaluate_policy
from stable_baselines3.common.monitor import Monitor

# Add both the parent directory AND the simulation folder to the Python path.
# This ensures that grid_gym_env.py can successfully find and import grid_env.py!
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'simulation')))

from simulation.grid_gym_env import GridBlackoutEnv

print("🚀 Starting Competition-Grade PPO Agent Training...")

# ==========================================
# 1. SETUP THE GYM ENVIRONMENT
# ==========================================
# We wrap the environment in a Monitor to automatically track the AI's success rate
log_dir = "results/rl_logs/"
os.makedirs(log_dir, exist_ok=True)

env = GridBlackoutEnv()
env = Monitor(env, log_dir)

print("✅ Grid Environment Loaded successfully.")

# ==========================================
# 2. INITIALIZE THE PPO AI (The Brain)
# ==========================================
# MlpPolicy means it uses a standard Neural Network to make decisions.
# verbose=1 prints the live training metrics to the terminal.
model = PPO("MlpPolicy", env, verbose=1, learning_rate=0.0003, n_steps=2048)

# ==========================================
# 3. TRAIN THE AGENT (The Hard Work)
# ==========================================
print("\n⏳ Commencing Training Phase. The AI is playing the simulation 50,000 times...")
# 50,000 steps is a solid baseline to prove the concept works without taking hours to train.
model.learn(total_timesteps=50000)

# ==========================================
# 4. SAVE THE AGENT
# ==========================================
model_path = "models/ppo_blackout_agent"
model.save(model_path)
print(f"\n🏆 Training Complete! The RL Agent has been saved to: {model_path}.zip")

# ==========================================
# 5. EVALUATE FOR THE JUDGES
# ==========================================
print("\n📊 Running Official Evaluation (10 Episodes)...")
# We test the trained agent 10 times to see its average score.
mean_reward, std_reward = evaluate_policy(model, env, n_eval_episodes=10)

print("=======================================")
print(f"RL AGENT PERFORMANCE METRICS")
print("=======================================")
print(f"Mean Reward: {mean_reward:.2f} +/- {std_reward:.2f}")
if mean_reward > 0:
    print("✅ Status: EXCELLENT. The AI is successfully stabilizing the grid!")
else:
    print("⚠️ Status: NEEDS MORE TRAINING. The AI is struggling with the blackouts.")
print("=======================================")

print("\n✅ Member A Week 7 Task is 100% DONE!")