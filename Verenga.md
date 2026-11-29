*This project has been created as part of the 42 curriculum by jakoch.*

# Fly-in

## Description

Fly-in routes a fleet of drones from a start hub to an end hub through a
network of zones and connections, in as few simulation turns as possible.

Each map sets the number of drones, the zones with their coordinates and type,
and the connections between them. Zones and connections can only hold a
limited number of drones at the same time. Zone types change how drones move:

| Type | Effect |
|---|---|
| `normal` | entering takes 1 turn |
| `priority` | entering takes 1 turn; preferred when routes arrive on the same turn |
| `restricted` | entering takes 2 turns; the drone is in flight on the connection in between |
| `blocked` | cannot be entered |

The program parses and validates the map, plans a route for every drone
without breaking any capacity, and prints the simulation turn by turn. It
reaches the known optimum on every map that ships with the subject, including
the bonus challenger map (43 turns).

The graph and the pathfinding are written from scratch, as the subject
requires: no graph library is used, only the standard library.

## Instructions

Requires Python 3.10 or later and [uv](https://docs.astral.sh/uv/).

```bash
make install                         # uv sync: create .venv, install flake8 and mypy
make run                             # run the default map
make run MAP=maps/hard/02_capacity_hell.txt
uv run python -m src <map_file>      # same thing without make
uv run python -m src <map_file> --visual   # animated map in the terminal
```

Other rules:

| Rule | What it does |
|---|---|
| `make debug` | run under `pdb` |
| `make lint` | `flake8` and `mypy` with the flags required by the subject |
| `make lint-strict` | `flake8` and `mypy --strict` |
| `make clean` | remove `__pycache__`, `.mypy_cache` and `.pytest_cache` |

An invalid map prints `Error: line N: <reason>` to stderr and exits with
status 1. A map where the end cannot be reached prints
`Error: no path from '<start>' to '<end>'` and exits with status 1. Ctrl-C
exits with status 130 and no traceback.

## Algorithm explanation

The program runs in four steps: parse, check, plan, simulate.

1. **Parse.** `MapParser` reads the file line by line into a `Network` of
   `Zone` and `Connection` objects and stops at the first invalid line,
   naming the line and the cause.
2. **Check.** `Pathfinder` runs a breadth-first search from start to end,
   skipping blocked zones. If the end is unreachable the program stops with
   a clear error instead of searching forever.
3. **Plan.** `Scheduler` plans the drones one after another. Each drone gets
   the earliest-arriving route that still fits around the drones planned
   before it (prioritised planning with a reservation table).
4. **Simulate.** `Simulation` turns the routes into one output line per
   turn.

**Search in space and time.** A search state is `(zone, turn)`, not just a
zone, because a zone that is full at turn 5 may be free at turn 6. From each
state a drone can:

- wait where it is: `(zone, turn + 1)`;
- move to a neighbour: `(neighbour, turn + cost)`, where the cost is 1, or 2
  for a restricted zone. Blocked zones are skipped.

A move is allowed only if the destination zone has a free place on the
arrival turn and the connection has a free place on the turn the drone
leaves on. A drone in flight to a restricted zone cannot wait on the
connection: it arrives on the next turn, and the connection is free again
from that turn. States sit in a min-heap (`heapq`) ordered by
`(turn, non-priority moves)`, so the first time the end comes off the heap
is the earliest possible arrival (Dijkstra, where the cost is the turn).

**Priority zones** break ties. Among routes that arrive on the same turn, the
search keeps the one with the fewest moves into non-priority zones, so a
drone goes through priority zones whenever that costs no extra turn. A state
reached again with fewer non-priority moves replaces the old one. This is
safe, because every path into `(zone, turn)` comes from an earlier turn, and
earlier turns are finished before that state leaves the heap.

**Booking calendar.** Two dictionaries count how many drones use each slot:
`zone_use[(zone, turn)]` and `link_use[(connection, turn)]`. After a drone's
route is found, every slot it uses is booked, so later drones see only what
is still free. Start and end zones have no limit. A connection is keyed by
the unordered pair of its endpoints (a `frozenset`), because connections are
bidirectional: `a-b` and `b-a` are the same connection, which is also how the
parser detects duplicates.

**Complexity and memory.** One search visits at most `Z × T` states, where
`Z` is the number of zones and `T` the last turn. A state is pushed again only
when it is reached with fewer non-priority moves, which happens a bounded
number of times, so planning `D` drones costs about
`O(D · Z · T · log(Z · T))`. Each drone is planned once and nothing is
recomputed or cached between drones, except the calendar itself, which grows
with the number of booked slots (`O(D · route length)`). The subject maps
plan in well under a second; very large fleets are slower (1,000 drones on
`ultimate_challenge` take about 40 s), because the searches of later drones
cover many more free `(zone, turn)` slots.

**Why this approach.** Planning drones one at a time keeps every search small
and simple, and the calendar guarantees that no capacity is ever broken. The
trade-off is that planning greedily in drone order is not optimal on every
possible map. It does reach the optimum on all ten maps of the subject:

| Map | Drones | Optimum | Fly-in |
|---|---:|---:|---:|
| easy/01_linear_path | 2 | 4 | 4 |
| easy/02_simple_fork | 4 | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 | 4 |
| medium/01_dead_end_trap | 5 | 8 | 8 |
| medium/02_circular_loop | 6 | 10 | 10 |
| medium/03_priority_puzzle | 5 | 6 | 6 |
| hard/01_maze_nightmare | 8 | 13 | 13 |
| hard/02_capacity_hell | 12 | 16 | 16 |
| hard/03_ultimate_challenge | 15 | 26 | 26 |
| challenger/01_the_impossible_dream | 25 | 43 | 43 |

## Visual representation

**Coloured output.** In a terminal, every move is printed in the colour of
the zone it reaches, taken from the map's `color=` values (about twenty
colour names are known, such as `red`, `blue`, `gold` or `cyan`). Drones that
end up in the same place share a colour, so bottlenecks and parallel routes
stand out at a glance. When the output is piped or redirected it stays plain
text, which keeps it exactly in the format the subject specifies, and
unknown colour names are printed without colour.

**`--visual`.** Redraws the map in the terminal, one frame per turn (0.7
seconds each). Zones sit at their map coordinates, coloured with their
`color=` value. Under each zone, one dot per place shows how full it is
(`●` drone, `○` free place, red when full). A zone with more places than fit
under its name shows `count/capacity` instead. The start and end hubs, which
have no limit, show `●n` for the drones in them. `»n` marks `n` drones in
flight to a restricted zone, and `✕` marks a blocked zone. The header shows
the turn, the number of delivered drones and that turn's output line, and a
legend sits under the map.

This makes waiting and queuing visible, which the plain text output only
implies: you can see a bottleneck fill up, a drone sit in a waiting zone, or
a restricted connection carry a drone for two turns.

## Example

Input, `maps/medium/03_priority_puzzle.txt`:

```text
nb_drones: 5

start_hub: start 0 0 [color=green]
hub: slow_path1 1 -1 [zone=restricted color=red]
hub: slow_path2 2 -1 [color=red]
hub: fast_junction 1 0 [zone=priority color=blue max_drones=2]
hub: fast_path 2 0 [zone=priority color=blue]
hub: merge_point 3 0 [color=yellow max_drones=3]
end_hub: goal 4 0 [color=green]

connection: start-slow_path1
connection: start-fast_junction
connection: slow_path1-slow_path2
connection: slow_path2-merge_point
connection: fast_junction-fast_path
connection: fast_path-merge_point
connection: merge_point-goal [max_link_capacity=2]
```

Output, `uv run python -m src maps/medium/03_priority_puzzle.txt`:

```text
D1-fast_junction D3-start-slow_path1
D1-fast_path D2-fast_junction D3-slow_path1 D5-start-slow_path1
D1-merge_point D2-fast_path D3-slow_path2 D4-fast_junction D5-slow_path1
D1-goal D2-merge_point D3-merge_point D4-fast_path D5-slow_path2
D2-goal D3-goal D4-merge_point D5-merge_point
D4-goal D5-goal
```

Each line is one turn. `D<id>-<zone>` means the drone reached that zone.
`D<id>-<a>-<b>` means it is in flight on connection `a-b` towards a
restricted zone. Drones that wait or are already delivered are left out.
All 5 drones arrive in 6 turns, the optimum: D3 and D5 take the slow
restricted path so the others don't have to queue for the fast one.

Errors stop the program before any simulation, naming the line and the cause:

```text
$ uv run python -m src bad_zone_type.txt
Error: line 3: invalid zone type 'lava'

$ uv run python -m src disconnected.txt
Error: no path from 'a' to 'c'
```

## Project structure

```text
fly_in/
├── Makefile
├── README.md
├── pyproject.toml
├── uv.lock
├── maps/                  subject maps: easy, medium, hard, challenger
└── src/
    ├── __main__.py        FlyIn: command-line entry point
    ├── parser.py          MapParser: file -> validated Network
    ├── models.py          Zone, Connection, ZoneType
    ├── graph.py           Network: zones, connections, capacities
    ├── pathfinder.py      Pathfinder: BFS reachability check
    ├── scheduler.py       Scheduler: time-expanded search + booking calendar
    ├── simulation.py      Simulation: routes -> turn-by-turn output
    ├── display.py         Display: coloured output
    ├── mapview.py         MapView: --visual terminal animation
    └── errors.py          FlyInError, ParseError, UnsolvableError
```

## Resources

- Python documentation:
  [`heapq`](https://docs.python.org/3/library/heapq.html),
  [`collections.deque`](https://docs.python.org/3/library/collections.html#collections.deque),
  [`dataclasses`](https://docs.python.org/3/library/dataclasses.html),
  [`enum`](https://docs.python.org/3/library/enum.html)
- [Breadth-first search](https://en.wikipedia.org/wiki/Breadth-first_search)
- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Multi-agent pathfinding](https://en.wikipedia.org/wiki/Multi-agent_pathfinding),
  in particular cooperative A* with a reservation table
- [mypy documentation](https://mypy.readthedocs.io/)
- [flake8 documentation](https://flake8.pycqa.org/)
- [uv documentation](https://docs.astral.sh/uv/)

### AI usage

I used Claude (Anthropic) as an assistant, not as a code generator I paste
from. I own the architecture and the core algorithm, and I can explain every
part of the code.

**Who wrote what**

- **Mine:** the parser and its validation, the graph model, the BFS
  reachability check, the search over `(zone, turn)` states, the booking
  calendar, the scheduler and the simulation output.
- **Written by Claude at my request and reviewed by me:** the priority
  tie-break, the fixes for Ctrl-C during `--visual` and for non-UTF-8 map
  files, and the stricter integer validation and the unknown-line-type error
  message in the parser.
- **Claude:** step-through explanations that taught me BFS, `heapq` and
  time-expanded search on this project's own code; docstrings, lint and type
  fixes; the drawing code of `--visual` (`MapView`, built on my
  `Simulation.positions`); the move of the project to `uv` and the `src/`
  layout; reviews and drafts of this README.

**Verification**

- A final review against the subject and the evaluation sheet: Claude wrote
  its own rule checker from the subject text, without importing my code, and
  it confirmed that all ten subject maps are valid and reach their optimum.
  It also ran 400 random maps with no rule violation and no crash.
- Nothing AI-made is taken on trust: every change is checked with
  `make lint-strict` and a run of every map against its known optimum, and
  the example outputs in this README come from the real program.