import os
from dataclasses import dataclass

import pygame

from . import settings


@dataclass
class AppContext:
    screen: pygame.Surface
    clock: pygame.Clock

    running: bool


class App:
    context: AppContext

    def __init__(self) -> None:
        if os.environ.get("WAYLAND_DISPLAY"):
            os.environ.setdefault("SDL_VIDEODRIVER", "wayland")

        pygame.init()
        pygame.display.set_caption(settings.TITLE)

        self.context = AppContext(
            screen=pygame.display.set_mode((settings.WIDTH, settings.HEIGHT), pygame.SCALED),
            clock=pygame.Clock(),
            running=True,
        )

    def run(self) -> None:
        while self.context.running == True:
            delta_time = self.context.clock.tick(settings.FPS) / 1000.0

            self._handle_events()
            self._render()

        pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.context.running = False

    def _render(self) -> None:
        pygame.display.flip()


def main() -> None:
    app = App()
    app.run()


if __name__ == "__main__":
    main()
