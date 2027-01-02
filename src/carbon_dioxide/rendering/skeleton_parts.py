"""Low-level pygame draw primitives for player limbs, face details, and ground decals."""

import pygame

from ..domain.catalogs.armors import ArmorSetDef
from ..domain.meshes import Color, Palette, Point2D
from .skeleton_pose import LimbPose, PlayerSockets

# Ground shadow and landing dust colors and sizing
BASE_SHADOW_RADIUS_X = 12.0
BASE_SHADOW_RADIUS_Y = 5.5
SHADOW_HEIGHT_FALLOFF = 120.0
SHADOW_OFFSET_X = 3.0
SHADOW_OFFSET_Y = 1.5
SHADOW_COLOR: Color = (8, 12, 10)
DUST_COLOR: Color = (190, 205, 195)
DUST_MAX_RADIUS = 24.0

# Limb proportions and eye color
LIMB_THICKNESS = 2.6
HAND_RADIUS = 1.9
FOOT_RADIUS = 2.1
EYE_COLOR: Color = (38, 28, 24)


def draw_shadow(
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


def draw_landing_dust(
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


def draw_legs(
    screen: pygame.Surface,
    sockets: PlayerSockets,
    pose: LimbPose,
    off_color: Color,
    main_color: Color,
    limb_width: int,
    foot_radius: int,
    armor: ArmorSetDef | None = None,
    scale: float = 1.0,
) -> None:
    """Draw both legs in back-to-front order with optional greaves and boots."""
    back_is_left = sockets.back_hip[0] < sockets.hip_center[0]
    draw_leg(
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
    draw_leg(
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


def _armored_stroke_widths(base_width: int, scale: float) -> tuple[int, int]:
    """Return `(fill_width, outline_width)` scaled consistently for armored limbs."""
    armored_width = base_width + max(1, int(scale * 0.8))
    outline_width = armored_width + max(2, int(round(1.6 * scale)))

    return armored_width, outline_width


def draw_leg(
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

    if not armor.has_greaves:
        thigh_color = armor.palette["cloth"]
        shin_color = armor.palette["trim"]
        boot_color = armor.palette["trim"]
    else:
        thigh_color = armor.palette["base"] if is_left_side else armor.palette["shade"]
        shin_color = armor.palette["light"] if is_left_side else armor.palette["shade"]
        boot_color = armor.palette["shade"]

    outline = armor.palette["outline"]
    armored_width, outline_width = _armored_stroke_widths(width, scale)

    pygame.draw.line(screen, outline, hip, knee, outline_width)
    pygame.draw.line(screen, thigh_color, hip, knee, armored_width)
    pygame.draw.line(screen, outline, knee, foot, outline_width)
    pygame.draw.line(screen, shin_color, knee, foot, armored_width)

    if armor.has_greaves:
        knee_radius = max(2, int(2.1 * scale))
        pygame.draw.circle(screen, outline, (int(knee[0]), int(knee[1])), knee_radius + 1)
        pygame.draw.circle(screen, armor.palette["trim"], (int(knee[0]), int(knee[1])), knee_radius)

    if armor.has_boots:
        pygame.draw.circle(screen, outline, (int(foot[0]), int(foot[1])), foot_radius + 1)
        pygame.draw.circle(screen, boot_color, (int(foot[0]), int(foot[1])), foot_radius)


def draw_arm(
    screen: pygame.Surface,
    shoulder: Point2D,
    hand: Point2D,
    color: Color,
    width: int,
    hand_radius: int,
    armor: ArmorSetDef | None = None,
    is_left_side: bool = True,
    scale: float = 1.0,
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
    armored_width, outline_width = _armored_stroke_widths(width, scale)

    pygame.draw.line(screen, outline, shoulder, hand, outline_width)
    pygame.draw.line(screen, sleeve_color, shoulder, hand, armored_width)
    pygame.draw.circle(screen, outline, (int(hand[0]), int(hand[1])), hand_radius + 1)
    pygame.draw.circle(screen, hand_color, (int(hand[0]), int(hand[1])), hand_radius)


def draw_eyes(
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


def draw_back_hair(
    screen: pygame.Surface,
    head_center: Point2D,
    hair_palette: Palette,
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
