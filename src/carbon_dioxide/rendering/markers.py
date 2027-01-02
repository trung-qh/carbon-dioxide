"""Renders temporary ground click-to-move rings beneath entities."""

import esper
import pygame

from ..core.camera import Camera
from ..domain.meshes import Color
from ..ecs.components import GroundMarker
from .pipeline import RenderPipeline

# Marker ring color and outline styling
MOVE_MARKER_COLOR: Color = (165, 225, 195)
MOVE_MARKER_MAX_ALPHA = 200
MOVE_MARKER_BASE_STROKE = 2.0


def render_ground_markers(pipeline: RenderPipeline, camera: Camera) -> None:
    """Queue expanding isometric ground rings for all active GroundMarker entities."""
    for _entity_id, marker in esper.get_component(GroundMarker):
        pipeline.submit_decal(
            lambda screen, m=marker: _draw_marker(screen, camera, m),
        )


def _draw_marker(
    screen: pygame.Surface,
    camera: Camera,
    marker: GroundMarker,
) -> None:
    """Draw one expanding, fading 2:1 isometric ellipse at the marker's ground position."""
    if marker.duration <= 0.0:
        return

    progress = min(1.0, marker.timer / marker.duration)
    # Ease out so the ring pops quickly at the click and settles smoothly as it fades.
    eased = 1.0 - (1.0 - progress) ** 2

    radius = marker.start_radius + (marker.max_radius - marker.start_radius) * eased
    radius_x = max(2, int(radius * camera.zoom))
    radius_y = max(1, int(radius * 0.5 * camera.zoom))

    alpha = max(0, int(MOVE_MARKER_MAX_ALPHA * (1.0 - progress)))
    if alpha <= 0:
        return

    stroke = max(1, int(MOVE_MARKER_BASE_STROKE * camera.zoom * (1.0 - progress * 0.4)))
    pad = stroke + 2

    surface = pygame.Surface((radius_x * 2 + pad * 2, radius_y * 2 + pad * 2), pygame.SRCALPHA)
    rect = surface.get_rect().inflate(-pad * 2, -pad * 2)
    pygame.draw.ellipse(surface, (*MOVE_MARKER_COLOR, alpha), rect, stroke)

    ground_x, ground_y = camera.world_to_screen(marker.x, marker.y, 0.0)
    screen.blit(surface, (ground_x - radius_x - pad, ground_y - radius_y - pad))
