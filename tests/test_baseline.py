"""Run with: pytest tests/   or: python -m unittest discover tests"""

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import baseline as b

SMALL, LARGE = b.Room("Small", 50), b.Room("Large", 200)


def session(sid, size, start=8, end=10, day="Monday"):
    return b.Session(sid, "C" + sid, size, day, start * 60, end * 60)


def rooms_used(sessions, rooms):
    return [d.room.name if d.room else None for d in b.first_fit(sessions, rooms)]


class FirstFit(unittest.TestCase):
    def test_takes_first_suitable_room_not_the_tightest(self):
        self.assertEqual(rooms_used([session("1", 40)], [LARGE, SMALL]), ["Large"])

    def test_skips_small_and_occupied_rooms(self):
        self.assertEqual(
            rooms_used([session("1", 60), session("2", 40)], [SMALL, LARGE]),
            ["Large", "Small"])
        self.assertEqual(
            rooms_used([session("1", 40), session("2", 40, 9, 11)], [SMALL, LARGE]),
            ["Small", "Large"])

    def test_exact_capacity_fits(self):
        self.assertEqual(rooms_used([session("1", 50)], [SMALL]), ["Small"])

    def test_room_reused_back_to_back_and_on_other_days(self):
        sessions = [session("1", 40), session("2", 40, 10, 12),
                    session("3", 40, day="Tuesday")]
        self.assertEqual(rooms_used(sessions, [SMALL]), ["Small"] * 3)

    def test_does_not_backtrack(self):
        # Swapping the rooms would seat both, but first-fit never reconsiders.
        self.assertEqual(
            rooms_used([session("1", 40), session("2", 150)], [LARGE, SMALL]),
            ["Large", None])

    def test_unallocated_reasons(self):
        decisions = b.first_fit(
            [session("1", 40), session("2", 40), session("3", 500)], [SMALL])
        self.assertEqual([d.reason for d in decisions[1:]],
                         [b.ALL_OCCUPIED, b.NO_ROOM_BIG_ENOUGH])


class CheckAndSummary(unittest.TestCase):
    def test_finds_overfull_room_and_clash(self):
        bad = [b.Decision(session("1", 60), SMALL, ""),
               b.Decision(session("2", 10), SMALL, "")]
        self.assertEqual(len(b.find_violations(bad)), 2)

    def test_summary(self):
        decisions = b.first_fit([session("1", 40), session("2", 500)], [SMALL])
        self.assertEqual(b.summarise(decisions), {
            "sessions": 2, "allocated": 1, "unallocated": 1,
            "mean_unused_seats": 10})
        self.assertIsNone(b.summarise([])["mean_unused_seats"])


class Files(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def write(self, rooms="Small,50\nLarge,200", courses="CS1,40,1\nCS2,150,1",
              timetable="S1,CS1,Monday,08:00,10:00\nS2,CS2,monday,09:00,11:00"):
        for name, header, body in [
            ("rooms", "room,capacity", rooms),
            ("courses", "course_code,enrolment,weekly_sessions", courses),
            ("timetable", "session_id,course_code,day,start_time,end_time", timetable),
        ]:
            (self.folder / f"{name}.csv").write_text(f"{header}\n{body}\n", "utf-8")

    def test_end_to_end(self):
        self.write()
        out = self.folder / "results"
        self.assertEqual(b.main(["--data", str(self.folder), "--out", str(out)]), 0)
        with open(out / "baseline_allocation.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["session_id"], r["room"], r["unused_seats"]) for r in rows],
                         [("S1", "Small", "10"), ("S2", "Large", "50")])

    def test_reports_all_problems_together(self):
        self.write(rooms="Small,-5\nSmall,50", courses="CS1,,1",
                   timetable="S1,XX9,Monday,10:00,08:00\nS1,CS1,,8am,10:00")
        with self.assertRaises(b.DataError) as caught:
            b.load_data(self.folder)
        for text in ["'-5'", "duplicate room", "got ''", "'XX9'", "before end",
                     "duplicate session", "day is blank", "HH:MM"]:
            self.assertIn(text, str(caught.exception))

    def test_missing_file_and_column(self):
        with self.assertRaisesRegex(b.DataError, "file not found"):
            b.load_data(self.folder)
        self.write()
        (self.folder / "rooms.csv").write_text("name,capacity\nSmall,50\n")
        with self.assertRaisesRegex(b.DataError, "missing columns: room"):
            b.load_data(self.folder)


if __name__ == "__main__":
    unittest.main()
