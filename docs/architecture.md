# Architecture

```mermaid
flowchart TD
    A[rooms.csv, courses.csv, timetable.csv] --> B[Load and validate input]
    B -->|problems found| X[List every problem and stop]
    B -->|valid| C{Method}
    C --> D[First-fit baseline]
    C --> E[Best-fit agent with backtracking]
    D --> F[Verify capacity and clashes]
    E --> F
    F --> G[Allocation, unallocated sessions and reasons]
    G --> H[Timetable officer reviews]
```

| File | Job |
|---|---|
| src/baseline.py | Loading, validation, first-fit, verification, measures, output |
| src/agent.py | Best-fit with backtracking; plain best-fit for comparison |
| src/generate_data.py | Synthetic example data and evaluation scenarios |
| src/run_evaluation.py | Runs every method on every scenario |

## How the agent decides
1. Split sessions into groups that do not overlap in time.
2. Get a starting answer for each group with plain best-fit.
3. Search, largest class first, trying the smallest suitable room first.
4. Back up when even perfect remaining choices could not beat the best answer so far.
5. Stop when the search is complete or reaches 20,000 steps, and keep the best answer.

Fewer unallocated sessions always comes first; fewer unused seats breaks ties.
