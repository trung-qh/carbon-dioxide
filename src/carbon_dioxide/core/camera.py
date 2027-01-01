"""2D follow camera with viewport scaling, zoom, and screen shake."""

import random
from dataclasses import dataclass

from ..settings import HEIGHT, WIDTH

# Zoom limits
MIN_ZOOM = 0.75
MIN_USER_ZOOM = 0.65
MAX_USER_ZOOM = 2.0


@dataclass
class Camera:
    """2D follow camera supporting zoom, viewport scaling, and screen shake."""

    # Viewport dimensions (pixels)
    width: int = WIDTH
    height: int = HEIGHT

    # World-space focus position
    x: float = 0.0
    y: float = 0.0

    # Zoom multipliers and effective zoom
    base_zoom: float = 1.65
    user_zoom: float = 1.0
    zoom: float = 1.65

    # Follow smoothing factor (higher tracks the target faster)
    smoothness: float = 7.5

    # Screen shake state and per-frame pixel offset
    shake_timer: float = 0.0
    shake_intensity: float = 0.0
    shake_ox: float = 0.0
    shake_oy: float = 0.0

    def sync_viewport(self, sw: int, sh: int) -> float:
        """Update viewport dimensions, recalculate effective zoom, and return the UI scale."""
        self.width = sw
        self.height = sh

        ui_scale = min(sw / WIDTH, sh / HEIGHT)
        self.zoom = max(MIN_ZOOM, self.base_zoom * ui_scale * self.user_zoom)

        return ui_scale

    def adjust_zoom(self, delta: float) -> None:
        """Shift the user zoom multiplier within allowed bounds."""
        self.user_zoom = max(MIN_USER_ZOOM, min(MAX_USER_ZOOM, self.user_zoom + delta))

    def snap_to(self, x: float, y: float) -> None:
        """Immediately center the camera on the given world coordinates."""
        self.x = x
        self.y = y

    def trigger_shake(self, duration: float = 0.16, intensity: float = 5.5) -> None:
        """Start or extend screen shake, keeping the stronger duration and intensity."""
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def update(self, target_x: float, target_y: float, dt: float) -> None:
        """Advance camera follow smoothing and screen shake by `dt` seconds."""
        self._update_follow(target_x, target_y, dt)
        self._update_shake(dt)

    def _update_follow(self, target_x: float, target_y: float, dt: float) -> None:
        """Smoothly interpolate camera position toward the target."""
        blend = min(1.0, self.smoothness * dt)
        self.x += (target_x - self.x) * blend
        self.y += (target_y - self.y) * blend

    def _update_shake(self, dt: float) -> None:
        """Decay active screen shake and compute a random pixel offset."""
        if self.shake_timer <= 0.0:
            self.shake_intensity = 0.0
            self.shake_ox = 0.0
            self.shake_oy = 0.0

            return

        self.shake_timer = max(0.0, self.shake_timer - dt)

        amplitude = self.shake_intensity * self.zoom
        self.shake_ox = random.uniform(-amplitude, amplitude)
        self.shake_oy = random.uniform(-amplitude, amplitude)

    def world_to_screen(self, wx: float, wy: float, z: float = 0.0) -> tuple[float, float]:
        """Convert world coordinates (with optional vertical elevation `z`) to screen pixels."""
        half_w = self.width * 0.5
        half_h = self.height * 0.5

        sx = (wx - self.x) * self.zoom + half_w + self.shake_ox
        sy = (wy - self.y - z) * self.zoom + half_h + self.shake_oy

        return sx, sy

    def screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        """Convert screen pixels to world coordinates (excluding screen shake)."""
        half_w = self.width * 0.5
        half_h = self.height * 0.5

        wx = (sx - half_w) / self.zoom + self.x
        wy = (sy - half_h) / self.zoom + self.y

        return wx, wy
