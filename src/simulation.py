"""Turn planned routes into output lines and per-turn positions."""

from src.graph import Network
from src.scheduler import Route


class Simulation:
    """Printer that turns planned routes into one output line per turn."""

    def __init__(self, network: Network, routes: list[Route]) -> None:
        """Store the network and one route per drone."""
        self.network = network
        self.routes = routes

    def lines(self) -> list[str]:
        """Return the movements of every turn, one line per turn."""
        last = max(route[-1][1] for route in self.routes)
        pages: list[list[str]] = [[] for _ in range(last + 1)]

        for drone_id, route in enumerate(self.routes, start=1):
            for (src, depart), (dst, arrive) in zip(route, route[1:]):
                if src == dst:
                    continue
                if arrive - depart == 2:
                    name = self.network.link(src, dst).name
                    pages[depart + 1].append(f"D{drone_id}-{name}")
                pages[arrive].append(f"D{drone_id}-{dst}")

        return [" ".join(page) for page in pages[1:]]

    def positions(self, turn: int) -> dict[str, list[int]]:
        """Return the drone ids in each zone or in-flight link at ``turn``."""
        where: dict[str, list[int]] = {}
        for drone_id, route in enumerate(self.routes, start=1):
            spot = route[-1][0]
            for (src, depart), (dst, arrive) in zip(route, route[1:]):
                if depart <= turn < arrive:
                    if turn == depart:
                        spot = src
                    else:
                        spot = self.network.link(src, dst).name
                    break
            where.setdefault(spot, []).append(drone_id)
        return where
