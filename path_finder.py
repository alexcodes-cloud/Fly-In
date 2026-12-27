from parsing import Graph


class Path:
    """Stores a path and tracks how many drones have been assigned to it."""
    def __init__(self, path: list[str], cost: float) -> None:
        self.path = path
        self.cost = cost
        self.assigned = 0

    def effective_cost(self) -> float:
        """Return cost adjusted by how many drones are already on this path."""
        return self.cost + self.assigned


class PathFinder:
    """Finds and assigns optimal paths for drones through the graph."""
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.edge_costs: dict[tuple[str, str], float] = {}

    def bellman_ford_with_costs(
        self,
    ) -> dict[str, str | None]:
        """Run Bellman Ford with current edge costs"""
        assert self.graph.start
        dist = {name: float("inf") for name in self.graph.zones}
        dist[self.graph.start.name] = 0
        previous: dict[str, str | None] = {
            name: None for name in self.graph.zones
        }

        edges = []
        base: float
        for zone_name, neighbors in self.graph.adjacency.items():
            for neighbor_name in neighbors:
                neighbor = self.graph.zones[neighbor_name]
                if neighbor.zone_type == "blocked":
                    continue
                if neighbor.zone_type == "restricted":
                    base = 2
                elif neighbor.zone_type == "priority":
                    base = 0.5
                else:
                    base = 1
                extra = self.edge_costs.get((zone_name, neighbor_name), 0.0)
                edges.append((zone_name, neighbor_name, base + extra))

        for _ in range(len(self.graph.zones) - 1):
            updated = False
            for a, b, cost in edges:
                if dist[a] + cost < dist[b]:
                    dist[b] = dist[a] + cost
                    previous[b] = a
                    updated = True
            if not updated:
                break

        return previous

    def reconstruct_path(
        self,
        previous: dict[str, str | None],
        start: str,
        end: str,
    ) -> list[str]:
        """Reconstruct path from previous map."""
        path: list[str] = []
        current: str | None = end
        while current is not None:
            path.append(current)
            current = previous[current]
        path.reverse()
        return path if (path and path[0] == start) else []

    def path_cost(self, path: list[str]) -> float:
        """Calculate total weighted cost of a path."""
        total = 0.0
        for name in path[1:]:
            zone = self.graph.zones[name]
            if zone.zone_type == "restricted":
                total += 2
            elif zone.zone_type == "priority":
                total += 0.5
            else:
                total += 1
        return total

    def assign_paths(self) -> list[list[str]]:
        """Assign an optimal path to each drone."""
        if self.graph.start is None or self.graph.end is None:
            return []

        unique_paths: list[Path] = []

        for _ in range(2):
            previous = self.bellman_ford_with_costs()
            path = self.reconstruct_path(
                previous, self.graph.start.name, self.graph.end.name
            )
            if not path:
                break
            if not any(p.path == path for p in unique_paths):
                unique_paths.append(Path(path, self.path_cost(path)))
            for i in range(len(path) - 1):
                key = (path[i], path[i + 1])
                self.edge_costs[key] = self.edge_costs.get(key, 0.0) + 999

        if not unique_paths:
            return []

        assigned: list[list[str]] = []
        for _ in range(self.graph.nb_drones):
            best = min(unique_paths, key=lambda p: p.effective_cost())
            assigned.append(best.path)
            best.assigned += 1

        return assigned
