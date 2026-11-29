# Fly-in

A drone routing and traffic simulation developed as part of the 42 curriculum.

Fly-in simulates multiple drones travelling through a network of connected zones. It parses a map, plans routes for the drones, and schedules their movements while respecting zone capacities, connection capacities, and movement costs.

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Maps](#maps)
- [How It Works](#how-it-works)
- [Algorithm Explanation](#algorithm-explanation)
- [Design Decisions](#design-decisions)
- [Performance Analysis](#performance-analysis)
- [Challenges and Solutions](#challenges-and-solutions)
- [Testing and Validation](#testing-and-validation)
- [Project Structure](#project-structure)
- [Resources](#resources)
- [Use of AI](#use-of-ai)

## Requirements

- Python 3.10 or later
- [uv](https://docs.astral.sh/uv/) for dependency and environment management

## Installation

Clone the repository and navigate to the project directory.

Synchronise the environment and install the development dependencies:

```bash
uv sync
```

## Usage

### Run the default map

```bash
make run
```

By default, this runs:

```text
maps/easy/01_linear_path.txt
```

### Run a specific map

Use the `MAP` variable with the Makefile:

```bash
make run MAP=maps/medium/01_dead_end_trap.txt
```

Alternatively, run the application directly:

```bash
uv run python -m src <map_file>
```

For example:

```bash
uv run python -m src maps/hard/01_maze_nightmare.txt
```

### Visual mode

To display the network visually, use the `--visual` option:

```bash
uv run python -m src maps/easy/01_linear_path.txt --visual
```

### Debugging

Start the application with Python's debugger:

```bash
make debug
```

### Development commands

| Command | Description |
|---|---|
| `make install` | Synchronises the project environment |
| `make run` | Runs the default map |
| `make debug` | Runs the application through the Python debugger |
| `make lint` | Runs Flake8 and Mypy |
| `make lint-strict` | Runs Flake8 and strict Mypy checks |
| `make clean` | Removes Python cache files and Mypy cache |

## Maps

The `maps/` directory contains the simulation scenarios, organised by difficulty.

| Directory | Description |
|---|---|
| `easy/` | Basic routing and capacity scenarios |
| `medium/` | More complex routing and scheduling scenarios |
| `hard/` | Challenging routing and capacity scenarios |
| `challenger/` | Optional advanced challenge |

Each map describes the drone network, including its zones, connections, and simulation constraints.

## How It Works

The application follows a sequence of stages:

1. **Parsing:** The map parser reads the input file and validates its contents.
2. **Network construction:** Zones and connections are represented as a graph.
3. **Reachability check:** A breadth-first search checks whether a route exists from the starting zone to the destination.
4. **Route scheduling:** The scheduler calculates routes for the drones while accounting for timing and capacity constraints.
5. **Simulation:** The planned routes are executed turn by turn.
6. **Display:** The simulation output is presented in the terminal or through the visual interface.

## Algorithm Explanation

### Graph representation

The network is represented as a graph:

- Zones are vertices.
- Connections between zones are edges.
- Connections are bidirectional.
- Each zone has properties such as its type, coordinates, and maximum drone capacity.
- Connections also have capacity constraints.

A drone can move between connected zones, but its movement must respect the restrictions of the network.

### Breadth-first search

Breadth-first search (BFS) is used to check whether a route exists between the starting and ending zones.

The search uses a queue and visits connected, non-blocked zones until it finds the destination or exhausts the reachable network.

The implementation uses `collections.deque` for efficient queue operations.

### Time-expanded scheduling

Finding a topological route is not sufficient when several drones share the same network. A route may be valid but impossible to follow at a particular turn because a zone or connection is occupied.

The scheduler therefore searches through a time-expanded state space.

A state is represented as:

```text
(zone, turn)
```

This allows the scheduler to distinguish between a drone occupying the same zone at different turns.

A min-heap prioritises states by:

1. Earliest arrival turn.
2. Number of movement steps.
3. Zone name as a deterministic tie-breaker.

The scheduler considers two possible actions:

- **Wait:** Remain in the current zone for another turn.
- **Move:** Travel to a connected zone, provided the destination is not blocked and the relevant capacity constraints are satisfied.

### Movement costs

Movement cost depends on the destination zone:

| Zone type | Movement cost |
|---|---:|
| Normal | 1 turn |
| Priority | 1 turn |
| Restricted | 2 turns |
| Blocked | Cannot enter |

Waiting is allowed inside zones. A drone cannot wait halfway through a connection.

### Capacity reservations

The scheduler maintains reservations for zones and connections.

- A destination zone must have available capacity when the drone arrives.
- A connection must have available capacity when the drone begins crossing it.
- A connection becomes available again when the drone arrives at its destination.
- Waiting and rerouting are considered when a move is not currently possible.

These reservations prevent drones from exceeding the network's capacity constraints.

### Multiple drones

Drones are planned sequentially in their defined order.

After a route is found, its zone and connection usage is recorded. The next drone is then planned against the updated reservations.

This is a greedy scheduling strategy: each drone receives the earliest feasible route available given the reservations already made.

It does not guarantee a globally optimal solution across all possible combinations of drone routes, but it provides a practical approach to multi-drone scheduling.

## Design Decisions

### Separate pathfinding from scheduling

BFS is used for basic network reachability, while the scheduler uses a time-expanded search.

This separates the question of whether a route exists from the more complex question of when a drone can travel through that route.

### Use of a priority queue

A min-heap allows the scheduler to explore the earliest-arriving states first. This is appropriate because movement costs and waiting times affect arrival times.

### Sequential drone planning

Planning drones sequentially makes reservation management straightforward. Each planned route becomes a constraint for subsequent drones.

The trade-off is that the result can depend on drone planning order and may not be globally optimal.

### Explicit reservations

Zone occupancy and connection usage are tracked separately. This makes it possible to enforce their different capacity and timing rules.

### Input validation

The parser validates map data before scheduling begins. Invalid values and unknown line types produce descriptive errors rather than being silently accepted.

## Performance Analysis

The implementation was evaluated using the supplied benchmark maps.

The following results were obtained during development:

| Difficulty | Map | Result (turns) |
|---|---|---:|
| Easy | 01 - Linear Path | 4 |
| Easy | 02 - Simple Fork | 4 |
| Easy | 03 - Basic Capacity | 4 |
| Medium | 01 - Dead End Trap | 8 |
| Medium | 02 - Circular Loop | 10 |
| Medium | 03 - Priority Puzzle | 6 |
| Hard | 01 - Maze Nightmare | 13 |
| Hard | 02 - Capacity Hell | 16 |
| Hard | 03 - Ultimate Challenge | 26 |
| Challenger | 01 - The Impossible Dream | 43 |

The required benchmark targets were reached on all nine mandatory maps. The optional Challenger target was also reached.

The results demonstrate that the scheduler handles increasingly complex routing and capacity constraints while maintaining the expected simulation behaviour.

The main performance considerations are:

- The time-expanded search explores zone-and-turn states rather than zones alone.
- The priority queue determines which states are explored first.
- Reservation checks add work as more drones are scheduled.
- Sequential planning avoids the complexity of jointly searching all drones' routes, but can sacrifice global optimality.

Performance depends on the map structure, number of drones, and capacity constraints.

## Challenges and Solutions

### Coordinating multiple drones

A shortest path for one drone does not necessarily remain feasible when other drones are using the same network.

**Solution:** The scheduler tracks zone occupancy and connection usage by turn, allowing it to account for previously scheduled drones.

### Handling waiting and movement costs

A drone may need to wait for a zone or connection to become available. Restricted zones also introduce additional movement time.

**Solution:** The scheduler includes waiting as a possible action and represents time explicitly in its search states.

### Detecting unreachable destinations

Because waiting is always an available action, a scheduling search could continue exploring later turns even when no topological route exists.

**Solution:** A preliminary BFS reachability check detects disconnected networks before scheduling begins.

### Improving search efficiency

Using a regular list as a BFS queue and removing its first element with `pop(0)` is inefficient because the remaining elements must be shifted.

**Solution:** The BFS implementations use `collections.deque` and `popleft()` for efficient queue operations.

### Improving input error handling

Malformed numeric values and unknown map line types should produce useful errors rather than confusing conversion failures.

**Solution:** The parser validates integer formats and reports errors with the relevant line number and offending value.

## Testing and Validation

The project was validated during development using:

- The supplied easy, medium, and hard benchmark maps.
- The optional Challenger map.
- Development test cases covering routing, capacities, parsing, and edge cases.
- Manual execution through the command-line interface.
- Python compilation checks.
- Flake8 and Mypy checks through the Makefile.

The benchmark results above were used to verify routing and scheduling performance.

## Project Structure

```text
fly_in/
├── maps/
│   ├── easy/
│   ├── medium/
│   ├── hard/
│   ├── challenger/
│   └── README.md
├── src/
│   ├── __init__.py
│   ├── __main__.py
│   ├── parser.py
│   ├── models.py
│   ├── graph.py
│   ├── pathfinder.py
│   ├── scheduler.py
│   ├── simulation.py
│   ├── display.py
│   ├── mapview.py
│   └── errors.py
├── .gitignore
├── Makefile
├── pyproject.toml
├── uv.lock
└── README.md
```

## Resources

The following resources were useful during development:

- (https://docs.python.org/3/)
- (https://docs.python.org/3/library/collections.html)
- (https://docs.python.org/3/library/heapq.html)
- (https://en.wikipedia.org/wiki/Breadth-first_search)
- (https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- (https://docs.astral.sh/uv/)
- (https://www.youtube.com/watch?)

## Use of AI

AI tools were used as development assistance during the project.

They were used to help:

- Review code structure and identify potential improvements.
- Understand Python concepts and standard-library functionality.
- Investigate bugs and interpret error messages.
