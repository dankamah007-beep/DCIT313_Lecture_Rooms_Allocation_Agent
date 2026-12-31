
"""Validate Seat-Fit's synthetic input datasets."""

import argparse
import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_COLUMNS = {
    "rooms.csv": ["room", "capacity"],
    "courses.csv": [
        "course_code", "enrolment", "weekly_sessions"
    ],
    "timetable.csv": [
        "session_id", "course_code", "day",
        "start_time", "end_time"
    ],
}

DAYS = {"Monday", "Tuesday", "Wednesday", "Thursday", "Friday"}


def read_csv(path, filename, errors):
    file_path = path / filename

    if not file_path.exists():
        errors.append(f"Missing file: {filename}")
        return []

    try:
        with open(file_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)

            if not reader.fieldnames:
                errors.append(f"{filename}: missing header")
                return []

            missing = set(REQUIRED_COLUMNS[filename]) - set(reader.fieldnames)

            if missing:
                errors.append(
                    f"{filename}: missing columns {sorted(missing)}"
                )
                return []

            return list(reader)

    except (OSError, UnicodeError, csv.Error) as exc:
        errors.append(f"{filename}: cannot read file: {exc}")
        return []


def positive_integer(value, description, errors):
    try:
        number = int(value)

        if str(number) != str(value).strip() or number <= 0:
            raise ValueError

        return number

    except (ValueError, TypeError):
        errors.append(f"{description}: must be a positive whole number")
        return None


def validate(folder):
    errors = []

    rooms = read_csv(folder, "rooms.csv", errors)
    courses = read_csv(folder, "courses.csv", errors)
    timetable = read_csv(folder, "timetable.csv", errors)

    # Validate rooms
    room_names = [r["room"].strip() for r in rooms]

    if any(not name for name in room_names):
        errors.append("rooms.csv: blank room name")

    if len(room_names) != len(set(room_names)):
        errors.append("rooms.csv: duplicate room names")

    for i, room in enumerate(rooms, start=2):
        positive_integer(
            room["capacity"], f"rooms.csv row {i} capacity", errors
        )

    # Validate courses
    course_codes = [c["course_code"].strip() for c in courses]

    if any(not code for code in course_codes):
        errors.append("courses.csv: blank course code")

    if len(course_codes) != len(set(course_codes)):
        errors.append("courses.csv: duplicate course codes")

    expected_sessions = {}

    for i, course in enumerate(courses, start=2):
        code = course["course_code"].strip()

        positive_integer(
            course["enrolment"], f"courses.csv row {i} enrolment", errors
        )

        weekly = positive_integer(
            course["weekly_sessions"],
            f"courses.csv row {i} weekly_sessions",
            errors
        )

        if weekly is not None:
            if weekly not in (1, 2):
                errors.append(
                    f"courses.csv row {i}: weekly_sessions must be 1 or 2"
                )
            expected_sessions[code] = weekly

    # Validate timetable
    session_ids = [s["session_id"].strip() for s in timetable]

    if any(not sid for sid in session_ids):
        errors.append("timetable.csv: blank session ID")

    if len(session_ids) != len(set(session_ids)):
        errors.append("timetable.csv: duplicate session IDs")

    actual_counts = Counter()
    course_days = {}

    for i, session in enumerate(timetable, start=2):
        code = session["course_code"].strip()
        day = session["day"].strip()

        if code not in expected_sessions:
            errors.append(
                f"timetable.csv row {i}: unknown course code {code}"
            )
            continue

        actual_counts[code] += 1

        if day not in DAYS:
            errors.append(
                f"timetable.csv row {i}: invalid day {day}"
            )

        course_days.setdefault(code, []).append(day)

        try:
            start = datetime.strptime(
                session["start_time"], "%H:%M"
            )
            end = datetime.strptime(
                session["end_time"], "%H:%M"
            )

            duration = (end - start).total_seconds() / 3600

            if duration not in (1, 2, 3):
                errors.append(
                    f"timetable.csv row {i}: duration must be 1, 2 or 3 hours"
                )

            if start.hour < 8 or end.hour > 18:
                errors.append(
                    f"timetable.csv row {i}: session outside 08:00-18:00"
                )

        except (ValueError, TypeError):
            errors.append(
                f"timetable.csv row {i}: invalid time format"
            )

    # Check weekly session counts and different days
    for code, expected in expected_sessions.items():
        actual = actual_counts[code]

        if actual != expected:
            errors.append(
                f"{code}: expected {expected} sessions, found {actual}"
            )

        days = course_days.get(code, [])

        if len(days) != len(set(days)):
            errors.append(
                f"{code}: weekly sessions must occur on different days"
            )

    # Report results
    print(f"\nValidating: {folder}")

    if errors:
        print(f"\nFound {len(errors)} problem(s):")

        for error in errors:
            print(f"- {error}")

        return False

    print("All data validation checks passed!")
    print(f"Rooms: {len(rooms)}")
    print(f"Courses: {len(courses)}")
    print(f"Sessions: {len(timetable)}")

    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Validate Seat-Fit datasets"
    )
    parser.add_argument(
        "folder", nargs="?", default="data",
        help="Dataset folder to validate"
    )

    args = parser.parse_args()

    folder = Path(args.folder)

    if not folder.is_absolute():
        folder = ROOT / folder

    raise SystemExit(0 if validate(folder) else 1)
