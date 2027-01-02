"""Mutable runtime state and click-target routing for the debug overlay."""

from collections.abc import Callable
from dataclasses import dataclass, field

import pygame

from ..core.config import DebugConfig


@dataclass
class DebugState:
    """Holds live debug layer toggles, telemetry values, and pane button hitboxes."""

    # Layer toggles
    enabled: bool = True
    show_hitboxes: bool = True
    show_targets: bool = True
    show_sockets: bool = True
    show_telemetry: bool = True

    # Panel layout
    pane_width: int = 270

    # Simulation telemetry
    sim_hz: int = 60
    sim_steps_last_frame: int = 0

    # Clickable pane regions rebuilt every rendered frame
    click_targets: list[tuple[pygame.Rect, Callable[[], None]]] = field(default_factory=list)

    @classmethod
    def from_config(cls, config: DebugConfig, sim_hz: int) -> "DebugState":
        """Create a DebugState seeded from `DebugConfig` and the simulation rate."""
        return cls(
            enabled=config.enabled,
            show_hitboxes=config.show_hitboxes,
            show_targets=config.show_targets,
            show_sockets=config.show_sockets,
            show_telemetry=config.show_telemetry,
            pane_width=config.pane_width,
            sim_hz=sim_hz,
        )

    def apply_config(self, config: DebugConfig) -> None:
        """Apply reloaded debug settings live and clear stale button regions."""
        self.enabled = config.enabled
        self.show_hitboxes = config.show_hitboxes
        self.show_targets = config.show_targets
        self.show_sockets = config.show_sockets
        self.show_telemetry = config.show_telemetry
        self.pane_width = config.pane_width

        if not self.enabled:
            self.click_targets.clear()

    def toggle(self) -> None:
        """Toggle the master debug overlay on or off."""
        self.enabled = not self.enabled

        if not self.enabled:
            self.click_targets.clear()

    def clear_click_targets(self) -> None:
        """Drop previous frame button rectangles before rebuilding the pane."""
        self.click_targets.clear()

    def register_click_target(
        self,
        rect: pygame.Rect,
        callback: Callable[[], None],
    ) -> None:
        """Record a clickable rectangle and the callback to run when clicked."""
        self.click_targets.append((rect, callback))

    def handle_click(self, pos: tuple[int, int]) -> bool:
        """Run the first matching pane button callback; return True if consumed."""
        for rect, callback in self.click_targets:
            if rect.collidepoint(pos):
                callback()

                return True

        return False
