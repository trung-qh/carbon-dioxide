"""Translates pygame events into camera, movement, leap, debug, and config actions."""

from collections.abc import Callable

import esper
import pygame

from ..debug.state import DebugState
from ..ecs.components import JumpArc, Transform
from ..ecs.systems.markers import spawn_move_marker
from ..ecs.systems.movement import trigger_leap
from .camera import Camera
from .config import AppConfig

# Mouse button identifiers
LEFT_MOUSE_BUTTON = 1
RIGHT_MOUSE_BUTTON = 3


class InputController:
    """Polls pygame events and routes player, camera, debug, and reload actions."""

    def __init__(
        self,
        camera: Camera,
        player_eid: int,
        debug_state: DebugState,
        get_config: Callable[[], AppConfig],
        get_viewport_size: Callable[[], tuple[int, int]],
        on_quit: Callable[[], None],
        on_reload_config: Callable[[], None],
    ) -> None:
        """Bind event routing to camera, player entity, debug state, and callbacks."""
        self._camera = camera
        self._player_eid = player_eid
        self._debug_state = debug_state
        self._get_config = get_config
        self._get_viewport_size = get_viewport_size
        self._on_quit = on_quit
        self._on_reload_config = on_reload_config

    def poll(self) -> None:
        """Drain the pygame event queue and dispatch each supported event."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._on_quit()

            elif event.type == pygame.MOUSEWHEEL:
                self._adjust_zoom(event.y)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse_button(event.button, event.pos)

            elif event.type == pygame.KEYDOWN:
                self._handle_key_down(event.key)

    def _adjust_zoom(self, scroll_delta: float) -> None:
        """Zoom the camera by one configured wheel step and refresh scaling."""
        config = self._get_config()
        self._camera.adjust_zoom(scroll_delta * config.camera.zoom_step)
        self._camera.sync_viewport(*self._get_viewport_size())

    def _handle_mouse_button(self, button: int, screen_pos: tuple[int, int]) -> None:
        """Route left-clicks to the debug pane or walking, and right-clicks to leap."""
        if button == LEFT_MOUSE_BUTTON:
            # Let active debug pane buttons consume the click before moving the player.
            if self._debug_state.enabled and self._debug_state.handle_click(screen_pos):
                return

            world_x, world_y = self._camera.screen_to_world(*screen_pos)
            self._command_walk(world_x, world_y)

        elif button == RIGHT_MOUSE_BUTTON:
            world_x, world_y = self._camera.screen_to_world(*screen_pos)
            self._trigger_leap(world_x, world_y)

    def _handle_key_down(self, key: int) -> None:
        """Handle Spacebar leap, F3 debug toggle, and F5 config reload."""
        if key == pygame.K_SPACE:
            world_x, world_y = self._camera.screen_to_world(*pygame.mouse.get_pos())
            self._trigger_leap(world_x, world_y)

        elif key == pygame.K_F3:
            self._debug_state.toggle()

        elif key == pygame.K_F5:
            self._on_reload_config()

    def _command_walk(self, world_x: float, world_y: float) -> None:
        """Set the player's walk target while grounded."""
        if esper.has_component(self._player_eid, JumpArc):
            return

        transform = esper.component_for_entity(self._player_eid, Transform)
        transform.target_x = world_x
        transform.target_y = world_y
        spawn_move_marker(world_x, world_y)

    def _trigger_leap(self, world_x: float, world_y: float) -> None:
        """Launch the player toward `(world_x, world_y)` and mark the landing spot."""
        gameplay = self._get_config().gameplay
        launched = trigger_leap(
            self._player_eid,
            world_x,
            world_y,
            gameplay.leap,
            gameplay.player.stop_distance,
        )

        if launched:
            # Mark the clamped landing point rather than the raw cursor click.
            arc = esper.component_for_entity(self._player_eid, JumpArc)
            spawn_move_marker(arc.end_x, arc.end_y)
