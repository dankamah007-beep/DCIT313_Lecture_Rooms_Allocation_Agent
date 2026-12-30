"""Generate synthetic timetables. Nothing here describes real UG rooms or courses.

The same seed and course count always give the same files.

Run: python src/generate_data.py              write data/ (one example timetable)
     python src/generate_data.py --scenarios  write evaluation/scenarios/
"""

import argparse
import csv
import random
from pathlib import Path

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
DAY_START, DAY_END = 8, 18
CAPACITIES = [30, 40, 50, 60, 80, 100, 120, 150, 200, 250, 350, 500]
MAX_ENROLMENT = 450

# Fixed before any results were looked at. Load = number of courses for 12 rooms.
LOADS = {"light": 60, "medium": 100, "heavy": 140}
SEEDS = range(1, 11)


def generate(folder, seed, course_count):
    rng = random.Random(seed)
    # Shuffled so that room order carries no information about size.
    capacities = rng.sample(CAPACITIES, len(CAPACITIES))
    rooms = [(f"Room {i:02d}", c) for i, c in enumerate(capacities, 1)]

    courses, timetable = [], []
    for i in range(1, course_count + 1):
        code = f"CRS{i:03d}"
        # Many small classes and a few very large ones (median about 60).
        enrolment = min(MAX_ENROLMENT, max(10, round(rng.lognormvariate(4.1, 0.8))))
        days = rng.sample(DAYS, rng.choice([1, 2]))
        courses.append((code, enrolment, len(days)))
        for day in days:
            hours = rng.choices([1, 2, 3], weights=[3, 5, 2])[0]
            start = rng.randint(DAY_START, DAY_END - hours)
            timetable.append((code, day, f"{start:02d}:00", f"{start + hours:02d}:00"))
    rng.shuffle(timetable)
    timetable = [(f"S{i:03d}", *row) for i, row in enumerate(timetable, 1)]

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, header, rows in [
        ("rooms", ["room", "capacity"], rooms),
        ("courses", ["course_code", "enrolment", "weekly_sessions"], courses),
        ("timetable",
         ["session_id", "course_code", "day", "start_time", "end_time"], timetable),
    ]:
        with open(folder / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic input data")
    parser.add_argument("--scenarios", action="store_true",
                        help="write the evaluation scenarios instead of data/")
    if parser.parse_args().scenarios:
        for load, course_count in LOADS.items():
            for seed in SEEDS:
                generate(f"evaluation/scenarios/{load}_{seed:02d}", seed, course_count)
    else:
        generate("data", 313, LOADS["medium"])


if __name__ == "__main__":
    main()
