"""Spawns and expires temporary ground click markers."""

import esper

from ..components import GroundMarker


def spawn_move_marker(world_x: float, world_y: float) -> int:
    """Place a new expanding walk marker at `(world_x, world_y)`, replacing any old one."""
    # Remove the previous marker so rapid clicks only highlight the latest destination.
    existing = [entity_id for entity_id, _marker in esper.get_component(GroundMarker)]
    for entity_id in existing:
        esper.delete_entity(entity_id, immediate=True)

    return esper.create_entity(GroundMarker(x=world_x, y=world_y))


class GroundMarkerProcessor(esper.Processor):
    """Advances timers on GroundMarker entities and removes them once faded out."""

    def process(self, dt: float) -> None:
        """Step active marker timers and delete expired marker entities."""
        expired: list[int] = []

        for entity_id, marker in esper.get_component(GroundMarker):
            marker.timer += dt

            if marker.timer >= marker.duration:
                expired.append(entity_id)

        # Delete immediately so a click before the next tick cannot double-delete it.
        for entity_id in expired:
            esper.delete_entity(entity_id, immediate=True)
