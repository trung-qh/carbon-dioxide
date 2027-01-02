"""Pure skeleton pose math, facing layers, sword orientation, and cape motion."""

import math
from dataclasses import dataclass

from ..core.config import AnimationConfig, GameplayConfig
from ..domain.meshes import Point2D
from ..ecs.components import JumpArc, Transform

# Logical-unit skeleton proportions (multiplied by camera.zoom * player_scale)
HIP_HEIGHT = 12.0
HIP_HALF_WIDTH = 3.2
TORSO_OFFSET_Y = 5.5
HEAD_OFFSET_Y = 13.5
SHOULDER_HALF_WIDTH = 6.2
SHOULDER_OFFSET_Y = 8.5

# Directional facing cues (above horizontal looks away; below looks toward camera)
NORTH_FACING_THRESHOLD = 0.0
SIDE_FACING_THRESHOLD = 0.35
AIRBORNE_Z_THRESHOLD = 0.5

# Relaxed downward sword carry blending facing direction with gravity
SWORD_FACING_SPREAD = 0.96
SWORD_DOWN_BIAS = 0.34
SWORD_VERTICAL_TILT = 0.20
SWORD_NORTH_BAND = 0.2
SWORD_NORTH_OUTWARD_NUDGE = 0.28
SWORD_WALK_SWAY_DEG = 8.0

# Rigid pendulum cape sway anchored at the shoulder collar pivot
CAPE_IDLE_SWAY_DEG = 1.6
CAPE_WALK_SWAY_DEG = 5.5
CAPE_TRAIL_ANGLE_DEG = 11.0
CAPE_AIRBORNE_TRAIL_BONUS_DEG = 8.0
CAPE_AIRBORNE_SWAY_RATE = 7.5
CAPE_FLIP_START_PROGRESS = 0.42
CAPE_FLIP_MAX_PITCH_DEG = 152.0
CAPE_EXPOSE_SCALE_Y = 0.85

# Vertical body squash distance right after landing (logical units)
LANDING_SQUASH_DEPTH = 3.5


@dataclass(frozen=True)
class PlayerSockets:
    """Screen-space attachment points for body meshes and limbs."""

    hip_center: Point2D
    torso_center: Point2D
    head_center: Point2D

    back_hip: Point2D
    front_hip: Point2D
    back_shoulder: Point2D
    front_shoulder: Point2D


@dataclass(frozen=True)
class LimbPose:
    """Screen-space joint positions for the player's arms and legs."""

    back_knee: Point2D
    back_foot: Point2D
    front_knee: Point2D
    front_foot: Point2D

    back_hand: Point2D
    front_hand: Point2D


@dataclass(frozen=True)
class PlayerFrame:
    """Resolved per-frame facing state, scale, squash, and socket positions."""

    scale: float
    facing_x: float
    facing_y: float
    facing_sign: float
    flip_x: bool
    facing_away: bool
    airborne: bool
    squash: float
    sockets: PlayerSockets


def resolve_player_frame(
    transform: Transform,
    gameplay_config: GameplayConfig,
    zoom: float,
    base_x: float,
    ground_y: float,
) -> PlayerFrame:
    """Compute shared facing, scale, squash, and socket coordinates for one frame."""
    anim = gameplay_config.animation
    scale = zoom * anim.player_scale

    facing_x = math.cos(transform.facing_angle)
    facing_y = math.sin(transform.facing_angle)
    facing_sign = 1.0 if facing_x >= 0.0 else -1.0
    flip_x = facing_x < 0.0
    facing_away = facing_y < NORTH_FACING_THRESHOLD
    airborne = transform.z > AIRBORNE_Z_THRESHOLD

    squash = compute_landing_squash(
        transform.landing_timer,
        gameplay_config.leap.landing_squash_duration,
    )
    body_offset_y = compute_body_offset_y(transform, anim, airborne, squash)
    sockets = compute_sockets(base_x, ground_y, body_offset_y, facing_sign, scale)

    return PlayerFrame(
        scale=scale,
        facing_x=facing_x,
        facing_y=facing_y,
        facing_sign=facing_sign,
        flip_x=flip_x,
        facing_away=facing_away,
        airborne=airborne,
        squash=squash,
        sockets=sockets,
    )


def resolve_socket_layers(facing_angle: float) -> dict[str, int]:
    """Return dynamic z-layer order for each player socket based on facing angle."""
    facing_x = math.cos(facing_angle)
    facing_away = math.sin(facing_angle) < NORTH_FACING_THRESHOLD

    # Keep small bands around South (in front) and North (behind) to avoid pops at x=0.
    if facing_away:
        sword_in_front = facing_x > SIDE_FACING_THRESHOLD
    else:
        sword_in_front = facing_x >= -SIDE_FACING_THRESHOLD

    # Facing away (NE): right hand on top, then sword, then body.
    if facing_away and sword_in_front:
        return {
            "off_arm": 2,
            "legs": 3,
            "pelvis": 4,
            "torso": 5,
            "head": 6,
            "weapon": 7,
            "main_arm": 8,
            "cape": 9,
        }

    # Facing away (NW/N): right hand lowest, then sword, then body.
    if facing_away:
        return {
            "main_arm": 1,
            "weapon": 2,
            "off_arm": 3,
            "legs": 4,
            "pelvis": 5,
            "torso": 6,
            "head": 7,
            "cape": 8,
        }

    # Facing camera (SE/E/S): right hand on top, then sword, then rest of body.
    if sword_in_front:
        return {
            "cape": 1,
            "off_arm": 2,
            "legs": 3,
            "pelvis": 4,
            "torso": 5,
            "head": 6,
            "weapon": 7,
            "main_arm": 8,
        }

    # Facing camera (SW/W): right hand lowest, then sword, then rest of body.
    return {
        "cape": 1,
        "main_arm": 2,
        "weapon": 3,
        "legs": 4,
        "pelvis": 5,
        "torso": 6,
        "head": 7,
        "off_arm": 8,
    }


def compute_sword_orientation(transform: Transform) -> tuple[float, bool]:
    """Return `(angle_deg, flip_x)` for relaxed downward sword carry with top-left light."""
    facing_x = math.cos(transform.facing_angle)
    facing_y = math.sin(transform.facing_angle)

    # Blend facing direction with downward hang so the sword stays relaxed.
    blade_dx = facing_x * SWORD_FACING_SPREAD
    blade_dy = SWORD_DOWN_BIAS + facing_y * SWORD_VERTICAL_TILT

    # Ramp the straight-north outward nudge smoothly so sweeping past North never pops.
    if abs(facing_x) < SWORD_NORTH_BAND and facing_y < 0.0:
        north_blend = 1.0 - abs(facing_x) / SWORD_NORTH_BAND
        blade_dx += SWORD_NORTH_OUTWARD_NUDGE * north_blend

    walk_sway = math.sin(transform.run_phase) * SWORD_WALK_SWAY_DEG if transform.is_moving else 0.0

    # Flip when blade normal faces closer to top-left light (-1, -1) with left bevel up.
    # Both branches add walk_sway so rotozoom keeps the same CCW sway direction.
    if blade_dx < blade_dy:
        angle_deg = math.degrees(math.atan2(blade_dy, -blade_dx)) + walk_sway

        return angle_deg, True

    # Negative angle because pygame.transform.rotozoom rotates counter-clockwise.
    angle_deg = -math.degrees(math.atan2(blade_dy, blade_dx)) + walk_sway

    return angle_deg, False


def compute_cape_motion(
    transform: Transform,
    airborne: bool,
    jump_arc: JumpArc | None,
) -> tuple[float, float]:
    """Return `(angle_deg, scale_y)` for cape sway, trail, and leap-descent flip."""
    facing_x = math.cos(transform.facing_angle)

    if airborne:
        # Smooth trail proportional to -facing_x so leaps near North/South never pop.
        trail_deg = -facing_x * (CAPE_TRAIL_ANGLE_DEG + CAPE_AIRBORNE_TRAIL_BONUS_DEG)
        sway_phase = (
            jump_arc.timer * CAPE_AIRBORNE_SWAY_RATE
            if jump_arc is not None
            else transform.bob_phase
        )
        sway_deg = math.sin(sway_phase) * (CAPE_WALK_SWAY_DEG * 0.5)
        scale_y = compute_cape_jump_scale_y(jump_arc)

        # Reverse side tilt after flipping vertically so the hem still trails backward.
        if scale_y < 0.0:
            trail_deg = -trail_deg

        return trail_deg + sway_deg, scale_y

    if transform.is_moving:
        trail_deg = -facing_x * CAPE_TRAIL_ANGLE_DEG
        sway_deg = math.sin(transform.run_phase) * CAPE_WALK_SWAY_DEG

        return trail_deg + sway_deg, 1.0

    return math.sin(transform.bob_phase) * CAPE_IDLE_SWAY_DEG, 1.0


def compute_cape_jump_scale_y(jump_arc: JumpArc | None) -> float:
    """Foreshorten and flip the cape upward as the player passes the jump apex and falls."""
    if jump_arc is None or jump_arc.duration <= 0.0:
        return 1.0

    progress = max(0.0, min(1.0, jump_arc.timer / jump_arc.duration))
    if progress <= CAPE_FLIP_START_PROGRESS:
        return 1.0

    # Smoothly pitch from 0 deg (down) through 90 deg (flat) up to ~152 deg (flipped up).
    fall_t = (progress - CAPE_FLIP_START_PROGRESS) / (1.0 - CAPE_FLIP_START_PROGRESS)
    eased = math.sin(fall_t * math.pi * 0.5)
    pitch_rad = math.radians(eased * CAPE_FLIP_MAX_PITCH_DEG)

    return math.cos(pitch_rad)


def compute_landing_squash(landing_timer: float, squash_duration: float) -> float:
    """Return the downward body squash offset right after landing."""
    if landing_timer <= 0.0 or squash_duration <= 0.0:
        return 0.0

    return (landing_timer / squash_duration) * LANDING_SQUASH_DEPTH


def compute_body_offset_y(
    transform: Transform,
    anim: AnimationConfig,
    airborne: bool,
    squash: float,
) -> float:
    """Combine idle breathing, walking bounce, and landing squash."""
    idle_bob = math.sin(transform.bob_phase) * anim.idle_breath_amp if not transform.is_moving else 0.0
    run_bounce = (
        -abs(math.sin(transform.run_phase)) * anim.walk_bob_height
        if (transform.is_moving and not airborne)
        else 0.0
    )

    return idle_bob + run_bounce + squash


def compute_sockets(
    base_x: float,
    ground_y: float,
    body_offset_y: float,
    facing_sign: float,
    scale: float,
) -> PlayerSockets:
    """Calculate screen positions for pelvis, torso, head, and limb joints."""
    hip_center = (base_x, ground_y - (HIP_HEIGHT - body_offset_y) * scale)
    torso_center = (base_x, hip_center[1] - TORSO_OFFSET_Y * scale)
    head_center = (base_x, torso_center[1] - HEAD_OFFSET_Y * scale)

    hip_span = HIP_HALF_WIDTH * facing_sign * scale
    shoulder_span = SHOULDER_HALF_WIDTH * facing_sign * scale
    shoulder_y = torso_center[1] - SHOULDER_OFFSET_Y * scale

    return PlayerSockets(
        hip_center=hip_center,
        torso_center=torso_center,
        head_center=head_center,
        back_hip=(hip_center[0] - hip_span, hip_center[1] + 1.5 * scale),
        front_hip=(hip_center[0] + hip_span, hip_center[1] + 1.5 * scale),
        back_shoulder=(torso_center[0] - shoulder_span, shoulder_y),
        front_shoulder=(torso_center[0] + shoulder_span, shoulder_y),
    )


def compute_pose(
    transform: Transform,
    anim: AnimationConfig,
    frame: PlayerFrame,
    ground_y: float,
) -> LimbPose:
    """Choose airborne tuck, walking stride, or relaxed idle limb positions."""
    if frame.airborne:
        return _airborne_pose(frame.sockets, frame.facing_sign, frame.scale)

    if transform.is_moving:
        return _walk_pose(
            frame.sockets,
            anim,
            transform.run_phase,
            frame.facing_x,
            frame.facing_y,
            frame.facing_sign,
            frame.scale,
        )

    return _idle_pose(
        frame.sockets,
        ground_y,
        transform.bob_phase,
        frame.squash,
        frame.facing_sign,
        frame.scale,
    )


def _airborne_pose(sockets: PlayerSockets, facing_sign: float, scale: float) -> LimbPose:
    """Compute tucked legs and raised arms for mid-air leaps."""
    back_knee, back_foot = _tucked_leg(sockets.back_hip, facing_sign, scale, is_back=True)
    front_knee, front_foot = _tucked_leg(sockets.front_hip, facing_sign, scale, is_back=False)

    back_hand = (
        sockets.back_shoulder[0] - 4.5 * facing_sign * scale,
        sockets.back_shoulder[1] + 3.0 * scale,
    )
    front_hand = (
        sockets.front_shoulder[0] + 5.0 * facing_sign * scale,
        sockets.front_shoulder[1] + 2.0 * scale,
    )

    return LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _walk_pose(
    sockets: PlayerSockets,
    anim: AnimationConfig,
    run_phase: float,
    facing_x: float,
    facing_y: float,
    facing_sign: float,
    scale: float,
) -> LimbPose:
    """Compute walking leg strides and counter-swinging arms from AnimationConfig."""
    stride = math.sin(run_phase)
    front_lift = max(0.0, math.cos(run_phase))
    back_lift = max(0.0, -math.cos(run_phase))

    # Blend smoothly from wide side-view stride to straight front/back stepping.
    lateral_scale = abs(facing_x)
    vertical_stride = abs(facing_y) * 2.1
    arm_swing = anim.stride_length * 0.87

    back_knee, back_foot = _stride_leg(
        sockets.back_hip,
        anim,
        -stride,
        back_lift,
        facing_sign,
        lateral_scale,
        vertical_stride,
        scale,
    )
    front_knee, front_foot = _stride_leg(
        sockets.front_hip,
        anim,
        stride,
        front_lift,
        facing_sign,
        lateral_scale,
        vertical_stride,
        scale,
    )

    # Keep arms slightly outside the torso in front/back view so they don't cross inward.
    outward_clearance = (1.0 - lateral_scale) * 1.6
    arm_drop = (8.2 - abs(stride) * 1.2 * lateral_scale) * scale
    arm_vertical_swing = abs(facing_y) * 2.2

    back_hand = (
        sockets.back_shoulder[0]
        + (stride * arm_swing * lateral_scale - outward_clearance) * facing_sign * scale,
        sockets.back_shoulder[1] + arm_drop - stride * arm_vertical_swing * scale,
    )
    front_hand = (
        sockets.front_shoulder[0]
        + (-stride * arm_swing * lateral_scale + outward_clearance) * facing_sign * scale,
        sockets.front_shoulder[1] + arm_drop + stride * arm_vertical_swing * scale,
    )

    return LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _idle_pose(
    sockets: PlayerSockets,
    ground_y: float,
    bob_phase: float,
    squash: float,
    facing_sign: float,
    scale: float,
) -> LimbPose:
    """Compute planted feet (widened slightly on landing) and relaxed arms."""
    stance_spread = squash * 0.6
    arm_sway = math.sin(bob_phase) * 0.8 * scale

    back_knee = (
        sockets.back_hip[0] - stance_spread * 0.5 * scale,
        sockets.back_hip[1] + 5.8 * scale,
    )
    back_foot = (
        sockets.back_hip[0] - (0.8 + stance_spread) * facing_sign * scale,
        ground_y,
    )
    front_knee = (
        sockets.front_hip[0] + stance_spread * 0.5 * scale,
        sockets.front_hip[1] + 5.8 * scale,
    )
    front_foot = (
        sockets.front_hip[0] + (0.8 + stance_spread) * facing_sign * scale,
        ground_y,
    )

    back_hand = (
        sockets.back_shoulder[0] - 1.4 * facing_sign * scale,
        sockets.back_shoulder[1] + 8.8 * scale + arm_sway,
    )
    front_hand = (
        sockets.front_shoulder[0] + 1.4 * facing_sign * scale,
        sockets.front_shoulder[1] + 8.8 * scale + arm_sway,
    )

    return LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _stride_leg(
    hip: Point2D,
    anim: AnimationConfig,
    swing: float,
    lift: float,
    facing_sign: float,
    lateral_scale: float,
    vertical_stride: float,
    scale: float,
) -> tuple[Point2D, Point2D]:
    """Compute knee and foot screen positions during one walking stride."""
    knee_swing = anim.stride_length * 0.57
    knee_lift = anim.lift_height * 0.5

    # Only bow knees forward in side view; keep them aligned in front/back view.
    knee_forward = (swing * knee_swing + 1.2 * lift) * lateral_scale
    knee_y_offset = 5.2 - lift * knee_lift
    foot_y_offset = 10.5 - lift * anim.lift_height + swing * vertical_stride

    knee = (
        hip[0] + knee_forward * facing_sign * scale,
        hip[1] + knee_y_offset * scale,
    )
    foot = (
        hip[0] + swing * anim.stride_length * lateral_scale * facing_sign * scale,
        hip[1] + foot_y_offset * scale,
    )

    return knee, foot


def _tucked_leg(
    hip: Point2D,
    facing_sign: float,
    scale: float,
    is_back: bool,
) -> tuple[Point2D, Point2D]:
    """Compute knee and foot positions tucked upward for a leap."""
    direction_x = -1.0 if is_back else 1.0

    knee = (
        hip[0] + direction_x * 3.2 * facing_sign * scale,
        hip[1] + 3.4 * scale,
    )
    foot = (
        hip[0] + direction_x * 1.4 * facing_sign * scale,
        hip[1] + 7.2 * scale,
    )

    return knee, foot
