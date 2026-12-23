"""The graph: all zones, all connections, and who is next to whom."""

from collections import deque

from flyin.connection import Connection
from flyin.zone import Zone


class Graph:
    """A network of zones linked by connections.

    It is stored as an *adjacency list*: for every zone name we keep
    the list of connections that touch it. Finding the neighbours of
    a zone is then a single dictionary lookup.
    """

    def __init__(self) -> None:
        """Create an empty graph."""
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self._links: dict[str, list[Connection]] = {}
        self._start: Zone | None = None
        self._end: Zone | None = None

    # ----- building the graph (used by the parser) -----

    def add_zone(self, zone: Zone) -> None:
        """Add a zone. The caller makes sure the name is new."""
        self.zones[zone.name] = zone
        self._links[zone.name] = []

    def add_connection(self, connection: Connection) -> None:
        """Add a connection between two zones already in the graph."""
        self.connections.append(connection)
        self._links[connection.zone_a.name].append(connection)
        self._links[connection.zone_b.name].append(connection)

    def set_start(self, zone: Zone) -> None:
        """Mark ``zone`` as the start: it has no capacity limit."""
        zone.unlimited = True
        self._start = zone

    def set_end(self, zone: Zone) -> None:
        """Mark ``zone`` as the end: it has no capacity limit."""
        zone.unlimited = True
        self._end = zone

    # ----- reading the graph -----

    @property
    def has_start(self) -> bool:
        """Return True once a start zone has been set."""
        return self._start is not None

    @property
    def has_end(self) -> bool:
        """Return True once an end zone has been set."""
        return self._end is not None

    @property
    def start(self) -> Zone:
        """Return the start zone."""
        if self._start is None:
            raise ValueError("the graph has no start zone")
        return self._start

    @property
    def end(self) -> Zone:
        """Return the end zone."""
        if self._end is None:
            raise ValueError("the graph has no end zone")
        return self._end

    def connections_of(self, zone: Zone) -> list[Connection]:
        """Return every connection touching ``zone``."""
        return self._links[zone.name]

    def find_connection(
        self, zone_a: Zone, zone_b: Zone
    ) -> Connection | None:
        """Return the connection between two zones, or None."""
        for connection in self._links[zone_a.name]:
            if connection.other_end(zone_a) is zone_b:
                return connection
        return None

    def end_is_reachable(self) -> bool:
        """Return True if some path leads from start to end.

        A plain breadth-first search (BFS) that never enters
        blocked zones. Used to detect disconnected maps early.
        """
        visited = {self.start.name}
        queue = deque([self.start])
        while queue:
            zone = queue.popleft()
            if zone is self.end:
                return True
            for connection in self.connections_of(zone):
                neighbour = connection.other_end(zone)
                if neighbour.is_blocked or neighbour.name in visited:
                    continue
                visited.add(neighbour.name)
                queue.append(neighbour)
        return False
