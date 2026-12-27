import math
from typing import Any
import arcade
from parsing import Graph


class SimulationWindow(arcade.Window):
    """Arcade window that renders the drone simulation graphically."""
    def __init__(self, graph: Graph, turns: list[list[str]]) -> None:
        assert graph.start is not None
        assert graph.end is not None
        super().__init__(1100, 700, "Fly-in | by yel-azim", resizable=True)
        self.graph = graph
        start = graph.start
        self.turns = turns
        self.current_turn = 0
        self.font_name = "Terminess Nerd Font Mono"
        self.compute_scale()
        self.drone_zones = {
            i + 1: graph.start.name
            for i in range(graph.nb_drones)
        }
        self.auto_play = True
        self.speed = 0.8
        self.turn_delay = 0.4
        self.delay_timer = 0.0
        start_x, start_y = self.scaled[start.name]

        self.drone_positions = {
            i + 1: [start_x, start_y]
            for i in range(graph.nb_drones)
        }

        self.drone_targets = {
            i + 1: [start_x, start_y]
            for i in range(graph.nb_drones)
        }
        arcade.set_background_color((12, 20, 32, 255))

    def resolve_move_target(
        self, zone: str
    ) -> tuple[float, float] | None:
        """Resolve a move string to screen coordinates."""
        if zone in self.scaled:
            return self.scaled[zone]
        for name_a in self.scaled:
            if zone.startswith(name_a + "-"):
                name_b = zone[len(name_a) + 1:]
                if name_b in self.scaled:
                    x1, y1 = self.scaled[name_a]
                    x2, y2 = self.scaled[name_b]
                    return (x1 + x2) / 2, (y1 + y2) / 2
        return None

    def compute_scale(self) -> None:
        """Compute scaled screen coordinates for all zones.
        Maps zone graph coordinates to pixel positions within the window,
        fitting all zones within a padded bounding box.
        """
        padding = 80
        xs = [z.x for z in self.graph.zones.values()]
        ys = [z.y for z in self.graph.zones.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        w, h = self.get_size()
        x_range = max_x - min_x or 1
        y_range = max_y - min_y or 1
        self.scaled = {
            name: (
                padding + (z.x - min_x) / x_range * (w - 2 * padding),
                padding + (z.y - min_y) / y_range * (h - 2 * padding),
            )
            for name, z in self.graph.zones.items()
        }

    def on_resize(self, width: int, height: int) -> None:
        """Recompute zone positions when the window is resized."""
        super().on_resize(width, height)
        self.compute_scale()

    def draw_zone(
            self, x: float, y: float,
            radius: float, color: Any
    ) -> None:
        """Draw a circle at the given position."""
        arcade.draw_circle_filled(x, y, radius, color)

    def on_draw(self) -> None:
        """Render the full simulation frame.
        Draws the turn counter, all connections as lines, all zones as
        neon circles with labels, and all drones as numbered circles.
        """
        assert self.graph.start is not None
        assert self.graph.end is not None
        self.clear()

        total_turns = len(self.turns)
        _, h = self.get_size()
        arcade.draw_text(
            f"Turn {self.current_turn} / {total_turns}", 10, h - 30,
            arcade.color.WHITE, 16,
            bold=True, font_name=self.font_name
        )

        # Connections
        for conn in self.graph.connections:
            zone_ax, zone_ay = self.scaled[conn.zone_a.name]
            zone_bx, zone_by = self.scaled[conn.zone_b.name]
            arcade.draw_line(
                zone_ax, zone_ay, zone_bx,
                zone_by, arcade.color.WHITE, 2
            )

        # Zones
        for name, (x, y) in self.scaled.items():
            zone = self.graph.zones[name]
            raw_color = zone.color if zone.color else "white"
            rich_to_arcade: dict[str, tuple[int, int, int]] = {
                "red":      (220, 50,  50),
                "green":    (50,  200, 80),
                "blue":     (50,  120, 220),
                "yellow":   (230, 210, 50),
                "orange":   (230, 140, 40),
                "purple":   (160, 60,  220),
                "gray":     (150, 150, 150),
                "grey":     (150, 150, 150),
                "white":    (255, 255, 255),
                "black":    (60,  60,  60),
                "brown":    (139, 90,  43),
                "maroon":   (128, 0,   0),
                "gold":     (255, 200, 0),
                "crimson":  (220, 20,  60),
                "violet":   (180, 50,  220),
                "darkred":  (139, 0,   0),
                "rainbow":  (255, 100, 200),
                "pink":     (255, 100, 200),
                "cyan":     (0,   220, 220),
                "lime":     (0,   255, 0),
                "magenta":  (220, 0,   220),
                "teal":     (0,   128, 128),
                "silver":   (192, 192, 192),
            }
            zone_color: Any
            if zone.is_start:
                zone_color = arcade.color.APPLE_GREEN
            elif zone.is_end:
                zone_color = arcade.color.RED_ORANGE
            else:
                rgb = rich_to_arcade.get(raw_color, (255, 255, 255))
                zone_color = (rgb[0], rgb[1], rgb[2], 255)

            zone_text_color = zone_color
            self.draw_zone(x, y, 20, zone_color)
            display_name = name.capitalize()
            parts = display_name.split("_")
            lines: Any = []

            for part in parts[:-1]:
                lines.append(part + "_")

            lines.append(parts[-1])
            lines = "\n".join(lines)

            if "_" in lines:
                arcade.draw_text(
                    lines, x, y + 40,
                    zone_text_color, 11,
                    font_name=self.font_name,
                    anchor_x="center", bold=True,
                    multiline=True, width=20
                )
            else:
                arcade.draw_text(
                    lines, x, y + 25,
                    zone_text_color, 11,
                    font_name=self.font_name,
                    anchor_x="center", bold=True
                )
        # drones
        for drone_id, (x, y) in self.drone_positions.items():
            arcade.draw_circle_filled(x, y, 10, arcade.color.BLUE_GRAY)

            arcade.draw_text(
                str(drone_id), x, y,
                arcade.color.WHITE,
                9, font_name=self.font_name,
                anchor_x="center", anchor_y="center",
                bold=True
            )

    def on_key_press(self, symbol: int, modifiers: int) -> None:
        """Handle keyboard input for simulation navigation."""
        assert self.graph.start is not None
        assert self.graph.end is not None
        if symbol == arcade.key.ESCAPE:
            arcade.exit()

        elif (symbol == arcade.key.RIGHT and
              self.current_turn < len(self.turns)):

            for move in self.turns[self.current_turn]:
                drone_id = int(move.split("-")[0][1:])
                zone = move.split("-", 1)[1]
                target = self.resolve_move_target(zone)
                if target:
                    self.drone_targets[drone_id] = list(target)
            self.current_turn += 1

        elif symbol == arcade.key.LEFT and self.current_turn > 0:
            self.auto_play = False
            self.current_turn -= 1

            start_x, start_y = self.scaled[self.graph.start.name]

            for drone_id in self.drone_targets:
                self.drone_targets[drone_id] = [start_x, start_y]

            for t in range(self.current_turn):
                for move in self.turns[t]:
                    drone_id = int(move.split("-")[0][1:])
                    zone = move.split("-", 1)[1]
                    target = self.resolve_move_target(zone)
                    if target:
                        self.drone_targets[drone_id] = list(target)
        elif symbol == arcade.key.SPACE:
            self.auto_play = not self.auto_play

    def on_update(self, delta_time: float) -> None:
        """Update drone positions and advance autoplay each frame."""
        move_speed = 300

        for drone_id in self.drone_positions:
            x, y = self.drone_positions[drone_id]
            tx, ty = self.drone_targets[drone_id]

            dx = tx - x
            dy = ty - y

            distance = math.hypot(dx, dy)

            if distance > 1:
                step = move_speed * delta_time

                if step >= distance:
                    x, y = tx, ty
                else:
                    x += dx / distance * step
                    y += dy / distance * step

                self.drone_positions[drone_id] = [x, y]

        if not self.auto_play or self.current_turn >= len(self.turns):
            return

        all_arrived = all(
            math.hypot(
                self.drone_targets[did][0] - self.drone_positions[did][0],
                self.drone_targets[did][1] - self.drone_positions[did][1],
            ) <= 1
            for did in self.drone_positions
        )

        if all_arrived:
            self.delay_timer += delta_time
            if self.delay_timer < self.turn_delay:
                return
            self.delay_timer = 0.0
            for move in self.turns[self.current_turn]:
                drone_id = int(move.split("-")[0][1:])
                zone = move.split("-", 1)[1]
                target = self.resolve_move_target(zone)
                if target:
                    self.drone_targets[drone_id] = list(target)
            self.current_turn += 1
        else:
            self.delay_timer = 0.0


def visualize(graph: Graph, turns: list[list[str]]) -> None:
    """Launch the graphical simulation window."""
    SimulationWindow(graph, turns)
    arcade.run()
