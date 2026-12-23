"""Connections are the links (graph edges) between two zones."""

from flyin.zone import Zone


class Connection:
    """A two-way link between two zones.

    Attributes:
        zone_a: First zone, as written in the map file.
        zone_b: Second zone, as written in the map file.
        max_link_capacity: How many drones may start crossing this
            link on the same turn.
    """

    def __init__(
        self, zone_a: Zone, zone_b: Zone, max_link_capacity: int = 1
    ) -> None:
        """Create a connection between ``zone_a`` and ``zone_b``."""
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = max_link_capacity

    @property
    def name(self) -> str:
        """Return the connection's name, e.g. ``roof1-roof2``."""
        return f"{self.zone_a.name}-{self.zone_b.name}"

    def other_end(self, zone: Zone) -> Zone:
        """Return the zone on the other side of ``zone``."""
        if zone is self.zone_a:
            return self.zone_b
        return self.zone_a

    def __repr__(self) -> str:
        """Return a short debug representation."""
        return f"Connection({self.name})"
