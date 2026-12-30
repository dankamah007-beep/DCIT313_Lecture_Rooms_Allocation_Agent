"""Compare the methods on every frozen scenario and save tables and a figure.

"best_fit" (no backtracking) is included to show how much of the improvement
comes from choosing tighter rooms and how much comes from backtracking.

Run: python src/run_evaluation.py
"""

import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean

import agent
import baseline
from generate_data import LOADS

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "evaluation" / "scenarios"
RESULTS = ROOT / "results"
METHODS = {
    "first_fit": "First-fit (baseline)",
    "best_fit": "Best-fit, no backtracking",
    "agent": "Best-fit with backtracking (agent)",
}
COLORS = ["#257de0", "#f47230", "#00b894"]


def evaluate(folder):
    """Return (metric rows, failure rows) for one scenario."""
    rooms, sessions = baseline.load_data(folder)
    solved, unfinished = agent.solve(sessions, rooms)
    results = {
        "first_fit": baseline.first_fit(sessions, rooms),
        "best_fit": agent.best_fit(sessions, rooms),
        "agent": solved,
    }
    metrics, failures = [], []
    for method, decisions in results.items():
        violations = baseline.find_violations(decisions)
        if violations or [d.session for d in decisions] != sessions:
            raise RuntimeError(f"{folder.name}, {method}: invalid result {violations}")
        metrics.append({
            "scenario": folder.name,
            "load": folder.name.rsplit("_", 1)[0],
            "method": method,
            **baseline.summarise(decisions),
            "groups_at_step_limit": unfinished if method == "agent" else 0,
        })
        failures += [
            {"scenario": folder.name, "method": method, "session_id": d.session.id,
             "enrolment": d.session.enrolment, "reason": d.reason}
            for d in decisions if not d.room
        ]
    return metrics, failures


def summary_rows(metrics):
    rows = []
    for load in LOADS:
        for method in METHODS:
            group = [m for m in metrics if m["load"] == load and m["method"] == method]
            sessions = sum(m["sessions"] for m in group)
            unallocated = sum(m["unallocated"] for m in group)
            rows.append({
                "load": load, "method": method, "scenarios": len(group),
                "sessions": sessions, "unallocated": unallocated,
                "unallocated_percent": round(100 * unallocated / sessions, 2),
                "mean_unused_seats": round(mean(m["mean_unused_seats"] for m in group), 2),
            })
    return rows


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def draw(summary, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), facecolor="white")
    panels = [("unallocated_percent", "Sessions left without a room (%)", "{:.1f}"),
              ("mean_unused_seats", "Unused seats per allocated session", "{:.0f}")]
    for ax, (key, title, fmt) in zip(axes, panels):
        for i, (method, label) in enumerate(METHODS.items()):
            values = [r[key] for r in summary if r["method"] == method]
            bars = ax.bar([x + (i - 1) * 0.27 for x in range(len(LOADS))], values,
                          width=0.25, color=COLORS[i], label=label)
            ax.bar_label(bars, [fmt.format(v) for v in values], padding=2,
                         fontsize=9, color="#333333")
        ax.set_title(title, loc="left", fontsize=11, color="#222222")
        ax.set_xticks(range(len(LOADS)),
                      [f"{load.title()}\n({n} courses)" for load, n in LOADS.items()])
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0, colors="#555555")
        ax.set_yticks([])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncols=3,
               frameon=False, fontsize=10)
    fig.text(0.01, 0.965, "Lower is better. Synthetic data, 10 timetables per load, "
             "12 rooms.", fontsize=10, color="#555555")
    fig.tight_layout(rect=(0, 0.07, 1, 0.95))
    fig.savefig(path, dpi=150)


def main():
    folders = sorted(p for p in SCENARIOS.iterdir() if p.is_dir())
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
        outcomes = list(pool.map(evaluate, folders))
    metrics = [row for rows, _ in outcomes for row in rows]
    failures = [row for _, rows in outcomes for row in rows]
    summary = summary_rows(metrics)

    RESULTS.mkdir(exist_ok=True)
    write_csv(RESULTS / "metrics.csv", metrics)
    write_csv(RESULTS / "summary.csv", summary)
    if failures:
        write_csv(RESULTS / "failure_log.csv", failures)
    draw(summary, RESULTS / "comparison.png")

    for r in summary:
        print(f"{r['load']:<7} {r['method']:<10} unallocated {r['unallocated']:>4}/"
              f"{r['sessions']} ({r['unallocated_percent']}%)  "
              f"mean unused seats {r['mean_unused_seats']}")
    print(f"Saved to {RESULTS}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
