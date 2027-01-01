"""Layered rendering pipeline with mesh baking and chunked isometric ground caching."""

from collections.abc import Callable
from dataclasses import dataclass

import pygame

from ..core.camera import Camera
from ..domain.catalogs.zones import DEFAULT_ZONE, ZoneDef
from ..domain.meshes import Color, Mesh2D, Palette

# Mesh surface baking defaults
MESH_SURFACE_PAD = 4.0
FALLBACK_FILL: Color = (255, 0, 255)
FALLBACK_OUTLINE: Color = (30, 30, 30)

# Isometric chunk grid layout (staggered rows form a seamless 4x4 diamond repeat)
CHUNK_COLUMNS = 4
CHUNK_ROWS = 8
SCALE_CACHE_PRECISION = 2
ZOOM_CACHE_PRECISION = 3


@dataclass
class BakedSprite:
    """Pre-rendered offscreen mesh surface paired with its pivot offset."""

    surface: pygame.Surface
    offset_x: float
    offset_y: float


class SurfaceCache:
    """Bakes `(mesh_id, palette, scale, flip_x)` combinations into SRCALPHA surfaces once."""

    def __init__(self) -> None:
        """Initialize an empty offscreen sprite cache."""
        self._cache: dict[tuple[str, tuple[tuple[str, Color], ...], float, bool], BakedSprite] = {}

    def get_mesh(
        self,
        mesh: Mesh2D,
        palette: Palette,
        scale: float,
        flip_x: bool = False,
    ) -> BakedSprite:
        """Return a cached baked sprite for the given mesh, palette, scale, and flip state."""
        quantized_scale = round(scale, SCALE_CACHE_PRECISION)
        palette_key = tuple(sorted(palette.items()))
        cache_key = (mesh.mesh_id, palette_key, quantized_scale, flip_x)

        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        baked = self._bake_mesh(mesh, palette, quantized_scale)
        if flip_x:
            flipped_surface = pygame.transform.flip(baked.surface, True, False)
            baked = BakedSprite(
                surface=flipped_surface,
                offset_x=flipped_surface.get_width() - baked.offset_x,
                offset_y=baked.offset_y,
            )

        self._cache[cache_key] = baked

        return baked

    def _bake_mesh(self, mesh: Mesh2D, palette: Palette, scale: float) -> BakedSprite:
        """Rasterize a Mesh2D's facets onto a tightly bounded transparent surface."""
        all_x = [point[0] for facet in mesh.facets for point in facet.points]
        all_y = [point[1] for facet in mesh.facets for point in facet.points]

        min_x = (min(all_x) - MESH_SURFACE_PAD) * scale
        max_x = (max(all_x) + MESH_SURFACE_PAD) * scale
        min_y = (min(all_y) - MESH_SURFACE_PAD) * scale
        max_y = (max(all_y) + MESH_SURFACE_PAD) * scale

        width = max(4, int(max_x - min_x) + 2)
        height = max(4, int(max_y - min_y) + 2)
        surface = pygame.Surface((width, height), pygame.SRCALPHA)

        origin_x = -min_x
        origin_y = -min_y

        for facet in mesh.facets:
            screen_points = [
                (origin_x + x * scale, origin_y + y * scale)
                for (x, y) in facet.points
            ]
            fill_color = palette.get(facet.color_role, FALLBACK_FILL)
            pygame.draw.polygon(surface, fill_color, screen_points)

            if facet.outline_role is not None:
                outline_color = palette.get(facet.outline_role, FALLBACK_OUTLINE)
                stroke_width = max(1, int(facet.stroke * scale))
                pygame.draw.polygon(surface, outline_color, screen_points, stroke_width)

        return BakedSprite(
            surface=surface,
            offset_x=origin_x + mesh.pivot[0] * scale,
            offset_y=origin_y + mesh.pivot[1] * scale,
        )


@dataclass
class _GroundChunk:
    """Cached isometric ground tile chunk surface and its pixel dimensions."""

    surface: pygame.Surface
    width: int
    height: int


class GroundChunkCache:
    """Pre-bakes a 4x4 isometric diamond tile chunk per `(zone_id, zoom)` for `fblits()`."""

    def __init__(self, tile_w: int = 96, tile_h: int = 48) -> None:
        """Configure base isometric diamond dimensions and initialize the chunk cache."""
        self.tile_w = tile_w
        self.tile_h = tile_h
        self._chunks: dict[tuple[str, float], _GroundChunk] = {}

    def _get_chunk(self, zone: ZoneDef, zoom: float) -> _GroundChunk:
        """Fetch or bake the repeatable 4x4 isometric chunk for `(zone.zone_id, zoom)`."""
        quantized_zoom = round(zoom, ZOOM_CACHE_PRECISION)
        cache_key = (zone.zone_id, quantized_zoom)

        cached = self._chunks.get(cache_key)
        if cached is not None:
            return cached

        chunk = self._bake_chunk(zone, quantized_zoom)
        self._chunks[cache_key] = chunk

        return chunk

    def _bake_chunk(self, zone: ZoneDef, zoom: float) -> _GroundChunk:
        """Draw one seamlessly tiling 4x4 isometric diamond chunk at the given zoom."""
        chunk_width = max(1, int(round(CHUNK_COLUMNS * self.tile_w * zoom)))
        chunk_height = max(1, int(round((CHUNK_ROWS // 2) * self.tile_h * zoom)))

        surface = pygame.Surface((chunk_width, chunk_height))
        surface.fill(zone.bg_color)

        half_tile_w = (self.tile_w * 0.5) * zoom
        half_tile_h = (self.tile_h * 0.5) * zoom

        # Overdraw by one tile ring so seam edges wrap cleanly across chunk borders.
        for row in range(-1, CHUNK_ROWS + 1):
            row_offset = self.tile_w * 0.5 if row % 2 else 0.0
            center_y = (row * (self.tile_h * 0.5)) * zoom

            for col in range(-1, CHUNK_COLUMNS + 1):
                center_x = (col * self.tile_w + row_offset) * zoom
                diamond = [
                    (center_x, center_y - half_tile_h),
                    (center_x + half_tile_w, center_y),
                    (center_x, center_y + half_tile_h),
                    (center_x - half_tile_w, center_y),
                ]
                fill_color = zone.tile_light if (row + col) % 2 == 0 else zone.tile_dark

                pygame.draw.polygon(surface, fill_color, diamond)
                pygame.draw.polygon(surface, zone.grid_line, diamond, 1)

        return _GroundChunk(surface=surface, width=chunk_width, height=chunk_height)

    def render(self, screen: pygame.Surface, camera: Camera, zone: ZoneDef = DEFAULT_ZONE) -> None:
        """Tile the cached ground chunk across the viewport using `screen.fblits()`."""
        chunk = self._get_chunk(zone, camera.zoom)
        screen_width, screen_height = screen.get_size()
        origin_x, origin_y = camera.world_to_screen(0.0, 0.0)

        start_x = int(origin_x % chunk.width) - chunk.width
        start_y = int(origin_y % chunk.height) - chunk.height

        blits: list[tuple[pygame.Surface, tuple[int, int]]] = []
        y = start_y

        while y < screen_height:
            x = start_x
            while x < screen_width:
                blits.append((chunk.surface, (x, y)))
                x += chunk.width
            y += chunk.height

        screen.fblits(blits)


@dataclass
class RenderItem:
    """Queued draw callback sorted by ground-plane Y and sub-layer."""

    sort_y: float
    layer: int
    draw_fn: Callable[[pygame.Surface], None]


class RenderPipeline:
    """Executes Ground -> Ground Decals (shadows/landing dust) -> Y-Sorted Entities."""

    def __init__(self) -> None:
        """Initialize sprite and ground caches plus per-frame render queues."""
        self.surfaces = SurfaceCache()
        self.ground = GroundChunkCache()

        self._decals: list[Callable[[pygame.Surface], None]] = []
        self._items: list[RenderItem] = []

    def submit_decal(self, draw_fn: Callable[[pygame.Surface], None]) -> None:
        """Queue a ground-plane decal (shadow, landing dust) rendered beneath entities."""
        self._decals.append(draw_fn)

    def submit(
        self, sort_y: float, draw_fn: Callable[[pygame.Surface], None], layer: int = 0
    ) -> None:
        """Queue an entity draw callback sorted by world Y coordinate and layer."""
        self._items.append(RenderItem(sort_y=sort_y, layer=layer, draw_fn=draw_fn))

    def blit_mesh(
        self,
        screen: pygame.Surface,
        mesh: Mesh2D,
        palette: Palette,
        x: float,
        y: float,
        scale: float,
        flip_x: bool = False,
    ) -> None:
        """Blit a cached Mesh2D centered on its pivot at screen position `(x, y)`."""
        baked = self.surfaces.get_mesh(mesh, palette, scale, flip_x=flip_x)
        screen.blit(baked.surface, (x - baked.offset_x, y - baked.offset_y))

    def flush(self, screen: pygame.Surface, camera: Camera, zone: ZoneDef = DEFAULT_ZONE) -> None:
        """Render all layers in order and clear queued commands for the next frame."""
        # 1. Ground tiles
        self.ground.render(screen, camera, zone)

        # 2. Ground decals (shadows, landing dust)
        for decal in self._decals:
            decal(screen)

        # 3. Depth-sorted entities
        self._items.sort(key=lambda item: (item.sort_y, item.layer))
        for item in self._items:
            item.draw_fn(screen)

        self._decals.clear()
        self._items.clear()
