"""Read a map file and turn it into a Graph plus a drone count."""

from flyin.connection import Connection
from flyin.graph import Graph
from flyin.zone import Zone, ZoneType


class ParseError(Exception):
    """A problem in the map file, with the line where it happened."""

    def __init__(self, line_number: int | None, message: str) -> None:
        """Build the message, e.g. ``line 4: unknown zone 'foo'``."""
        if line_number is None:
            super().__init__(message)
        else:
            super().__init__(f"line {line_number}: {message}")


class MapParser:
    """Parse the map format described in the subject.

    Usage::

        nb_drones, graph = MapParser().parse_file("maps/easy/1.txt")

    The parser reads the file line by line. Each meaningful line
    looks like ``<keyword>: <rest>``, and the keyword decides which
    method handles the rest.
    """

    ZONE_KEYWORDS = ("start_hub", "end_hub", "hub")
    ZONE_METADATA = ("zone", "color", "max_drones")
    CONNECTION_METADATA = ("max_link_capacity",)

    def __init__(self) -> None:
        """Create a parser with an empty graph."""
        self._graph = Graph()
        self._nb_drones: int | None = None

    def parse_file(self, path: str) -> tuple[int, Graph]:
        """Read and parse a map file.

        Raises:
            OSError: If the file cannot be read.
            ParseError: If the file content is invalid.
        """
        with open(path, encoding="utf-8") as file:
            lines = file.readlines()
        return self.parse_lines(lines)

    def parse_lines(self, lines: list[str]) -> tuple[int, Graph]:
        """Parse the lines of a map and return (nb_drones, graph)."""
        self._graph = Graph()
        self._nb_drones = None

        for line_number, raw_line in enumerate(lines, start=1):
            line = raw_line.strip()
            if line == "" or line.startswith("#"):
                continue
            self._parse_line(line_number, line)

        return self._check_complete()

    # ----- one line -----

    def _parse_line(self, line_number: int, line: str) -> None:
        """Send a line to the right handler based on its keyword."""
        if ":" not in line:
            raise ParseError(
                line_number, f"expected '<keyword>: ...', got '{line}'"
            )
        keyword, _, rest = line.partition(":")
        keyword = keyword.strip()
        rest = rest.strip()

        if self._nb_drones is None:
            if keyword != "nb_drones":
                raise ParseError(
                    line_number,
                    "the first line must be 'nb_drones: <positive integer>'",
                )
            self._nb_drones = self._positive_int(
                line_number, "nb_drones", rest
            )
        elif keyword == "nb_drones":
            raise ParseError(line_number, "nb_drones is defined twice")
        elif keyword in self.ZONE_KEYWORDS:
            self._parse_zone(line_number, keyword, rest)
        elif keyword == "connection":
            self._parse_connection(line_number, rest)
        else:
            raise ParseError(line_number, f"unknown keyword '{keyword}'")

    def _parse_zone(self, line_number: int, keyword: str, rest: str) -> None:
        """Handle ``hub: <name> <x> <y> [metadata]`` (and start/end)."""
        text, metadata = self._split_metadata(line_number, rest)
        parts = text.split()
        if len(parts) != 3:
            raise ParseError(
                line_number,
                f"expected '{keyword}: <name> <x> <y> [metadata]'",
            )
        name, x_text, y_text = parts

        if "-" in name:
            raise ParseError(
                line_number, f"zone name '{name}' must not contain '-'"
            )
        if name in self._graph.zones:
            raise ParseError(line_number, f"duplicate zone name '{name}'")
        x = self._int(line_number, "x coordinate", x_text)
        y = self._int(line_number, "y coordinate", y_text)
        for other in self._graph.zones.values():
            if (other.x, other.y) == (x, y):
                raise ParseError(
                    line_number,
                    f"zone '{name}' has the same coordinates as "
                    f"'{other.name}' ({x}, {y})",
                )

        self._check_keys(line_number, metadata, self.ZONE_METADATA)
        zone_type = self._zone_type(line_number, metadata.get("zone"))
        if keyword != "hub" and zone_type == ZoneType.BLOCKED:
            raise ParseError(
                line_number, f"{keyword} '{name}' cannot be blocked"
            )
        max_drones = 1
        if "max_drones" in metadata:
            max_drones = self._positive_int(
                line_number, "max_drones", metadata["max_drones"]
            )

        zone = Zone(name, x, y, zone_type, metadata.get("color"), max_drones)
        self._graph.add_zone(zone)

        if keyword == "start_hub":
            if self._graph.has_start:
                raise ParseError(line_number, "more than one start_hub")
            self._graph.set_start(zone)
        elif keyword == "end_hub":
            if self._graph.has_end:
                raise ParseError(line_number, "more than one end_hub")
            self._graph.set_end(zone)

    def _parse_connection(self, line_number: int, rest: str) -> None:
        """Handle ``connection: <zone1>-<zone2> [metadata]``."""
        text, metadata = self._split_metadata(line_number, rest)
        names = text.split("-")
        if len(text.split()) != 1 or len(names) != 2 or "" in names:
            raise ParseError(
                line_number, "expected 'connection: <zone1>-<zone2>'"
            )
        for name in names:
            if name not in self._graph.zones:
                raise ParseError(line_number, f"unknown zone '{name}'")
        zone_a = self._graph.zones[names[0]]
        zone_b = self._graph.zones[names[1]]

        if zone_a is zone_b:
            raise ParseError(
                line_number, "a zone cannot be connected to itself"
            )
        if self._graph.find_connection(zone_a, zone_b) is not None:
            raise ParseError(
                line_number, f"duplicate connection '{text}'"
            )

        self._check_keys(line_number, metadata, self.CONNECTION_METADATA)
        capacity = 1
        if "max_link_capacity" in metadata:
            capacity = self._positive_int(
                line_number,
                "max_link_capacity",
                metadata["max_link_capacity"],
            )
        self._graph.add_connection(Connection(zone_a, zone_b, capacity))

    # ----- end of file checks -----

    def _check_complete(self) -> tuple[int, Graph]:
        """Make sure nothing mandatory is missing from the file."""
        if self._nb_drones is None:
            raise ParseError(None, "missing 'nb_drones: <number>' line")
        if not self._graph.has_start:
            raise ParseError(None, "missing 'start_hub:' zone")
        if not self._graph.has_end:
            raise ParseError(None, "missing 'end_hub:' zone")
        return self._nb_drones, self._graph

    # ----- small helpers -----

    def _split_metadata(
        self, line_number: int, text: str
    ) -> tuple[str, dict[str, str]]:
        """Split ``a b c [k=v k2=v2]`` into ``("a b c", {k: v, ...})``."""
        if "[" not in text and "]" not in text:
            return text, {}

        opening = text.find("[")
        closing = text.find("]")
        if (
            text.count("[") != 1
            or text.count("]") != 1
            or closing < opening
            or not text.endswith("]")
        ):
            raise ParseError(
                line_number,
                "malformed metadata, expected '[key=value ...]' at the end",
            )

        metadata: dict[str, str] = {}
        for item in text[opening + 1:closing].split():
            key, equals, value = item.partition("=")
            if equals == "" or key == "" or value == "":
                raise ParseError(
                    line_number,
                    f"invalid metadata '{item}', expected key=value",
                )
            if key in metadata:
                raise ParseError(line_number, f"metadata '{key}' repeated")
            metadata[key] = value
        return text[:opening].strip(), metadata

    def _check_keys(
        self,
        line_number: int,
        metadata: dict[str, str],
        allowed: tuple[str, ...],
    ) -> None:
        """Reject metadata keys that are not in ``allowed``."""
        for key in metadata:
            if key not in allowed:
                raise ParseError(
                    line_number,
                    f"unknown metadata '{key}' (allowed: "
                    f"{', '.join(allowed)})",
                )

    def _zone_type(self, line_number: int, text: str | None) -> ZoneType:
        """Convert the ``zone=`` value to a ZoneType (default normal)."""
        if text is None:
            return ZoneType.NORMAL
        try:
            return ZoneType(text)
        except ValueError:
            raise ParseError(
                line_number,
                f"invalid zone type '{text}' (expected normal, "
                "blocked, restricted or priority)",
            )

    def _int(self, line_number: int, what: str, text: str) -> int:
        """Convert ``text`` to an int or raise a clear ParseError.

        Only plain digits with an optional leading '-' are accepted:
        Python's int() would also take '+2', '1_0' or non-ASCII digits.
        """
        digits = text[1:] if text.startswith("-") else text
        if not (digits.isascii() and digits.isdigit()):
            raise ParseError(
                line_number, f"{what} must be an integer, got '{text}'"
            )
        return int(text)

    def _positive_int(self, line_number: int, what: str, text: str) -> int:
        """Like ``_int`` but the value must also be >= 1."""
        value = self._int(line_number, what, text)
        if value < 1:
            raise ParseError(
                line_number, f"{what} must be a positive integer, got {value}"
            )
        return value
