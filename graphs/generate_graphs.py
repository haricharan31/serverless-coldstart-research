"""
graphs/generate_graphs.py
Generates 7 publication-quality graphs from baseline and controller simulation data.

Graph 1: Bar chart of cold start probability for all 6 baseline conditions
Graph 2: CDF of response latency for all 6 baseline conditions
Graph 3: Mean latency with 95th-percentile error bars for all 6 baseline conditions
Graph 4: Side-by-side bar chart — cold start probability baseline vs controller
Graph 5: CDF overlay — baseline vs controller per expiration threshold (2 subplots)
Graph 6: Cold start reduction (%) per condition — colour-coded by reduction level
Graph 7: Ping count vs arrival rate — both threshold configs
"""

import os
import sys
import glob
import re
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import seaborn as sns

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from experiments.config import GRAPHS_DIR, RESULTS_BASELINE_DIR, RESULTS_CONTROLLER_DIR

# --- Styling ---
sns.set_theme(style="whitegrid", context="paper", font_scale=1.3)
PALETTE = sns.color_palette("tab10", 6)
DPI = 300

THRESHOLD_MARKERS = {600: 'solid', 300: 'dashed'}
RATE_COLORS = {5: PALETTE[0], 10: PALETTE[1], 20: PALETTE[2]}


def load_all_baseline() -> list[dict]:
    """Load all baseline CSVs from results/baseline_data/."""
    pattern = os.path.join(RESULTS_BASELINE_DIR, "baseline_rate*rph_thresh*s.csv")
    files = sorted(glob.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"No baseline CSVs found in {RESULTS_BASELINE_DIR}. "
            "Run experiments/baseline.py first."
        )
    records = []
    for path in files:
        m = re.search(r'rate(\d+)rph_thresh(\d+)s', os.path.basename(path))
        if not m:
            continue
        rate_hr = int(m.group(1))
        threshold = int(m.group(2))
        df = pd.read_csv(path)
        records.append({
            'rate_hr': rate_hr,
            'threshold': threshold,
            'df': df,
            'label': f"{rate_hr} req/hr, T={threshold}s"
        })
    records.sort(key=lambda r: (r['threshold'], r['rate_hr']))
    return records


def condition_stats(records: list[dict]) -> pd.DataFrame:
    rows = []
    for r in records:
        df = r['df']
        rows.append({
            'label': r['label'],
            'rate_hr': r['rate_hr'],
            'threshold': r['threshold'],
            'cold_prob': df['is_cold_start'].mean(),
            'mean_lat': df['response_time'].mean(),
            'std_lat': df['response_time'].std(),
            'p95_lat': df['response_time'].quantile(0.95),
            'n': len(df)
        })
    return pd.DataFrame(rows).sort_values(['threshold', 'rate_hr'])


# ---------------------------------------------------------------------------
# Graph 1: Bar chart of cold-start probability
# ---------------------------------------------------------------------------
def graph1_cold_start_bar(records: list[dict], out_dir: str) -> str:
    stats = condition_stats(records)
    fig, ax = plt.subplots(figsize=(10, 5.5))

    x = np.arange(len(stats))
    bars = ax.bar(x, stats['cold_prob'] * 100,
                  color=[RATE_COLORS.get(r, PALETTE[3]) for r in stats['rate_hr']],
                  edgecolor='white', linewidth=0.8, width=0.6,
                  hatch=['/' if t == 300 else '' for t in stats['threshold']])

    # value labels on bars
    for bar, val in zip(bars, stats['cold_prob']):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{val*100:.1f}%", ha='center', va='bottom', fontsize=10)

    ax.set_xticks(x)
    ax.set_xticklabels(stats['label'], rotation=20, ha='right', fontsize=10)
    ax.set_ylabel("Cold Start Probability (%)", fontsize=12)
    ax.set_xlabel("Simulation Condition (Arrival Rate, Expiration Threshold)", fontsize=11)
    ax.set_title("Graph 1: Cold Start Probability — Baseline (No Controller)", fontsize=13, fontweight='bold')
    ax.set_ylim(0, max(stats['cold_prob']) * 120)
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.0f%%'))

    # legend for hatch patterns
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='grey', edgecolor='grey', label='Threshold = 600s'),
        Patch(facecolor='grey', edgecolor='grey', hatch='/', label='Threshold = 300s'),
        Patch(facecolor=RATE_COLORS[5], label='5 req/hr'),
        Patch(facecolor=RATE_COLORS[10], label='10 req/hr'),
        Patch(facecolor=RATE_COLORS[20], label='20 req/hr'),
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=9, framealpha=0.85)

    fig.tight_layout()
    path = os.path.join(out_dir, "graph1_cold_start_probability.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Graph 2: CDF of response latency
# ---------------------------------------------------------------------------
def graph2_latency_cdf(records: list[dict], out_dir: str) -> str:
    fig, ax = plt.subplots(figsize=(9, 6))

    linestyles = {600: '-', 300: '--'}
    color_cycle = {5: PALETTE[0], 10: PALETTE[1], 20: PALETTE[2]}

    for i, r in enumerate(sorted(records, key=lambda x: (x['threshold'], x['rate_hr']))):
        rt = np.sort(r['df']['response_time'].values)
        cdf = np.arange(1, len(rt) + 1) / len(rt)
        ls = linestyles.get(r['threshold'], '-')
        col = color_cycle.get(r['rate_hr'], PALETTE[i % len(PALETTE)])
        ax.plot(rt, cdf, linestyle=ls, color=col, linewidth=1.8, label=r['label'])

    ax.set_xlabel("Response Latency (seconds)", fontsize=12)
    ax.set_ylabel("Cumulative Probability", fontsize=12)
    ax.set_title("Graph 2: CDF of Response Latency — Baseline (No Controller)", fontsize=13, fontweight='bold')
    ax.set_xlim(left=0)
    ax.set_ylim(0, 1.02)
    ax.axhline(0.95, color='black', linestyle=':', linewidth=1, alpha=0.6, label='P95 reference')
    ax.legend(loc='lower right', fontsize=9, framealpha=0.85)
    ax.grid(True, alpha=0.4)

    fig.tight_layout()
    path = os.path.join(out_dir, "graph2_latency_cdf.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Graph 3: Mean latency with P95 error bars
# ---------------------------------------------------------------------------
def graph3_mean_latency_errorbars(records: list[dict], out_dir: str) -> str:
    stats = condition_stats(records)
    fig, ax = plt.subplots(figsize=(10, 5.5))

    x = np.arange(len(stats))
    means = stats['mean_lat'].values
    # error bar: show 95th percentile deviation above mean
    p95s = stats['p95_lat'].values
    yerr_upper = p95s - means
    # lower bar: mean - 5th percentile
    p5s = []
    for r in records:
        key = (r['rate_hr'], r['threshold'])
        p5s.append(r['df']['response_time'].quantile(0.05))
    # reorder to match stats sort
    stats_keys = [(row['rate_hr'], row['threshold']) for _, row in stats.iterrows()]
    p5_map = {(r['rate_hr'], r['threshold']): r['df']['response_time'].quantile(0.05) for r in records}
    p5s_ordered = np.array([p5_map[k] for k in stats_keys])
    yerr_lower = means - p5s_ordered

    colors = [RATE_COLORS.get(r, PALETTE[3]) for r in stats['rate_hr']]
    hatches = ['/' if t == 300 else '' for t in stats['threshold']]

    bars = ax.bar(x, means, color=colors, edgecolor='white', linewidth=0.8,
                  width=0.6, hatch=hatches)
    ax.errorbar(x, means, yerr=[yerr_lower, yerr_upper],
                fmt='none', color='black', capsize=6, linewidth=1.5, capthick=1.5)

    # value labels
    for bar, mean_v, p95_v in zip(bars, means, p95s):
        ax.text(bar.get_x() + bar.get_width() / 2, p95_v + 0.05,
                f"μ={mean_v:.2f}s", ha='center', va='bottom', fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels(stats['label'], rotation=20, ha='right', fontsize=10)
    ax.set_ylabel("Response Latency (seconds)", fontsize=12)
    ax.set_xlabel("Simulation Condition (Arrival Rate, Expiration Threshold)", fontsize=11)
    ax.set_title("Graph 3: Mean Latency with P5–P95 Error Bars — Baseline (No Controller)",
                 fontsize=12, fontweight='bold')

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='grey', edgecolor='grey', label='T=600s (no hatch)'),
        Patch(facecolor='grey', edgecolor='grey', hatch='/', label='T=300s (hatched)'),
        Patch(facecolor=RATE_COLORS[5], label='5 req/hr'),
        Patch(facecolor=RATE_COLORS[10], label='10 req/hr'),
        Patch(facecolor=RATE_COLORS[20], label='20 req/hr'),
    ]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=9, framealpha=0.85)
    ax.set_ylim(bottom=0)
    ax.grid(axis='y', alpha=0.4)

    fig.tight_layout()
    path = os.path.join(out_dir, "graph3_mean_latency_errorbars.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


def load_all_controller() -> list[dict]:
    """Load all controller CSVs from results/controller_data/."""
    pattern = os.path.join(RESULTS_CONTROLLER_DIR, "controller_rate*rph_thresh*s.csv")
    files = sorted(glob.glob(pattern))
    if not files:
        raise FileNotFoundError(
            f"No controller CSVs found in {RESULTS_CONTROLLER_DIR}. "
            "Run experiments/with_controller.py first."
        )
    records = []
    for path in files:
        m = re.search(r'rate(\d+)rph_thresh(\d+)s', os.path.basename(path))
        if not m:
            continue
        rate_hr = int(m.group(1))
        threshold = int(m.group(2))
        df = pd.read_csv(path)
        records.append({
            'rate_hr': rate_hr,
            'threshold': threshold,
            'df': df,
            'label': f"{rate_hr} req/hr, T={threshold}s",
            'ping_count': int(df['ping_count'].max()) if 'ping_count' in df.columns else 0,
        })
    records.sort(key=lambda r: (r['threshold'], r['rate_hr']))
    return records


# ---------------------------------------------------------------------------
# Graph 4: Side-by-side bar — baseline vs controller cold start probability
# ---------------------------------------------------------------------------
def graph4_cold_start_comparison(
    baseline_records: list[dict], ctrl_records: list[dict], out_dir: str
) -> str:
    base_stats = condition_stats(baseline_records)
    ctrl_stats  = condition_stats(ctrl_records)

    # Align on (rate_hr, threshold)
    keys = [(r['rate_hr'], r['threshold']) for _, r in base_stats.iterrows()]
    base_probs = base_stats['cold_prob'].values * 100
    ctrl_probs  = ctrl_stats.set_index(['rate_hr', 'threshold']).loc[
        keys, 'cold_prob'
    ].values * 100

    labels = [f"{k[0]} rph\nT={k[1]}s" for k in keys]
    x = np.arange(len(keys))
    w = 0.35

    fig, ax = plt.subplots(figsize=(12, 5.5))
    bars_b = ax.bar(x - w / 2, base_probs, width=w, label='Baseline',
                    color=PALETTE[0], edgecolor='white', linewidth=0.8)
    bars_c = ax.bar(x + w / 2, ctrl_probs,  width=w, label='Controller',
                    color=PALETTE[2], edgecolor='white', linewidth=0.8)

    for bar, val in zip(bars_b, base_probs):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                f"{val:.1f}%", ha='center', va='bottom', fontsize=9)
    for bar, val in zip(bars_c, ctrl_probs):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.3,
                f"{val:.2f}%", ha='center', va='bottom', fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Cold Start Probability (%)", fontsize=12)
    ax.set_xlabel("Condition (Arrival Rate, Expiration Threshold)", fontsize=11)
    ax.set_title(
        "Graph 4: Cold Start Probability — Baseline vs Controller (All 6 Conditions)",
        fontsize=13, fontweight='bold'
    )
    ax.yaxis.set_major_formatter(mticker.FormatStrFormatter('%.0f%%'))
    ax.legend(fontsize=11, framealpha=0.85)
    ax.set_ylim(0, max(base_probs) * 1.2)
    fig.tight_layout()

    path = os.path.join(out_dir, "graph4_cold_start_comparison.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Graph 5: CDF overlay — baseline vs controller, one subplot per threshold
# ---------------------------------------------------------------------------
def graph5_latency_cdf_comparison(
    baseline_records: list[dict], ctrl_records: list[dict], out_dir: str
) -> str:
    thresholds = sorted({r['threshold'] for r in baseline_records})
    fig, axes = plt.subplots(1, len(thresholds), figsize=(14, 5.5), sharey=True)
    if len(thresholds) == 1:
        axes = [axes]

    rate_colors = {5: PALETTE[0], 10: PALETTE[1], 20: PALETTE[2]}

    for ax, thresh in zip(axes, thresholds):
        b_sub = [r for r in baseline_records if r['threshold'] == thresh]
        c_sub = [r for r in ctrl_records    if r['threshold'] == thresh]

        for r in sorted(b_sub, key=lambda x: x['rate_hr']):
            rt = np.sort(r['df']['response_time'].values)
            cdf = np.arange(1, len(rt) + 1) / len(rt)
            col = rate_colors.get(r['rate_hr'], PALETTE[3])
            ax.plot(rt, cdf, linestyle='--', color=col, linewidth=1.6,
                    label=f"Base {r['rate_hr']} rph", alpha=0.75)

        for r in sorted(c_sub, key=lambda x: x['rate_hr']):
            rt = np.sort(r['df']['response_time'].values)
            cdf = np.arange(1, len(rt) + 1) / len(rt)
            col = rate_colors.get(r['rate_hr'], PALETTE[3])
            ax.plot(rt, cdf, linestyle='-', color=col, linewidth=2.0,
                    label=f"Ctrl {r['rate_hr']} rph")

        ax.axhline(0.95, color='black', linestyle=':', linewidth=1, alpha=0.5,
                   label='P95 reference')
        ax.set_title(f"T = {thresh}s", fontsize=12, fontweight='bold')
        ax.set_xlabel("Response Latency (seconds)", fontsize=11)
        ax.set_xlim(left=0)
        ax.set_ylim(0, 1.03)
        ax.grid(True, alpha=0.35)
        ax.legend(fontsize=8, framealpha=0.85, loc='lower right')

    axes[0].set_ylabel("Cumulative Probability", fontsize=12)
    fig.suptitle(
        "Graph 5: CDF of Response Latency — Baseline (dashed) vs Controller (solid)",
        fontsize=13, fontweight='bold', y=1.02
    )
    fig.tight_layout()

    path = os.path.join(out_dir, "graph5_latency_cdf_comparison.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Graph 6: Cold start reduction % per condition — colour-coded
# ---------------------------------------------------------------------------
def graph6_cold_start_reduction(
    baseline_records: list[dict], ctrl_records: list[dict], out_dir: str
) -> str:
    base_stats = condition_stats(baseline_records)
    ctrl_stats  = condition_stats(ctrl_records)

    reductions = []
    labels = []
    for _, brow in base_stats.iterrows():
        crow = ctrl_stats[
            (ctrl_stats['rate_hr'] == brow['rate_hr']) &
            (ctrl_stats['threshold'] == brow['threshold'])
        ]
        if crow.empty or brow['cold_prob'] == 0:
            pct = 0.0
        else:
            pct = (brow['cold_prob'] - crow.iloc[0]['cold_prob']) / brow['cold_prob'] * 100
        reductions.append(pct)
        labels.append(f"{brow['rate_hr']} rph\nT={brow['threshold']}s")

    colors = []
    for r in reductions:
        if r >= 50:
            colors.append('#2ca02c')   # green
        elif r >= 30:
            colors.append('#ff7f0e')   # orange
        else:
            colors.append('#d62728')   # red

    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(11, 5.5))
    bars = ax.bar(x, reductions, color=colors, edgecolor='white', linewidth=0.8, width=0.55)

    for bar, val in zip(bars, reductions):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.5,
                f"{val:.1f}%", ha='center', va='bottom', fontsize=11, fontweight='bold')

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Cold Start Reduction (%)", fontsize=12)
    ax.set_xlabel("Condition (Arrival Rate, Expiration Threshold)", fontsize=11)
    ax.set_title(
        "Graph 6: Cold Start Reduction Achieved by Prewarm Controller",
        fontsize=13, fontweight='bold'
    )
    ax.set_ylim(0, 115)
    ax.axhline(50, color='#ff7f0e', linestyle=':', linewidth=1.2, alpha=0.7,
               label='50% threshold (orange/green boundary)')
    ax.axhline(30, color='#d62728', linestyle=':', linewidth=1.2, alpha=0.7,
               label='30% threshold (red/orange boundary)')

    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='#2ca02c', label='Reduction ≥ 50% (green)'),
        Patch(facecolor='#ff7f0e', label='Reduction 30–50% (orange)'),
        Patch(facecolor='#d62728', label='Reduction < 30% (red)'),
    ]
    ax.legend(handles=legend_elements, fontsize=9, framealpha=0.85)
    fig.tight_layout()

    path = os.path.join(out_dir, "graph6_cold_start_reduction.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


# ---------------------------------------------------------------------------
# Graph 7: Ping count vs arrival rate, both thresholds
# ---------------------------------------------------------------------------
def graph7_ping_count_vs_rate(ctrl_records: list[dict], out_dir: str) -> str:
    thresholds = sorted({r['threshold'] for r in ctrl_records})
    rates      = sorted({r['rate_hr']   for r in ctrl_records})

    x = np.arange(len(rates))
    w = 0.35
    thresh_colors = {thresholds[0]: PALETTE[4], thresholds[1]: PALETTE[5]} if len(thresholds) >= 2 \
                    else {thresholds[0]: PALETTE[4]}

    fig, ax = plt.subplots(figsize=(9, 5.5))
    for i, thresh in enumerate(thresholds):
        pings = []
        for rate in rates:
            match = [r for r in ctrl_records if r['rate_hr'] == rate and r['threshold'] == thresh]
            pings.append(match[0]['ping_count'] if match else 0)

        offset = (i - (len(thresholds) - 1) / 2) * w
        bars = ax.bar(x + offset, pings, width=w,
                      color=thresh_colors[thresh], edgecolor='white',
                      linewidth=0.8, label=f"T={thresh}s")
        for bar, val in zip(bars, pings):
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 30,
                    f"{val:,}", ha='center', va='bottom', fontsize=9)

    ax.set_xticks(x)
    ax.set_xticklabels([f"{r} req/hr" for r in rates], fontsize=11)
    ax.set_ylabel("Total Keepalive Pings Sent (10,000 invocations)", fontsize=11)
    ax.set_xlabel("Arrival Rate", fontsize=11)
    ax.set_title(
        "Graph 7: Ping Count vs Arrival Rate — Controller More Active at Lower Rates",
        fontsize=13, fontweight='bold'
    )
    ax.legend(title="Expiration Threshold", fontsize=10, framealpha=0.85)
    ax.set_ylim(0, max(r['ping_count'] for r in ctrl_records) * 1.18)
    fig.tight_layout()

    path = os.path.join(out_dir, "graph7_ping_count_vs_rate.png")
    fig.savefig(path, dpi=DPI, bbox_inches='tight')
    plt.close(fig)
    return path


def main():
    os.makedirs(GRAPHS_DIR, exist_ok=True)
    print("Loading baseline data...")
    baseline_records = load_all_baseline()
    print(f"  Loaded {len(baseline_records)} baseline conditions.")

    print("Loading controller data...")
    ctrl_records = load_all_controller()
    print(f"  Loaded {len(ctrl_records)} controller conditions.")

    print("Generating graphs...")
    p1 = graph1_cold_start_bar(baseline_records, GRAPHS_DIR)
    print(f"  Graph 1 saved: {p1}")
    p2 = graph2_latency_cdf(baseline_records, GRAPHS_DIR)
    print(f"  Graph 2 saved: {p2}")
    p3 = graph3_mean_latency_errorbars(baseline_records, GRAPHS_DIR)
    print(f"  Graph 3 saved: {p3}")
    p4 = graph4_cold_start_comparison(baseline_records, ctrl_records, GRAPHS_DIR)
    print(f"  Graph 4 saved: {p4}")
    p5 = graph5_latency_cdf_comparison(baseline_records, ctrl_records, GRAPHS_DIR)
    print(f"  Graph 5 saved: {p5}")
    p6 = graph6_cold_start_reduction(baseline_records, ctrl_records, GRAPHS_DIR)
    print(f"  Graph 6 saved: {p6}")
    p7 = graph7_ping_count_vs_rate(ctrl_records, GRAPHS_DIR)
    print(f"  Graph 7 saved: {p7}")
    print("All 7 graphs generated.")


if __name__ == "__main__":
    main()
