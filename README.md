*This project has been created as part of the 42 curriculum by tsimao-g.*

# Fly-in

## Description

Fly-in is a drone routing simulation. The program reads a map made of
zones and connections, and has to move every drone from the start zone
to the end zone in as few turns as possible.

A few rules make it harder than a simple shortest path:

- A zone can only hold `max_drones` drones at a time (1 by default).
  The start and end zones have no limit.
- A connection can only be used by `max_link_capacity` drones per turn
  (1 by default).
- `restricted` zones take 2 turns to enter, `priority` zones should be
  preferred, and `blocked` zones can't be entered at all.

The program prints the moves of each turn in the format required by the
subject, for example `D1-roof1 D2-corridorA`.

## Instructions

You need Python 3.10 or newer. `flake8` and `mypy` are only used for
linting.

```sh
make install                 # install flake8 and mypy
make run MAP=path/to/map.txt # run a map with the visual board
make debug MAP=path/to/map.txt
make lint                    # flake8 + mypy
make lint-strict             # flake8 + mypy --strict
make clean                   # remove caches
```

Or run it directly:

```sh
python3 fly_in.py <map_file> [--visual]
```

## Project structure

```
fly_in.py              entry point, reads arguments and handles errors
flyin/parser.py        reads and validates the map file
flyin/zone.py          Zone and ZoneType
flyin/connection.py    Connection between two zones
flyin/graph.py         the map: zones, connections, BFS check
flyin/drone.py         a drone and its route
flyin/reservations.py  how full each zone/connection is on each turn
flyin/planner.py       the pathfinding
flyin/simulation.py    plans the routes, then prints them turn by turn
flyin/display.py       terminal output and colors
```

## Algorithm

The idea is to plan the drones one at a time, and have each drone avoid
the ones that were planned before it.

1. **Check the map can be solved.** A BFS from the start (ignoring
   blocked zones) checks that the end can be reached. If it can't, the
   program prints an error instead of searching forever.
2. **Plan drone by drone.** D1 is planned first, then D2, and so on.
3. **Search in space and time.** Each drone runs Dijkstra, where a state
   is `(zone, turn)` instead of just a zone. From a state the drone can
   wait, move to a neighbour (1 turn) or move to a restricted neighbour
   (2 turns, spending the middle turn on the connection). A move is only
   allowed if the zone and the connection still have room at that turn.
4. **Earliest arrival first.** States are sorted by turn, so the first
   time the search reaches the end zone is the earliest possible arrival.
   On a tie, routes through priority zones win.
5. **Book the route.** Once a drone has its route, it's written in a
   reservation table (how many drones are in each zone and on each
   connection, per turn). The next drone reads that table, so it goes
   around the earlier drones or waits for them.

Why this works well:

- Drones can never collide or get stuck, because each one only uses
  space that is still free, and a drone can always wait at the start
  (which has no limit) until the way is clear.
- When the shortest path is busy, the search sees that a longer path
  arrives sooner than waiting, so drones spread over several paths on
  their own.
- Capacity is counted at the end of each turn, so a spot freed by one
  drone can be taken by another drone on the same turn.

The downside is that it's greedy: an early drone never gives up its
spot for a later one, so the result isn't guaranteed to be optimal on
every map. On the maps provided with the subject it reaches the
optimum every time:

| Map | Target | Result |
|-----|-------:|-------:|
| easy/01_linear_path | 4 | 4 |
| easy/02_simple_fork | 4 | 4 |
| easy/03_basic_capacity | 4 | 4 |
| medium/01_dead_end_trap | 8 | 8 |
| medium/02_circular_loop | 10 | 10 |
| medium/03_priority_puzzle | 6 | 6 |
| hard/01_maze_nightmare | 13 | 13 |
| hard/02_capacity_hell | 16 | 16 |
| hard/03_ultimate_challenge | 26 | 26 |

Complexity: with `Z` zones, `C` connections, `D` drones and a search
limit of `T` turns, one drone's search is `O((Z + C) · T · log(Z·T))`,
so all drones together cost `D` times that. Routes are computed once
and the simulation only replays them.

## Visual representation

- Each move is printed in the color given to the zone in the map, so you
  can follow drones by area. Drones flying toward a restricted zone
  (`D1-a-b`) are shown dimmed.
- With `--visual`, a line under each turn shows where the drones are
  and how full each zone is, for example:

  ```
  D1-junction D2-junction
     after turn 1: junction[D1 D2] 2/2  start[D3 D4]
  ```

  This makes it easy to see which zones are full and which drones are
  waiting.
- Colors are only used in a terminal. If the output goes to a file or a
  pipe, it's plain text in the subject format.

## Example

Input:

```
nb_drones: 2
start_hub: start 0 0 [color=green]
hub: waypoint1 1 0 [color=blue]
hub: waypoint2 2 0 [color=blue]
end_hub: goal 3 0 [color=red]
connection: start-waypoint1
connection: waypoint1-waypoint2
connection: waypoint2-goal
```

Output:

```
D1-waypoint1
D1-waypoint2 D2-waypoint1
D1-goal D2-waypoint2
D2-goal
2 drone(s) delivered in 4 turn(s)
```

Invalid maps are rejected with the line number and the reason:

```
Error in 'map.txt', line 3: invalid zone type 'lava' (expected normal, blocked, restricted or priority)
Error: map cannot be solved: no path from 's' to 'e'
```

## Resources

- [Dijkstra's algorithm](https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm)
- [Breadth-first search](https://en.wikipedia.org/wiki/Breadth-first_search)
- [Cooperative Pathfinding, D. Silver (2005)](https://ojs.aaai.org/index.php/AIIDE/article/view/18726),
  where the reservation table idea comes from
- [Python heapq](https://docs.python.org/3/library/heapq.html)
- [ANSI escape codes](https://en.wikipedia.org/wiki/ANSI_escape_code)

**AI usage:** Claude was used to help design the class structure, draft
the parser and planner, and write this README. I reviewed and tested
everything against the provided maps, and I understand all of the code.
