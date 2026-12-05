# AI-Powered Grid Blackout Prevention System

A simulation-based smart-grid monitoring and blackout-prevention research project combining power-system simulation, AI-based load forecasting, reinforcement learning, fault classification, and a web-based monitoring dashboard.

> **Project type:** Academic Final Year Project (FYP)  
> **Operating scope:** Research and simulation prototype only. This software is not connected to a real electrical grid and must never be used to monitor, protect, or control an operational power system.

---

## Table of Contents

- [Overview](#overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [System Architecture](#system-architecture)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Installation and Setup](#installation-and-setup)
- [Running the Complete Local Demonstration](#running-the-complete-local-demonstration)
- [Running the Integrated AI Controller](#running-the-integrated-ai-controller)
- [Training and Evaluation](#training-and-evaluation)
- [Pretrained Models and Data](#pretrained-models-and-data)
- [Troubleshooting](#troubleshooting)
- [Known Limitations](#known-limitations)
- [Security and Public Repository Checklist](#security-and-public-repository-checklist)
- [License](#license)
- [Disclaimer](#disclaimer)

---

## Overview

The project explores how artificial intelligence techniques can support grid monitoring and blackout-prevention research in a simulated power network. It uses a simulated **IEEE 14-bus power network** and brings together the following components:

1. **Power-system simulation** – `pandapower` models grid behaviour and generates simulated measurements.
2. **Load forecasting** – a Long Short-Term Memory (LSTM) model estimates upcoming electrical load.
3. **Reinforcement-learning control** – a Proximal Policy Optimization (PPO) agent selects load-shedding actions within a Gymnasium environment.
4. **Fault classification** – a trained neural-network classifier identifies fault categories using scaled input features.
5. **Monitoring dashboard and login portal** – a Streamlit dashboard presents grid telemetry and predictions. A React + Vite login portal communicates with a Flask authentication API.

The repository contains both a live dashboard workflow and a separate integrated AI controller demonstration. These workflows are described separately below.

## Key Features

- Simulated IEEE 14-bus power-grid environment.
- Continuous generation of simulated grid measurements and event logs.
- LSTM-based electrical load forecasting.
- PPO-based load-shedding policy in a reinforcement-learning environment.
- Neural-network-based fault classification.
- Streamlit command-centre dashboard with live metrics, charts, and activity history.
- React + Vite login portal.
- Flask authentication API.
- Model training, evaluation, validation, stress-testing, and hyperparameter-tuning scripts.

## Technology Stack

| Component | Technologies |
|---|---|
| Programming languages | Python, JavaScript |
| Frontend | React, Vite, Tailwind CSS |
| Authentication API | Flask, Flask-CORS |
| Dashboard and visualisation | Streamlit, Plotly |
| Power-grid simulation | pandapower, NumPy, pandas |
| Machine learning | TensorFlow / Keras, scikit-learn |
| Reinforcement learning | Stable-Baselines3, Gymnasium, PyTorch |
| Data and model utilities | Joblib, CSV, JSON |

## System Architecture

The application is made up of separate services and scripts. For the local demonstration, start each component in its own terminal.

### Live dashboard workflow

```text
React + Vite Login Portal
http://localhost:5173
          |
          v
Flask Authentication API
http://localhost:5000
          |
          v
Streamlit Dashboard
http://localhost:8501
          ^
          |
     live_data/*.json
       ^          ^
       |          |
Grid Simulation  LSTM Predictor
stream_grid.py   live_predictor.py
```

The grid simulation generates simulated measurements and event information. The LSTM live predictor reads the generated measurements and writes prediction data. The Streamlit dashboard reads the runtime JSON data and displays the available information.

### Integrated AI controller workflow

```text
master_controller.py
       |
       +-- LSTM load forecasting
       |
       +-- PPO reinforcement-learning action
       |
       +-- Fault classification
       |
       +-- Terminal output
```

`master_controller.py` is a separate terminal-based demonstration. It loads the LSTM, PPO, and fault-classification models and runs its own simulation loop. It is not the same execution path as the live dashboard workflow.

## Repository Structure

The following is the intended high-level directory layout. Keep the directory names and model/data paths consistent with the Python scripts. If you change a path or filename, update the relevant script references as well.

```text
FYP-Grid-Blackout-Prevention/
│
├── dashboard/
│   ├── app.py
│   └── auth_api.py
│
├── data/
│   ├── competition_training_data.csv
│   ├── grid_simulation_fault.csv
│   ├── grid_simulation_results.csv
│   ├── processed_train_data.csv
│   └── simulation_data.csv
│
├── login-portal/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── package-lock.json
│
├── models/
│   ├── lstm_load_forecaster.h5
│   ├── fault_classifier.h5
│   ├── fault_encoder.pkl
│   ├── fault_scaler.pkl
│   ├── ppo_blackout_agent.zip
│   ├── live_predictor.py
│   ├── master_controller.py
│   ├── train_lstm.py
│   ├── train_rl_agent.py
│   ├── evaluate_model.py
│   └── ...
│
├── simulation/
│   ├── grid_env.py
│   ├── grid_gym_env.py
│   └── stream_grid.py
│
├── results/
│   ├── rl_logs/
│   └── ...
│
├── live_data/                 # Runtime-generated JSON files
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

`live_data/` and `results/` may be created or populated when the scripts run. The tree above describes the intended layout; check that your actual repository contains the required source files, datasets, and model files before sharing it.

## Prerequisites

Install the following software before setting up the project:

- **Git** – to clone the repository.
- **Python 3.10** – recommended for this project. The supplied Python bytecode files were generated for CPython 3.10; use a clean Python 3.10 virtual environment.
- **Node.js and npm** – required for the React/Vite login portal. Use a Node.js version supported by the Vite version specified in `login-portal/package.json`.
- **A modern web browser** – to access the local login portal and dashboard.

The AI and simulation libraries can require substantial disk space and memory. A CPU-only computer can run the simulation, although model loading and predictions may take longer.

## Installation and Setup

Run the following commands from a terminal. Unless a step says otherwise, commands should be run from the repository root directory.

### 1. Clone the repository

Replace `YOUR-USERNAME` with the GitHub account that hosts the repository.

```bash
git clone https://github.com/YOUR-USERNAME/FYP-Grid-Blackout-Prevention.git
cd FYP-Grid-Blackout-Prevention
```

### 2. Create a Python virtual environment

**Windows PowerShell:**

```powershell
py -3.10 -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell prevents activation, use Command Prompt:

```bat
.venv\Scripts\activate.bat
```

**macOS / Linux:**

```bash
python3.10 -m venv .venv
source .venv/bin/activate
```

### 3. Install Python dependencies

Make sure the virtual environment is activated and that your terminal is in the repository root:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Install frontend dependencies

From the repository root:

```bash
cd login-portal
npm install
```

After installation, return to the repository root when running the Python commands:

```bash
cd ..
```

Keep `node_modules/` out of Git. Commit `package-lock.json` so that other developers can install the frontend dependency tree consistently.

## Running the Complete Local Demonstration

The live dashboard workflow uses multiple processes. **Start each component in a separate terminal window.** Keep the Python virtual environment activated in terminals running Python commands.

### Terminal 1 – Flask authentication API

From the repository root:

```bash
python dashboard/auth_api.py
```

The API is expected to run at:

```text
http://localhost:5000
```

### Terminal 2 – React login portal

From the repository root:

```bash
cd login-portal
npm run dev
```

Open the local development URL printed by Vite. The default address is usually:

```text
http://localhost:5173
```

### Terminal 3 – Streamlit dashboard

From the repository root:

```bash
streamlit run dashboard/app.py
```

The dashboard is normally available at:

```text
http://localhost:8501
```

### Terminal 4 – Grid simulation

From the repository root:

```bash
python simulation/stream_grid.py
```

This script simulates grid conditions and continuously writes telemetry and activity-history data under `live_data/`.

### Terminal 5 – LSTM live predictor

From the repository root:

```bash
python models/live_predictor.py
```

The predictor reads the simulated measurements, generates load predictions, and writes prediction data for the dashboard. Allow the simulator to generate enough readings before expecting predictions to appear.

### Accessing the local application

- Login portal: `http://localhost:5173`
- Flask API: `http://localhost:5000`
- Streamlit dashboard: `http://localhost:8501`

Open the React login portal and use the local demonstration login flow to proceed to the dashboard. Do not use demonstration credentials or tokens as real authentication.

To stop a process, select its terminal and press **Ctrl + C**.

## Running the Integrated AI Controller

The integrated controller is a separate terminal-based demonstration that loads the LSTM forecaster, PPO agent, and fault classifier together.

From the repository root, with the Python virtual environment activated:

```bash
python models/master_controller.py
```

The script runs its own finite simulation loop and prints information such as the predicted load, reinforcement-learning action, voltage condition, and fault diagnosis in the terminal.

**Note:** This controller is separate from the live dashboard workflow. Its complete output stream is not currently described as being published to the Streamlit dashboard.

## Training and Evaluation

The `models/` directory contains scripts for model training, evaluation, validation, stress testing, and hyperparameter tuning.

Examples of commands to run from the repository root:

```bash
python models/train_lstm.py
python models/train_rl_agent.py
python models/evaluate_model.py
python models/advanced_evaluation.py
python models/validation_stress_test.py
python models/hyperparameter_tuning.py
```

Training may take considerably longer than running the pretrained models. Some scripts may create or overwrite model files and result logs. Back up the supplied pretrained models before running training scripts if you want to preserve the original model files and results.

## Pretrained Models and Data

The following pretrained files are identified as inputs to the integrated controller:

| File | Purpose |
|---|---|
| `models/lstm_load_forecaster.h5` | LSTM load-forecasting model |
| `models/ppo_blackout_agent.zip` | Stable-Baselines3 PPO agent |
| `models/fault_classifier.h5` | Fault-classification neural network |
| `models/fault_scaler.pkl` | Feature scaler used by the fault classifier |
| `models/fault_encoder.pkl` | Label encoder used to decode fault classes |

### PPO model archive

Keep the PPO archive named `ppo_blackout_agent.zip` inside the `models/` directory. Do not extract its internal files into the directory. The project scripts load it using:

```python
PPO.load("models/ppo_blackout_agent")
```

### Datasets and runtime files

The `data/` directory contains CSV datasets used by simulation, preprocessing, training, and evaluation. Runtime telemetry and prediction information are written as JSON files under `live_data/`. Logs and charts are stored under `results/` or other output directories used by the scripts.

Ensure that all required datasets and pretrained model files are present in the expected locations before running the relevant workflow. This README does not claim that every generated result or model can be recreated without the original data and compatible dependency versions.

## Troubleshooting

| Problem | What to check |
|---|---|
| `ModuleNotFoundError` | Confirm that the virtual environment is activated and that `python -m pip install -r requirements.txt` completed successfully. |
| Model file not found | Check that the required pretrained model is inside `models/` and that its filename matches the path used by the script. |
| CSV file not found | Run the command from the repository root and confirm that the required dataset exists in `data/`. |
| Dashboard shows no live readings | Confirm that `simulation/stream_grid.py` is running and that `live_data/sensor_readings.json` is being created or updated. |
| No AI prediction appears | Confirm that `models/live_predictor.py` is running, the LSTM model loads successfully, and new sensor readings are being generated. |
| React portal cannot reach Flask | Confirm that `dashboard/auth_api.py` is running on port `5000` and that the frontend is configured to use the correct API address. |
| Port already in use | Stop the process using the port or update the relevant service configuration and frontend URL consistently. |
| TensorFlow / Keras model-loading error | Check Python and TensorFlow/Keras compatibility. The dependency list is not fully version-pinned, so a fresh installation may require compatible package versions. |

## Known Limitations

- The live dashboard telemetry workflow and `master_controller.py` are separate execution paths. The controller runs the LSTM, PPO, and fault-classifier pipeline in the terminal; its complete output stream is not currently published to the Streamlit dashboard.
- The Flask authentication code uses an in-memory demonstration user and a demonstration token. It is intended for a local academic demonstration, not production authentication.
- The grid simulator is software-based. It does not connect to physical sensors or an operational electrical grid.
- Dependency versions in `requirements.txt` are not pinned. A fresh installation may require package-version adjustments depending on the Python version and operating system.

## Security and Public Repository Checklist

Before making the repository public:

- Review `dashboard/auth_api.py`, `dashboard/app.py`, and the frontend configuration for hardcoded credentials, tokens, API keys, or private information.
- Do not publish real passwords, API keys, private tokens, or personal data.
- The current dashboard access token is a fixed demonstration value and is not secure authentication. Do not deploy this login flow on the public internet as-is.
- Do not commit `.env` files, virtual environments (`.venv/`), `node_modules/`, Python cache folders, or private datasets.
- Check that you have permission to publish the source code, datasets, model weights, and other materials included in the repository.
- Review the licence terms of third-party datasets, pretrained models, and dependencies. The project's MIT licence does not replace or override third-party licences.

## License

Copyright (c) 2026 [Your Full Legal Name]

This project is licensed under the **MIT License**. You may use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the software, subject to the conditions of the MIT License.

The copyright notice and permission notice must be included in all copies or substantial portions of the software.

See the [`LICENSE`](LICENSE) file for the complete licence terms.

Third-party libraries, datasets, pretrained models, and externally sourced materials may be subject to their own licences and usage restrictions. Check their respective terms before using or redistributing them.

## Disclaimer

This project is developed for academic research, learning, and simulation purposes only. All grid operations and results are simulated. The system is not certified, validated, or designed for real-world power-grid operation, protection, or control.

---

**Developed as an Academic Final Year Project – AI-Powered Grid Blackout Prevention System.**
