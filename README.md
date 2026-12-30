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
1. Install Python [version].
2. Run: pip install -r requirements.txt

## Run
- Baseline: python src/baseline.py
- Improved agent: python src/agent.py
- Full evaluation: python src/run_evaluation.py

## Reproduce the results
Run python src/run_evaluation.py. Tables and figures are saved in results/. 

## Tests
Run: pytest tests/

## Limitations
[e.g. synthetic data, small number of scenarios, one semester only]

## Status
[e.g. Milestone 2: skeleton only. Code to be added.]

## AI use
See ai_use_log.md.