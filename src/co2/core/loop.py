"""Fixed-timestep accumulator so simulation runs at a steady pace."""

from collections.abc import Callable

# Cap frame time so window drags or stalls never trigger huge catch-up bursts
DEFAULT_MAX_FRAME_DT = 0.25


class FixedTimestep:
    """Steps a simulation callback in fixed increments independent of render FPS."""

    def __init__(
        self,
        sim_hz: int,
        max_frame_dt: float = DEFAULT_MAX_FRAME_DT,
    ) -> None:
        """Set the step duration from `sim_hz` and limit per-frame catch-up time."""
        self.fixed_dt = 1.0 / sim_hz
        self.max_frame_dt = max_frame_dt
        self.accumulator = 0.0

    def step(self, frame_dt: float, update_fn: Callable[[float], None]) -> int:
        """Add `frame_dt`, run all ready fixed steps, and return how many ran."""
        # Clamp very slow frames so the game never tries to simulate seconds at once.
        self.accumulator += min(frame_dt, self.max_frame_dt)

        steps_run = 0
        while self.accumulator >= self.fixed_dt:
            update_fn(self.fixed_dt)
            self.accumulator -= self.fixed_dt
            steps_run += 1

        return steps_run
