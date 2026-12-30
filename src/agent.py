"""Improved agent: best-fit allocation with backtracking.

Goal, in order: leave as few sessions unallocated as possible, then waste as few
seats as possible.

Sessions are split into groups that cannot affect each other (no overlap in
time). In each group the agent starts from a plain best-fit answer, then
searches for a better one. It tries the smallest suitable room first, backs up
when a choice cannot lead to a better answer, and may skip a session. A group
whose search finishes within the step limit is optimal for the goal above.

Run: python src/agent.py [--data data] [--out results]
"""

import sys

from baseline import (ALL_OCCUPIED, NO_ROOM_BIG_ENOUGH, Decision, overlaps, run)

# Search steps per group. Chosen on practice timetables (seeds 101-103) that are
# not in the evaluation set: 100,000 steps was much slower and little better.
STEP_LIMIT = 20_000


def best_fit(sessions, rooms):
    """Smallest free suitable room, in the order given, with no backtracking."""
    return decide(sessions, rooms, greedy(sessions, suitable_rooms(sessions, rooms)),
                  "smallest suitable free room")


def suitable_rooms(sessions, rooms):
    """Rooms big enough for each session, smallest first."""
    by_size = sorted(rooms, key=lambda r: r.capacity)
    return {s.id: [r for r in by_size if r.capacity >= s.enrolment] for s in sessions}


def greedy(sessions, options):
    booked, plan = {}, {}
    for s in sessions:
        for room in options[s.id]:
            if not any(overlaps(s, o) for o in booked.get(room.name, [])):
                booked.setdefault(room.name, []).append(s)
                plan[s.id] = room
                break
    return plan


def cost(sessions, plan):
    """(sessions skipped, seats wasted). Python compares these left to right."""
    return (len(sessions) - len(plan),
            sum(plan[s.id].capacity - s.enrolment for s in sessions if s.id in plan))


def split_groups(sessions):
    """Split into groups with no time overlap between them."""
    groups, end = [], None
    for s in sorted(sessions, key=lambda s: (s.day, s.start)):
        if groups and groups[-1][0].day == s.day and s.start < end:
            groups[-1].append(s)
            end = max(end, s.end)
        else:
            groups.append([s])
            end = s.end
    return groups


def search(group, options, step_limit):
    """Return (best plan found, whether the search finished)."""
    # Hardest to place first: biggest classes have the fewest suitable rooms.
    order = sorted(group, key=lambda s: (-s.enrolment, s.start, s.id))
    best = min((greedy(order, options), greedy(group, options)),
               key=lambda plan: cost(group, plan))
    best_cost = cost(group, best)

    # Least waste the sessions from position i onwards could possibly add.
    least_waste = [0] * (len(order) + 1)
    for i in range(len(order) - 1, -1, -1):
        s = order[i]
        least_waste[i] = least_waste[i + 1] + options[s.id][0].capacity - s.enrolment

    booked, plan, steps = {}, {}, 0

    def visit(i, skipped, wasted):
        """Try every worthwhile choice for session i. False if out of steps."""
        nonlocal best, best_cost, steps
        # Even perfect choices from here cannot beat the best plan: back up.
        if (skipped, wasted + least_waste[i]) >= best_cost:
            return True
        if i == len(order):
            best, best_cost = dict(plan), (skipped, wasted)
            return True
        steps += 1
        if steps > step_limit:
            return False
        s = order[i]
        for room in options[s.id]:
            bookings = booked.setdefault(room.name, [])
            if any(overlaps(s, other) for other in bookings):
                continue
            bookings.append(s)
            plan[s.id] = room
            finished = visit(i + 1, skipped, wasted + room.capacity - s.enrolment)
            bookings.pop()
            del plan[s.id]
            if not finished:
                return False
        return visit(i + 1, skipped + 1, wasted)

    finished = visit(0, 0, 0)
    return best, finished


def solve(sessions, rooms, step_limit=STEP_LIMIT):
    """Return (decisions, number of groups whose search hit the step limit)."""
    options = suitable_rooms(sessions, rooms)
    plan, unfinished = {}, 0
    for group in split_groups([s for s in sessions if options[s.id]]):
        group_plan, finished = search(group, options, step_limit)
        plan.update(group_plan)
        unfinished += not finished
    return decide(sessions, rooms, plan, "chosen by best-fit search"), unfinished


def allocate(sessions, rooms):
    decisions, unfinished = solve(sessions, rooms)
    if unfinished:
        print(f"Note: {unfinished} group(s) hit the step limit; "
              "their result may not be the best possible.")
    return decisions


def decide(sessions, rooms, plan, reason):
    largest = max((r.capacity for r in rooms), default=0)
    return [
        Decision(s, plan[s.id], reason) if s.id in plan
        else Decision(s, None, ALL_OCCUPIED if s.enrolment <= largest
                      else NO_ROOM_BIG_ENOUGH)
        for s in sessions
    ]


if __name__ == "__main__":
    sys.exit(run(allocate, "agent_allocation.csv", "Best-fit agent with backtracking"))
