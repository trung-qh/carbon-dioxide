"""2D follow camera with viewport scaling, zoom, and screen shake."""

import random
from dataclasses import dataclass

from .config import CameraConfig

# Safety floor so zoom can never reach zero or invert coordinates
MIN_EFFECTIVE_ZOOM = 0.75


@dataclass
class Camera:
    """2D follow camera supporting zoom, viewport scaling, and screen shake."""

    # Camera tuning loaded from camera.toml
    config: CameraConfig

    # Viewport dimensions and reference size for UI scaling (pixels)
    width: int
    height: int

    # World-space focus position
    x: float = 0.0
    y: float = 0.0

    # Active zoom state
    base_zoom: float = 1.0
    user_zoom: float = 1.0
    zoom: float = 1.0

    # Follow tracking speed
    smoothness: float = 1.0

    # Screen shake state and current frame pixel offset
    shake_timer: float = 0.0
    shake_intensity: float = 0.0
    shake_ox: float = 0.0
    shake_oy: float = 0.0

    def __post_init__(self) -> None:
        """Store reference dimensions and seed zoom and smoothing from config."""
        self._ref_width = self.width
        self._ref_height = self.height
        self.apply_config(self.config)

    def apply_config(self, config: CameraConfig) -> None:
        """Apply updated camera settings live without losing focus position."""
        self.config = config
        self.base_zoom = config.base_zoom
        self.smoothness = config.smoothness

        self.user_zoom = max(
            config.min_user_zoom,
            min(config.max_user_zoom, self.user_zoom),
        )
        self.sync_viewport(self.width, self.height)

    def sync_viewport(self, sw: int, sh: int) -> float:
        """Update viewport size, recalculate effective zoom, and return UI scale."""
        self.width = sw
        self.height = sh

        ui_scale = min(sw / self._ref_width, sh / self._ref_height)
        self.zoom = max(MIN_EFFECTIVE_ZOOM, self.base_zoom * ui_scale * self.user_zoom)

        return ui_scale

    def adjust_zoom(self, delta: float) -> None:
        """Shift the user zoom multiplier within configured limits."""
        self.user_zoom = max(
            self.config.min_user_zoom,
            min(self.config.max_user_zoom, self.user_zoom + delta),
        )

    def snap_to(self, x: float, y: float) -> None:
        """Immediately center the camera on the given world coordinates."""
        self.x = x
        self.y = y

    def trigger_shake(
        self,
        duration: float | None = None,
        intensity: float | None = None,
    ) -> None:
        """Start or extend screen shake using config defaults when omitted."""
        target_duration = (
            self.config.shake_default_duration if duration is None else duration
        )
        target_intensity = (
            self.config.shake_default_intensity if intensity is None else intensity
        )

        self.shake_timer = max(self.shake_timer, target_duration)
        self.shake_intensity = max(self.shake_intensity, target_intensity)

    def update(self, target_x: float, target_y: float, dt: float) -> None:
        """Advance camera follow smoothing and screen shake by `dt` seconds."""
        self._update_follow(target_x, target_y, dt)
        self._update_shake(dt)

    def _update_follow(self, target_x: float, target_y: float, dt: float) -> None:
        """Smoothly move the camera toward the target position."""
        blend = min(1.0, self.smoothness * dt)
        self.x += (target_x - self.x) * blend
        self.y += (target_y - self.y) * blend

    def _update_shake(self, dt: float) -> None:
        """Decay active screen shake and pick a random pixel offset."""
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
        """Convert world coordinates (with optional height `z`) to screen pixels."""
        half_w = self.width * 0.5
        half_h = self.height * 0.5

        sx = (wx - self.x) * self.zoom + half_w + self.shake_ox
        sy = (wy - self.y - z) * self.zoom + half_h + self.shake_oy

        return sx, sy

    def screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        """Convert screen pixels to world coordinates (ignoring screen shake)."""
        half_w = self.width * 0.5
        half_h = self.height * 0.5

        wx = (sx - half_w) / self.zoom + self.x
        wy = (sy - half_h) / self.zoom + self.y

        return wx, wy
