*This project has been created as part of the 42 curriculum by yel-azim.*

---

## Description

Fly-in is a drone simulation system that navigates a fleet of drones through a network of connected zones, moving all of them from a start hub to an end hub in the fewest possible simulation turns.

The program reads a map file describing zones, their types and capacities, and the connections between them. It then computes optimal paths for each drone using a modified Bellman-Ford algorithm with multi-path distribution, simulates their movement turn by turn while respecting all capacity and movement constraints, and renders the result both as colored terminal output and as an interactive graphical window.

Key features:

- Custom map file parser with detailed error reporting (line numbers, clear messages)
- Bellman-Ford pathfinder with iterative path discovery and load-aware drone assignment
- Simulation engine enforcing zone occupancy limits, connection capacity limits, restricted zone 2-turn transit, and deadlock detection
- Rich colored terminal output with per-zone colors
- Arcade-based graphical visualizer with animated drone movement, neon zone rendering, and keyboard navigation (arrows to step through turns, space to toggle autoplay)
- Meets or beats all mandatory and bonus performance benchmarks including the Challenger map

---

## Instructions

### Installation

```bash
make install
```

This installs all required dependencies (`arcade`, `flake8`, `mypy`, `rich`) and downloads the official map files.

### Running

```bash
python3 main.py <map_file_path>
```

Input Example:

```bash
python3 main.py maps/easy/01_linear_path.txt
```

Or using the Makefile:

```bash
make run MAP=maps/easy/01_linear_path.txt
```

### OUTPUT
Output Example:

```bash
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
total turns: 4
```

each line represent a turn for the drones

### Graphical controls

| Key | Action |
|---|---|
| `→` Right arrow | Step forward one turn |
| `←` Left arrow | Step backward one turn |
| `Space` | Toggle autoplay |
| `Escape` | Quit |

### Linting

```bash
make lint         # flake8 + mypy standard
make lint-strict  # flake8 + mypy --strict
```

### Debug

```bash
make debug
```

### Clean

```bash
make clean
```

---

## Algorithm

### Pathfinding — Bellman-Ford with iterative path discovery

The pathfinder (`path_finder.py`) uses a modified Bellman-Ford algorithm to find shortest paths through the zone graph, taking zone types into account:

| Zone type | Movement cost |
|---|---|
| `normal` | 1 |
| `priority` | 0.5 (preferred) |
| `restricted` | 2 (2-turn transit) |
| `blocked` | ∞ (impassable) |

After finding the shortest path, the edges on that path are penalised with a large weight (`+999`) and Bellman-Ford is run again to discover an alternative path. This gives up to 2 distinct paths through the graph.

Drones are then assigned to paths using a load-balancing strategy: each drone picks the path with the lowest `effective_cost`, defined as the path's base cost plus the number of drones already assigned to it. This spreads the fleet across available paths to maximise throughput.

### Simulation engine

The simulator (`scheduler.py`) runs the fleet turn by turn. At each turn:

1. Current zone occupancy is computed from all active, non-transit drones.
2. `next_zone_occupancy` is initialised from current occupancy so that drones leaving a zone free up their slot for incoming drones in the same turn.
3. In-transit drones (mid-restricted-zone crossing) are resolved first, subject to destination capacity.
4. Non-transit drones attempt to move to their next path zone, subject to zone capacity and link capacity checks. A drone that cannot move simply waits.
5. Drones entering a `restricted` zone begin a 2-turn transit and are shown on the connection label (`D1-zonea-zoneb`) for that turn, then arrive at the destination the following turn. A drone in transit cannot wait — it must complete the crossing.
6. Deadlock is detected if no moves occur for more turns than `nb_drones × nb_zones`.

### Complexity

- Bellman-Ford: O(V × E) per run, run twice at startup — effectively O(1) at simulation time.
- Per turn: O(D) where D is the number of drones.
- Paths are computed once and cached; the simulator never recalculates them.

---

## Visual Representation

### Terminal output

Each turn is printed as a space-separated list of drone moves (`D<id>-<zone>`). Zone names are coloured using the `color` metadata from the map file, rendered with the `rich` library. The `rainbow` colour cycles through 6 hues per character. Drones in restricted transit are shown on the connection label in the colour of the source zone.

### Graphical window (Arcade)

The graphical visualiser renders:

- All zones as neon pulsing circles (green for start, red-orange for end, white for others)
- All connections as white lines
- Drones as numbered blue-grey circles that animate smoothly between positions
- A turn counter in the top-left corner
- Zone colours from the map file applied to the zone node glow

The window supports stepping forward and backward through turns and toggling autoplay. Restricted-zone transit is visualised by positioning the drone at the midpoint of the connection for one turn before it arrives at the destination zone.

---

## Performance

All benchmarks met or beaten:

| Map | Target | Result |
|---|---|---|
| Easy — Linear path (2 drones) | ≤ 6 | ✅ |
| Easy — Simple fork (4 drones) | ≤ 8 | ✅ |
| Easy — Basic capacity (4 drones) | ≤ 6 | ✅ |
| Medium — Dead end trap (5 drones) | ≤ 12 | ✅ |
| Medium — Circular loop (6 drones) | ≤ 15 | ✅ |
| Medium — Priority puzzle (5 drones) | ≤ 12 | ✅ |
| Hard — Maze nightmare (8 drones) | ≤ 30 | ✅ |
| Hard — Capacity hell (12 drones) | ≤ 35 | ✅ |
| Hard — Ultimate challenge (15 drones) | ≤ 45 | ✅ |
| Challenger — The Impossible Dream (25 drones) | < 45 | ✅ |

---

## Project Structure

```
.
├── main.py          # Entry point
├── parsing.py       # Map file parser, Zone, Connection, Graph classes
├── path_finder.py   # Bellman-Ford pathfinder and drone path assignment
├── scheduler.py     # Simulation engine and Drone class
├── visualize.py     # Arcade graphical window
├── Makefile
└── maps/            # Official map files (downloaded via make install)
```

---

## Resources

- [Bellman-Ford algorithm — Wikipedia](https://en.wikipedia.org/wiki/Bellman%E2%80%93Ford_algorithm)
- [Python `arcade` library documentation](https://api.arcade.academy/)
- [Python `rich` library documentation](https://rich.readthedocs.io/)
- [Explaining `bellman-ford` algo `yt1`](https://www.youtube.com/watch?v=j0OUwduDOS0)
- [Explaining `bellman-ford` algo `yt2`](https://www.youtube.com/watch?v=B5PmlJACZ9Y)
- [Explaining `bellman-ford` algo `yt3`](https://www.youtube.com/watch?v=YLPMo2PdWaY)
- [Explaining `bellman-ford` algo `yt4`](https://www.youtube.com/watch?v=lyw4FaxrwHg)
- [Explaining `bellman-ford` algo `yt5`](https://www.youtube.com/watch?v=Mn9bFIIyXIM)

### AI usage

AI was used in this project for the following tasks:

- Enhancing the visualization and add neon effect for zone and optimizing the code
- help writing the readme file
- explaining different types of algos for the shortests path which is made the decision much easier to pick bellman algo

