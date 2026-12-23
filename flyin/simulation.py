"""Tie everything together: plan the routes, then play them."""

from flyin.display import Display
from flyin.drone import Drone
from flyin.graph import Graph
from flyin.planner import Planner


class Simulation:
    """Run one full simulation on a parsed map."""

    def __init__(self, graph: Graph, nb_drones: int, display: Display) -> None:
        """Prepare ``nb_drones`` drones, all waiting at the start."""
        self.graph = graph
        self.display = display
        self.drones = [Drone(number) for number in range(1, nb_drones + 1)]
        self.planner = Planner(graph)

    def run(self) -> int:
        """Plan every route, print each turn and return the turn count.

        Raises:
            NoPathError: If the map has no path from start to end.
        """
        self.planner.plan(self.drones)
        total_turns = max(drone.arrival_turn for drone in self.drones)

        for turn in range(1, total_turns + 1):
            self.display.show_turn(turn, self.drones)

        self.display.show_summary(len(self.drones), total_turns)
        return total_turns
