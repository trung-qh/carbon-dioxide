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

    # Motion cycle speed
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


def _parse_int(
    table: dict[str, object],
    key: str,
    section: str,
    min_value: int | None = None,
) -> int:
    """Parse a strict integer TOML field (rejecting bool) with optional min bound."""
    raw = table[key]
    if isinstance(raw, bool) or not isinstance(raw, int):
        raise ValueError(f"Expected integer for {section}.{key}, got {type(raw).__name__}")

    if min_value is not None and raw < min_value:
        raise ValueError(f"Expected {section}.{key} >= {min_value}, got {raw}")

    return raw


def _parse_float(
    table: dict[str, object],
    key: str,
    section: str,
    min_value: float | None = None,
) -> float:
    """Parse a strict numeric TOML field (rejecting bool) with optional min bound."""
    raw = table[key]
    if isinstance(raw, bool) or not isinstance(raw, (int, float)):
        raise ValueError(f"Expected number for {section}.{key}, got {type(raw).__name__}")

    value = float(raw)
    if min_value is not None and value < min_value:
        raise ValueError(f"Expected {section}.{key} >= {min_value}, got {value}")

    return value


def _parse_window(data: dict[str, dict[str, object]]) -> WindowConfig:
    """Build a validated WindowConfig from `app.toml`."""
    window_raw = data["window"]

    return WindowConfig(
        title=str(window_raw["title"]),
        width=_parse_int(window_raw, "width", "window", min_value=1),
        height=_parse_int(window_raw, "height", "window", min_value=1),
    )


def _parse_timing(data: dict[str, dict[str, object]]) -> TimingConfig:
    """Build a validated TimingConfig from `app.toml`."""
    timing_raw = data["timing"]

    return TimingConfig(
        fps=_parse_int(timing_raw, "fps", "timing", min_value=1),
        sim_hz=_parse_int(timing_raw, "sim_hz", "timing", min_value=1),
    )


def _parse_gameplay(data: dict[str, dict[str, object]]) -> GameplayConfig:
    """Build a validated GameplayConfig from raw `gameplay.toml` tables."""
    player_raw = data["player"]
    leap_raw = data["leap"]
    anim_raw = data["animation"]

    player = PlayerConfig(
        move_speed=_parse_float(player_raw, "move_speed", "player", min_value=0.0),
        stop_distance=_parse_float(player_raw, "stop_distance", "player", min_value=0.1),
    )
    leap = LeapConfig(
        max_distance=_parse_float(leap_raw, "max_distance", "leap", min_value=1.0),
        duration=_parse_float(leap_raw, "duration", "leap", min_value=1e-6),
        max_height=_parse_float(leap_raw, "max_height", "leap", min_value=0.0),
        landing_squash_duration=_parse_float(
            leap_raw,
            "landing_squash_duration",
            "leap",
            min_value=0.0,
        ),
    )
    animation = AnimationConfig(
        run_cycle_rate=_parse_float(anim_raw, "run_cycle_rate", "animation", min_value=0.0),
        stride_length=_parse_float(anim_raw, "stride_length", "animation", min_value=0.0),
        lift_height=_parse_float(anim_raw, "lift_height", "animation", min_value=0.0),
        walk_bob_height=_parse_float(anim_raw, "walk_bob_height", "animation", min_value=0.0),
        idle_breath_rate=_parse_float(anim_raw, "idle_breath_rate", "animation", min_value=0.0),
        idle_breath_amp=_parse_float(anim_raw, "idle_breath_amp", "animation", min_value=0.0),
        player_scale=_parse_float(anim_raw, "player_scale", "animation", min_value=0.1),
    )

    return GameplayConfig(
        player=player,
        leap=leap,
        animation=animation,
    )


def _parse_camera(data: dict[str, dict[str, object]]) -> CameraConfig:
    """Build a validated CameraConfig from raw `camera.toml` tables."""
    camera_raw = data["camera"]
    min_zoom = _parse_float(camera_raw, "min_user_zoom", "camera", min_value=0.1)
    max_zoom = _parse_float(camera_raw, "max_user_zoom", "camera", min_value=0.1)

    if min_zoom > max_zoom:
        raise ValueError(
            f"Expected camera.min_user_zoom ({min_zoom}) <= max_user_zoom ({max_zoom})"
        )

    return CameraConfig(
        base_zoom=_parse_float(camera_raw, "base_zoom", "camera", min_value=0.1),
        min_user_zoom=min_zoom,
        max_user_zoom=max_zoom,
        zoom_step=_parse_float(camera_raw, "zoom_step", "camera", min_value=0.0),
        smoothness=_parse_float(camera_raw, "smoothness", "camera", min_value=0.0),
        shake_default_duration=_parse_float(
            camera_raw,
            "shake_default_duration",
            "camera",
            min_value=0.0,
        ),
        shake_default_intensity=_parse_float(
            camera_raw,
            "shake_default_intensity",
            "camera",
            min_value=0.0,
        ),
    )


def _parse_flag(table: dict[str, object], key: str) -> bool:
    """Parse an integer debug toggle (1 = on, 0 = off) into a boolean."""
    value = _parse_int(table, key, "debug")
    if value not in (0, 1):
        raise ValueError(f"Expected 0 or 1 for debug.{key}, got {value}")

    return bool(value)


def _parse_debug(data: dict[str, dict[str, object]]) -> DebugConfig:
    """Build a validated DebugConfig from the `[debug]` table in `gameplay.toml`."""
    debug_raw = data["debug"]

    return DebugConfig(
        enabled=_parse_flag(debug_raw, "enabled"),
        show_hitboxes=_parse_flag(debug_raw, "show_hitboxes"),
        show_targets=_parse_flag(debug_raw, "show_targets"),
        show_sockets=_parse_flag(debug_raw, "show_sockets"),
        show_telemetry=_parse_flag(debug_raw, "show_telemetry"),
        pane_width=_parse_int(debug_raw, "pane_width", "debug", min_value=180),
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
