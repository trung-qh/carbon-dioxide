"""Layered rendering pipeline with mesh baking and chunked isometric ground caching."""

from collections.abc import Callable
from dataclasses import dataclass

import pygame

from ..core.camera import Camera
from ..domain.catalogs.zones import DEFAULT_ZONE, ZoneDef
from ..domain.meshes import Color, Mesh2D, Palette, Point2D, PolyFacet

# Mesh surface baking defaults
MESH_SURFACE_PAD = 4.0
FALLBACK_FILL: Color = (255, 0, 255)
FALLBACK_OUTLINE: Color = (30, 30, 30)

# Three-tone top-left relighting thresholds for flipped meshes
THREE_TONE_ROLES = ("light", "base", "shade")
TOP_LEFT_LIGHT_THRESHOLD = 0.80
BOTTOM_RIGHT_SHADE_THRESHOLD = 0.25

# Skip vertical-flip blits right through horizontal so capes never snap across the pivot
SCALE_Y_SKIP_THRESHOLD = 0.06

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
    """Bakes `(mesh_id, palette, scale, flip_x, relight)` into SRCALPHA surfaces once."""

    def __init__(self) -> None:
        """Initialize an empty offscreen sprite cache."""
        self._cache: dict[
            tuple[str, tuple[tuple[str, Color], ...], float, bool, bool],
            BakedSprite,
        ] = {}

    def get_mesh(
        self,
        mesh: Mesh2D,
        palette: Palette,
        scale: float,
        flip_x: bool = False,
        relight: bool = True,
    ) -> BakedSprite:
        """Return a cached baked sprite for the given mesh, palette, scale, and flip."""
        effective_relight = flip_x and relight
        quantized_scale = round(scale, SCALE_CACHE_PRECISION)
        palette_key = tuple(sorted(palette.items()))
        cache_key = (mesh.mesh_id, palette_key, quantized_scale, flip_x, effective_relight)

        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        baked = self._bake_mesh(
            mesh,
            palette,
            quantized_scale,
            flip_x=flip_x,
            relight=relight,
        )
        self._cache[cache_key] = baked

        return baked

    def _bake_mesh(
        self,
        mesh: Mesh2D,
        palette: Palette,
        scale: float,
        flip_x: bool = False,
        relight: bool = True,
    ) -> BakedSprite:
        """Rasterize a Mesh2D, optionally re-scoring 3-tone facets when flipped."""
        facets = _mirror_facets(mesh.facets) if flip_x else mesh.facets
        pivot_x = -mesh.pivot[0] if flip_x else mesh.pivot[0]
        pivot_y = mesh.pivot[1]

        all_x = [point[0] for facet in facets for point in facet.points]
        all_y = [point[1] for facet in facets for point in facet.points]

        min_x = (min(all_x) - MESH_SURFACE_PAD) * scale
        max_x = (max(all_x) + MESH_SURFACE_PAD) * scale
        min_y = (min(all_y) - MESH_SURFACE_PAD) * scale
        max_y = (max(all_y) + MESH_SURFACE_PAD) * scale

        width = max(4, int(max_x - min_x) + 2)
        height = max(4, int(max_y - min_y) + 2)
        surface = pygame.Surface((width, height), pygame.SRCALPHA)

        origin_x = -min_x
        origin_y = -min_y

        for facet, role in _facets_with_roles(facets, relight=(flip_x and relight)):
            screen_points = [
                (origin_x + x * scale, origin_y + y * scale)
                for (x, y) in facet.points
            ]
            fill_color = palette.get(role, FALLBACK_FILL)
            pygame.draw.polygon(surface, fill_color, screen_points)

            if facet.outline_role is not None:
                outline_color = palette.get(facet.outline_role, FALLBACK_OUTLINE)
                stroke_width = max(1, int(facet.stroke * scale))
                pygame.draw.polygon(surface, outline_color, screen_points, stroke_width)

        return BakedSprite(
            surface=surface,
            offset_x=origin_x + pivot_x * scale,
            offset_y=origin_y + pivot_y * scale,
        )


def _mirror_facets(facets: tuple[PolyFacet, ...]) -> tuple[PolyFacet, ...]:
    """Mirror facet X coordinates around zero so shape flips without flipping the surface."""
    mirrored: list[PolyFacet] = []

    for facet in facets:
        flipped_points: tuple[Point2D, ...] = tuple((-x, y) for (x, y) in facet.points)
        mirrored.append(
            PolyFacet(
                points=flipped_points,
                color_role=facet.color_role,
                outline_role=facet.outline_role,
                stroke=facet.stroke,
            )
        )

    return tuple(mirrored)


def _facet_center(facet: PolyFacet) -> Point2D:
    """Return the average point of a polygon facet."""
    count = len(facet.points)
    sum_x = sum(point[0] for point in facet.points)
    sum_y = sum(point[1] for point in facet.points)

    return sum_x / count, sum_y / count


def _facets_with_roles(
    facets: tuple[PolyFacet, ...],
    relight: bool,
) -> list[tuple[PolyFacet, str]]:
    """Pair each facet with its color role, re-scoring 3-tone meshes for top-left light."""
    if not relight:
        return [(facet, facet.color_role) for facet in facets]

    # Higher score means closer to the top-left light (-X, -Y).
    scores = [-(center_x + center_y) for (center_x, center_y) in map(_facet_center, facets)]
    min_score = min(scores)
    span = max(scores) - min_score

    if span <= 1e-6:
        return [(facet, facet.color_role) for facet in facets]

    paired: list[tuple[PolyFacet, str]] = []
    for facet, score in zip(facets, scores, strict=True):
        if facet.color_role not in THREE_TONE_ROLES:
            paired.append((facet, facet.color_role))
            continue

        normalized = (score - min_score) / span
        if normalized >= TOP_LEFT_LIGHT_THRESHOLD:
            role = "light"
        elif normalized <= BOTTOM_RIGHT_SHADE_THRESHOLD:
            role = "shade"
        else:
            role = "base"

        paired.append((facet, role))

    return paired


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

    def submit_mesh(
        self,
        sort_y: float,
        mesh: Mesh2D,
        palette: Palette,
        x: float,
        y: float,
        scale: float,
        layer: int = 0,
        flip_x: bool = False,
    ) -> None:
        """Queue a cached Mesh2D blit sorted by world Y coordinate and layer."""
        self.submit(
            sort_y=sort_y,
            layer=layer,
            draw_fn=lambda screen: self.blit_mesh(
                screen,
                mesh,
                palette,
                x,
                y,
                scale,
                flip_x=flip_x,
            ),
        )

    def submit_rotated_mesh(
        self,
        sort_y: float,
        mesh: Mesh2D,
        palette: Palette,
        x: float,
        y: float,
        scale: float,
        angle_deg: float,
        layer: int = 0,
        flip_x: bool = False,
        scale_y: float = 1.0,
        relight: bool = True,
    ) -> None:
        """Queue a rotated (and optionally vertically flipped) Mesh2D blit."""
        self.submit(
            sort_y=sort_y,
            layer=layer,
            draw_fn=lambda screen: self.blit_rotated_mesh(
                screen,
                mesh,
                palette,
                x,
                y,
                scale,
                angle_deg=angle_deg,
                flip_x=flip_x,
                scale_y=scale_y,
                relight=relight,
            ),
        )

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

    def blit_rotated_mesh(
        self,
        screen: pygame.Surface,
        mesh: Mesh2D,
        palette: Palette,
        x: float,
        y: float,
        scale: float,
        angle_deg: float,
        flip_x: bool = False,
        scale_y: float = 1.0,
        relight: bool = True,
    ) -> None:
        """Blit a cached Mesh2D rotated around its pivot (supports vertical flip)."""
        if abs(scale_y) < SCALE_Y_SKIP_THRESHOLD:
            return

        baked = self.surfaces.get_mesh(
            mesh,
            palette,
            scale,
            flip_x=flip_x,
            relight=relight,
        )
        source = baked.surface
        offset_y = baked.offset_y

        if scale_y != 1.0:
            height_factor = abs(scale_y)
            old_h = source.get_height()
            new_h = max(1, int(round(old_h * height_factor)))
            source = pygame.transform.smoothscale(source, (source.get_width(), new_h))
            offset_y *= new_h / old_h

            if scale_y < 0.0:
                source = pygame.transform.flip(source, False, True)
                offset_y = new_h - offset_y

        rotated = pygame.transform.rotozoom(source, angle_deg, 1.0)

        # Rotate the pivot-to-center vector so the grip/collar stays pinned to its socket.
        center_dx = source.get_width() * 0.5 - baked.offset_x
        center_dy = source.get_height() * 0.5 - offset_y
        offset = pygame.Vector2(center_dx, center_dy).rotate(-angle_deg)

        blit_x = x + offset.x - rotated.get_width() * 0.5
        blit_y = y + offset.y - rotated.get_height() * 0.5
        screen.blit(rotated, (blit_x, blit_y))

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
