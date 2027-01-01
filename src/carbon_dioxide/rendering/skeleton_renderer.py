"""Articulated base player skeleton renderer with cached low-poly Mesh2D attachments."""

import math
from dataclasses import dataclass

import esper
import pygame

from ..core.camera import Camera
from ..domain.catalogs.player import (
    BASE_HAIR_MESH,
    BASE_HEAD_MESH,
    BASE_PELVIS_MESH,
    BASE_TORSO_MESH,
)
from ..domain.meshes import Color, Point2D
from ..ecs.components import BaseBody, Transform
from ..ecs.systems.movement import LANDING_SQUASH_DURATION
from .pipeline import RenderPipeline

# Ground shadow and landing dust tuning
BASE_SHADOW_RADIUS_X = 12.0
BASE_SHADOW_RADIUS_Y = 5.5
SHADOW_HEIGHT_FALLOFF = 120.0
SHADOW_COLOR: Color = (8, 12, 10)
DUST_COLOR: Color = (190, 205, 195)
DUST_MAX_RADIUS = 24.0

# Logical-unit skeleton proportions (multiplied by camera.zoom at render time)
HIP_HEIGHT = 12.0
HIP_HALF_WIDTH = 3.2
TORSO_OFFSET_Y = 5.5
HEAD_OFFSET_Y = 13.5
SHOULDER_HALF_WIDTH = 6.2
SHOULDER_OFFSET_Y = 8.5

LIMB_THICKNESS = 2.6
HAND_RADIUS = 1.9
FOOT_RADIUS = 2.1

# Directional facing cues
BACK_FACING_THRESHOLD = -0.35
EYE_COLOR: Color = (38, 28, 24)


@dataclass(frozen=True)
class _PlayerSockets:
    """Screen-space attachment sockets for the player's body meshes and limbs."""

    hip_center: Point2D
    torso_center: Point2D
    head_center: Point2D

    back_hip: Point2D
    front_hip: Point2D
    back_shoulder: Point2D
    front_shoulder: Point2D


@dataclass(frozen=True)
class _LimbPose:
    """Screen-space joint targets for the player's arms and legs."""

    back_knee: Point2D
    back_foot: Point2D
    front_knee: Point2D
    front_foot: Point2D

    back_hand: Point2D
    front_hand: Point2D


def render_base_players(pipeline: RenderPipeline, camera: Camera) -> None:
    """Queue ground decals and Y-sorted draw callbacks for all base player entities."""
    for _entity_id, (transform, body) in esper.get_components(Transform, BaseBody):
        _submit_ground_decals(pipeline, camera, transform)

        pipeline.submit(
            sort_y=transform.y,
            draw_fn=lambda screen, t=transform, b=body: _draw_player(screen, pipeline, camera, t, b),
        )


def _submit_ground_decals(
    pipeline: RenderPipeline,
    camera: Camera,
    transform: Transform,
) -> None:
    """Queue the player's contact shadow and optional landing dust ring."""

    def draw_decal(screen: pygame.Surface) -> None:
        ground_x, ground_y = camera.world_to_screen(transform.x, transform.y, 0.0)
        zoom = camera.zoom

        _draw_shadow(screen, ground_x, ground_y, transform.z, zoom)

        if transform.landing_timer > 0.0:
            _draw_landing_dust(screen, ground_x, ground_y, transform.landing_timer, zoom)

    pipeline.submit_decal(draw_decal)


def _draw_shadow(
    screen: pygame.Surface,
    ground_x: float,
    ground_y: float,
    elevation_z: float,
    zoom: float,
) -> None:
    """Draw a ground shadow ellipse that shrinks and fades with jump elevation."""
    height_ratio = min(0.55, elevation_z / SHADOW_HEIGHT_FALLOFF)
    scale = 1.0 - height_ratio
    alpha = int(115 * (1.0 - height_ratio * 0.85))

    radius_x = max(2, int(BASE_SHADOW_RADIUS_X * zoom * scale))
    radius_y = max(1, int(BASE_SHADOW_RADIUS_Y * zoom * scale))

    surface = pygame.Surface((radius_x * 2, radius_y * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (*SHADOW_COLOR, alpha), surface.get_rect())

    screen.blit(surface, (ground_x - radius_x, ground_y - radius_y))


def _draw_landing_dust(
    screen: pygame.Surface,
    ground_x: float,
    ground_y: float,
    landing_timer: float,
    zoom: float,
) -> None:
    """Draw an expanding translucent dust ring right after a leap touchdown."""
    progress = 1.0 - min(1.0, landing_timer / LANDING_SQUASH_DURATION)
    radius_x = max(4, int((BASE_SHADOW_RADIUS_X + DUST_MAX_RADIUS * progress) * zoom))
    radius_y = max(2, int((BASE_SHADOW_RADIUS_Y + DUST_MAX_RADIUS * 0.45 * progress) * zoom))

    alpha = int(140 * (1.0 - progress))
    stroke = max(1, int(2.0 * zoom * (1.0 - progress * 0.5)))

    surface = pygame.Surface((radius_x * 2 + 4, radius_y * 2 + 4), pygame.SRCALPHA)
    rect = surface.get_rect().inflate(-4, -4)
    pygame.draw.ellipse(surface, (*DUST_COLOR, alpha), rect, stroke)

    screen.blit(surface, (ground_x - radius_x - 2, ground_y - radius_y - 2))


def _draw_player(
    screen: pygame.Surface,
    pipeline: RenderPipeline,
    camera: Camera,
    transform: Transform,
    body: BaseBody,
) -> None:
    """Render the unarmored base player turned toward `transform.facing_angle`."""
    zoom = camera.zoom
    facing_x = math.cos(transform.facing_angle)
    facing_y = math.sin(transform.facing_angle)
    facing_sign = 1.0 if facing_x >= 0.0 else -1.0
    flip_x = facing_x < 0.0
    facing_away = facing_y < BACK_FACING_THRESHOLD
    airborne = transform.z > 0.5

    squash = _compute_landing_squash(transform.landing_timer)
    body_offset_y = _compute_body_offset_y(transform, airborne, squash)

    base_x, ground_y = camera.world_to_screen(transform.x, transform.y, transform.z)
    sockets = _compute_sockets(base_x, ground_y, body_offset_y, facing_sign, zoom)
    pose = _compute_pose(
        transform,
        sockets,
        ground_y,
        airborne,
        squash,
        facing_x,
        facing_y,
        facing_sign,
        zoom,
    )

    limb_width = max(1, int(LIMB_THICKNESS * zoom))
    hand_radius = max(1, int(HAND_RADIUS * zoom))
    foot_radius = max(1, int(FOOT_RADIUS * zoom))

    # Draw back-to-front in painter's order so near limbs overlap the torso cleanly.
    _draw_arm(
        screen,
        sockets.back_shoulder,
        pose.back_hand,
        body.skin["shade"],
        limb_width,
        hand_radius,
    )
    _draw_leg(
        screen,
        sockets.back_hip,
        pose.back_knee,
        pose.back_foot,
        body.skin["shade"],
        limb_width,
        foot_radius,
    )
    _draw_leg(
        screen,
        sockets.front_hip,
        pose.front_knee,
        pose.front_foot,
        body.skin["base"],
        limb_width,
        foot_radius,
    )

    pipeline.blit_mesh(
        screen, BASE_PELVIS_MESH, body.cloth, *sockets.hip_center, zoom, flip_x=flip_x
    )
    pipeline.blit_mesh(
        screen, BASE_TORSO_MESH, body.skin, *sockets.torso_center, zoom, flip_x=flip_x
    )
    pipeline.blit_mesh(
        screen, BASE_HEAD_MESH, body.skin, *sockets.head_center, zoom, flip_x=flip_x
    )

    if facing_away:
        _draw_back_hair(screen, sockets.head_center, body.hair, zoom)
    else:
        _draw_eyes(screen, sockets.head_center, facing_x, facing_y, zoom)

    pipeline.blit_mesh(
        screen, BASE_HAIR_MESH, body.hair, *sockets.head_center, zoom, flip_x=flip_x
    )

    _draw_arm(
        screen,
        sockets.front_shoulder,
        pose.front_hand,
        body.skin["base"],
        limb_width,
        hand_radius,
    )


def _draw_eyes(
    screen: pygame.Surface,
    head_center: Point2D,
    facing_x: float,
    facing_y: float,
    zoom: float,
) -> None:
    """Draw minimal directional eye dots shifted toward the player's facing vector."""
    shift_x = facing_x * 1.9 * zoom
    shift_y = facing_y * 0.7 * zoom
    eye_spacing = 1.6 * zoom
    eye_y = head_center[1] - 4.2 * zoom + shift_y
    eye_radius = max(1, int(0.85 * zoom))

    left_eye = (int(head_center[0] + shift_x - eye_spacing), int(eye_y))
    right_eye = (int(head_center[0] + shift_x + eye_spacing), int(eye_y))

    pygame.draw.circle(screen, EYE_COLOR, left_eye, eye_radius)
    pygame.draw.circle(screen, EYE_COLOR, right_eye, eye_radius)


def _draw_back_hair(
    screen: pygame.Surface,
    head_center: Point2D,
    hair_palette: dict[str, Color],
    zoom: float,
) -> None:
    """Draw fuller back-of-head hair coverage when the player walks away from camera."""
    half_width = 5.0 * zoom
    top_y = head_center[1] - 8.2 * zoom
    nape_y = head_center[1] - 1.2 * zoom

    polygon = [
        (head_center[0] - half_width, top_y),
        (head_center[0] + half_width, top_y),
        (head_center[0] + half_width * 0.78, nape_y),
        (head_center[0] - half_width * 0.78, nape_y),
    ]
    pygame.draw.polygon(screen, hair_palette["base"], polygon)


def _compute_landing_squash(landing_timer: float) -> float:
    """Return the downward squash offset (in logical units) after landing."""
    if landing_timer <= 0.0:
        return 0.0

    return (landing_timer / LANDING_SQUASH_DURATION) * 3.5


def _compute_body_offset_y(transform: Transform, airborne: bool, squash: float) -> float:
    """Combine idle breathing, walk bounce, and landing squash into one vertical offset."""
    idle_bob = math.sin(transform.bob_phase) * 0.9 if not transform.is_moving else 0.0
    run_bounce = (
        -abs(math.sin(transform.run_phase)) * 2.8
        if (transform.is_moving and not airborne)
        else 0.0
    )

    return idle_bob + run_bounce + squash


def _compute_sockets(
    base_x: float,
    ground_y: float,
    body_offset_y: float,
    facing_sign: float,
    zoom: float,
) -> _PlayerSockets:
    """Calculate screen-space socket positions for the pelvis, torso, head, and joints."""
    hip_center = (base_x, ground_y - (HIP_HEIGHT - body_offset_y) * zoom)
    torso_center = (base_x, hip_center[1] - TORSO_OFFSET_Y * zoom)
    head_center = (base_x, torso_center[1] - HEAD_OFFSET_Y * zoom)

    hip_span = HIP_HALF_WIDTH * facing_sign * zoom
    shoulder_span = SHOULDER_HALF_WIDTH * facing_sign * zoom
    shoulder_y = torso_center[1] - SHOULDER_OFFSET_Y * zoom

    return _PlayerSockets(
        hip_center=hip_center,
        torso_center=torso_center,
        head_center=head_center,
        back_hip=(hip_center[0] - hip_span, hip_center[1] + 1.5 * zoom),
        front_hip=(hip_center[0] + hip_span, hip_center[1] + 1.5 * zoom),
        back_shoulder=(torso_center[0] - shoulder_span, shoulder_y),
        front_shoulder=(torso_center[0] + shoulder_span, shoulder_y),
    )


def _compute_pose(
    transform: Transform,
    sockets: _PlayerSockets,
    ground_y: float,
    airborne: bool,
    squash: float,
    facing_x: float,
    facing_y: float,
    facing_sign: float,
    zoom: float,
) -> _LimbPose:
    """Select airborne tuck, walk stride, or relaxed idle limb kinematics."""
    if airborne:
        return _airborne_pose(sockets, facing_sign, zoom)

    if transform.is_moving:
        return _walk_pose(sockets, transform.run_phase, facing_x, facing_y, facing_sign, zoom)

    return _idle_pose(sockets, ground_y, transform.bob_phase, squash, facing_sign, zoom)


def _airborne_pose(sockets: _PlayerSockets, facing_sign: float, zoom: float) -> _LimbPose:
    """Compute tucked knees and raised arms for mid-air leaps."""
    back_knee, back_foot = _tucked_leg(sockets.back_hip, facing_sign, zoom, is_back=True)
    front_knee, front_foot = _tucked_leg(sockets.front_hip, facing_sign, zoom, is_back=False)

    back_hand = (
        sockets.back_shoulder[0] - 4.5 * facing_sign * zoom,
        sockets.back_shoulder[1] + 3.0 * zoom,
    )
    front_hand = (
        sockets.front_shoulder[0] + 5.0 * facing_sign * zoom,
        sockets.front_shoulder[1] + 2.0 * zoom,
    )

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _walk_pose(
    sockets: _PlayerSockets,
    run_phase: float,
    facing_x: float,
    facing_y: float,
    facing_sign: float,
    zoom: float,
) -> _LimbPose:
    """Compute directional leg stride and counter-swinging arm positions."""
    stride = math.sin(run_phase)
    front_lift = max(0.0, math.cos(run_phase))
    back_lift = max(0.0, -math.cos(run_phase))

    # Project horizontal stride along heading so vertical walking reads naturally.
    lateral_scale = max(0.25, abs(facing_x))
    vertical_stride = abs(facing_y) * 1.4

    back_knee, back_foot = _stride_leg(
        sockets.back_hip, -stride, back_lift, facing_sign, lateral_scale, vertical_stride, zoom
    )
    front_knee, front_foot = _stride_leg(
        sockets.front_hip, stride, front_lift, facing_sign, lateral_scale, vertical_stride, zoom
    )

    arm_drop = (8.0 - abs(stride) * 1.8) * zoom
    back_hand = (
        sockets.back_shoulder[0] + (stride * 5.2 * lateral_scale - 1.0) * facing_sign * zoom,
        sockets.back_shoulder[1] + arm_drop - stride * vertical_stride * zoom,
    )
    front_hand = (
        sockets.front_shoulder[0] + (-stride * 5.2 * lateral_scale + 1.0) * facing_sign * zoom,
        sockets.front_shoulder[1] + arm_drop + stride * vertical_stride * zoom,
    )

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _idle_pose(
    sockets: _PlayerSockets,
    ground_y: float,
    bob_phase: float,
    squash: float,
    facing_sign: float,
    zoom: float,
) -> _LimbPose:
    """Compute planted feet (widened briefly during landing squash) and relaxed arms."""
    stance_spread = squash * 0.6
    arm_sway = math.sin(bob_phase) * 0.8 * zoom

    back_knee = (
        sockets.back_hip[0] - stance_spread * 0.5 * zoom,
        sockets.back_hip[1] + 5.8 * zoom,
    )
    back_foot = (
        sockets.back_hip[0] - (0.8 + stance_spread) * facing_sign * zoom,
        ground_y,
    )
    front_knee = (
        sockets.front_hip[0] + stance_spread * 0.5 * zoom,
        sockets.front_hip[1] + 5.8 * zoom,
    )
    front_foot = (
        sockets.front_hip[0] + (0.8 + stance_spread) * facing_sign * zoom,
        ground_y,
    )

    back_hand = (
        sockets.back_shoulder[0] - 1.4 * facing_sign * zoom,
        sockets.back_shoulder[1] + 8.8 * zoom + arm_sway,
    )
    front_hand = (
        sockets.front_shoulder[0] + 1.4 * facing_sign * zoom,
        sockets.front_shoulder[1] + 8.8 * zoom + arm_sway,
    )

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _stride_leg(
    hip: Point2D,
    swing: float,
    lift: float,
    facing_sign: float,
    lateral_scale: float,
    vertical_stride: float,
    zoom: float,
) -> tuple[Point2D, Point2D]:
    """Compute knee and foot screen positions during a directional walk stride."""
    knee = (
        hip[0] + (swing * 3.4 * lateral_scale + 1.2 * lift) * facing_sign * zoom,
        hip[1] + (5.2 - lift * 1.8) * zoom,
    )
    foot = (
        hip[0] + swing * 6.0 * lateral_scale * facing_sign * zoom,
        hip[1] + (10.5 - lift * 3.6 + swing * vertical_stride) * zoom,
    )

    return knee, foot


def _tucked_leg(
    hip: Point2D,
    facing_sign: float,
    zoom: float,
    is_back: bool,
) -> tuple[Point2D, Point2D]:
    """Compute knee and foot screen positions for a mid-air jump tuck."""
    direction_x = -1.0 if is_back else 1.0

    knee = (
        hip[0] + direction_x * 3.2 * facing_sign * zoom,
        hip[1] + 3.4 * zoom,
    )
    foot = (
        hip[0] + direction_x * 1.4 * facing_sign * zoom,
        hip[1] + 7.2 * zoom,
    )

    return knee, foot


def _draw_leg(
    screen: pygame.Surface,
    hip: Point2D,
    knee: Point2D,
    foot: Point2D,
    color: Color,
    width: int,
    foot_radius: int,
) -> None:
    """Draw a two-segment articulated bare leg with a rounded foot cap."""
    pygame.draw.line(screen, color, hip, knee, width)
    pygame.draw.line(screen, color, knee, foot, width)
    pygame.draw.circle(screen, color, (int(foot[0]), int(foot[1])), foot_radius)


def _draw_arm(
    screen: pygame.Surface,
    shoulder: Point2D,
    hand: Point2D,
    color: Color,
    width: int,
    hand_radius: int,
) -> None:
    """Draw a bare arm segment with a hand circle at the end."""
    pygame.draw.line(screen, color, shoulder, hand, width)
    pygame.draw.circle(screen, color, (int(hand[0]), int(hand[1])), hand_radius)
