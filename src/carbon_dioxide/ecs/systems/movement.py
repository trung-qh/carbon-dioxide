"""Movement and parabolic leap ECS systems."""

import math

import esper

from ..components import JumpArc, Transform

# Movement and animation tuning
ARRIVAL_EPSILON = 2.0
IDLE_BOB_SPEED = 2.8
RUN_CYCLE_SPEED = 11.5
LANDING_SQUASH_DURATION = 0.20


def trigger_leap(eid: int, dest_x: float, dest_y: float) -> bool:
    """Launch an entity along a parabolic JumpArc toward `(dest_x, dest_y)`."""
    if not esper.entity_exists(eid):
        return False

    if not esper.has_component(eid, Transform) or esper.has_component(eid, JumpArc):
        return False

    transform = esper.component_for_entity(eid, Transform)
    dx = dest_x - transform.x
    dy = dest_y - transform.y

    if math.hypot(dx, dy) > ARRIVAL_EPSILON:
        transform.facing_angle = math.atan2(dy, dx)

    transform.target_x = dest_x
    transform.target_y = dest_y
    transform.is_moving = True

    esper.add_component(
        eid,
        JumpArc(
            start_x=transform.x,
            start_y=transform.y,
            end_x=dest_x,
            end_y=dest_y,
        ),
    )

    return True


class JumpArcProcessor(esper.Processor):
    """Advances parabolic `z` trajectories and triggers landing squash on touchdown."""

    def process(self, dt: float) -> None:
        """Update all active JumpArc components and remove those that have landed."""
        finished: list[int] = []

        for eid, (transform, arc) in esper.get_components(Transform, JumpArc):
            arc.timer += dt
            progress = min(1.0, arc.timer / arc.duration)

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
                transform.landing_timer = LANDING_SQUASH_DURATION
                finished.append(eid)

        for eid in finished:
            esper.remove_component(eid, JumpArc)


class MovementProcessor(esper.Processor):
    """Moves grounded entities toward their target coordinates and updates gait phases."""

    def process(self, dt: float) -> None:
        """Advance breathing, landing decay, and ground walking for each Transform."""
        for eid, transform in esper.get_component(Transform):
            # Always update ambient idle breathing and landing squash decay.
            transform.bob_phase += dt * IDLE_BOB_SPEED
            transform.landing_timer = max(0.0, transform.landing_timer - dt)

            # Airborne movement is owned exclusively by JumpArcProcessor.
            if esper.has_component(eid, JumpArc):
                continue

            self._advance_walk(transform, dt)

    def _advance_walk(self, transform: Transform, dt: float) -> None:
        """Move a grounded entity toward its target and advance the run cycle."""
        delta_x = transform.target_x - transform.x
        delta_y = transform.target_y - transform.y
        distance = math.hypot(delta_x, delta_y)

        if distance <= ARRIVAL_EPSILON:
            transform.x = transform.target_x
            transform.y = transform.target_y
            transform.is_moving = False

            return

        step = min(distance, transform.speed * dt)
        transform.x += (delta_x / distance) * step
        transform.y += (delta_y / distance) * step
        transform.facing_angle = math.atan2(delta_y, delta_x)
        transform.is_moving = True
        transform.run_phase += dt * RUN_CYCLE_SPEED
