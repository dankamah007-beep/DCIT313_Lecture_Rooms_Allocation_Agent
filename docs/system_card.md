# System card: Seat-Fit

**Purpose:** suggest rooms for sessions whose day and time are already fixed.

**Users:** a timetable officer, who reviews every result before it is used.

**Not for:** choosing session times, or assigning rooms without human review.

**Method:** rule-based search. It uses no machine learning and does not learn from data.

**Inputs:** room capacities, course enrolments and a timetable. No personal data.

**Outputs:** a room for each session, or "unallocated" with a reason.

**Safeguards:** invalid input is refused, and every finished allocation is checked
again for overfull rooms and clashes before it is saved.

**Evaluation:** 30 synthetic timetables. See the results in README.md.

## Known risks
| Risk | What to do |
|---|---|
| Enrolment figures are wrong, so a room is too small | Check figures before running |
| A room is unsuitable for reasons the system cannot see, such as access needs or equipment | Officer checks and changes the room |
| A session gets no room | Officer moves the session or finds another room |
| The search stops early on busy days | The program says so; the result is valid but may not be the best |
| Real timetables differ from the synthetic ones | Test on real data before relying on it |
