"""Check how much the first-fit baseline depends on the order of rooms.csv.

First-fit takes the first suitable room, so a lucky or unlucky order could change
the comparison with the agent. This reruns the baseline on every frozen scenario
with 50 random room orders, plus smallest-first and largest-first.

Run after run_evaluation.py: python src/check_room_order.py
"""

import csv
import random
import sys
from statistics import mean

import baseline
from generate_data import LOADS
from run_evaluation import RESULTS, SCENARIOS, write_csv

ORDERS = 50


def main():
    with open(RESULTS / "metrics.csv", newline="", encoding="utf-8") as f:
        agent = {r["scenario"]: r for r in csv.DictReader(f) if r["method"] == "agent"}

    rows = []
    for folder in sorted(p for p in SCENARIOS.iterdir() if p.is_dir()):
        rooms, sessions = baseline.load_data(folder)
        rng = random.Random(folder.name)

        def score(order):
            result = baseline.summarise(baseline.first_fit(sessions, order))
            return result["unallocated"], result["mean_unused_seats"]

        shuffled = [score(rng.sample(rooms, len(rooms))) for _ in range(ORDERS)]
        small = score(sorted(rooms, key=lambda r: r.capacity))
        large = score(sorted(rooms, key=lambda r: -r.capacity))
        ours = agent[folder.name]
        agent_score = int(ours["unallocated"]), float(ours["mean_unused_seats"])
        rows.append({
            "scenario": folder.name,
            "load": folder.name.rsplit("_", 1)[0],
            "random_unallocated_min": min(u for u, _ in shuffled),
            "random_unallocated_mean": round(mean(u for u, _ in shuffled), 2),
            "random_unallocated_max": max(u for u, _ in shuffled),
            "random_unused_seats_min": round(min(w for _, w in shuffled), 2),
            "random_unused_seats_mean": round(mean(w for _, w in shuffled), 2),
            "random_unused_seats_max": round(max(w for _, w in shuffled), 2),
            "smallest_first_unallocated": small[0],
            "smallest_first_unused_seats": round(small[1], 2),
            "largest_first_unallocated": large[0],
            "largest_first_unused_seats": round(large[1], 2),
            "agent_unallocated": agent_score[0],
            "agent_unused_seats": round(agent_score[1], 2),
            "orders_leaving_fewer_than_agent": sum(u < agent_score[0] for u, _ in shuffled),
            "orders_wasting_less_than_agent": sum(w < agent_score[1] for _, w in shuffled),
        })
    write_csv(RESULTS / "room_order_check.csv", rows)

    for load in LOADS:
        group = [r for r in rows if r["load"] == load]
        print(load)
        for name, u, w in [
            ("random order", "random_unallocated_mean", "random_unused_seats_mean"),
            ("smallest first", "smallest_first_unallocated", "smallest_first_unused_seats"),
            ("largest first", "largest_first_unallocated", "largest_first_unused_seats"),
            ("agent", "agent_unallocated", "agent_unused_seats"),
        ]:
            print(f"  {name:<15} unallocated {sum(r[u] for r in group):7.1f}  "
                  f"unused seats {mean(r[w] for r in group):6.1f}")
    total = ORDERS * len(rows)
    print(f"Random orders that left fewer sessions out than the agent: "
          f"{sum(r['orders_leaving_fewer_than_agent'] for r in rows)} of {total}")
    print(f"Random orders that wasted fewer seats than the agent: "
          f"{sum(r['orders_wasting_less_than_agent'] for r in rows)} of {total}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
