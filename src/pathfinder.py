from collections import deque
from src.errors import UnsolvableError
from src.graph import Network
from src.models import ZoneType


class Pathfinder:
    """Route finder for a single drone."""

    def __init__(self, network: Network) -> None:
        """Keep the network to search."""
        self.network = network

    def shortest_path(self) -> list[str]:
        """Return the zones from start to end, skipping blocked ones."""
        start = self.network.start
        goal = self.network.end
        queue = deque([start])
        came_from: dict[str, str | None] = {start: None}

        while queue:
            zone = queue.popleft()
            if zone == goal:
                return self._build_path(came_from, goal)

            for neighbor in self.network.neighbours.get(zone, []):
                if self.network.zones[neighbor].zone_type is ZoneType.BLOCKED:
                    continue
                if neighbor not in came_from:
                    came_from[neighbor] = zone
                    queue.append(neighbor)
        raise UnsolvableError(f"no path from {start!r} to {goal!r}")

    def _build_path(
        self, came_from: dict[str, str | None], goal: str
    ) -> list[str]:
        """Walk ``came_from`` back from ``goal`` and return the route."""
        path: list[str] = []
        zone: str | None = goal
        while zone is not None:
            path.append(zone)
            zone = came_from[zone]
        return path[::-1]
