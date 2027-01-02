"""Orchestrates player decals and facing-ordered socket submissions into RenderPipeline."""

import esper
import pygame

from ..core.camera import Camera
from ..core.config import GameplayConfig
from ..domain.catalogs.armors import ARMORS, ArmorSetDef
from ..domain.catalogs.player import (
    BASE_HAIR_MESH,
    BASE_HEAD_MESH,
    BASE_PELVIS_MESH,
    BASE_TORSO_MESH,
)
from ..domain.catalogs.weapons import WEAPONS
from ..domain.meshes import Point2D
from ..ecs.components import BaseBody, EquipmentLoadout, JumpArc, Transform
from .pipeline import RenderPipeline
from .skeleton_parts import (
    FOOT_RADIUS,
    HAND_RADIUS,
    LIMB_THICKNESS,
    draw_arm,
    draw_back_hair,
    draw_eyes,
    draw_landing_dust,
    draw_legs,
    draw_shadow,
)
from .skeleton_pose import (
    CAPE_EXPOSE_SCALE_Y,
    compute_cape_motion,
    compute_pose,
    compute_sword_orientation,
    resolve_player_frame,
    resolve_socket_layers,
)


def resolve_player_sockets(
    camera: Camera,
    transform: Transform,
    gameplay_config: GameplayConfig,
) -> tuple[Point2D, Point2D, Point2D]:
    """Return screen-space `(hip, torso, head)` socket coordinates for a player entity."""
    base_x, ground_y = camera.world_to_screen(transform.x, transform.y, transform.z)
    frame = resolve_player_frame(transform, gameplay_config, camera.zoom, base_x, ground_y)

    return frame.sockets.hip_center, frame.sockets.torso_center, frame.sockets.head_center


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
    _submit_ground_decals(pipeline, camera, transform, gameplay_config)

    base_x, ground_y = camera.world_to_screen(transform.x, transform.y, transform.z)
    frame = resolve_player_frame(transform, gameplay_config, camera.zoom, base_x, ground_y)
    sockets = frame.sockets
    scale = frame.scale
    pose = compute_pose(transform, gameplay_config.animation, frame, ground_y)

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
    main_is_back = (not back_is_left) if frame.facing_away else back_is_left
    if main_is_back:
        main_shoulder, main_hand, main_arm_color = sockets.back_shoulder, pose.back_hand, back_limb_color
        off_shoulder, off_hand, off_arm_color = sockets.front_shoulder, pose.front_hand, front_limb_color
    else:
        main_shoulder, main_hand, main_arm_color = sockets.front_shoulder, pose.front_hand, front_limb_color
        off_shoulder, off_hand, off_arm_color = sockets.back_shoulder, pose.back_hand, back_limb_color

    sword_angle_deg, sword_flip_x = compute_sword_orientation(transform)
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
            frame.airborne,
            jump_arc,
            scale,
        )

    pipeline.submit(
        sort_y=sort_y,
        layer=layers["legs"],
        draw_fn=lambda screen: draw_legs(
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
        draw_fn=lambda screen: draw_arm(
            screen,
            off_shoulder,
            off_hand,
            off_arm_color,
            limb_width,
            hand_radius,
            armor=armor,
            is_left_side=(off_shoulder[0] < sockets.torso_center[0]),
            scale=scale,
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
            if frame.facing_away and cape_expose_back and armor.back_chest_mesh is not None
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
        frame.facing_x,
        frame.facing_y,
        scale,
        frame.facing_away,
        frame.flip_x,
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
        draw_fn=lambda screen: draw_arm(
            screen,
            main_shoulder,
            main_hand,
            main_arm_color,
            limb_width,
            hand_radius,
            armor=armor,
            is_left_side=(main_shoulder[0] < sockets.torso_center[0]),
            scale=scale,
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
    angle_deg, scale_y = compute_cape_motion(transform, airborne, jump_arc)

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
            draw_fn=lambda screen: draw_back_hair(screen, head_center, back_palette, scale),
        )
    elif not hide_eyes:
        pipeline.submit(
            sort_y=sort_y,
            layer=layer,
            draw_fn=lambda screen: draw_eyes(screen, head_center, facing_x, facing_y, scale),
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

        draw_shadow(screen, ground_x, ground_y, transform.z, scale)

        if transform.landing_timer > 0.0 and squash_duration > 0.0:
            draw_landing_dust(
                screen,
                ground_x,
                ground_y,
                transform.landing_timer,
                squash_duration,
                scale,
            )

    pipeline.submit_decal(draw_decal)


def _resolve_armor(loadout: EquipmentLoadout | None) -> ArmorSetDef | None:
    """Return the equipped ArmorSetDef, or None when unarmored."""
    if loadout is None or loadout.armor is None:
        return None

    return ARMORS.get(loadout.armor.item_id)
