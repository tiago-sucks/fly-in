"""Pathfinding: give every drone a route that never breaks a rule.

The idea, in three sentences:

1. Drones are planned one after the other (D1, then D2, ...).
2. Each drone searches the fastest route through SPACE and TIME,
   only using places that still have room at that exact turn.
3. Its route is then written in the ReservationTable, so the next
   drones see it and go around it (or wait).

A "state" of the search is (zone name, turn): "I am in this zone at
the end of this turn". From a state a drone can:

* wait:               (zone, t)  ->  (zone, t + 1)
* fly to a neighbour: (zone, t)  ->  (next, t + 1)
* fly to a restricted neighbour, which takes two turns:
                      (zone, t)  ->  (next, t + 2)
  (at the end of turn t + 1 the drone is on the connection)
"""

import heapq

from flyin.drone import Drone, Position
from flyin.graph import Graph
from flyin.reservations import ReservationTable
from flyin.zone import Zone

State = tuple[str, int]  # (zone name, turn)


class NoPathError(Exception):
    """Raised when no route can lead from the start to the end."""


class Planner:
    """Compute a conflict-free route for every drone."""

    def __init__(self, graph: Graph) -> None:
        """Create a planner for ``graph`` with an empty calendar."""
        self.graph = graph
        self.reservations = ReservationTable()

    def plan(self, drones: list[Drone]) -> None:
        """Fill ``drone.route`` for every drone, in order.

        Raises:
            NoPathError: If the end zone cannot be reached at all.
        """
        if not self.graph.end_is_reachable():
            raise NoPathError(
                f"no path from '{self.graph.start.name}' "
                f"to '{self.graph.end.name}'"
            )
        for drone in drones:
            drone.route = self._find_route()
            self._book_route(drone.route)

    # ----- the search -----

    def _find_route(self) -> list[Position]:
        """Return the earliest-arriving route for one drone.

        This is Dijkstra's algorithm on (zone, turn) states. The heap
        is ordered by (turn, penalty), so:

        * the first time the end zone is popped, it is the earliest
          possible arrival;
        * among routes arriving on the same turn, the one with the
          lowest penalty wins. Entering a non-priority zone costs 1
          penalty point, so priority zones are preferred.
        """
        start = self.graph.start
        # After `last_turn` nothing is booked any more, so a drone can
        # always finish within 2 turns per zone after it. Searching
        # further would be useless.
        horizon = self.reservations.last_turn + 2 * len(self.graph.zones)

        first: State = (start.name, 0)
        came_from: dict[State, State | None] = {first: None}
        best_penalty: dict[State, int] = {first: 0}
        heap: list[tuple[int, int, str]] = [(0, 0, start.name)]
        done: set[State] = set()

        while heap:
            turn, penalty, name = heapq.heappop(heap)
            state = (name, turn)
            if state in done:
                continue
            done.add(state)

            zone = self.graph.zones[name]
            if zone is self.graph.end:
                return self._build_route(state, came_from)
            if turn >= horizon:
                continue

            for next_zone, arrival, cost in self._moves_from(zone, turn):
                next_state = (next_zone.name, arrival)
                new_penalty = penalty + cost
                old_penalty = best_penalty.get(next_state)
                if old_penalty is not None and old_penalty <= new_penalty:
                    continue
                best_penalty[next_state] = new_penalty
                came_from[next_state] = state
                heapq.heappush(heap, (arrival, new_penalty, next_zone.name))

        # Cannot happen when end_is_reachable() is True, but be safe.
        raise NoPathError("could not schedule a drone")

    def _moves_from(
        self, zone: Zone, turn: int
    ) -> list[tuple[Zone, int, int]]:
        """List the legal moves from ``zone`` at the end of ``turn``.

        Each move is (destination, arrival turn, penalty).
        """
        moves: list[tuple[Zone, int, int]] = []

        # Option 1: stay where we are.
        if self.reservations.zone_has_room(zone, turn + 1):
            moves.append((zone, turn + 1, 0))

        # Option 2: fly to a neighbour.
        for connection in self.graph.connections_of(zone):
            neighbour = connection.other_end(zone)
            if neighbour.is_blocked:
                continue
            if not self.reservations.link_has_room(connection, turn + 1):
                continue
            arrival = turn + neighbour.move_cost
            if not self.reservations.zone_has_room(neighbour, arrival):
                continue
            penalty = 0 if neighbour.is_priority else 1
            moves.append((neighbour, arrival, penalty))

        return moves

    # ----- turning the search result into a route -----

    def _build_route(
        self, last: State, came_from: dict[State, State | None]
    ) -> list[Position]:
        """Walk back from the end state and list one position per turn."""
        states: list[State] = []
        current: State | None = last
        while current is not None:
            states.append(current)
            current = came_from[current]
        states.reverse()

        route: list[Position] = [self.graph.zones[states[0][0]]]
        for (prev_name, prev_turn), (name, turn) in zip(states, states[1:]):
            zone = self.graph.zones[name]
            if turn - prev_turn == 2:
                # Restricted move: one turn spent on the connection.
                previous = self.graph.zones[prev_name]
                connection = self.graph.find_connection(previous, zone)
                if connection is None:
                    raise NoPathError("internal error: missing connection")
                route.append(connection)
            route.append(zone)
        return route

    def _book_route(self, route: list[Position]) -> None:
        """Write a finished route into the reservation table."""
        for turn in range(1, len(route)):
            here = route[turn]
            before = route[turn - 1]

            if isinstance(here, Zone):
                self.reservations.book_zone(here, turn)

            if here is before:
                continue  # waited: no connection used
            if not isinstance(here, Zone):
                # Just entered a connection toward a restricted zone.
                self.reservations.book_link(here, turn)
            elif isinstance(before, Zone):
                # Normal one-turn move between two zones.
                link = self.graph.find_connection(before, here)
                if link is not None:
                    self.reservations.book_link(link, turn)
            # else: arriving from a connection, already booked.
