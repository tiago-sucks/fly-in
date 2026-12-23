"""Entry point.

Usage:
    python3 fly_in.py <map_file> [--visual]
"""

import sys

from flyin.display import Display
from flyin.parser import MapParser, ParseError
from flyin.planner import NoPathError
from flyin.simulation import Simulation

USAGE = "usage: python3 fly_in.py <map_file> [--visual]"


def main(arguments: list[str]) -> int:
    """Run the program and return the exit code (0 = success)."""
    visual = "--visual" in arguments
    files = [arg for arg in arguments if arg != "--visual"]
    if len(files) != 1:
        print(USAGE)
        return 1
    path = files[0]

    try:
        nb_drones, graph = MapParser().parse_file(path)
    except OSError as error:
        print(f"Error: cannot read '{path}': {error.strerror}")
        return 1
    except UnicodeDecodeError:
        print(f"Error: '{path}' is not a text file")
        return 1
    except ParseError as error:
        print(f"Error in '{path}', {error}")
        return 1

    display = Display(use_color=sys.stdout.isatty(), visual=visual)
    try:
        Simulation(graph, nb_drones, display).run()
    except NoPathError as error:
        display.show_error(f"map cannot be solved: {error}")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        print("\nInterrupted.")
        sys.exit(130)
