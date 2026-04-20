# Platform-Independent Cold Start Mitigation in Serverless Computing Using a Prewarm Controller

## Overview
This repository contains the implementation and experimental evaluation of the Prewarm Controller — a platform-independent cold start mitigation solution for serverless computing platforms.

**Student:** Hari Charan Yamsani | B.Tech | BITS Pilani (2022A7PS0042P)
**Supervisor:** Dr. K Hari Babu | Dept. of Computer Science & Information Systems | BITS Pilani

## Problem
Serverless computing suffers from cold start latency — when a function container is terminated after an idle timeout, the next request must wait for full container initialization adding 2 to 7 seconds of latency. Every existing solution uses platform specific APIs making them non-portable across platforms.

## Solution
The Prewarm Controller is a lightweight Python service that communicates exclusively through HTTP — the only interface universally exposed by every FaaS platform. It consists of three components:
- **Traffic Monitor** — records invocation timestamps and calculates inter-arrival time (IAT)
- **Decision Engine** — triggers a keep-alive ping when IAT reaches 80% of the idle timeout threshold
- **HTTP Trigger** — sends HTTP GET request to the function endpoint to reset the idle container timer

Platform independence is guaranteed by architectural design — since every FaaS platform exposes HTTP, the controller works on AWS Lambda, Google Cloud Functions, Azure Functions, Apache OpenWhisk, Knative, and Fission without any modification.

## Project Structure
```
serverless-coldstart-research/
├── workload/
│   └── generator.py          — Poisson workload generator
├── controller/
│   ├── traffic_monitor.py    — Component 1
│   ├── decision_engine.py    — Component 2
│   ├── http_trigger.py       — Component 3
│   └── prewarm_controller.py — Main controller
├── experiments/
│   ├── config.py             — Centralized parameters
│   ├── baseline.py           — Baseline experiments
│   └── with_controller.py    — Controller experiments
├── results/
│   ├── baseline_data/        — 6 baseline CSV files
│   └── controller_data/      — 6 controller CSV files
├── graphs/
│   └── generate_graphs.py    — All 7 graphs
└── tests/
    ├── test_traffic_monitor.py
    ├── test_decision_engine.py
    └── test_http_trigger.py
```

## Installation
```bash
pip install simfaas numpy matplotlib pandas seaborn requests pytest
```

## How to Run

### Run Baseline Experiments
```bash
python3 experiments/baseline.py
```

### Run Controller Experiments
```bash
python3 experiments/with_controller.py
```

### Generate All Graphs
```bash
python3 graphs/generate_graphs.py
```

### Run Unit Tests
```bash
pytest tests/ -v
```

## Results
The Prewarm Controller achieved 99.8% to 100% cold start reduction across all 6 experimental conditions:

| Condition | Baseline Cold Start % | Controller Cold Start % | Reduction |
|-----------|----------------------|------------------------|-----------|
| 5 req/hr, T=300s | 66.3% | 0.01% | 100.0% |
| 10 req/hr, T=300s | 43.5% | 0.01% | 100.0% |
| 20 req/hr, T=300s | 20.1% | 0.01% | 100.0% |
| 5 req/hr, T=600s | 43.4% | 0.01% | 100.0% |
| 10 req/hr, T=600s | 19.7% | 0.01% | 99.9% |
| 20 req/hr, T=600s | 4.9% | 0.01% | 99.8% |

Portability proven: same controller code with zero modifications achieved reduction across both T=300s (simulating Knative) and T=600s (simulating OpenWhisk).

## References
1. Golec et al. 2023 — ACM Computing Surveys — DOI: 10.1145/3595296
2. Ebrahimi et al. 2024 — Journal of Systems Architecture — DOI: 10.1016/j.sysarc.2023.103056
3. Vahidinia et al. 2022 — IEEE Internet of Things Journal — DOI: 10.1109/JIOT.2022.3165127
4. Joosen et al. 2025 — EuroSys 2025 — DOI: 10.1145/3689031.3696073
5. SimFaaS — PACS Lab — https://github.com/pacslab/simfaas
