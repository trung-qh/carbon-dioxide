"""Zone color palettes and ground tile theme definitions."""

from dataclasses import dataclass

from ..meshes import Color


@dataclass(frozen=True)
class ZoneDef:
    """Visual palette defining a zone's background and isometric ground tiles."""

    # Identifier
    zone_id: str

    # Background and isometric tile palette
    bg_color: Color
    tile_light: Color
    tile_dark: Color
    grid_line: Color


ZONES: dict[str, ZoneDef] = {
    "test": ZoneDef(
        zone_id="test",
        bg_color=(25, 34, 30),
        tile_light=(31, 41, 36),
        tile_dark=(28, 38, 33),
        grid_line=(36, 48, 42),
    ),
}

DEFAULT_ZONE: ZoneDef = ZONES["test"]
