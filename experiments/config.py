"""
experiments/config.py
Centralized configuration for all simulation experiments.
"""

# Arrival rates (invocations per second)
ARRIVAL_RATES = [5 / 3600, 10 / 3600, 20 / 3600]

# Container expiration thresholds (seconds of idle time before container is evicted)
EXPIRATION_THRESHOLDS = [600, 300]

# Service rates (invocations per second)
WARM_SERVICE_RATE = 1 / 1.991   # Warm start: mean 1.991s latency
COLD_SERVICE_RATE = 1 / 2.244   # Cold start: mean 2.244s latency

# Minimum invocations per simulation run
MIN_INVOCATIONS = 10_000

# Random seed for reproducibility
RANDOM_SEED = 42

# Results directory
import os
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESULTS_BASELINE_DIR = os.path.join(BASE_DIR, "results", "baseline_data")
RESULTS_CONTROLLER_DIR = os.path.join(BASE_DIR, "results", "controller_data")
GRAPHS_DIR = os.path.join(BASE_DIR, "graphs")
