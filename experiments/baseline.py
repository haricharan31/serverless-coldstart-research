"""
experiments/baseline.py
Runs SimFaaS baseline (no controller) for all 6 conditions:
  3 arrival rates × 2 expiration thresholds.
Collects per-invocation data and saves to CSV.
"""

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.config import (
    ARRIVAL_RATES, EXPIRATION_THRESHOLDS,
    WARM_SERVICE_RATE, COLD_SERVICE_RATE,
    MIN_INVOCATIONS, RANDOM_SEED, RESULTS_BASELINE_DIR
)

from simfaas.ServerlessSimulator import ServerlessSimulator as _Sim


class InstrumentedSimulator(_Sim):
    """
    Subclass of ServerlessSimulator that captures per-invocation records:
      (invocation_id, arrival_time, is_cold_start, response_time)
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.invocation_records = []
        self._inv_id = 0

    def warm_start_arrival(self, t):
        # Identify the warm instance that will handle this request
        # We need to capture the response time before calling super, since
        # the instance will update next_departure during arrival_transition.
        # Instead, we hook in after calling super by tracking servers before/after.
        from simfaas.ServerlessSimulator import FunctionInstance

        # Capture state before super()
        pre_departures = {id(s): s.next_departure for s in self.servers if s.is_idle()}

        super().warm_start_arrival(t)

        # Find which warm instance was assigned (its departure changed from a warm service sample)
        # The newly scheduled departure is the warm service time
        for s in self.servers:
            sid = id(s)
            if sid in pre_departures and s.next_departure != pre_departures[sid]:
                response_time = s.next_departure - t
                self.invocation_records.append({
                    'invocation_id': self._inv_id,
                    'arrival_time': t,
                    'is_cold_start': 0,
                    'response_time': response_time
                })
                self._inv_id += 1
                return
        # Fallback: request was rejected or could not match — record with NaN
        # (shouldn't happen in normal conditions)

    def cold_start_arrival(self, t):
        super().cold_start_arrival(t)
        # The newest server is the one just created for this cold start
        if self.servers:
            new_server = self.servers[-1]
            response_time = new_server.next_departure - t
            self.invocation_records.append({
                'invocation_id': self._inv_id,
                'arrival_time': t,
                'is_cold_start': 1,
                'response_time': response_time
            })
            self._inv_id += 1


def run_baseline(arrival_rate: float, expiration_threshold: int,
                 min_invocations: int = MIN_INVOCATIONS,
                 seed: int = RANDOM_SEED) -> pd.DataFrame:
    """
    Run one baseline simulation condition.

    SimFaaS uses max_time to control simulation length; we set it high enough
    to guarantee at least min_invocations arrivals.
    Expected arrivals ≈ arrival_rate * max_time, so:
        max_time = (min_invocations / arrival_rate) * 1.5   (50% buffer)
    """
    np.random.seed(seed)
    max_time = (min_invocations / arrival_rate) * 1.5

    sim = InstrumentedSimulator(
        arrival_rate=arrival_rate,
        warm_service_rate=WARM_SERVICE_RATE,
        cold_service_rate=COLD_SERVICE_RATE,
        expiration_threshold=expiration_threshold,
        max_time=max_time
    )
    sim.generate_trace()

    df = pd.DataFrame(sim.invocation_records)
    # Trim to exactly min_invocations rows (discard tail to avoid edge effects)
    df = df.head(min_invocations).copy()
    df.reset_index(drop=True, inplace=True)
    return df


def save_csv(df: pd.DataFrame, arrival_rate: float, threshold: int) -> str:
    os.makedirs(RESULTS_BASELINE_DIR, exist_ok=True)
    rate_per_hr = int(arrival_rate * 3600)
    filename = f"baseline_rate{rate_per_hr}rph_thresh{threshold}s.csv"
    path = os.path.join(RESULTS_BASELINE_DIR, filename)
    df.to_csv(path, index=False)
    return path


def print_summary(results: list[dict]) -> None:
    header = f"{'Condition':<35} {'Cold Prob':>10} {'Mean Lat(s)':>12} {'P95 Lat(s)':>11}"
    print("\n" + "=" * len(header))
    print("BASELINE SUMMARY — No Controller")
    print("=" * len(header))
    print(header)
    print("-" * len(header))
    for r in sorted(results, key=lambda x: (x['arrival_rate'], x['threshold'])):
        rate_hr = int(r['arrival_rate'] * 3600)
        cond = f"{rate_hr} req/hr, thresh={r['threshold']}s"
        print(f"{cond:<35} {r['cold_prob']:>10.4f} {r['mean_lat']:>12.4f} {r['p95_lat']:>11.4f}")
    print("=" * len(header))
    print("\nExpected: lower arrival rate → higher cold-start probability")


def main():
    results = []

    for threshold in EXPIRATION_THRESHOLDS:
        for arrival_rate in ARRIVAL_RATES:
            rate_hr = int(arrival_rate * 3600)
            print(f"  Running: {rate_hr} req/hr, expiration={threshold}s ...", end=" ", flush=True)

            df = run_baseline(arrival_rate, threshold)
            path = save_csv(df, arrival_rate, threshold)

            cold_prob = df['is_cold_start'].mean()
            mean_lat = df['response_time'].mean()
            p95_lat = df['response_time'].quantile(0.95)

            results.append({
                'arrival_rate': arrival_rate,
                'threshold': threshold,
                'cold_prob': cold_prob,
                'mean_lat': mean_lat,
                'p95_lat': p95_lat,
                'csv_path': path,
                'n_invocations': len(df)
            })
            print(f"done  (n={len(df):,}, cold={cold_prob:.3f})")

    print_summary(results)
    return results


if __name__ == "__main__":
    print("Running SimFaaS baseline experiments...")
    main()
