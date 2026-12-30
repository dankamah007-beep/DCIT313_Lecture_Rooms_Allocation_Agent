import itertools
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import agent
import baseline as b
import generate_data


def session(sid, size, start=8, end=10, day="Monday"):
    return b.Session(str(sid), "C", size, day, start * 60, end * 60)


def score(decisions):
    return (sum(d.room is None for d in decisions),
            sum(d.unused_seats for d in decisions if d.room))


def brute_force(sessions, rooms):
    """Best score over every possible assignment."""
    scores = []
    for choice in itertools.product([None, *rooms], repeat=len(sessions)):
        decisions = [b.Decision(s, r, "") for s, r in zip(sessions, choice)]
        if not b.find_violations(decisions):
            scores.append(score(decisions))
    return min(scores)


class Agent(unittest.TestCase):
    def test_seats_both_where_first_fit_cannot(self):
        rooms = [b.Room("Large", 200), b.Room("Small", 50)]
        decisions, _ = agent.solve([session(1, 40), session(2, 150)], rooms)
        self.assertEqual([d.room.name for d in decisions], ["Small", "Large"])

    def test_matches_brute_force_on_random_small_cases(self):
        rng = random.Random(1)
        for case in range(150):
            rooms = [b.Room(f"R{i}", rng.randint(20, 100)) for i in range(3)]
            sessions = []
            for i in range(6):
                start = rng.randint(8, 12)
                sessions.append(session(i, rng.randint(10, 105), start,
                                        start + rng.randint(1, 3),
                                        rng.choice(["Monday", "Tuesday"])))
            with self.subTest(case=case):
                decisions, unfinished = agent.solve(sessions, rooms)
                self.assertEqual(unfinished, 0)
                self.assertEqual(b.find_violations(decisions), [])
                self.assertEqual(score(decisions), brute_force(sessions, rooms))

    def test_step_limit_still_gives_valid_answer(self):
        rooms = [b.Room("A", 50), b.Room("B", 60)]
        sessions = [session(i, 40, 8 + i, 10 + i) for i in range(6)]
        decisions, _ = agent.solve(sessions, rooms, step_limit=0)
        self.assertEqual(b.find_violations(decisions), [])
        self.assertLessEqual(score(decisions), score(agent.best_fit(sessions, rooms)))

    def test_first_fit_on_sorted_rooms_equals_best_fit(self):
        rooms = [b.Room("Large", 200), b.Room("Small", 50), b.Room("Mid", 90)]
        sessions = [session(i, size) for i, size in enumerate([40, 45, 150, 30])]
        by_size = sorted(rooms, key=lambda r: r.capacity)
        self.assertEqual([d.room for d in b.first_fit(sessions, by_size)],
                         [d.room for d in agent.best_fit(sessions, rooms)])

    def test_empty_input(self):
        self.assertEqual(agent.solve([], []), ([], 0))


class Generator(unittest.TestCase):
    def test_repeatable_and_loadable(self):
        with tempfile.TemporaryDirectory() as temp:
            for name in ["one", "two"]:
                generate_data.generate(Path(temp) / name, 5, 60)
            for name in ["rooms", "courses", "timetable"]:
                self.assertEqual((Path(temp) / "one" / f"{name}.csv").read_bytes(),
                                 (Path(temp) / "two" / f"{name}.csv").read_bytes())
            rooms, sessions = b.load_data(Path(temp) / "one")
            self.assertEqual(len(rooms), 12)
            self.assertGreaterEqual(len(sessions), 60)


if __name__ == "__main__":
    unittest.main()
