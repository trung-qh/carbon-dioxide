"""Application entry point wiring pygame-ce, esper ECS, Camera, and RenderPipeline."""

import os
from dataclasses import dataclass

import esper
import pygame

from . import settings
from .core.camera import Camera
from .domain.catalogs.zones import DEFAULT_ZONE, ZoneDef
from .ecs.components import BaseBody, JumpArc, Transform
from .ecs.systems.movement import JumpArcProcessor, MovementProcessor, trigger_leap
from .rendering.pipeline import RenderPipeline
from .rendering.skeleton_renderer import render_base_players

# Frame timing and input tuning
MAX_FRAME_DT = 0.05
ZOOM_WHEEL_STEP = 0.1

# Mouse button identifiers
LEFT_MOUSE_BUTTON = 1
RIGHT_MOUSE_BUTTON = 3


@dataclass
class AppContext:
    """Shared runtime state for the Carbon Dioxide game loop."""

    # Window and frame timing
    screen: pygame.Surface
    clock: pygame.Clock

    # Camera and layered rendering
    camera: Camera
    pipeline: RenderPipeline
    zone: ZoneDef

    # ECS player reference and loop flag
    player_eid: int
    running: bool


class App:
    """Owns the window, ECS world, input handling, and main game loop."""

    context: AppContext

    def __init__(self) -> None:
        """Initialize the display, ECS processors, player entity, and camera."""
        if os.environ.get("WAYLAND_DISPLAY"):
            os.environ.setdefault("SDL_VIDEODRIVER", "wayland")

        pygame.init()
        pygame.display.set_caption(settings.TITLE)

        # Fixed logical window with SDL hardware scaling (non-resizable).
        screen = pygame.display.set_mode(
            (settings.WIDTH, settings.HEIGHT),
            pygame.SCALED,
        )
        clock = pygame.Clock()

        camera = Camera()
        pipeline = RenderPipeline()
        zone = DEFAULT_ZONE

        # Register ECS processors (movement runs before leaps so touchdown shows full squash).
        esper.clear_database()
        esper.add_processor(MovementProcessor())
        esper.add_processor(JumpArcProcessor())

        player_eid = esper.create_entity(Transform(), BaseBody())

        camera.sync_viewport(*screen.get_size())
        camera.snap_to(0.0, 0.0)

        self.context = AppContext(
            screen=screen,
            clock=clock,
            camera=camera,
            pipeline=pipeline,
            zone=zone,
            player_eid=player_eid,
            running=True,
        )

    def run(self) -> None:
        """Execute the fixed-cap event, simulation, and rendering loop."""
        while self.context.running:
            dt = min(MAX_FRAME_DT, self.context.clock.tick(settings.FPS) / 1000.0)

            self._handle_events()
            self._update(dt)
            self._render()

        pygame.quit()

    def _handle_events(self) -> None:
        """Process quit, pointer, keyboard, and mouse-wheel zoom events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.context.running = False

            elif event.type == pygame.MOUSEWHEEL:
                self._adjust_zoom(event.y)

            elif event.type == pygame.MOUSEBUTTONDOWN:
                self._handle_mouse_button(event.button, event.pos)

            elif event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                self._leap_to_cursor()

    def _adjust_zoom(self, scroll_delta: float) -> None:
        """Adjust camera zoom from mouse wheel input and refresh viewport scaling."""
        camera = self.context.camera
        camera.adjust_zoom(scroll_delta * ZOOM_WHEEL_STEP)
        camera.sync_viewport(*self.context.screen.get_size())

    def _handle_mouse_button(self, button: int, screen_pos: tuple[int, int]) -> None:
        """Translate a mouse click into a grounded walk command or parabolic leap."""
        world_x, world_y = self.context.camera.screen_to_world(*screen_pos)

        if button == LEFT_MOUSE_BUTTON:
            self._command_walk(world_x, world_y)

        elif button == RIGHT_MOUSE_BUTTON:
            trigger_leap(self.context.player_eid, world_x, world_y)

    def _leap_to_cursor(self) -> None:
        """Trigger a parabolic leap from the player toward the current mouse cursor."""
        world_x, world_y = self.context.camera.screen_to_world(*pygame.mouse.get_pos())
        trigger_leap(self.context.player_eid, world_x, world_y)

    def _command_walk(self, world_x: float, world_y: float) -> None:
        """Update the player's walk destination when grounded."""
        player_eid = self.context.player_eid

        if esper.has_component(player_eid, JumpArc):
            return

        transform = esper.component_for_entity(player_eid, Transform)
        transform.target_x = world_x
        transform.target_y = world_y

    def _update(self, dt: float) -> None:
        """Advance ECS processors and smooth-follow the player with the camera."""
        esper.process(dt)

        transform = esper.component_for_entity(self.context.player_eid, Transform)
        self.context.camera.update(transform.x, transform.y, dt)

    def _render(self) -> None:
        """Submit visible entities and flush the layered rendering pipeline."""
        context = self.context

        render_base_players(context.pipeline, context.camera)
        context.pipeline.flush(context.screen, context.camera, context.zone)

        pygame.display.flip()


def main() -> None:
    """Entry point for the `co2` console script."""
    app = App()
    app.run()


if __name__ == "__main__":
    main()
