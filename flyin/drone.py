"""A drone and the route it will follow."""

from flyin.connection import Connection
from flyin.zone import Zone

# Where a drone can be at the end of a turn: inside a zone, or in the
# middle of a connection (only while flying to a restricted zone).
Position = Zone | Connection


class Drone:
    """One drone of the fleet.

    The whole plan of the drone is stored in ``route``, a list where
    ``route[turn]`` is where the drone is at the end of that turn:

        route[0]  -> the start zone
        route[-1] -> the end zone

    If ``route[t]`` is the same as ``route[t - 1]``, the drone waited.
    """

    def __init__(self, drone_id: int) -> None:
        """Create drone number ``drone_id`` with an empty route."""
        self.drone_id = drone_id
        self.route: list[Position] = []

    @property
    def label(self) -> str:
        """Return the name used in the output, e.g. ``D3``."""
        return f"D{self.drone_id}"

    @property
    def arrival_turn(self) -> int:
        """Return the turn on which the drone reaches the end zone."""
        return len(self.route) - 1

    def position_at(self, turn: int) -> Position:
        """Return where the drone is at the end of ``turn``."""
        last = len(self.route) - 1
        return self.route[min(turn, last)]

    def moved_on(self, turn: int) -> bool:
        """Return True if the drone changed position during ``turn``."""
        if turn < 1 or turn >= len(self.route):
            return False
        return self.route[turn] is not self.route[turn - 1]
