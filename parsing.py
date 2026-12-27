import re
import sys
from typing import NoReturn


def error(msg: str) -> NoReturn:
    """ Display an error message and terminate the program."""
    from rich.console import Console
    from rich.text import Text
    console = Console(stderr=True)
    text = Text()
    text.append("Error: ", style="bold red")
    parts = msg.split("'")
    for i, part in enumerate(parts):
        if i % 2 == 0:
            text.append(part, style="sky_blue1")
        else:
            text.append(f"'{part}'", style="bold red")
    console.print(text)
    sys.exit(1)


class Zone:
    """Represents a node in the drone graph."""
    def __init__(self, name: str, x: int, y: int, line_num: int = 0) -> None:
        self.name: str = name
        self.x = x
        self.y = y
        self.zone_type = "normal"
        self.max_drones = 1
        self.color = ""
        self.is_start = False
        self.is_end = False
        self.line_num = line_num


class Connection:
    """Represents a bidirectional edge between two zones."""
    def __init__(self, zone_a: Zone, zone_b: Zone) -> None:
        self.zone_a = zone_a
        self.zone_b = zone_b
        self.max_link_capacity = 1


class Graph:
    """Holds the full map structure: zones, connections, and adjacency data."""
    def __init__(self) -> None:
        self.zones: dict[str, Zone] = {}
        self.connections: list[Connection] = []
        self.adjacency: dict[str, list[str]] = {}
        self.start: Zone | None = None
        self.end: Zone | None = None
        self.nb_drones: int = 0

    def check_reachability(self) -> None:
        """Check all zones are reachable from start to end."""
        assert self.start
        assert self.end
        visited: set[str] = set()
        queue: list[str] = [self.start.name]

        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            for neighbor in self.adjacency[current]:
                zone = self.zones[neighbor]
                if neighbor not in visited and zone.zone_type != "blocked":
                    queue.append(neighbor)

        if self.end.name not in visited:
            error(f"Line {self.end.line_num}: "
                  f"No path from start '{self.start.name}' "
                  f"to end '{self.end.name}' :)")

        for zone_name, zone in self.zones.items():
            if zone_name not in visited and zone.zone_type != "blocked":
                error(f"Line {zone.line_num}: "
                      f"Zone '{zone_name}' is not reachable from start :)")


class Parser:
    """Handles parsing of map files into a Graph."""

    @staticmethod
    def parse_metadata(
        metadata_str: str,
        line_num: int,
        zone: Zone | None = None,
        conn: Connection | None = None
    ) -> None:
        """Parse metadata block and apply to zone or connection."""
        zone_keys = {"zone", "color", "max_drones"}
        conn_key = {"max_link_capacity"}

        content = metadata_str.strip("[]")
        for token in content.split():
            if not re.match(r'^\w+=\w+$', token):
                error(f"Line {line_num}: Invalid metadata format '{token}' "
                      "expected 'key=value' :)")
            key, _, value = token.partition("=")
            if zone is not None:
                if key not in zone_keys:
                    error(f"Line {line_num}: Unknown zone key '{key}' valid "
                          f"keys: {', '.join(zone_keys)} :)")
                if key == "zone":
                    zone.zone_type = value
                elif key == "color":
                    zone.color = value
                elif key == "max_drones":
                    try:
                        zone.max_drones = int(value)
                    except ValueError:
                        error(f"Line {line_num}: 'max_drones' must "
                              f"be an integer, got '{value}' :)")
            if conn is not None:
                if key not in conn_key:
                    error(f"Line {line_num}: Unknown connection key '{key}' "
                          f"valid keys: {', '.join(conn_key)} :)")
                if key == "max_link_capacity":
                    try:
                        conn.max_link_capacity = int(value)
                    except ValueError:
                        error(f"Line {line_num}: 'max_link_capacity' "
                              f"must be an integer, got '{value}' :)")

    @staticmethod
    def parse_file(filepath: str) -> Graph:
        """Parse a map file and return a Graph."""
        graph = Graph()
        nb_drones_started = False
        nb_drones_line: int = 0
        checks = {
            "nb_drones":  r'nb_drones\s*:',
            "start_hub":  r'start_hub\s*:',
            "end_hub":    r'end_hub\s*:',
        }

        with open(filepath) as f:
            content = f.read()
        for key, pattern in checks.items():
            matches = re.findall(pattern, content)
            if len(matches) == 0:
                error(f"Missing required key '{key}' add it "
                      "wherever you want :)")
            elif len(matches) > 1:
                first_line = 0
                for i, line in enumerate(content.splitlines(), start=1):
                    if re.search(pattern, line):
                        first_line = i
                        break
                error(f"Line {first_line}: Duplicated key '{key}' :)")

        with open(filepath) as f:
            for line_num, line in enumerate(f, start=1):
                line = line.strip()

                if not line or line.startswith("#"):
                    continue

                if line.replace(" ", "").startswith("nb_drones:"):
                    nb_drones_started = True
                    nb_drones_line = line_num
                    try:
                        graph.nb_drones = int(line.split(":")[1].strip())
                    except ValueError:
                        error(
                            f"Line {line_num}: "
                            "'nb_drones' value must be an integer :)"
                        )
                elif not nb_drones_started:
                    error(
                        f"Line {line_num}: "
                        "You must start with the key 'nb_drones' :)"
                    )

                elif line.replace(" ", "").startswith(
                        ("start_hub:", "end_hub:", "hub:")
                     ):
                    prefix, _, rest = line.partition(":")
                    prefix = prefix.strip()
                    rest = rest.strip()

                    metadata = ""
                    if "]" in rest and "[" not in rest:
                        error(f"Line {line_num}: Unexpected closing ']' "
                              f"without opening '[' :)")
                    if "[" in rest:
                        rest, _, metadata = rest.partition("[")
                        metadata = "[" + metadata
                        if not metadata.endswith("]"):
                            error(f"Line {line_num}: Unclosed metadata bracket"
                                  f" expected closing ']' :)")

                    parts = rest.split()
                    name = parts[0]
                    if "-" in name:
                        error(f"Line {line_num}: Zone name '{name}' cannot "
                              "contain dashes '-' use underscores instead :)")
                    try:
                        x = int(parts[1])
                        y = int(parts[2])
                    except (ValueError, IndexError):
                        error(f"Line {line_num}: invalid format expected: "
                              "<name> <x:int> <y:int> [metadata:optional] :)")

                    zone = Zone(name, x, y, line_num)
                    if name in graph.zones:
                        duplicate = graph.zones[name]
                        error(f"Line {line_num}: Zone '{name}' already defined"
                              f" at line {duplicate.line_num} :)")
                    for existing_zone in graph.zones.values():
                        if existing_zone.x == x and existing_zone.y == y:
                            error(
                                f"Line {line_num}: Zone '{name}' has the same "
                                f"coordinates ({x}, {y}) as "
                                f"zone '{existing_zone.name}' :)"
                            )

                    if metadata:
                        Parser.parse_metadata(metadata, line_num, zone=zone)

                    valid_types = {
                        "normal", "blocked", "restricted", "priority"
                    }
                    if zone.zone_type not in valid_types:
                        error(f"Line {line_num}: invalid zone "
                              f"type '{zone.zone_type}'")

                    if zone.max_drones < 1:
                        error(f"Line {line_num}: The key 'max_drones' "
                              "must be a positive integer :)")

                    if prefix == "start_hub":
                        zone.is_start = True
                        zone.max_drones = graph.nb_drones
                        graph.start = zone
                    elif prefix == "end_hub":
                        zone.is_end = True
                        zone.max_drones = graph.nb_drones
                        graph.end = zone
                    graph.zones[name] = zone
                    graph.adjacency[name] = []

                elif re.match(r'^(start_hub|end_hub|hub)\s+', line):
                    prefix = line.split()[0]
                    error(f"Line {line_num}: Missing ':' after '{prefix}' — "
                          f"did you mean '{prefix}: ...' :)")

                elif line.startswith("connection:"):
                    _, _, rest = line.partition(":")
                    rest = rest.strip()

                    metadata = ""
                    if "]" in rest and "[" not in rest:
                        error(f"Line {line_num}: Unexpected closing ']' "
                              f"without opening '[' :)")

                    if "[" in rest:
                        rest, _, metadata = rest.partition("[")
                        metadata = "[" + metadata
                        if not metadata.endswith("]"):
                            error(f"Line {line_num}: Unclosed metadata bracket"
                                  f" expected closing ']' :)")

                    conn_str = rest.strip().replace(" ", "")
                    if "-" not in conn_str:
                        error(
                            f"Line {line_num}: Invalid connection "
                            f"'{rest.strip()}' format must be "
                            "'zone_a-zone_b' :)"
                        )

                    zone_a_name, _, zone_b_name = conn_str.partition("-")
                    if zone_a_name == zone_b_name:
                        error(f"Line {line_num}: '{zone_a_name}-{zone_b_name}'"
                              " connected to itself :)")
                    if zone_a_name not in graph.zones:
                        error(f"Line {line_num}: Zone '{zone_a_name}' used in "
                              f"connection before being defined :)")
                    if zone_b_name not in graph.zones:
                        error(f"Line {line_num}: Zone '{zone_b_name}' used in "
                              f"connection before being defined :)")

                    for existing in graph.connections:
                        a, b = existing.zone_a.name, existing.zone_b.name
                        if (
                            (a == zone_a_name and b == zone_b_name) or
                            (a == zone_b_name and b == zone_a_name)
                        ):
                            error(f"Line {line_num}: duplicated connection"
                                  f" '{zone_a_name}-{zone_b_name}' :)")

                    connection = Connection(
                        graph.zones[zone_a_name],
                        graph.zones[zone_b_name]
                    )

                    if metadata:
                        Parser.parse_metadata(
                            metadata, line_num, conn=connection
                        )

                    if connection.max_link_capacity < 1:
                        error(f"Line {line_num}: The value for "
                              "'max_link_capacity' must be > 0 :)")

                    graph.adjacency[zone_a_name].append(zone_b_name)
                    graph.adjacency[zone_b_name].append(zone_a_name)
                    graph.connections.append(connection)
                else:
                    first_token = line.split()[0].rstrip(":")
                    error(f"Line {line_num}: Unknown keyword"
                          f" '{first_token}' :)")

        if graph.nb_drones <= 0:
            error(f"Line {nb_drones_line}: "
                  "The value for 'nb_drones' must be > 0 :)")

        for zone_name, zone in graph.zones.items():
            if len(graph.adjacency[zone_name]) == 0:
                error(f"Line {zone.line_num}: "
                      f"Zone '{zone_name}' has no connections :)")

        if graph.start and graph.start.zone_type == "blocked":
            error(f"Line {graph.start.line_num}: "
                  "Start zone cannot be blocked :)")
        if graph.end and graph.end.zone_type == "blocked":
            error(f"Line {graph.end.line_num}: "
                  "End zone cannot be blocked :)")

        graph.check_reachability()
        return graph
