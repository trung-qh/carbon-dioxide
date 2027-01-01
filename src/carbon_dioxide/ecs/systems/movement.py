"""Movement and parabolic leap ECS systems."""

import math

import esper

from ...core.config import GameplayConfig, LeapConfig
from ..components import JumpArc, Transform


def trigger_leap(
    eid: int,
    dest_x: float,
    dest_y: float,
    leap_config: LeapConfig,
    stop_distance: float,
) -> bool:
    """Launch an entity along a capped parabolic JumpArc toward `(dest_x, dest_y)`."""
    if not esper.entity_exists(eid):
        return False

    if not esper.has_component(eid, Transform) or esper.has_component(eid, JumpArc):
        return False

    transform = esper.component_for_entity(eid, Transform)
    delta_x = dest_x - transform.x
    delta_y = dest_y - transform.y
    distance = math.hypot(delta_x, delta_y)

    # Cap leap range so clicking far away jumps toward the cursor up to max_distance.
    end_x = dest_x
    end_y = dest_y
    leap_distance = distance
    if distance > leap_config.max_distance and distance > 0.0:
        scale = leap_config.max_distance / distance
        end_x = transform.x + delta_x * scale
        end_y = transform.y + delta_y * scale
        leap_distance = leap_config.max_distance

    # Scale height linearly and airtime by sqrt(ratio) so gravity feels consistent.
    distance_ratio = (
        leap_distance / leap_config.max_distance
        if leap_config.max_distance > 0.0
        else 0.0
    )
    peak_height = leap_config.max_height * distance_ratio
    leap_duration = leap_config.duration * math.sqrt(distance_ratio)

    if distance > stop_distance:
        transform.facing_angle = math.atan2(delta_y, delta_x)

    transform.target_x = end_x
    transform.target_y = end_y
    transform.is_moving = True

    esper.add_component(
        eid,
        JumpArc(
            start_x=transform.x,
            start_y=transform.y,
            end_x=end_x,
            end_y=end_y,
            duration=leap_duration,
            max_height=peak_height,
        ),
    )

    return True


class JumpArcProcessor(esper.Processor):
    """Advances parabolic `z` arcs and starts landing squash on touchdown."""

    def __init__(self, config: GameplayConfig) -> None:
        """Store gameplay config so landing timing supports live reload."""
        self.config = config

    def apply_config(self, config: GameplayConfig) -> None:
        """Replace gameplay config after a hot reload."""
        self.config = config

    def process(self, dt: float) -> None:
        """Update active JumpArc components and clear those that have landed."""
        finished: list[int] = []
        squash_duration = self.config.leap.landing_squash_duration

        for eid, (transform, arc) in esper.get_components(Transform, JumpArc):
            arc.timer += dt
            duration = max(1e-6, arc.duration)
            progress = min(1.0, arc.timer / duration)

            transform.x = arc.start_x + (arc.end_x - arc.start_x) * progress
            transform.y = arc.start_y + (arc.end_y - arc.start_y) * progress
            transform.z = 4.0 * arc.max_height * progress * (1.0 - progress)
            transform.is_moving = True

            if progress >= 1.0:
                transform.x = arc.end_x
                transform.y = arc.end_y
                transform.z = 0.0
                transform.target_x = arc.end_x
                transform.target_y = arc.end_y
                transform.is_moving = False
                transform.landing_timer = squash_duration
                finished.append(eid)

        # Remove components after iterating so esper's query stays valid.
        for eid in finished:
            esper.remove_component(eid, JumpArc)


class MovementProcessor(esper.Processor):
    """Moves grounded entities toward their target and updates animation phases."""

    def __init__(self, config: GameplayConfig) -> None:
        """Store gameplay config so rates and stop distance support live reload."""
        self.config = config

    def apply_config(self, config: GameplayConfig) -> None:
        """Replace gameplay config after a hot reload."""
        self.config = config

    def process(self, dt: float) -> None:
        """Advance breathing, landing decay, and ground walking for each Transform."""
        anim = self.config.animation

        for eid, transform in esper.get_component(Transform):
            # Use idle breathing rate when standing still, bob rate otherwise.
            phase_rate = anim.bob_rate if transform.is_moving else anim.idle_breath_rate
            transform.bob_phase += dt * phase_rate
            transform.landing_timer = max(0.0, transform.landing_timer - dt)

            # Leaping entities are controlled solely by JumpArcProcessor.
            if esper.has_component(eid, JumpArc):
                continue

            self._advance_walk(transform, dt)

    def _advance_walk(self, transform: Transform, dt: float) -> None:
        """Move a grounded entity toward its target and advance its run cycle."""
        stop_distance = self.config.player.stop_distance
        delta_x = transform.target_x - transform.x
        delta_y = transform.target_y - transform.y
        distance = math.hypot(delta_x, delta_y)

        if distance <= stop_distance:
            transform.x = transform.target_x
            transform.y = transform.target_y
            transform.is_moving = False

            return

        step = min(distance, transform.speed * dt)
        transform.x += (delta_x / distance) * step
        transform.y += (delta_y / distance) * step
        transform.facing_angle = math.atan2(delta_y, delta_x)
        transform.is_moving = True
        transform.run_phase += dt * self.config.animation.run_cycle_rate
