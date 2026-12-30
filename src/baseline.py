"""First-fit baseline for lecture room allocation.

Sessions are taken in timetable.csv order and rooms in rooms.csv order. Each
session gets the first room that is large enough and free at that time.
Decisions are never revisited.

Neither list is sorted, on purpose. If rooms were sorted by capacity, first-fit
would always pick the smallest suitable room, which is best-fit, and the
comparison with the improved agent would be meaningless.

Run: python src/baseline.py [--data data] [--out results]
"""

import argparse
import csv
import sys
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

NO_ROOM_BIG_ENOUGH = "no room is large enough"
ALL_OCCUPIED = "every large enough room is occupied"


@dataclass(frozen=True)
class Room:
    name: str
    capacity: int


@dataclass(frozen=True)
class Session:
    id: str
    course: str
    enrolment: int
    day: str
    start: int  # minutes after midnight
    end: int


@dataclass(frozen=True)
class Decision:
    session: Session
    room: Room | None
    reason: str

    @property
    def unused_seats(self):
        return self.room.capacity - self.session.enrolment if self.room else None


class DataError(ValueError):
    """The input files are missing, malformed or inconsistent."""


# --- Loading and validation -------------------------------------------------

def read_rows(path, columns):
    """Return (line number, row) pairs with whitespace stripped."""
    try:
        with open(path, newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            missing = [c for c in columns if c not in (reader.fieldnames or [])]
            if missing:
                raise DataError(f"{path}: missing columns: {', '.join(missing)}")
            return [
                (reader.line_num, {c: (row[c] or "").strip() for c in columns})
                for row in reader
            ]
    except FileNotFoundError:
        raise DataError(f"{path}: file not found") from None


def parse_time(text):
    t = datetime.strptime(text, "%H:%M")
    return t.hour * 60 + t.minute


def load_data(folder):
    """Load rooms and sessions, reporting every problem found at once."""
    folder = Path(folder)
    problems = []

    def positive_int(text, where):
        try:
            value = int(text)
        except ValueError:
            value = 0
        if value <= 0:
            problems.append(f"{where}: expected a positive whole number, got '{text}'")
        return value

    rooms = {}
    for line, row in read_rows(folder / "rooms.csv", ["room", "capacity"]):
        where = f"rooms.csv line {line}"
        if not row["room"] or row["room"] in rooms:
            problems.append(f"{where}: blank or duplicate room '{row['room']}'")
        rooms[row["room"]] = Room(row["room"], positive_int(row["capacity"], where))

    courses = {}
    for line, row in read_rows(folder / "courses.csv", ["course_code", "enrolment"]):
        where = f"courses.csv line {line}"
        if not row["course_code"] or row["course_code"] in courses:
            problems.append(f"{where}: blank or duplicate course '{row['course_code']}'")
        courses[row["course_code"]] = positive_int(row["enrolment"], where)

    sessions = {}
    columns = ["session_id", "course_code", "day", "start_time", "end_time"]
    for line, row in read_rows(folder / "timetable.csv", columns):
        where = f"timetable.csv line {line}"
        sid, course = row["session_id"], row["course_code"]
        if not sid or sid in sessions:
            problems.append(f"{where}: blank or duplicate session '{sid}'")
        if course not in courses:
            problems.append(f"{where}: course '{course}' is not in courses.csv")
        if not row["day"]:
            problems.append(f"{where}: day is blank")
        try:
            start, end = parse_time(row["start_time"]), parse_time(row["end_time"])
            if start >= end:
                problems.append(f"{where}: start time must be before end time")
        except ValueError:
            problems.append(f"{where}: times must be 24-hour HH:MM")
            start = end = 0
        sessions[sid] = Session(
            sid, course, courses.get(course, 0), row["day"].title(), start, end
        )

    if problems:
        raise DataError("\n".join(problems))
    return list(rooms.values()), list(sessions.values())


# --- Allocation -------------------------------------------------------------

def overlaps(a, b):
    """True if two sessions clash. Back-to-back sessions do not."""
    return a.day == b.day and a.start < b.end and b.start < a.end


def first_fit(sessions, rooms):
    """Return one Decision per session, in the order given."""
    booked = {room.name: [] for room in rooms}
    decisions = []
    for session in sessions:
        big_enough = [r for r in rooms if r.capacity >= session.enrolment]
        chosen = next(
            (r for r in big_enough
             if not any(overlaps(session, other) for other in booked[r.name])),
            None,
        )
        if chosen:
            booked[chosen.name].append(session)
            reason = "first large enough free room"
        else:
            reason = ALL_OCCUPIED if big_enough else NO_ROOM_BIG_ENOUGH
        decisions.append(Decision(session, chosen, reason))
    return decisions


def find_violations(decisions):
    """Independently check a finished allocation for broken constraints."""
    placed = [d for d in decisions if d.room]
    violations = [
        f"{d.session.id}: {d.session.enrolment} students in {d.room.name} "
        f"({d.room.capacity} seats)"
        for d in placed if d.session.enrolment > d.room.capacity
    ]
    for i, a in enumerate(placed):
        for b in placed[i + 1:]:
            if a.room.name == b.room.name and overlaps(a.session, b.session):
                violations.append(
                    f"{a.session.id} and {b.session.id} clash in {a.room.name}"
                )
    return violations


def summarise(decisions):
    """The two measures in the research question, plus session counts."""
    unused = [d.unused_seats for d in decisions if d.room]
    return {
        "sessions": len(decisions),
        "allocated": len(unused),
        "unallocated": len(decisions) - len(unused),
        "mean_unused_seats": sum(unused) / len(unused) if unused else None,
    }


# --- Output -----------------------------------------------------------------

def write_allocation(decisions, path):
    """Write every decision, including unallocated sessions and the reason."""
    def clock(minutes):
        return f"{minutes // 60:02d}:{minutes % 60:02d}"

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "session_id", "course_code", "day", "start_time", "end_time",
            "enrolment", "status", "room", "capacity", "unused_seats", "reason",
        ])
        for d in decisions:
            s = d.session
            writer.writerow([
                s.id, s.course, s.day, clock(s.start), clock(s.end), s.enrolment,
                "allocated" if d.room else "unallocated",
                d.room.name if d.room else "",
                d.room.capacity if d.room else "",
                d.unused_seats if d.room else "",
                d.reason,
            ])


def run(allocate, filename, description, argv=None):
    """Command line shared by the baseline and the agent."""
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--data", default="data", help="folder with the input CSVs")
    parser.add_argument("--out", default="results", help="folder for the output CSV")
    args = parser.parse_args(argv)

    try:
        rooms, sessions = load_data(args.data)
    except DataError as error:
        print(f"Input problems:\n{error}", file=sys.stderr)
        return 1

    decisions = allocate(sessions, rooms)
    violations = find_violations(decisions)
    if violations:
        print("Invalid allocation:\n" + "\n".join(violations), file=sys.stderr)
        return 1

    output = Path(args.out) / filename
    write_allocation(decisions, output)
    summary = summarise(decisions)
    mean = summary["mean_unused_seats"]
    print(f"Sessions:    {summary['sessions']}")
    print(f"Allocated:   {summary['allocated']}")
    print(f"Unallocated: {summary['unallocated']}")
    print("Mean unused seats per allocated session: "
          + ("n/a" if mean is None else f"{mean:.1f}"))
    for d in decisions:
        if not d.room:
            print(f"  {d.session.id} ({d.session.course}): {d.reason}")
    print(f"Saved to {output}")
    return 0


def main(argv=None):
    return run(first_fit, "baseline_allocation.csv",
               "First-fit room allocation baseline", argv)


if __name__ == "__main__":
    sys.exit(main())
