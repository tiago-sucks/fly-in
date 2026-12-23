"""Everything that is printed to the terminal lives here."""

from flyin.connection import Connection
from flyin.drone import Drone, Position

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"

# Map color names (as written in map files) to ANSI terminal codes.
# Unknown colors are simply printed without color.
ANSI_COLORS: dict[str, str] = {
    "black": "\033[90m",
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "purple": "\033[35m",
    "cyan": "\033[96m",
    "white": "\033[97m",
    "gray": "\033[37m",
    "grey": "\033[37m",
    "orange": "\033[38;5;208m",
    "brown": "\033[38;5;130m",
    "lime": "\033[38;5;118m",
    "gold": "\033[38;5;220m",
    "pink": "\033[38;5;213m",
}


class Display:
    """Print the simulation, with colors if the terminal supports it.

    * The turn lines always follow the subject's format
      (``D1-roof1 D2-corridorA``); colors are only added around it.
    * With ``visual=True`` a second line per turn shows every zone
      that holds drones, e.g. ``roof1[D1 D3] 2/2``.
    """

    def __init__(self, use_color: bool, visual: bool) -> None:
        """Create a display with or without colors and the board."""
        self.use_color = use_color
        self.visual = visual

    def _paint(self, text: str, color: str | None) -> str:
        """Wrap ``text`` in the ANSI code for ``color``, if any."""
        if not self.use_color or color is None:
            return text
        code = ANSI_COLORS.get(color.lower())
        if code is None:
            return text
        return f"{code}{text}{RESET}"

    def _style(self, text: str, code: str) -> str:
        """Apply a raw ANSI style like BOLD or DIM."""
        if not self.use_color:
            return text
        return f"{code}{text}{RESET}"

    def _position_text(self, position: Position) -> str:
        """Return a position's name, colored like its zone."""
        if isinstance(position, Connection):
            # In flight toward a restricted zone: shown dimmed.
            return self._style(position.name, DIM)
        return self._paint(position.name, position.color)

    # ----- what the simulation calls -----

    def show_turn(self, turn: int, drones: list[Drone]) -> None:
        """Print the moves of one turn (stationary drones omitted)."""
        moves = [
            f"{drone.label}-{self._position_text(drone.position_at(turn))}"
            for drone in drones
            if drone.moved_on(turn)
        ]
        print(" ".join(moves))
        if self.visual:
            self._show_state(turn, drones)

    def _show_state(self, turn: int, drones: list[Drone]) -> None:
        """Print where every not-yet-delivered drone is."""
        groups: dict[str, list[str]] = {}
        places: dict[str, Position] = {}
        for drone in drones:
            if drone.arrival_turn < turn:
                continue  # delivered on an earlier turn
            position = drone.position_at(turn)
            groups.setdefault(position.name, []).append(drone.label)
            places[position.name] = position

        parts: list[str] = []
        for name, labels in groups.items():
            position = places[name]
            text = f"{self._position_text(position)}[{' '.join(labels)}]"
            if isinstance(position, Connection):
                text += " (in flight)"
            elif not position.unlimited:
                text += f" {len(labels)}/{position.max_drones}"
            parts.append(text)
        print(self._style(f"   after turn {turn}: ", DIM) + "  ".join(parts))

    def show_summary(self, nb_drones: int, total_turns: int) -> None:
        """Print the final result."""
        message = f"{nb_drones} drone(s) delivered in {total_turns} turn(s)"
        print(self._style(message, BOLD))

    def show_error(self, message: str) -> None:
        """Print an error message."""
        print(self._paint(f"Error: {message}", "red"))
