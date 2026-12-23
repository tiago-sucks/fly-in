"""Zones are the places (graph nodes) where drones can be."""

from enum import Enum


class ZoneType(Enum):
    """The four kinds of zone a map can declare with ``zone=<type>``."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class Zone:
    """One zone of the map.

    Attributes:
        name: Unique name of the zone (no dashes, no spaces).
        x: Horizontal coordinate (only used for display).
        y: Vertical coordinate (only used for display).
        zone_type: normal, blocked, restricted or priority.
        color: Optional color name used by the terminal display.
        max_drones: How many drones may be inside at the same time.
        unlimited: True for the start and end zones, which ignore
            ``max_drones`` and can hold any number of drones.
    """

    def __init__(
        self,
        name: str,
        x: int,
        y: int,
        zone_type: ZoneType = ZoneType.NORMAL,
        color: str | None = None,
        max_drones: int = 1,
    ) -> None:
        """Create a zone. Defaults match the subject's defaults."""
        self.name = name
        self.x = x
        self.y = y
        self.zone_type = zone_type
        self.color = color
        self.max_drones = max_drones
        self.unlimited = False

    @property
    def move_cost(self) -> int:
        """Return how many turns it takes to fly INTO this zone."""
        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1

    @property
    def is_blocked(self) -> bool:
        """Return True if drones may never enter this zone."""
        return self.zone_type == ZoneType.BLOCKED

    @property
    def is_priority(self) -> bool:
        """Return True if pathfinding should prefer this zone."""
        return self.zone_type == ZoneType.PRIORITY

    def __repr__(self) -> str:
        """Return a short debug representation, e.g. ``Zone(hub)``."""
        return f"Zone({self.name})"
