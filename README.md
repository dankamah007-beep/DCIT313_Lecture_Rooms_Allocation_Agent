# Seat-Fit: Lecture Rooms Allocation Agent

DCIT 313 Semester Project, University of Ghana
Team: WISE MASTER BUILDERS
Members and roles: Estella Gyamaa Agunobi [Documentation and Integration Lead], Daniel Ankamah [Proposed Agent Developer], Redeemer Jerrey Kow Williams [Baseline Algorithm Developer], Ashraf Alhassani [Testing and Evaluation Lead], Stephen Doe Sumagbo [Data Preparation Lead]

## Purpose
An agent that assigns lecture rooms to already-scheduled course sessions so that classes are seated in rooms that fit them, with as little wasted space as possible.

## Research question
Does best-fit allocation with backtracking leave fewer sessions unallocated, and fewer unused seats per allocated session, than first-fit on the same timetable and rooms?

## How the agent works
Receive timetable, enrolments and room capacities -> validate input -> check constraints -> choose a room for each session -> verify the result -> output the allocation and a list of unallocated sessions -> log every decision. A human timetable officer reviews the output.

## Folder guide
- src/: baseline and improved allocation code, constraint checker
- data/: room, course and timetable files (see data/README.md)
- tests/: automated checks
- evaluation/: frozen test scenarios and metric scripts
- results/: tables, figures and the failure log
- docs/: proposal, architecture diagram, system card
- ai_use_log.md: AI tools used and how output was verified

## Setup
1. Install Python 3.10 or newer (tested on 3.12).
2. Run: pip install -r requirements.txt

## Run
- Example data (already included): python src/generate_data.py
- Baseline: python src/baseline.py
- Improved agent: python src/agent.py
- Full evaluation: python src/run_evaluation.py
- Room order check: python src/check_room_order.py (after the full evaluation)

## Reproduce the results
Run python src/run_evaluation.py. Tables and figures are saved in results/:
- summary.csv: totals per load and method
- metrics.csv: every scenario and method
- failure_log.csv: every session left without a room, and why
- comparison.png: chart of the summary
- room_order_check.csv: the baseline with different room orders (from check_room_order.py)

To rebuild the frozen scenarios themselves: python src/generate_data.py --scenarios

## Results
30 synthetic timetables, 10 per load, 12 rooms each.

| Load | Method | Unallocated sessions | Mean unused seats |
|---|---|---|---|
| Light | First-fit (baseline) | 5 of 903 (0.55%) | 99.5 |
| Light | Best-fit, no backtracking | 1 of 903 (0.11%) | 22.7 |
| Light | Agent | 1 of 903 (0.11%) | 20.6 |
| Medium | First-fit (baseline) | 37 of 1493 (2.48%) | 100.5 |
| Medium | Best-fit, no backtracking | 15 of 1493 (1.00%) | 39.1 |
| Medium | Agent | 9 of 1493 (0.60%) | 32.3 |
| Heavy | First-fit (baseline) | 148 of 2078 (7.12%) | 100.2 |
| Heavy | Best-fit, no backtracking | 108 of 2078 (5.20%) | 56.6 |
| Heavy | Agent | 72 of 2078 (3.46%) | 50.1 |

On this data the answer to the research question is yes. Compared with first-fit,
the agent left fewer sessions unallocated in 22 scenarios and the same number in 8,
and had fewer unused seats per allocated session in all 30. Most of the saving in
seats comes from best-fit itself; backtracking adds a smaller saving and places
more sessions when rooms are scarce.

First-fit depends on the order of the rooms, so we also tried 50 random orders per
scenario. None of the 1,500 beat the agent on either measure (see docs/baseline.md).

## Tests
Run: pytest tests/

## Limitations
- All data is synthetic, so these results may not hold for real UG timetables.
- Only capacity and time clashes are considered, not location, equipment,
  accessibility or lecturer preferences.
- The agent's search has a step limit. Most medium-load days and all heavy-load days
  reach it, so those answers are valid but may not be the best possible.

## Status
Data generator, baseline, agent, evaluation and tests are working on synthetic data.

## AI use
See ai_use_log.md.