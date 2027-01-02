"""Application entry point wiring config, fixed timestep, input, ECS, and rendering."""

import os
import tomllib
from dataclasses import dataclass

import esper
import pygame

from .core.camera import Camera
from .core.config import AppConfig, load_config
from .core.input import InputController
from .core.loop import FixedTimestep
from .debug.overlay import render_debug_overlay
from .debug.state import DebugState
from .domain.catalogs.zones import DEFAULT_ZONE, ZoneDef
from .ecs.components import BaseBody, Collider, EquipmentLoadout, EquippedItem, Transform
from .ecs.systems.collision import SoftSeparationProcessor
from .ecs.systems.markers import GroundMarkerProcessor
from .ecs.systems.movement import JumpArcProcessor, MovementProcessor
from .rendering.markers import render_ground_markers
from .rendering.pipeline import RenderPipeline
from .rendering.skeleton_renderer import render_base_players

# Player spawn defaults
PLAYER_COLLIDER_RADIUS = 16.0
STARTING_EQUIPMENT_ID = "tier_1"


@dataclass
class AppContext:
    """Shared runtime state for the Carbon Dioxide game loop."""

    # Window, timing, and loaded configuration
    screen: pygame.Surface
    clock: pygame.Clock
    config: AppConfig

    # Core subsystems
    camera: Camera
    pipeline: RenderPipeline
    input: InputController
    loop: FixedTimestep
    debug_state: DebugState

    # Active zone, player reference, and loop flag
    zone: ZoneDef
    player_eid: int
    running: bool


class App:
    """Wires subsystems together and runs the main game loop."""

    context: AppContext

    def __init__(self) -> None:
        """Load config, initialize display/ECS/subsystems, and build AppContext."""
        if os.environ.get("WAYLAND_DISPLAY"):
            os.environ.setdefault("SDL_VIDEODRIVER", "wayland")

        config = load_config()

        pygame.init()
        pygame.display.set_caption(config.window.title)

        screen = pygame.display.set_mode(
            (config.window.width, config.window.height),
            pygame.SCALED,
        )
        clock = pygame.Clock()

        camera = Camera(
            config=config.camera,
            width=config.window.width,
            height=config.window.height,
        )
        pipeline = RenderPipeline()
        loop = FixedTimestep(sim_hz=config.timing.sim_hz)
        debug_state = DebugState.from_config(config.debug, sim_hz=config.timing.sim_hz)
        zone = DEFAULT_ZONE

        # Register ECS processors (movement before leaps for full landing squash).
        esper.clear_database()
        esper.add_processor(MovementProcessor(config.gameplay))
        esper.add_processor(JumpArcProcessor(config.gameplay))
        esper.add_processor(SoftSeparationProcessor())
        esper.add_processor(GroundMarkerProcessor())

        player_eid = esper.create_entity(
            Transform(speed=config.gameplay.player.move_speed),
            BaseBody(),
            Collider(radius=PLAYER_COLLIDER_RADIUS),
            EquipmentLoadout(
                weapon=EquippedItem(item_id=STARTING_EQUIPMENT_ID),
                armor=EquippedItem(item_id=STARTING_EQUIPMENT_ID),
            ),
        )

        camera.sync_viewport(*screen.get_size())
        camera.snap_to(0.0, 0.0)

        input_controller = InputController(
            camera=camera,
            player_eid=player_eid,
            debug_state=debug_state,
            get_config=lambda: self.context.config,
            get_viewport_size=screen.get_size,
            on_quit=self._stop,
            on_reload_config=self._reload_config,
        )

        self.context = AppContext(
            screen=screen,
            clock=clock,
            config=config,
            camera=camera,
            pipeline=pipeline,
            input=input_controller,
            loop=loop,
            debug_state=debug_state,
            zone=zone,
            player_eid=player_eid,
            running=True,
        )

    def run(self) -> None:
        """Run the main loop until exit is requested."""
        context = self.context

        while context.running:
            dt = context.clock.tick(context.config.timing.fps) / 1000.0

            context.input.poll()
            context.debug_state.sim_steps_last_frame = context.loop.step(dt, esper.process)

            self._update_camera(dt)
            self._render()

        pygame.quit()

    def _stop(self) -> None:
        """Signal the main loop to exit cleanly."""
        self.context.running = False

    def _reload_config(self) -> None:
        """Hot-reload TOML configs and apply them to live systems."""
        try:
            new_config = load_config()
        except (OSError, tomllib.TOMLDecodeError, KeyError, ValueError, TypeError) as error:
            print(f"Config reload failed: {error}")

            return

        self.context.config = new_config
        self.context.camera.apply_config(new_config.camera)
        self.context.debug_state.apply_config(new_config.debug)

        movement_processor = esper.get_processor(MovementProcessor)
        if movement_processor is not None:
            movement_processor.apply_config(new_config.gameplay)

        jump_processor = esper.get_processor(JumpArcProcessor)
        if jump_processor is not None:
            jump_processor.apply_config(new_config.gameplay)

        transform = esper.component_for_entity(self.context.player_eid, Transform)
        transform.speed = new_config.gameplay.player.move_speed

    def _update_camera(self, dt: float) -> None:
        """Smoothly follow the player entity with the camera."""
        transform = esper.component_for_entity(self.context.player_eid, Transform)
        self.context.camera.update(transform.x, transform.y, dt)

    def _render(self) -> None:
        """Queue visible entities, flush the pipeline, and draw the debug overlay."""
        context = self.context

        render_ground_markers(context.pipeline, context.camera)
        render_base_players(
            context.pipeline,
            context.camera,
            context.config.gameplay,
        )
        context.pipeline.flush(context.screen, context.camera, context.zone)

        if context.debug_state.enabled:
            render_debug_overlay(
                context.screen,
                context.clock,
                context.camera,
                context.debug_state,
                context.config.gameplay,
            )

        pygame.display.flip()


def main() -> None:
    """Entry point for the `co2` console script."""
    app = App()
    app.run()


if __name__ == "__main__":
    main()
