"""
experiments/with_controller.py
Runs controller-active simulation for all 6 conditions:
  3 arrival rates × 2 expiration thresholds.

Simulation model:
- Poisson arrivals (same as baseline)
- Container pool tracks idle containers by expiry time
- PrewarmController monitors IAT; when ping is triggered it refreshes
  the soonest-to-expire container (simulates keepalive before expiry)
- Service times: Exp(warm_service_rate) or Exp(cold_service_rate) per config
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.config import (
    ARRIVAL_RATES, EXPIRATION_THRESHOLDS,
    WARM_SERVICE_RATE, COLD_SERVICE_RATE,
    MIN_INVOCATIONS, RANDOM_SEED, RESULTS_CONTROLLER_DIR
)
from controller.prewarm_controller import PrewarmController


def run_with_controller(
    arrival_rate: float,
    expiration_threshold: int,
    min_invocations: int = MIN_INVOCATIONS,
    seed: int = RANDOM_SEED,
) -> pd.DataFrame:
    """
    Run one controller-active simulation condition.

    Container model:
    - containers: list of expiry times (time when idle container expires)
    - expiry_time = finish_time + expiration_threshold
    - A container is available at time t  iff  t < expiry_time
    - Keepalive ping at time t: refreshes the soonest-to-expire container
      by extending its expiry to t + expiration_threshold
    """
    rng = np.random.default_rng(seed)

    # Generate enough Poisson arrivals (50% buffer)
    n_generate = int(min_invocations * 1.5)
    iats = rng.exponential(1.0 / arrival_rate, size=n_generate)
    timestamps = np.cumsum(iats)

    controller = PrewarmController(
        endpoint_url="SIMULATION",
        expiration_threshold=expiration_threshold,
        safety_factor=0.8,
    )

    # Container pool: each entry is the expiry time of one idle container
    containers: list[float] = []
    records = []

    for inv_id, t in enumerate(timestamps[:min_invocations]):

        # ── Step 1: controller processes this invocation ────────────────────
        prev_pings = controller.get_ping_count()
        controller.process_invocation(t)
        ping_sent = controller.get_ping_count() > prev_pings

        # ── Step 2: if ping was triggered, refresh soonest-to-expire container
        #    (the ping was conceptually sent before expiry, keeping it alive)
        if ping_sent and containers:
            containers.sort()  # soonest expiry first
            containers[0] = t + expiration_threshold  # reset its idle timer

        # ── Step 3: remove truly expired containers ─────────────────────────
        available = [e for e in containers if e > t]

        # ── Step 4: handle invocation (warm or cold start) ──────────────────
        if available:
            is_cold = 0
            service_time = float(rng.exponential(1.0 / WARM_SERVICE_RATE))
            available.sort()
            available.pop(0)  # consume soonest-to-expire (most conservative)
        else:
            is_cold = 1
            service_time = float(rng.exponential(1.0 / COLD_SERVICE_RATE))

        # Container becomes idle at t+service_time, expires threshold seconds later
        new_expiry = t + service_time + expiration_threshold
        containers = available + [new_expiry]

        records.append({
            "invocation_id": inv_id,
            "arrival_time": t,
            "is_cold_start": is_cold,
            "response_time": service_time,
            "ping_count": controller.get_ping_count(),
        })

    df = pd.DataFrame(records)
    return df, controller.get_ping_count()


def save_csv(df: pd.DataFrame, arrival_rate: float, threshold: int) -> str:
    os.makedirs(RESULTS_CONTROLLER_DIR, exist_ok=True)
    rate_per_hr = int(arrival_rate * 3600)
    filename = f"controller_rate{rate_per_hr}rph_thresh{threshold}s.csv"
    path = os.path.join(RESULTS_CONTROLLER_DIR, filename)
    df.to_csv(path, index=False)
    return path


def main(min_invocations: int = MIN_INVOCATIONS):
    results = []

    for threshold in EXPIRATION_THRESHOLDS:
        for arrival_rate in ARRIVAL_RATES:
            rate_hr = int(arrival_rate * 3600)
            print(
                f"  Running: {rate_hr} req/hr, expiration={threshold}s ...",
                end=" ", flush=True,
            )

            df, total_pings = run_with_controller(
                arrival_rate, threshold, min_invocations=min_invocations
            )
            path = save_csv(df, arrival_rate, threshold)

            cold_prob = df["is_cold_start"].mean()
            mean_lat = df["response_time"].mean()
            p95_lat = df["response_time"].quantile(0.95)

            results.append({
                "arrival_rate": arrival_rate,
                "threshold": threshold,
                "cold_prob": cold_prob,
                "mean_lat": mean_lat,
                "p95_lat": p95_lat,
                "ping_count": total_pings,
                "csv_path": path,
                "n_invocations": len(df),
            })
            print(
                f"done  (n={len(df):,}, cold={cold_prob:.4f}, pings={total_pings})"
            )

    return results


if __name__ == "__main__":
    print("Running controller-active experiments...")
    main()
