"""Loads TOML configuration files into frozen, typed dataclasses."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

# Project root sits three levels above src/carbon_dioxide/core/config.py
DEFAULT_CONFIG_DIR = Path(__file__).resolve().parents[3] / "config"


@dataclass(frozen=True)
class WindowConfig:
    """Display title and logical window dimensions."""

    title: str
    width: int
    height: int


@dataclass(frozen=True)
class TimingConfig:
    """Render frame cap and fixed simulation tick rate."""

    fps: int
    sim_hz: int


@dataclass(frozen=True)
class PlayerConfig:
    """Movement tuning for the player character."""

    move_speed: float
    stop_distance: float


@dataclass(frozen=True)
class LeapConfig:
    """Trajectory and landing tuning for parabolic leaps."""

    max_distance: float
    duration: float
    max_height: float
    landing_squash_duration: float


@dataclass(frozen=True)
class AnimationConfig:
    """Procedural animation rates, amplitudes, and character scale."""

    # Motion cycle speeds
    bob_rate: float
    run_cycle_rate: float

    # Stride and bounce sizes
    stride_length: float
    lift_height: float
    walk_bob_height: float

    # Idle breathing and visual scale
    idle_breath_rate: float
    idle_breath_amp: float
    player_scale: float


@dataclass(frozen=True)
class GameplayConfig:
    """Grouped gameplay settings loaded from `gameplay.toml`."""

    player: PlayerConfig
    leap: LeapConfig
    animation: AnimationConfig


@dataclass(frozen=True)
class CameraConfig:
    """Camera zoom, follow smoothing, and screen shake settings."""

    # Zoom limits and wheel step
    base_zoom: float
    min_user_zoom: float
    max_user_zoom: float
    zoom_step: float

    # Follow tracking speed
    smoothness: float

    # Default screen shake strength
    shake_default_duration: float
    shake_default_intensity: float


@dataclass(frozen=True)
class DebugConfig:
    """Debug overlay visibility flags and side-pane width."""

    # Layer toggles parsed from 1 (on) or 0 (off)
    enabled: bool
    show_hitboxes: bool
    show_targets: bool
    show_sockets: bool
    show_telemetry: bool

    # Right-hand debug pane width in pixels
    pane_width: int


@dataclass(frozen=True)
class AppConfig:
    """Root immutable config bundle for window, timing, gameplay, camera, and debug."""

    window: WindowConfig
    timing: TimingConfig
    gameplay: GameplayConfig
    camera: CameraConfig
    debug: DebugConfig


def _read_toml(path: Path) -> dict[str, dict[str, object]]:
    """Parse a TOML file from disk and return its table mapping."""
    with path.open("rb") as file_handle:
        return tomllib.load(file_handle)


def _parse_window(data: dict[str, dict[str, object]]) -> WindowConfig:
    """Build a typed WindowConfig from `app.toml`."""
    window_raw = data["window"]

    return WindowConfig(
        title=str(window_raw["title"]),
        width=int(window_raw["width"]),
        height=int(window_raw["height"]),
    )


def _parse_timing(data: dict[str, dict[str, object]]) -> TimingConfig:
    """Build a typed TimingConfig from `app.toml`."""
    timing_raw = data["timing"]

    return TimingConfig(
        fps=int(timing_raw["fps"]),
        sim_hz=int(timing_raw["sim_hz"]),
    )


def _parse_gameplay(data: dict[str, dict[str, object]]) -> GameplayConfig:
    """Build a typed GameplayConfig from raw `gameplay.toml` tables."""
    player_raw = data["player"]
    leap_raw = data["leap"]
    anim_raw = data["animation"]

    player = PlayerConfig(
        move_speed=float(player_raw["move_speed"]),
        stop_distance=float(player_raw["stop_distance"]),
    )
    leap = LeapConfig(
        max_distance=float(leap_raw["max_distance"]),
        duration=float(leap_raw["duration"]),
        max_height=float(leap_raw["max_height"]),
        landing_squash_duration=float(leap_raw["landing_squash_duration"]),
    )
    animation = AnimationConfig(
        bob_rate=float(anim_raw["bob_rate"]),
        run_cycle_rate=float(anim_raw["run_cycle_rate"]),
        stride_length=float(anim_raw["stride_length"]),
        lift_height=float(anim_raw["lift_height"]),
        walk_bob_height=float(anim_raw["walk_bob_height"]),
        idle_breath_rate=float(anim_raw["idle_breath_rate"]),
        idle_breath_amp=float(anim_raw["idle_breath_amp"]),
        player_scale=float(anim_raw["player_scale"]),
    )

    return GameplayConfig(
        player=player,
        leap=leap,
        animation=animation,
    )


def _parse_camera(data: dict[str, dict[str, object]]) -> CameraConfig:
    """Build a typed CameraConfig from raw `camera.toml` tables."""
    camera_raw = data["camera"]

    return CameraConfig(
        base_zoom=float(camera_raw["base_zoom"]),
        min_user_zoom=float(camera_raw["min_user_zoom"]),
        max_user_zoom=float(camera_raw["max_user_zoom"]),
        zoom_step=float(camera_raw["zoom_step"]),
        smoothness=float(camera_raw["smoothness"]),
        shake_default_duration=float(camera_raw["shake_default_duration"]),
        shake_default_intensity=float(camera_raw["shake_default_intensity"]),
    )


def _parse_flag(table: dict[str, object], key: str) -> bool:
    """Parse an integer debug toggle (1 = on, 0 = off) into a boolean."""
    raw = table[key]
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"Expected integer 0 or 1 for debug.{key}, got {type(raw).__name__}")

    if raw not in (0, 1):
        raise ValueError(f"Expected 0 or 1 for debug.{key}, got {raw}")

    return bool(raw)


def _parse_debug(data: dict[str, dict[str, object]]) -> DebugConfig:
    """Build a typed DebugConfig from the `[debug]` table in `gameplay.toml`."""
    debug_raw = data["debug"]

    return DebugConfig(
        enabled=_parse_flag(debug_raw, "enabled"),
        show_hitboxes=_parse_flag(debug_raw, "show_hitboxes"),
        show_targets=_parse_flag(debug_raw, "show_targets"),
        show_sockets=_parse_flag(debug_raw, "show_sockets"),
        show_telemetry=_parse_flag(debug_raw, "show_telemetry"),
        pane_width=int(debug_raw["pane_width"]),
    )


def load_config(config_dir: Path | str = DEFAULT_CONFIG_DIR) -> AppConfig:
    """Load app, gameplay, and camera TOML files into an AppConfig."""
    base_path = Path(config_dir)

    app_data = _read_toml(base_path / "app.toml")
    gameplay_data = _read_toml(base_path / "gameplay.toml")
    camera_data = _read_toml(base_path / "camera.toml")

    return AppConfig(
        window=_parse_window(app_data),
        timing=_parse_timing(app_data),
        gameplay=_parse_gameplay(gameplay_data),
        camera=_parse_camera(camera_data),
        debug=_parse_debug(gameplay_data),
    )
