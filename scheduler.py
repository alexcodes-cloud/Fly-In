from typing import Any
from rich.text import Text
from parsing import error, Graph
from rich.console import Console
from path_finder import PathFinder


class Drone:
    """Represents a single drone with its current position and path state."""
    def __init__(self, drone_id: int, start: str) -> None:
        self.id = drone_id
        self.current_zone = start
        self.path: list[str] = []
        self.path_index: int = 0
        self.done: bool = False
        self.in_transit: bool = False
        self.transit_dest: str = ""
        self.transit_conn: str = ""


class Simulator:
    """Runs the drone simulation."""
    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        self.cap_lookup: dict[tuple[str, str], int] = {}
        self.drones: list[Drone] = []
        self.build_cap_lookup()
        self.init_drones()

    def build_cap_lookup(self) -> None:
        """Build connection capacity lookup from graph connections."""
        for conn in self.graph.connections:
            a, b = conn.zone_a.name, conn.zone_b.name
            self.cap_lookup[(a, b)] = conn.max_link_capacity
            self.cap_lookup[(b, a)] = conn.max_link_capacity

    def init_drones(self) -> None:
        """Assign paths to drones via PathFinder."""
        assert self.graph.start
        assigned_paths = PathFinder(self.graph).assign_paths()
        for i, path in enumerate(assigned_paths, start=1):
            drone = Drone(i, self.graph.start.name)
            drone.path = path
            self.drones.append(drone)

    def print_turn(self, turn_moves: list[str]) -> None:
        """Print a single turn's moves with rich colors."""
        rich_colors = {
            "red":      "bold red",
            "green":    "bold green",
            "blue":     "bold blue",
            "yellow":   "bold yellow",
            "orange":   "bold dark_orange",
            "purple":   "bold purple",
            "gray":     "bold grey50",
            "grey":     "bold grey50",
            "white":    "bold white",
            "black":    "bold grey30",
            "brown":    "bold rgb(139,90,43)",
            "maroon":   "bold rgb(128,0,0)",
            "gold":     "bold rgb(255,200,0)",
            "crimson":  "bold rgb(220,20,60)",
            "violet":   "bold rgb(180,50,220)",
            "darkred":  "bold rgb(139,0,0)",
            "rainbow":  "bold magenta",
            "pink":     "bold bright_magenta",
            "cyan":     "bold cyan",
            "lime":     "bold rgb(0,255,0)",
            "magenta":  "bold magenta",
            "teal":     "bold rgb(0,128,128)",
            "silver":   "bold rgb(192,192,192)",
        }
        line = Text()
        console = Console()
        for i, move in enumerate(turn_moves):
            if i > 0:
                line.append(" ")
            drone_part, _, zone_part = move.partition("-")
            zone_name = zone_part.split("-")[0]
            zone = self.graph.zones.get(zone_name)
            raw_color = zone.color if zone and zone.color else "white"
            line.append(drone_part + "-", style="bold white")
            if raw_color == "rainbow":
                rainbow = [
                    "red", "dark_orange", "yellow",
                    "green", "blue", "purple"
                ]
                for j, char in enumerate(zone_part):
                    line.append(
                        char, style=f"bold {rainbow[j % len(rainbow)]}"
                    )
            else:
                color = rich_colors.get(raw_color, "bold white")
                line.append(zone_part, style=color)
        console.print(line)

    def process_turn(self) -> list[str]:
        """Compute and apply one turn of movement, return move strings."""
        assert self.graph.end

        current_occupancy: dict[str, int] = {}
        for drone in self.drones:
            if not drone.done and not drone.in_transit:
                current_occupancy[drone.current_zone] = (
                    current_occupancy.get(drone.current_zone, 0) + 1
                )

        next_zone_occupancy: dict[str, int] = dict(current_occupancy)
        link_usage: Any = {}
        trans: dict[int, tuple[str, str]] = {}
        moves: dict[int, str] = {}
        turn_moves: list[str] = []

        for drone in self.drones:
            if drone.done:
                continue

            """drone in the middle of the connection"""
            if drone.in_transit:
                dest = drone.transit_dest
                count = next_zone_occupancy.get(dest, 0)
                next_zone = self.graph.zones[dest]
                if count < next_zone.max_drones or next_zone.is_end:
                    moves[drone.id] = dest
                    next_zone_occupancy[dest] = count + 1
                    link_key = (drone.current_zone, dest)
                    rev_key = (dest, drone.current_zone)
                    link_usage[link_key] = link_usage.get(link_key, 0) + 1
                    link_usage[rev_key] = link_usage.get(rev_key, 0) + 1
                continue

            """next move for the drone in a zone to the new zone"""
            next_index = drone.path_index + 1
            if next_index >= len(drone.path):
                drone.done = True
                continue

            next_zone_name = drone.path[next_index]
            next_zone = self.graph.zones[next_zone_name]

            zone_count = next_zone_occupancy.get(next_zone_name, 0)
            if zone_count >= next_zone.max_drones and not next_zone.is_end:
                continue

            link_key = (drone.current_zone, next_zone_name)
            if next_zone_name in self.graph.adjacency[drone.current_zone]:
                used = link_usage.get(link_key, 0)
                rev_key = (next_zone_name, drone.current_zone)
                if used >= self.cap_lookup[link_key]:
                    continue
                link_usage[link_key] = used + 1
                link_usage[rev_key] = link_usage.get(rev_key, 0) + 1

            next_zone_occupancy[drone.current_zone] = (
                next_zone_occupancy.get(drone.current_zone, 0) - 1
            )

            if next_zone.zone_type == "restricted":
                conn_lab = f"{drone.current_zone}-{next_zone_name}"
                trans[drone.id] = (next_zone_name, conn_lab)
                next_zone_occupancy[next_zone_name] = zone_count + 1
            else:
                moves[drone.id] = next_zone_name
                next_zone_occupancy[next_zone_name] = zone_count + 1

        for drone in self.drones:
            if drone.done:
                continue
            if drone.id in trans:
                dest, conn_label = trans[drone.id]
                drone.in_transit = True
                drone.transit_dest = dest
                drone.transit_conn = conn_label
                drone.path_index += 1
                turn_moves.append(f"D{drone.id}-{conn_label}")
            elif drone.id in moves:
                if drone.in_transit:
                    drone.in_transit = False
                    drone.transit_dest = ""
                    drone.transit_conn = ""
                    drone.current_zone = moves[drone.id]
                else:
                    drone.current_zone = moves[drone.id]
                    drone.path_index += 1
                if drone.current_zone == self.graph.end.name:
                    drone.done = True
                turn_moves.append(f"D{drone.id}-{drone.current_zone}")

        return turn_moves

    def run_simulation(self) -> list[list[str]]:
        """Run the full simulation and return all turns."""
        assert self.graph.start and self.graph.end
        turns: list[list[str]] = []
        counting = 0

        while not all(drone.done for drone in self.drones):
            turn_moves = self.process_turn()
            if turn_moves:
                counting += 1
                self.print_turn(turn_moves)
                turns.append(turn_moves)
            else:
                counting += 1
                if counting > len(self.drones) * len(self.graph.zones):
                    error("Deadlock detected: drones are permanently blocked")

        return turns
