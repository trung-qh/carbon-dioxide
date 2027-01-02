"""Soft circle separation system for grounded solid entities."""

import math

import esper

from ..components import Collider, JumpArc, Transform

# Fraction of overlap resolved per fixed step so pushes feel smooth, not snappy
SEPARATION_STRENGTH = 0.5


class SoftSeparationProcessor(esper.Processor):
    """Gently pushes overlapping grounded solid colliders apart along the ground plane."""

    def process(self, dt: float) -> None:
        """Resolve ground overlaps between all grounded entities with `solid=True`."""
        grounded: list[tuple[Transform, Collider]] = []

        for eid, (transform, collider) in esper.get_components(Transform, Collider):
            if not collider.solid or esper.has_component(eid, JumpArc):
                continue

            grounded.append((transform, collider))

        count = len(grounded)
        for index_a in range(count):
            transform_a, collider_a = grounded[index_a]

            for index_b in range(index_a + 1, count):
                transform_b, collider_b = grounded[index_b]
                _separate_pair(transform_a, collider_a, transform_b, collider_b)


def _separate_pair(
    transform_a: Transform,
    collider_a: Collider,
    transform_b: Transform,
    collider_b: Collider,
) -> None:
    """Push two overlapping colliders apart evenly along their center-to-center line."""
    delta_x = transform_b.x - transform_a.x
    delta_y = transform_b.y - transform_a.y
    min_distance = collider_a.radius + collider_b.radius
    distance_sq = delta_x * delta_x + delta_y * delta_y

    if distance_sq >= min_distance * min_distance:
        return

    # If both entities sit on the exact same pixel, nudge them apart along X.
    if distance_sq < 1e-6:
        dir_x = 1.0
        dir_y = 0.0
        distance = 0.0
    else:
        distance = math.sqrt(distance_sq)
        dir_x = delta_x / distance
        dir_y = delta_y / distance

    overlap = min_distance - distance
    push = overlap * 0.5 * SEPARATION_STRENGTH

    transform_a.x -= dir_x * push
    transform_a.y -= dir_y * push
    transform_b.x += dir_x * push
    transform_b.y += dir_y * push
