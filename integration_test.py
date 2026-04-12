"""
integration_test.py
Validates PrewarmController end-to-end using simulated Poisson arrivals.
Low arrival rate (5 req/hr) should trigger more pings than high rate (20 req/hr).
"""
import random
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from controller.prewarm_controller import PrewarmController


def generate_poisson_timestamps(rate_per_hour, n=50, seed=42):
    """Generate n Poisson arrival timestamps (seconds) for a given rate."""
    rng = random.Random(seed)
    rate_per_sec = rate_per_hour / 3600.0
    timestamps = []
    t = 0.0
    for _ in range(n):
        iat = rng.expovariate(rate_per_sec)
        t += iat
        timestamps.append(t)
    return timestamps


def run_scenario(rate_per_hour, n=50, expiration_threshold=600, safety_factor=0.8, seed=42):
    controller = PrewarmController(
        endpoint_url="SIMULATION",
        expiration_threshold=expiration_threshold,
        safety_factor=safety_factor,
    )
    timestamps = generate_poisson_timestamps(rate_per_hour, n=n, seed=seed)
    for ts in timestamps:
        controller.process_invocation(ts)
    return controller.get_ping_count(), controller.get_average_iat()


if __name__ == "__main__":
    pings_5rph,  avg_iat_5rph  = run_scenario(rate_per_hour=5,  n=50)
    pings_20rph, avg_iat_20rph = run_scenario(rate_per_hour=20, n=50)

    print("=" * 55)
    print("  INTEGRATION TEST: PrewarmController")
    print("=" * 55)
    print(f"  Scenario: 5 req/hr  | avg IAT: {avg_iat_5rph:>8.1f}s | pings sent: {pings_5rph}")
    print(f"  Scenario: 20 req/hr | avg IAT: {avg_iat_20rph:>8.1f}s | pings sent: {pings_20rph}")
    print("-" * 55)

    if pings_5rph > pings_20rph:
        print("  PASS: low arrival rate triggered MORE pings than high rate")
        sys.exit(0)
    else:
        print("  FAIL: expected 5 req/hr pings > 20 req/hr pings")
        sys.exit(1)
