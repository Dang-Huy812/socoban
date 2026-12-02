"""Generate grayscale-friendly benchmark plots for UCS vs A* across Sokoban maps.

Produces two multi-panel figures (grouped bar chart with distinct hatches, and
line/marker trend chart with distinct line styles and markers) so every series
remains distinguishable when printed in grayscale.
"""

import argparse
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

DEFAULT_CSV = PROJECT_ROOT / "benchmark_results.csv"
DEFAULT_OUT_DIR = PROJECT_ROOT / "results"

METRICS = (
    ("avg_seconds", "Execution Time (s)", "Time by Map"),
    ("avg_expanded", "Expanded Nodes (nodes)", "Expanded Nodes by Map"),
    ("avg_peak_kb", "Peak Memory (KB)", "Peak Memory by Map"),
)

# Grayscale-safe styling: distinct fills, hatches, line styles, and markers.
ALGO_STYLES = {
    "UCS": {
        "bar_color": "#404040",
        "hatch": "///",
        "line_color": "#1a1a1a",
        "linestyle": "-",
        "marker": "o",
        "markerfacecolor": "#1a1a1a",
        "markeredgecolor": "#1a1a1a",
    },
    "A*": {
        "bar_color": "#d9d9d9",
        "hatch": "...",
        "line_color": "#555555",
        "linestyle": "--",
        "marker": "s",
        "markerfacecolor": "#ffffff",
        "markeredgecolor": "#1a1a1a",
    },
}


def load_benchmark_rows(csv_path):
    """Load benchmark CSV rows and convert numeric columns to floats."""
    path = Path(csv_path)
    if not path.exists():
        raise FileNotFoundError(
            f"Benchmark CSV not found: {path}. Run experiments/benchmark.py or pass --run-benchmark."
        )
    rows = []
    with path.open("r", newline="", encoding="utf-8") as stream:
        for raw in csv.DictReader(stream):
            row = dict(raw)
            for key in ("avg_seconds", "avg_peak_kb", "avg_generated", "avg_expanded"):
                row[key] = float(raw[key])
            rows.append(row)
    if not rows:
        raise ValueError(f"Benchmark CSV is empty: {path}")
    return rows


def _ordered_maps(rows):
    """Order maps by UCS expanded nodes (ascending) for readable progression."""
    ucs_expanded = {
        r["map"]: r["avg_expanded"] for r in rows if r["algorithm"] == "UCS"
    }
    seen = []
    for r in rows:
        if r["map"] not in seen:
            seen.append(r["map"])
    return sorted(seen, key=lambda m: ucs_expanded.get(m, 0.0))


def _short_map_label(map_name):
    return map_name[:-4] if map_name.endswith(".txt") else map_name


def _format_value(val, metric_key):
    if metric_key == "avg_seconds":
        return f"{val:.4f}" if val < 0.01 else f"{val:.2f}"
    if metric_key == "avg_expanded":
        return f"{int(round(val)):,}"
    return f"{val:,.1f}" if val < 100 else f"{int(round(val)):,}"


def _should_use_log_scale(values):
    positives = [v for v in values if v > 0]
    if len(positives) < 2:
        return False
    return (max(positives) / min(positives)) >= 10.0


def plot_grouped_bars(rows, out_path):
    """Plot a 3-panel grouped bar chart with distinct hatches and grayscale fills."""
    maps = _ordered_maps(rows)
    labels = [_short_map_label(m) for m in maps]
    lookup = {(r["map"], r["algorithm"]): r for r in rows}
    x = np.arange(len(maps))
    width = 0.36

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for ax, (metric_key, ylabel, title) in zip(axes, METRICS):
        all_vals = []
        for idx, algo in enumerate(("UCS", "A*")):
            style = ALGO_STYLES[algo]
            vals = [lookup[(m, algo)][metric_key] for m in maps]
            all_vals.extend(vals)
            offset = -width / 2 if idx == 0 else width / 2
            bars = ax.bar(
                x + offset,
                vals,
                width,
                label=algo,
                color=style["bar_color"],
                edgecolor="#111111",
                linewidth=0.9,
                hatch=style["hatch"],
            )
            for bar, val in zip(bars, vals):
                ax.annotate(
                    _format_value(val, metric_key),
                    xy=(bar.get_x() + bar.get_width() / 2, val),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    rotation=0,
                )

        if _should_use_log_scale(all_vals):
            ax.set_yscale("log")
            ymin = min(v for v in all_vals if v > 0) * 0.5
            ymax = max(all_vals) * 3.5
            ax.set_ylim(ymin, ymax)
        else:
            ax.set_ylim(0, max(all_vals) * 1.22 if all_vals else 1)

        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Map", fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.45, color="#888888")
        ax.set_axisbelow(True)
        ax.legend(frameon=True, facecolor="white", edgecolor="#333333")

    fig.suptitle(
        "Sokoban Search Benchmark: UCS vs A* (Grayscale-Compatible)",
        fontsize=13,
        fontweight="bold",
    )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return out_path


def plot_trend_lines(rows, out_path):
    """Plot a 3-panel line chart using distinct line styles and markers."""
    maps = _ordered_maps(rows)
    labels = [_short_map_label(m) for m in maps]
    lookup = {(r["map"], r["algorithm"]): r for r in rows}
    x = np.arange(len(maps))

    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), constrained_layout=True)
    for ax, (metric_key, ylabel, title) in zip(axes, METRICS):
        all_vals = []
        for algo in ("UCS", "A*"):
            style = ALGO_STYLES[algo]
            vals = [lookup[(m, algo)][metric_key] for m in maps]
            all_vals.extend(vals)
            ax.plot(
                x,
                vals,
                label=algo,
                color=style["line_color"],
                linestyle=style["linestyle"],
                linewidth=2.0,
                marker=style["marker"],
                markersize=7,
                markerfacecolor=style["markerfacecolor"],
                markeredgecolor=style["markeredgecolor"],
                markeredgewidth=1.4,
            )

        if _should_use_log_scale(all_vals):
            ax.set_yscale("log")
            ymin = min(v for v in all_vals if v > 0) * 0.5
            ymax = max(all_vals) * 2.5
            ax.set_ylim(ymin, ymax)

        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("Map (ordered by UCS expanded nodes)", fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=15, ha="right", fontsize=9)
        ax.grid(True, linestyle=":", alpha=0.5, color="#888888")
        ax.set_axisbelow(True)
        ax.legend(frameon=True, facecolor="white", edgecolor="#333333")

    fig.suptitle(
        "Sokoban Scaling Trends: UCS vs A* (Distinct Line Styles & Markers)",
        fontsize=13,
        fontweight="bold",
    )
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return out_path


def plot_benchmarks(csv_path=DEFAULT_CSV, out_dir=DEFAULT_OUT_DIR):
    """Generate all benchmark plots from the given CSV into out_dir."""
    rows = load_benchmark_rows(csv_path)
    out_dir = Path(out_dir)
    bars_path = plot_grouped_bars(rows, out_dir / "benchmark_comparison.png")
    trends_path = plot_trend_lines(rows, out_dir / "benchmark_trends.png")
    return [bars_path, trends_path]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Plot UCS vs A* benchmark metrics (time, expanded nodes, memory)."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV,
        help="Path to benchmark_results.csv",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Directory to save generated PNG charts",
    )
    parser.add_argument(
        "--run-benchmark",
        action="store_true",
        help="Re-run experiments.benchmark.benchmark() before plotting",
    )
    args = parser.parse_args(argv)

    if args.run_benchmark:
        from experiments.benchmark import benchmark

        benchmark(csv_path=args.csv)

    outputs = plot_benchmarks(csv_path=args.csv, out_dir=args.out_dir)
    for path in outputs:
        print(f"Saved plot: {path}")


if __name__ == "__main__":
    main()
