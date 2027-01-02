"""Articulated base player skeleton renderer with cached low-poly Mesh2D attachments."""

import math
from dataclasses import dataclass

import esper
import pygame

from ..core.camera import Camera
from ..core.config import AnimationConfig, GameplayConfig
from ..domain.catalogs.armors import ARMORS, ArmorSetDef
from ..domain.catalogs.player import (
    BASE_HAIR_MESH,
    BASE_HEAD_MESH,
    BASE_PELVIS_MESH,
    BASE_TORSO_MESH,
)
from ..domain.catalogs.weapons import WEAPONS
from ..domain.meshes import Color, Point2D
from ..ecs.components import BaseBody, EquipmentLoadout, JumpArc, Transform
from .pipeline import RenderPipeline

# Ground shadow and landing dust colors and sizing
BASE_SHADOW_RADIUS_X = 12.0
BASE_SHADOW_RADIUS_Y = 5.5
SHADOW_HEIGHT_FALLOFF = 120.0
SHADOW_OFFSET_X = 3.0
SHADOW_OFFSET_Y = 1.5
SHADOW_COLOR: Color = (8, 12, 10)
DUST_COLOR: Color = (190, 205, 195)
DUST_MAX_RADIUS = 24.0

# Logical-unit skeleton proportions (multiplied by camera.zoom * player_scale)
HIP_HEIGHT = 12.0
HIP_HALF_WIDTH = 3.2
TORSO_OFFSET_Y = 5.5
HEAD_OFFSET_Y = 13.5
SHOULDER_HALF_WIDTH = 6.2
SHOULDER_OFFSET_Y = 8.5

LIMB_THICKNESS = 2.6
HAND_RADIUS = 1.9
FOOT_RADIUS = 2.1

# Directional facing cues (above horizontal looks away; below looks toward camera)
NORTH_FACING_THRESHOLD = 0.0
SIDE_FACING_THRESHOLD = 0.35
AIRBORNE_Z_THRESHOLD = 0.5
EYE_COLOR: Color = (38, 28, 24)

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
CAPE_VERTICAL_TRAIL_DEADZONE = 0.1
CAPE_FLIP_START_PROGRESS = 0.42
CAPE_FLIP_MAX_PITCH_DEG = 152.0
CAPE_EXPOSE_SCALE_Y = 0.85


@dataclass(frozen=True)
class _PlayerSockets:
    """Screen-space attachment points for body meshes and limbs."""

    hip_center: Point2D
    torso_center: Point2D
    head_center: Point2D

    back_hip: Point2D
    front_hip: Point2D
    back_shoulder: Point2D
    front_shoulder: Point2D


@dataclass(frozen=True)
class _LimbPose:
    """Screen-space joint positions for the player's arms and legs."""

    back_knee: Point2D
    back_foot: Point2D
    front_knee: Point2D
    front_foot: Point2D

    back_hand: Point2D
    front_hand: Point2D


def resolve_player_sockets(
    camera: Camera,
    transform: Transform,
    gameplay_config: GameplayConfig,
) -> tuple[Point2D, Point2D, Point2D]:
    """Return screen-space `(hip, torso, head)` socket coordinates for a player entity."""
    anim = gameplay_config.animation
    scale = camera.zoom * anim.player_scale

    facing_x = math.cos(transform.facing_angle)
    facing_sign = 1.0 if facing_x >= 0.0 else -1.0
    airborne = transform.z > AIRBORNE_Z_THRESHOLD

    squash = _compute_landing_squash(
        transform.landing_timer,
        gameplay_config.leap.landing_squash_duration,
    )
    body_offset_y = _compute_body_offset_y(transform, anim, airborne, squash)

    base_x, ground_y = camera.world_to_screen(transform.x, transform.y, transform.z)
    sockets = _compute_sockets(base_x, ground_y, body_offset_y, facing_sign, scale)

    return sockets.hip_center, sockets.torso_center, sockets.head_center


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

    # Facing away (NW/N): right hand lowest, then sword, then body (distinct ints).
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


def render_base_players(
    pipeline: RenderPipeline,
    camera: Camera,
    gameplay_config: GameplayConfig,
) -> None:
    """Queue ground decals and layer-ordered draw calls for all base players."""
    for entity_id, (transform, body) in esper.get_components(Transform, BaseBody):
        loadout = esper.try_component(entity_id, EquipmentLoadout)
        jump_arc = esper.try_component(entity_id, JumpArc)
        submit_base_player(
            pipeline,
            camera,
            transform,
            body,
            gameplay_config,
            loadout=loadout,
            jump_arc=jump_arc,
        )


def submit_base_player(
    pipeline: RenderPipeline,
    camera: Camera,
    transform: Transform,
    body: BaseBody,
    gameplay_config: GameplayConfig,
    loadout: EquipmentLoadout | None = None,
    jump_arc: JumpArc | None = None,
) -> None:
    """Queue one base player's decals and facing-ordered socket draw commands."""
    _submit_ground_decals(
        pipeline,
        camera,
        transform,
        gameplay_config,
    )

    anim = gameplay_config.animation
    scale = camera.zoom * anim.player_scale

    facing_x = math.cos(transform.facing_angle)
    facing_y = math.sin(transform.facing_angle)
    facing_sign = 1.0 if facing_x >= 0.0 else -1.0
    flip_x = facing_x < 0.0
    facing_away = facing_y < NORTH_FACING_THRESHOLD
    show_back_hair = facing_away
    airborne = transform.z > AIRBORNE_Z_THRESHOLD

    squash = _compute_landing_squash(
        transform.landing_timer,
        gameplay_config.leap.landing_squash_duration,
    )
    body_offset_y = _compute_body_offset_y(transform, anim, airborne, squash)

    base_x, ground_y = camera.world_to_screen(transform.x, transform.y, transform.z)
    sockets = _compute_sockets(base_x, ground_y, body_offset_y, facing_sign, scale)
    pose = _compute_pose(
        transform,
        anim,
        sockets,
        ground_y,
        airborne,
        squash,
        facing_x,
        facing_y,
        facing_sign,
        scale,
    )

    limb_width = max(1, int(LIMB_THICKNESS * scale))
    hand_radius = max(1, int(HAND_RADIUS * scale))
    foot_radius = max(1, int(FOOT_RADIUS * scale))

    # Top-left light rule: limbs on screen-left stay lit; limbs on screen-right are shaded.
    left_limb_color = body.skin["base"]
    right_limb_color = body.skin["shade"]
    back_is_left = sockets.back_hip[0] < sockets.hip_center[0]
    back_limb_color = left_limb_color if back_is_left else right_limb_color
    front_limb_color = right_limb_color if back_is_left else left_limb_color

    # Keep the sword in the character's anatomical right hand in every direction.
    main_is_back = (not back_is_left) if facing_away else back_is_left
    if main_is_back:
        main_shoulder, main_hand, main_arm_color = sockets.back_shoulder, pose.back_hand, back_limb_color
        off_shoulder, off_hand, off_arm_color = sockets.front_shoulder, pose.front_hand, front_limb_color
    else:
        main_shoulder, main_hand, main_arm_color = sockets.front_shoulder, pose.front_hand, front_limb_color
        off_shoulder, off_hand, off_arm_color = sockets.back_shoulder, pose.back_hand, back_limb_color

    sword_angle_deg, sword_flip_x = _compute_sword_orientation(transform)
    armor = _resolve_armor(loadout)
    layers = resolve_socket_layers(transform.facing_angle)
    sort_y = transform.y

    cape_expose_back = False
    if armor is not None and armor.cape_mesh is not None:
        cape_expose_back = _submit_cape_socket(
            pipeline,
            sort_y,
            layers["cape"],
            armor,
            sockets.torso_center,
            transform,
            airborne,
            jump_arc,
            scale,
        )

    pipeline.submit(
        sort_y=sort_y,
        layer=layers["legs"],
        draw_fn=lambda screen: _draw_legs(
            screen,
            sockets,
            pose,
            back_limb_color,
            front_limb_color,
            limb_width,
            foot_radius,
            armor=armor,
            scale=scale,
        ),
    )
    pipeline.submit_mesh(
        sort_y=sort_y,
        mesh=BASE_PELVIS_MESH,
        palette=body.cloth,
        x=sockets.hip_center[0],
        y=sockets.hip_center[1],
        scale=scale,
        layer=layers["pelvis"],
    )
    if armor is not None:
        pipeline.submit_mesh(
            sort_y=sort_y,
            mesh=armor.pelvis_mesh,
            palette=armor.palette,
            x=sockets.hip_center[0],
            y=sockets.hip_center[1],
            scale=scale,
            layer=layers["pelvis"],
        )

    pipeline.submit(
        sort_y=sort_y,
        layer=layers["off_arm"],
        draw_fn=lambda screen: _draw_arm(
            screen,
            off_shoulder,
            off_hand,
            off_arm_color,
            limb_width,
            hand_radius,
            armor=armor,
            is_left_side=(off_shoulder[0] < sockets.torso_center[0]),
        ),
    )
    pipeline.submit_mesh(
        sort_y=sort_y,
        mesh=BASE_TORSO_MESH,
        palette=body.skin,
        x=sockets.torso_center[0],
        y=sockets.torso_center[1],
        scale=scale,
        layer=layers["torso"],
    )
    if armor is not None:
        # Use the emblem-free back chest mesh when a lifted cape exposes the back.
        chest_mesh = (
            armor.back_chest_mesh
            if facing_away and cape_expose_back and armor.back_chest_mesh is not None
            else armor.chest_mesh
        )
        pipeline.submit_mesh(
            sort_y=sort_y,
            mesh=chest_mesh,
            palette=armor.palette,
            x=sockets.torso_center[0],
            y=sockets.torso_center[1],
            scale=scale,
            layer=layers["torso"],
        )

    _submit_head_socket(
        pipeline,
        sort_y,
        layers["head"],
        sockets.head_center,
        body,
        facing_x,
        facing_y,
        scale,
        show_back_hair,
        flip_x,
        armor=armor,
    )
    _submit_weapon_socket(
        pipeline,
        sort_y,
        layers["weapon"],
        loadout,
        main_hand,
        scale,
        sword_angle_deg,
        sword_flip_x,
    )
    pipeline.submit(
        sort_y=sort_y,
        layer=layers["main_arm"],
        draw_fn=lambda screen: _draw_arm(
            screen,
            main_shoulder,
            main_hand,
            main_arm_color,
            limb_width,
            hand_radius,
            armor=armor,
            is_left_side=(main_shoulder[0] < sockets.torso_center[0]),
        ),
    )


def _submit_cape_socket(
    pipeline: RenderPipeline,
    sort_y: float,
    layer: int,
    armor: ArmorSetDef,
    torso_center: Point2D,
    transform: Transform,
    airborne: bool,
    jump_arc: JumpArc | None,
    scale: float,
) -> bool:
    """Queue the cape from its collar pivot and return True if lifted off the back."""
    if armor.cape_mesh is None:
        return False

    anchor_x = torso_center[0] + armor.cape_mesh.pivot[0] * scale
    anchor_y = torso_center[1] + armor.cape_mesh.pivot[1] * scale
    angle_deg, scale_y = _compute_cape_motion(transform, airborne, jump_arc)

    pipeline.submit_rotated_mesh(
        sort_y=sort_y,
        mesh=armor.cape_mesh,
        palette=armor.palette,
        x=anchor_x,
        y=anchor_y,
        scale=scale,
        angle_deg=angle_deg,
        layer=layer,
        scale_y=scale_y,
    )

    return scale_y < CAPE_EXPOSE_SCALE_Y


def _compute_cape_motion(
    transform: Transform,
    airborne: bool,
    jump_arc: JumpArc | None,
) -> tuple[float, float]:
    """Return `(angle_deg, scale_y)` for cape sway, trail, and leap-descent flip."""
    facing_x = math.cos(transform.facing_angle)

    if airborne:
        # Positive rotozoom swings the bottom hem right, so trail opposite facing_x.
        trail_dir = -facing_x if abs(facing_x) >= CAPE_VERTICAL_TRAIL_DEADZONE else -1.0
        trail_deg = trail_dir * (CAPE_TRAIL_ANGLE_DEG + CAPE_AIRBORNE_TRAIL_BONUS_DEG)
        sway_deg = math.sin(transform.run_phase) * (CAPE_WALK_SWAY_DEG * 0.5)
        scale_y = _compute_cape_jump_scale_y(jump_arc)

        # Reverse side tilt after flipping vertically so the hem still trails backward.
        if scale_y < 0.0:
            trail_deg = -trail_deg

        return trail_deg + sway_deg, scale_y

    if transform.is_moving:
        trail_deg = -facing_x * CAPE_TRAIL_ANGLE_DEG
        sway_deg = math.sin(transform.run_phase) * CAPE_WALK_SWAY_DEG

        return trail_deg + sway_deg, 1.0

    return math.sin(transform.bob_phase) * CAPE_IDLE_SWAY_DEG, 1.0


def _compute_cape_jump_scale_y(jump_arc: JumpArc | None) -> float:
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


def _resolve_armor(loadout: EquipmentLoadout | None) -> ArmorSetDef | None:
    """Return the equipped ArmorSetDef, or None when unarmored."""
    if loadout is None or loadout.armor is None:
        return None

    return ARMORS.get(loadout.armor.item_id)


def _submit_weapon_socket(
    pipeline: RenderPipeline,
    sort_y: float,
    layer: int,
    loadout: EquipmentLoadout | None,
    hand_pos: Point2D,
    scale: float,
    angle_deg: float,
    flip_x: bool,
) -> None:
    """Queue the equipped sword mesh at the right-hand socket."""
    if loadout is None or loadout.weapon is None:
        return

    weapon = WEAPONS.get(loadout.weapon.item_id)
    if weapon is None:
        return

    # Disable flip relighting so mirrored swords keep their authored bevel and fuller tones.
    pipeline.submit_rotated_mesh(
        sort_y=sort_y,
        mesh=weapon.mesh,
        palette=weapon.palette,
        x=hand_pos[0],
        y=hand_pos[1],
        scale=scale,
        angle_deg=angle_deg,
        layer=layer,
        flip_x=flip_x,
        relight=False,
    )


def _compute_sword_orientation(transform: Transform) -> tuple[float, bool]:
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
    if blade_dx < blade_dy:
        angle_deg = math.degrees(math.atan2(blade_dy, -blade_dx)) - walk_sway

        return angle_deg, True

    # Negative angle because pygame.transform.rotozoom rotates counter-clockwise.
    angle_deg = -math.degrees(math.atan2(blade_dy, blade_dx)) + walk_sway

    return angle_deg, False


def _draw_legs(
    screen: pygame.Surface,
    sockets: _PlayerSockets,
    pose: _LimbPose,
    off_color: Color,
    main_color: Color,
    limb_width: int,
    foot_radius: int,
    armor: ArmorSetDef | None = None,
    scale: float = 1.0,
) -> None:
    """Draw both legs in back-to-front order with optional greaves and boots."""
    back_is_left = sockets.back_hip[0] < sockets.hip_center[0]
    _draw_leg(
        screen,
        sockets.back_hip,
        pose.back_knee,
        pose.back_foot,
        off_color,
        limb_width,
        foot_radius,
        armor=armor,
        is_left_side=back_is_left,
        scale=scale,
    )
    _draw_leg(
        screen,
        sockets.front_hip,
        pose.front_knee,
        pose.front_foot,
        main_color,
        limb_width,
        foot_radius,
        armor=armor,
        is_left_side=not back_is_left,
        scale=scale,
    )


def _submit_head_socket(
    pipeline: RenderPipeline,
    sort_y: float,
    layer: int,
    head_center: Point2D,
    body: BaseBody,
    facing_x: float,
    facing_y: float,
    scale: float,
    show_back_hair: bool,
    flip_x: bool,
    armor: ArmorSetDef | None = None,
) -> None:
    """Queue head mesh, hair/back-of-helm, eyes, and optional helmet at one layer."""
    pipeline.submit_mesh(
        sort_y=sort_y,
        mesh=BASE_HEAD_MESH,
        palette=body.skin,
        x=head_center[0],
        y=head_center[1],
        scale=scale,
        layer=layer,
    )

    hide_hair = armor is not None and armor.hides_hair
    hide_eyes = armor is not None and armor.hides_eyes

    if show_back_hair:
        back_palette = armor.palette if hide_hair and armor is not None else body.hair
        pipeline.submit(
            sort_y=sort_y,
            layer=layer,
            draw_fn=lambda screen: _draw_back_hair(screen, head_center, back_palette, scale),
        )
    elif not hide_eyes:
        pipeline.submit(
            sort_y=sort_y,
            layer=layer,
            draw_fn=lambda screen: _draw_eyes(screen, head_center, facing_x, facing_y, scale),
        )

    if not hide_hair:
        pipeline.submit_mesh(
            sort_y=sort_y,
            mesh=BASE_HAIR_MESH,
            palette=body.hair,
            x=head_center[0],
            y=head_center[1],
            scale=scale,
            layer=layer,
            flip_x=flip_x,
        )

    if armor is not None:
        # Use the visor-free back-of-helm mesh when the player is facing away.
        helm_mesh = (
            armor.back_head_mesh
            if show_back_hair and armor.back_head_mesh is not None
            else armor.head_mesh
        )

        pipeline.submit_mesh(
            sort_y=sort_y,
            mesh=helm_mesh,
            palette=armor.palette,
            x=head_center[0],
            y=head_center[1],
            scale=scale,
            layer=layer,
        )


def _submit_ground_decals(
    pipeline: RenderPipeline,
    camera: Camera,
    transform: Transform,
    gameplay_config: GameplayConfig,
) -> None:
    """Queue the player's ground shadow and any active landing dust ring."""
    squash_duration = gameplay_config.leap.landing_squash_duration
    scale = camera.zoom * gameplay_config.animation.player_scale

    def draw_decal(screen: pygame.Surface) -> None:
        """Draw the player's ground shadow and any active landing dust ring."""
        ground_x, ground_y = camera.world_to_screen(transform.x, transform.y, 0.0)

        _draw_shadow(screen, ground_x, ground_y, transform.z, scale)

        if transform.landing_timer > 0.0 and squash_duration > 0.0:
            _draw_landing_dust(
                screen,
                ground_x,
                ground_y,
                transform.landing_timer,
                squash_duration,
                scale,
            )

    pipeline.submit_decal(draw_decal)


def _draw_shadow(
    screen: pygame.Surface,
    ground_x: float,
    ground_y: float,
    elevation_z: float,
    scale: float,
) -> None:
    """Draw a shadow ellipse under the player that shrinks while airborne."""
    height_ratio = min(0.55, elevation_z / SHADOW_HEIGHT_FALLOFF)
    shadow_scale = 1.0 - height_ratio
    alpha = int(115 * (1.0 - height_ratio * 0.85))

    radius_x = max(2, int(BASE_SHADOW_RADIUS_X * scale * shadow_scale))
    radius_y = max(1, int(BASE_SHADOW_RADIUS_Y * scale * shadow_scale))

    # Push the contact shadow down-right, away from the top-left light source.
    offset_x = SHADOW_OFFSET_X * scale
    offset_y = SHADOW_OFFSET_Y * scale

    surface = pygame.Surface((radius_x * 2, radius_y * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(surface, (*SHADOW_COLOR, alpha), surface.get_rect())

    screen.blit(surface, (ground_x - radius_x + offset_x, ground_y - radius_y + offset_y))


def _draw_landing_dust(
    screen: pygame.Surface,
    ground_x: float,
    ground_y: float,
    landing_timer: float,
    squash_duration: float,
    scale: float,
) -> None:
    """Draw an expanding dust ring right after landing from a leap."""
    progress = 1.0 - min(1.0, landing_timer / squash_duration)
    radius_x = max(4, int((BASE_SHADOW_RADIUS_X + DUST_MAX_RADIUS * progress) * scale))
    radius_y = max(2, int((BASE_SHADOW_RADIUS_Y + DUST_MAX_RADIUS * 0.45 * progress) * scale))

    alpha = int(140 * (1.0 - progress))
    stroke = max(1, int(2.0 * scale * (1.0 - progress * 0.5)))

    surface = pygame.Surface((radius_x * 2 + 4, radius_y * 2 + 4), pygame.SRCALPHA)
    rect = surface.get_rect().inflate(-4, -4)
    pygame.draw.ellipse(surface, (*DUST_COLOR, alpha), rect, stroke)

    screen.blit(surface, (ground_x - radius_x - 2, ground_y - radius_y - 2))


def _draw_eyes(
    screen: pygame.Surface,
    head_center: Point2D,
    facing_x: float,
    facing_y: float,
    scale: float,
) -> None:
    """Draw two small eye dots shifted toward the player's facing direction."""
    shift_x = facing_x * 1.9 * scale
    shift_y = facing_y * 0.7 * scale
    eye_spacing = 1.6 * scale
    eye_y = head_center[1] - 4.2 * scale + shift_y
    eye_radius = max(1, int(0.85 * scale))

    left_eye = (int(head_center[0] + shift_x - eye_spacing), int(eye_y))
    right_eye = (int(head_center[0] + shift_x + eye_spacing), int(eye_y))

    pygame.draw.circle(screen, EYE_COLOR, left_eye, eye_radius)
    pygame.draw.circle(screen, EYE_COLOR, right_eye, eye_radius)


def _draw_back_hair(
    screen: pygame.Surface,
    head_center: Point2D,
    hair_palette: dict[str, Color],
    scale: float,
) -> None:
    """Draw shaded back-of-head hair following the top-left light when walking away."""
    center_x = head_center[0]
    half_width = 5.0 * scale
    top_y = head_center[1] - 8.2 * scale
    nape_y = head_center[1] - 1.2 * scale

    left_half = [
        (center_x - half_width, top_y),
        (center_x, top_y),
        (center_x, nape_y),
        (center_x - half_width * 0.78, nape_y),
    ]
    right_half = [
        (center_x, top_y),
        (center_x + half_width, top_y),
        (center_x + half_width * 0.78, nape_y),
        (center_x, nape_y),
    ]

    pygame.draw.polygon(screen, hair_palette["base"], left_half)
    pygame.draw.polygon(screen, hair_palette["shade"], right_half)


def _compute_landing_squash(landing_timer: float, squash_duration: float) -> float:
    """Return the downward body squash offset right after landing."""
    if landing_timer <= 0.0 or squash_duration <= 0.0:
        return 0.0

    return (landing_timer / squash_duration) * 3.5


def _compute_body_offset_y(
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


def _compute_sockets(
    base_x: float,
    ground_y: float,
    body_offset_y: float,
    facing_sign: float,
    scale: float,
) -> _PlayerSockets:
    """Calculate screen positions for pelvis, torso, head, and limb joints."""
    hip_center = (base_x, ground_y - (HIP_HEIGHT - body_offset_y) * scale)
    torso_center = (base_x, hip_center[1] - TORSO_OFFSET_Y * scale)
    head_center = (base_x, torso_center[1] - HEAD_OFFSET_Y * scale)

    hip_span = HIP_HALF_WIDTH * facing_sign * scale
    shoulder_span = SHOULDER_HALF_WIDTH * facing_sign * scale
    shoulder_y = torso_center[1] - SHOULDER_OFFSET_Y * scale

    return _PlayerSockets(
        hip_center=hip_center,
        torso_center=torso_center,
        head_center=head_center,
        back_hip=(hip_center[0] - hip_span, hip_center[1] + 1.5 * scale),
        front_hip=(hip_center[0] + hip_span, hip_center[1] + 1.5 * scale),
        back_shoulder=(torso_center[0] - shoulder_span, shoulder_y),
        front_shoulder=(torso_center[0] + shoulder_span, shoulder_y),
    )


def _compute_pose(
    transform: Transform,
    anim: AnimationConfig,
    sockets: _PlayerSockets,
    ground_y: float,
    airborne: bool,
    squash: float,
    facing_x: float,
    facing_y: float,
    facing_sign: float,
    scale: float,
) -> _LimbPose:
    """Choose airborne tuck, walking stride, or relaxed idle limb positions."""
    if airborne:
        return _airborne_pose(sockets, facing_sign, scale)

    if transform.is_moving:
        return _walk_pose(
            sockets,
            anim,
            transform.run_phase,
            facing_x,
            facing_y,
            facing_sign,
            scale,
        )

    return _idle_pose(sockets, ground_y, transform.bob_phase, squash, facing_sign, scale)


def _airborne_pose(sockets: _PlayerSockets, facing_sign: float, scale: float) -> _LimbPose:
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

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _walk_pose(
    sockets: _PlayerSockets,
    anim: AnimationConfig,
    run_phase: float,
    facing_x: float,
    facing_y: float,
    facing_sign: float,
    scale: float,
) -> _LimbPose:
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

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


def _idle_pose(
    sockets: _PlayerSockets,
    ground_y: float,
    bob_phase: float,
    squash: float,
    facing_sign: float,
    scale: float,
) -> _LimbPose:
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

    return _LimbPose(back_knee, back_foot, front_knee, front_foot, back_hand, front_hand)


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


def _draw_leg(
    screen: pygame.Surface,
    hip: Point2D,
    knee: Point2D,
    foot: Point2D,
    color: Color,
    width: int,
    foot_radius: int,
    armor: ArmorSetDef | None = None,
    is_left_side: bool = True,
    scale: float = 1.0,
) -> None:
    """Draw a two-segment leg with optional trousers, shin greaves, knee cop, and boot."""
    if armor is None:
        pygame.draw.line(screen, color, hip, knee, width)
        pygame.draw.line(screen, color, knee, foot, width)
        pygame.draw.circle(screen, color, (int(foot[0]), int(foot[1])), foot_radius)

        return

    thigh_color = armor.palette["cloth"] if not armor.has_greaves else (
        armor.palette["base"] if is_left_side else armor.palette["shade"]
    )
    shin_color = (
        (armor.palette["light"] if is_left_side else armor.palette["shade"])
        if armor.has_greaves
        else armor.palette["trim"]
    )
    boot_color = armor.palette["trim"] if not armor.has_greaves else armor.palette["shade"]
    outline = armor.palette["outline"]
    armored_width = width + max(1, int(scale * 0.8))

    pygame.draw.line(screen, outline, hip, knee, armored_width + 2)
    pygame.draw.line(screen, thigh_color, hip, knee, armored_width)
    pygame.draw.line(screen, outline, knee, foot, armored_width + 2)
    pygame.draw.line(screen, shin_color, knee, foot, armored_width)

    if armor.has_greaves:
        knee_radius = max(2, int(2.1 * scale))
        pygame.draw.circle(screen, outline, (int(knee[0]), int(knee[1])), knee_radius + 1)
        pygame.draw.circle(screen, armor.palette["trim"], (int(knee[0]), int(knee[1])), knee_radius)

    if armor.has_boots:
        pygame.draw.circle(screen, outline, (int(foot[0]), int(foot[1])), foot_radius + 1)
        pygame.draw.circle(screen, boot_color, (int(foot[0]), int(foot[1])), foot_radius)


def _draw_arm(
    screen: pygame.Surface,
    shoulder: Point2D,
    hand: Point2D,
    color: Color,
    width: int,
    hand_radius: int,
    armor: ArmorSetDef | None = None,
    is_left_side: bool = True,
) -> None:
    """Draw an arm segment with optional armored sleeve and gauntlets."""
    if armor is None:
        pygame.draw.line(screen, color, shoulder, hand, width)
        pygame.draw.circle(screen, color, (int(hand[0]), int(hand[1])), hand_radius)

        return

    sleeve_color = (
        (armor.palette["light"] if is_left_side else armor.palette["shade"])
        if armor.has_gauntlets
        else armor.palette["cloth"]
    )
    hand_color = armor.palette["trim"] if armor.has_gauntlets else color
    outline = armor.palette["outline"]
    armored_width = width + 1

    pygame.draw.line(screen, outline, shoulder, hand, armored_width + 2)
    pygame.draw.line(screen, sleeve_color, shoulder, hand, armored_width)
    pygame.draw.circle(screen, outline, (int(hand[0]), int(hand[1])), hand_radius + 1)
    pygame.draw.circle(screen, hand_color, (int(hand[0]), int(hand[1])), hand_radius)
