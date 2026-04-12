"""
workload/generator.py
Generates synthetic serverless invocation timestamps using Poisson arrivals
(inter-arrival times drawn from exponential distribution).
"""

import numpy as np
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from experiments.config import ARRIVAL_RATES, MIN_INVOCATIONS


def generate_timestamps(arrival_rate: float, n_invocations: int, seed: int = 42) -> np.ndarray:
    """
    Generate arrival timestamps for a Poisson process.

    Args:
        arrival_rate: Mean arrival rate in invocations/second.
        n_invocations: Number of invocation timestamps to generate.
        seed: Random seed for reproducibility.

    Returns:
        Sorted numpy array of arrival timestamps (seconds from t=0).
    """
    rng = np.random.default_rng(seed)
    # Inter-arrival times ~ Exp(1/arrival_rate)
    inter_arrivals = rng.exponential(scale=1.0 / arrival_rate, size=n_invocations)
    timestamps = np.cumsum(inter_arrivals)
    return timestamps


def generate_all_workloads(n_invocations: int = MIN_INVOCATIONS, seed: int = 42) -> dict:
    """
    Generate workloads for all configured arrival rates.

    Returns:
        Dict mapping arrival_rate -> timestamps array.
    """
    workloads = {}
    for rate in ARRIVAL_RATES:
        workloads[rate] = generate_timestamps(rate, n_invocations, seed=seed)
    return workloads


if __name__ == "__main__":
    print("=" * 60)
    print("Workload Generator — Poisson Arrival Timestamps")
    print("=" * 60)

    workloads = generate_all_workloads()

    for rate in ARRIVAL_RATES:
        ts = workloads[rate]
        rate_per_hr = rate * 3600
        print(f"\nArrival rate: {rate_per_hr:.0f} req/hr  ({rate:.6f} req/s)")
        print(f"Total invocations: {len(ts):,}")
        print(f"Simulation span: {ts[-1]/3600:.2f} hours")
        print(f"First 20 timestamps (seconds):")
        print("  " + ", ".join(f"{t:.2f}" for t in ts[:20]))

    print("\n" + "=" * 60)
    print("Workload generation complete.")
