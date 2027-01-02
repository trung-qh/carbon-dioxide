"""Pure ECS component dataclasses for Carbon Dioxide."""

from dataclasses import dataclass, field

from ..domain.meshes import Palette

# Default three-tone palettes for the unarmored base player
_DEFAULT_SKIN: Palette = {
    "light": (244, 208, 178),
    "base": (222, 178, 146),
    "shade": (176, 132, 102),
}

_DEFAULT_HAIR: Palette = {
    "light": (108, 82, 68),
    "base": (78, 56, 46),
    "shade": (48, 34, 28),
}

_DEFAULT_CLOTH: Palette = {
    "light": (118, 112, 102),
    "base": (88, 82, 74),
    "shade": (58, 54, 48),
}


@dataclass
class Transform:
    """World-space position, walk target, and animation phase state."""

    # World coordinates (x, y ground plane; z height above ground)
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    # Walk destination
    target_x: float = 0.0
    target_y: float = 0.0

    # Movement speed (seeded from config) and facing direction in radians
    speed: float = 0.0
    facing_angle: float = 0.0

    # Animation state
    bob_phase: float = 0.0
    run_phase: float = 0.0
    is_moving: bool = False
    landing_timer: float = 0.0


@dataclass
class JumpArc:
    """Parabolic leap trajectory from a start point to a landing spot."""

    # Ground-plane endpoints
    start_x: float
    start_y: float
    end_x: float
    end_y: float

    # Arc timing and peak height (seeded from config)
    duration: float = 0.0
    max_height: float = 0.0
    timer: float = 0.0


@dataclass
class BaseBody:
    """Three-tone flat-shading palettes for the unarmored base player."""

    skin: Palette = field(default_factory=lambda: dict(_DEFAULT_SKIN))
    hair: Palette = field(default_factory=lambda: dict(_DEFAULT_HAIR))
    cloth: Palette = field(default_factory=lambda: dict(_DEFAULT_CLOTH))


@dataclass
class Collider:
    """Ground-plane circle collider used for soft entity separation."""

    radius: float = 16.0
    solid: bool = True


@dataclass
class GroundMarker:
    """Expanding ground ring that marks where the player clicked to walk."""

    # World-space click location on the ground plane
    x: float
    y: float

    # Ring lifetime and expansion size (in world units)
    timer: float = 0.0
    duration: float = 0.45
    start_radius: float = 4.0
    max_radius: float = 20.0


@dataclass
class EquippedItem:
    """Reference to one equipped catalog item by ID."""

    item_id: str


@dataclass
class EquipmentLoadout:
    """Active equipment slots for an entity (base weapon and armor tier)."""

    weapon: EquippedItem | None = None
    armor: EquippedItem | None = None
