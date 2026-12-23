"""Remember how full every zone and connection is on every turn."""

from flyin.connection import Connection
from flyin.zone import Zone


class ReservationTable:
    """A calendar of the capacity already taken by planned drones.

    Two counters, both indexed by (name, turn):

    * zones: how many drones are INSIDE a zone at the end of a turn
      (drones that wait there count too).
    * links: how many drones START crossing a connection on a turn.

    Because counts are taken at the end of a turn, a drone leaving a
    zone frees its place for another drone arriving on the same turn,
    exactly like the subject asks.
    """

    def __init__(self) -> None:
        """Create an empty table."""
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[str, int], int] = {}
        self.last_turn = 0

    # ----- questions -----

    def zone_usage(self, zone: Zone, turn: int) -> int:
        """Return how many drones are in ``zone`` at end of ``turn``."""
        return self._zones.get((zone.name, turn), 0)

    def link_usage(self, connection: Connection, turn: int) -> int:
        """Return how many drones enter ``connection`` on ``turn``."""
        return self._links.get((connection.name, turn), 0)

    def zone_has_room(self, zone: Zone, turn: int) -> bool:
        """Return True if one more drone fits in ``zone`` on ``turn``."""
        if zone.unlimited:
            return True
        return self.zone_usage(zone, turn) < zone.max_drones

    def link_has_room(self, connection: Connection, turn: int) -> bool:
        """Return True if one more drone may use ``connection``."""
        used = self.link_usage(connection, turn)
        return used < connection.max_link_capacity

    # ----- bookings -----

    def book_zone(self, zone: Zone, turn: int) -> None:
        """Count one more drone inside ``zone`` on ``turn``."""
        key = (zone.name, turn)
        self._zones[key] = self._zones.get(key, 0) + 1
        self.last_turn = max(self.last_turn, turn)

    def book_link(self, connection: Connection, turn: int) -> None:
        """Count one more drone entering ``connection`` on ``turn``."""
        key = (connection.name, turn)
        self._links[key] = self._links.get(key, 0) + 1
        self.last_turn = max(self.last_turn, turn)
