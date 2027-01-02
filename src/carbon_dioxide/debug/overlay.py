"""Interactive debug overlay with hitboxes, vectors, sockets, telemetry, and side pane."""

from collections.abc import Callable
from dataclasses import dataclass

import esper
import pygame

from ..core.camera import Camera
from ..core.config import GameplayConfig
from ..domain.catalogs.armors import ARMOR_ORDER, ARMORS
from ..domain.catalogs.weapons import WEAPON_ORDER, WEAPONS
from ..domain.meshes import Color, Point2D
from ..ecs.components import BaseBody, Collider, EquipmentLoadout, EquippedItem, JumpArc, Transform
from ..rendering.skeleton_renderer import resolve_player_sockets
from .state import DebugState

# Overlay colors
HITBOX_COLOR: Color = (235, 55, 55)
TARGET_LINE_COLOR: Color = (95, 220, 145)
LEAP_START_COLOR: Color = (240, 200, 90)
LEAP_END_COLOR: Color = (90, 195, 255)

HIP_SOCKET_COLOR: Color = (255, 210, 75)
TORSO_SOCKET_COLOR: Color = (75, 225, 255)
HEAD_SOCKET_COLOR: Color = (255, 110, 210)

# Panel styling
PANEL_BG_RGBA: tuple[int, int, int, int] = (18, 24, 22, 215)
PANEL_BORDER_COLOR: Color = (58, 76, 68)
SUBPANEL_BG_COLOR: Color = (28, 36, 33)
ARROW_BG_COLOR: Color = (48, 62, 56)
BUTTON_ON_COLOR: Color = (46, 118, 86)
BUTTON_OFF_COLOR: Color = (62, 54, 54)
BUTTON_BORDER_COLOR: Color = (96, 116, 106)
TEXT_PRIMARY: Color = (228, 236, 232)
TEXT_MUTED: Color = (148, 166, 158)
STATUS_ON_COLOR: Color = (135, 240, 175)
STATUS_OFF_COLOR: Color = (225, 125, 125)

# Panel layout metrics (logical pixels)
PANEL_PADDING = 14
TELEMETRY_MARGIN = 12
BUTTON_HEIGHT = 34
BUTTON_GAP = 8
CROSSHAIR_RADIUS = 5
MIN_TARGET_DRAW_DISTANCE = 1.0


@dataclass
class _DebugFonts:
    """Cached system fonts so the debug overlay never reloads fonts per frame."""

    title: pygame.font.Font
    body: pygame.font.Font
    small: pygame.font.Font


_CACHED_FONTS: _DebugFonts | None = None


def _get_fonts() -> _DebugFonts:
    """Return cached monospace debug fonts, creating them on first use."""
    global _CACHED_FONTS

    if _CACHED_FONTS is None:
        _CACHED_FONTS = _DebugFonts(
            title=pygame.font.SysFont("monospace", 15, bold=True),
            body=pygame.font.SysFont("monospace", 13),
            small=pygame.font.SysFont("monospace", 12),
        )

    return _CACHED_FONTS


def render_debug_overlay(
    screen: pygame.Surface,
    clock: pygame.Clock,
    camera: Camera,
    debug_state: DebugState,
    gameplay_config: GameplayConfig | None = None,
) -> None:
    """Draw all enabled debug layers, telemetry, and the clickable right-hand pane."""
    debug_state.clear_click_targets()
    if not debug_state.enabled:
        return

    fonts = _get_fonts()

    if debug_state.show_hitboxes:
        _draw_hitboxes(screen, camera)

    if debug_state.show_targets:
        _draw_targets_and_leaps(screen, camera)

    if debug_state.show_sockets and gameplay_config is not None:
        _draw_sockets(screen, camera, gameplay_config)

    if debug_state.show_telemetry:
        _draw_telemetry(screen, clock, camera, debug_state, fonts)

    _draw_debug_pane(screen, debug_state, fonts)


def _draw_hitboxes(screen: pygame.Surface, camera: Camera) -> None:
    """Draw red 2:1 isometric ground ellipses matching each entity's Collider radius."""
    for _entity_id, (transform, collider) in esper.get_components(Transform, Collider):
        center_x, center_y = camera.world_to_screen(transform.x, transform.y, 0.0)
        radius_x = max(2, int(collider.radius * camera.zoom))
        radius_y = max(1, int(collider.radius * 0.5 * camera.zoom))

        rect = pygame.Rect(
            int(center_x - radius_x),
            int(center_y - radius_y),
            radius_x * 2,
            radius_y * 2,
        )
        stroke = 2 if collider.solid else 1
        pygame.draw.ellipse(screen, HITBOX_COLOR, rect, stroke)


def _draw_targets_and_leaps(screen: pygame.Surface, camera: Camera) -> None:
    """Draw walk target lines/reticles and start/landing markers for active leaps."""
    for entity_id, transform in esper.get_component(Transform):
        arc = esper.try_component(entity_id, JumpArc)
        ground_pos = camera.world_to_screen(transform.x, transform.y, 0.0)
        target_pos = camera.world_to_screen(transform.target_x, transform.target_y, 0.0)

        distance = (
            abs(transform.target_x - transform.x)
            + abs(transform.target_y - transform.y)
        )
        if distance > MIN_TARGET_DRAW_DISTANCE or arc is not None:
            pygame.draw.line(screen, TARGET_LINE_COLOR, ground_pos, target_pos, 1)
            _draw_reticle(screen, target_pos, TARGET_LINE_COLOR, 6)

        if arc is not None:
            start_pos = camera.world_to_screen(arc.start_x, arc.start_y, 0.0)
            end_pos = camera.world_to_screen(arc.end_x, arc.end_y, 0.0)
            pygame.draw.line(screen, LEAP_END_COLOR, start_pos, end_pos, 1)
            _draw_reticle(screen, start_pos, LEAP_START_COLOR, 5)
            _draw_reticle(screen, end_pos, LEAP_END_COLOR, 8)


def _draw_reticle(
    screen: pygame.Surface,
    pos: Point2D,
    color: Color,
    radius: int,
) -> None:
    """Draw a small circle and crosshair marker at a screen coordinate."""
    center = (int(pos[0]), int(pos[1]))
    pygame.draw.circle(screen, color, center, radius, 1)
    pygame.draw.line(
        screen,
        color,
        (center[0] - radius - 2, center[1]),
        (center[0] + radius + 2, center[1]),
        1,
    )
    pygame.draw.line(
        screen,
        color,
        (center[0], center[1] - radius - 2),
        (center[0], center[1] + radius + 2),
        1,
    )


def _draw_sockets(
    screen: pygame.Surface,
    camera: Camera,
    gameplay_config: GameplayConfig,
) -> None:
    """Draw color-coded crosshairs at each player's hip, torso, and head sockets."""
    for _entity_id, (transform, _body) in esper.get_components(Transform, BaseBody):
        hip_pos, torso_pos, head_pos = resolve_player_sockets(
            camera,
            transform,
            gameplay_config,
        )

        _draw_socket_crosshair(screen, hip_pos, HIP_SOCKET_COLOR)
        _draw_socket_crosshair(screen, torso_pos, TORSO_SOCKET_COLOR)
        _draw_socket_crosshair(screen, head_pos, HEAD_SOCKET_COLOR)


def _draw_socket_crosshair(
    screen: pygame.Surface,
    pos: Point2D,
    color: Color,
) -> None:
    """Draw a crisp small crosshair marking one skeleton attachment socket."""
    x = int(pos[0])
    y = int(pos[1])

    pygame.draw.line(
        screen,
        color,
        (x - CROSSHAIR_RADIUS, y),
        (x + CROSSHAIR_RADIUS, y),
        1,
    )
    pygame.draw.line(
        screen,
        color,
        (x, y - CROSSHAIR_RADIUS),
        (x, y + CROSSHAIR_RADIUS),
        1,
    )
    pygame.draw.circle(screen, color, (x, y), 2, 1)


def _draw_telemetry(
    screen: pygame.Surface,
    clock: pygame.Clock,
    camera: Camera,
    debug_state: DebugState,
    fonts: _DebugFonts,
) -> None:
    """Draw the compact top-left telemetry badge with FPS, ticks, entities, and pose."""
    entity_count = sum(1 for _ in esper.get_entities())
    player_pos = "n/a"

    for _entity_id, (transform, _body) in esper.get_components(Transform, BaseBody):
        player_pos = f"({transform.x:.1f}, {transform.y:.1f}, {transform.z:.1f})"
        break

    lines = [
        f"Render FPS : {clock.get_fps():5.1f}",
        f"Sim Tick   : {debug_state.sim_hz} Hz ({debug_state.sim_steps_last_frame}/frame)",
        f"Entities   : {entity_count}",
        f"Player     : {player_pos}",
        f"Zoom       : {camera.zoom:.2f}x",
    ]

    rendered = [fonts.body.render(line, True, TEXT_PRIMARY) for line in lines]
    max_width = max(surf.get_width() for surf in rendered)
    line_height = rendered[0].get_height() + 4
    badge_width = max_width + PANEL_PADDING * 2
    badge_height = len(rendered) * line_height + PANEL_PADDING * 2 - 4

    badge = pygame.Surface((badge_width, badge_height), pygame.SRCALPHA)
    badge.fill(PANEL_BG_RGBA)
    pygame.draw.rect(badge, PANEL_BORDER_COLOR, badge.get_rect(), 1)

    y = PANEL_PADDING
    for surf in rendered:
        badge.blit(surf, (PANEL_PADDING, y))
        y += line_height

    screen.blit(badge, (TELEMETRY_MARGIN, TELEMETRY_MARGIN))


def _draw_debug_pane(
    screen: pygame.Surface,
    debug_state: DebugState,
    fonts: _DebugFonts,
) -> None:
    """Draw the right-hand debug dock and register clickable toggle button rects."""
    screen_width, screen_height = screen.get_size()
    pane_width = max(180, min(debug_state.pane_width, screen_width // 2))
    pane_rect = pygame.Rect(screen_width - pane_width, 0, pane_width, screen_height)

    pane_surface = pygame.Surface((pane_rect.width, pane_rect.height), pygame.SRCALPHA)
    pane_surface.fill(PANEL_BG_RGBA)
    pygame.draw.line(pane_surface, PANEL_BORDER_COLOR, (0, 0), (0, pane_rect.height), 1)
    screen.blit(pane_surface, pane_rect.topleft)

    cursor_y = PANEL_PADDING
    header = fonts.title.render("DEBUG PANE  [F3]", True, TEXT_PRIMARY)
    screen.blit(header, (pane_rect.x + PANEL_PADDING, cursor_y))
    cursor_y += header.get_height() + 4

    hint = fonts.small.render("F5: Reload TOML config", True, TEXT_MUTED)
    screen.blit(hint, (pane_rect.x + PANEL_PADDING, cursor_y))
    cursor_y += hint.get_height() + PANEL_PADDING

    toggles: list[tuple[str, bool, Callable[[], None]]] = [
        ("Hitboxes (Red)", debug_state.show_hitboxes, lambda: _toggle_hitboxes(debug_state)),
        ("Move / Leap Vectors", debug_state.show_targets, lambda: _toggle_targets(debug_state)),
        ("Skeleton Sockets", debug_state.show_sockets, lambda: _toggle_sockets(debug_state)),
        ("FPS & Tick Rate", debug_state.show_telemetry, lambda: _toggle_telemetry(debug_state)),
    ]

    button_width = pane_rect.width - PANEL_PADDING * 2
    for label, is_on, callback in toggles:
        button_rect = pygame.Rect(
            pane_rect.x + PANEL_PADDING,
            cursor_y,
            button_width,
            BUTTON_HEIGHT,
        )
        _draw_toggle_button(screen, button_rect, label, is_on, fonts.body)
        debug_state.register_click_target(button_rect, callback)
        cursor_y += BUTTON_HEIGHT + BUTTON_GAP

    # Socket color legend for quick visual reading.
    cursor_y += 10
    legend_title = fonts.small.render("Socket Colors:", True, TEXT_MUTED)
    screen.blit(legend_title, (pane_rect.x + PANEL_PADDING, cursor_y))
    cursor_y += legend_title.get_height() + 6

    for label, color in (
        ("Hip", HIP_SOCKET_COLOR),
        ("Torso", TORSO_SOCKET_COLOR),
        ("Head", HEAD_SOCKET_COLOR),
    ):
        swatch_rect = pygame.Rect(pane_rect.x + PANEL_PADDING, cursor_y + 3, 10, 10)
        pygame.draw.rect(screen, color, swatch_rect)
        text = fonts.small.render(label, True, TEXT_PRIMARY)
        screen.blit(text, (swatch_rect.right + 8, cursor_y))
        cursor_y += text.get_height() + 4

    # Weapon and armor tier cycling controls at the bottom of the pane.
    _draw_equipment_controls(screen, pane_rect, debug_state, fonts)

    # Register pane background last so empty clicks inside the dock don't walk the player.
    debug_state.register_click_target(pane_rect, lambda: None)


def _draw_toggle_button(
    screen: pygame.Surface,
    rect: pygame.Rect,
    label: str,
    is_on: bool,
    font: pygame.font.Font,
) -> None:
    """Draw one labeled `[ON]` / `[OFF]` toggle button inside the debug pane."""
    bg_color = BUTTON_ON_COLOR if is_on else BUTTON_OFF_COLOR
    status_text = "[ON]" if is_on else "[OFF]"
    status_color = STATUS_ON_COLOR if is_on else STATUS_OFF_COLOR

    pygame.draw.rect(screen, bg_color, rect, border_radius=4)
    pygame.draw.rect(screen, BUTTON_BORDER_COLOR, rect, 1, border_radius=4)

    label_surf = font.render(label, True, TEXT_PRIMARY)
    status_surf = font.render(status_text, True, status_color)

    text_y = rect.y + (rect.height - label_surf.get_height()) // 2
    screen.blit(label_surf, (rect.x + 10, text_y))
    screen.blit(status_surf, (rect.right - status_surf.get_width() - 10, text_y))


def _draw_equipment_controls(
    screen: pygame.Surface,
    pane_rect: pygame.Rect,
    debug_state: DebugState,
    fonts: _DebugFonts,
) -> None:
    """Render clickable `<` / `>` cycling rows for Sword and Armor tiers."""
    loadout = _get_player_loadout()
    if loadout is None:
        return

    box_height = 104
    box_rect = pygame.Rect(
        pane_rect.x + PANEL_PADDING,
        pane_rect.bottom - box_height - PANEL_PADDING,
        pane_rect.width - PANEL_PADDING * 2,
        box_height,
    )
    pygame.draw.rect(screen, SUBPANEL_BG_COLOR, box_rect, border_radius=4)
    pygame.draw.rect(screen, PANEL_BORDER_COLOR, box_rect, 1, border_radius=4)

    title = fonts.small.render("EQUIPMENT TEST", True, TEXT_MUTED)
    screen.blit(title, (box_rect.x + 10, box_rect.y + 8))

    sword_value = "None"
    if loadout.weapon is not None and loadout.weapon.item_id in WEAPONS:
        sword_value = WEAPONS[loadout.weapon.item_id].name

    armor_value = "None"
    if loadout.armor is not None and loadout.armor.item_id in ARMORS:
        armor_value = ARMORS[loadout.armor.item_id].name

    row_y = box_rect.y + 30
    _draw_cycler_row(
        screen,
        debug_state,
        box_rect.x + 8,
        row_y,
        box_rect.width - 16,
        "Sword",
        sword_value,
        fonts.body,
        on_prev=lambda: _set_weapon(loadout, _next_item_id(loadout.weapon, WEAPON_ORDER, -1)),
        on_next=lambda: _set_weapon(loadout, _next_item_id(loadout.weapon, WEAPON_ORDER, 1)),
    )

    _draw_cycler_row(
        screen,
        debug_state,
        box_rect.x + 8,
        row_y + 34,
        box_rect.width - 16,
        "Armor",
        armor_value,
        fonts.body,
        on_prev=lambda: _set_armor(loadout, _next_item_id(loadout.armor, ARMOR_ORDER, -1)),
        on_next=lambda: _set_armor(loadout, _next_item_id(loadout.armor, ARMOR_ORDER, 1)),
    )


def _draw_cycler_row(
    screen: pygame.Surface,
    debug_state: DebugState,
    x: int,
    y: int,
    width: int,
    label: str,
    value: str,
    font: pygame.font.Font,
    on_prev: Callable[[], None],
    on_next: Callable[[], None],
) -> None:
    """Draw one labeled `<  value  >` selector row and register arrow click targets."""
    row_height = 26
    arrow_w = 24
    prev_rect = pygame.Rect(x, y, arrow_w, row_height)
    next_rect = pygame.Rect(x + width - arrow_w, y, arrow_w, row_height)

    for rect, text in ((prev_rect, "<"), (next_rect, ">")):
        pygame.draw.rect(screen, ARROW_BG_COLOR, rect, border_radius=3)
        pygame.draw.rect(screen, BUTTON_BORDER_COLOR, rect, 1, border_radius=3)
        arrow_surf = font.render(text, True, TEXT_PRIMARY)
        screen.blit(
            arrow_surf,
            (
                rect.centerx - arrow_surf.get_width() // 2,
                rect.centery - arrow_surf.get_height() // 2,
            ),
        )

    debug_state.register_click_target(prev_rect, on_prev)
    debug_state.register_click_target(next_rect, on_next)

    center_x = x + width // 2
    label_prefix = f"{label}: "
    label_surf = font.render(label_prefix, True, TEXT_MUTED)
    value_surf = font.render(value, True, TEXT_PRIMARY)
    total_w = label_surf.get_width() + value_surf.get_width()
    start_x = center_x - total_w // 2
    text_y = y + (row_height - label_surf.get_height()) // 2

    screen.blit(label_surf, (start_x, text_y))
    screen.blit(value_surf, (start_x + label_surf.get_width(), text_y))


def _get_player_loadout() -> EquipmentLoadout | None:
    """Return the first player entity's EquipmentLoadout component if present."""
    for _entity_id, (_body, loadout) in esper.get_components(BaseBody, EquipmentLoadout):
        return loadout

    return None


def _next_item_id(
    current: EquippedItem | None,
    order: tuple[str, ...],
    delta: int,
) -> str | None:
    """Return the next item ID (or None) stepping by `delta` around `order`."""
    options: list[str | None] = [None, *order]
    current_id = current.item_id if current is not None else None
    index = options.index(current_id) if current_id in options else 0

    return options[(index + delta) % len(options)]


def _set_weapon(loadout: EquipmentLoadout, item_id: str | None) -> None:
    """Assign the equipped weapon slot by ID (or unequip when None)."""
    loadout.weapon = None if item_id is None else EquippedItem(item_id=item_id)


def _set_armor(loadout: EquipmentLoadout, item_id: str | None) -> None:
    """Assign the equipped armor slot by ID (or unequip when None)."""
    loadout.armor = None if item_id is None else EquippedItem(item_id=item_id)


def _toggle_hitboxes(debug_state: DebugState) -> None:
    """Toggle hitbox ellipse rendering on the debug overlay."""
    debug_state.show_hitboxes = not debug_state.show_hitboxes


def _toggle_targets(debug_state: DebugState) -> None:
    """Toggle movement target and leap vector rendering on the debug overlay."""
    debug_state.show_targets = not debug_state.show_targets


def _toggle_sockets(debug_state: DebugState) -> None:
    """Toggle skeleton socket crosshair rendering on the debug overlay."""
    debug_state.show_sockets = not debug_state.show_sockets


def _toggle_telemetry(debug_state: DebugState) -> None:
    """Toggle top-left telemetry badge rendering on the debug overlay."""
    debug_state.show_telemetry = not debug_state.show_telemetry
