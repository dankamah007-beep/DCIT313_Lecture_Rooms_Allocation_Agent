# First-fit baseline

The baseline is the simple method the agent has to beat. Code: `src/baseline.py`.

## Algorithm
```
for each session, in timetable.csv order:
    for each room, in rooms.csv order:
        if the room has enough seats and is free at that time:
            give the room to the session and stop looking
    if no room was found:
        record the session as unallocated, with the reason
```

A choice is never changed later. Two sessions clash if they are on the same day and
their times overlap; one ending at 10:00 does not clash with one starting at 10:00.

## Example
Rooms in file order: Large (200 seats), Small (50 seats). Both sessions are on Monday
at 08:00-10:00.

| Session | Students | First-fit | Agent |
|---|---|---|---|
| S1 | 40 | Large | Small |
| S2 | 150 | No room | Large |

First-fit gives Large to S1 because it is listed first. Small cannot hold S2, so S2 is
left out. The agent seats both.

## Strengths and weaknesses
- Simple, fast and easy to explain.
- Wastes seats, because it does not compare room sizes.
- Can leave out a large class because a small one took its room.
- Depends on the order of both files.

## Does the order of the rooms matter?
Yes, a lot. `src/check_room_order.py` reran the baseline on the 30 evaluation scenarios
with 50 random room orders each. Unallocated sessions are totals over 10 scenarios.

| Room order | Light: unallocated | Light: unused seats | Medium: unallocated | Medium: unused seats | Heavy: unallocated | Heavy: unused seats |
|---|---|---|---|---|---|---|
| Random (average) | 8.7 | 123.4 | 44.4 | 116.8 | 167.2 | 112.5 |
| Smallest first | 1 | 22.7 | 15 | 39.1 | 108 | 56.6 |
| Largest first | 39 | 250.2 | 153 | 205.0 | 338 | 176.6 |
| Agent, for comparison | 1 | 20.6 | 9 | 32.3 | 72 | 50.1 |

- None of the 1,500 random orders beat the agent on either measure, so the agent's
  advantage does not come from an unlucky room order.
- The orders used in the main results were somewhat kinder to first-fit than an average
  order (5, 37 and 148 unallocated).
- Smallest first gives the same allocation as best-fit without backtracking. This is why
  `rooms.csv` must not be sorted by capacity.

These results are from synthetic data. Full figures: `results/room_order_check.csv`.
