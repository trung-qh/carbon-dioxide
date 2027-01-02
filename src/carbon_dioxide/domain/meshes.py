"""Pure geometric mesh definitions with zero rendering or ECS dependencies."""

from dataclasses import dataclass

# Geometry and color type aliases
Point2D = tuple[float, float]
Color = tuple[int, int, int]
Palette = dict[str, Color]


@dataclass(frozen=True)
class PolyFacet:
    """Single flat-shaded polygon facet referencing color roles from a Palette."""

    points: tuple[Point2D, ...]
    color_role: str
    outline_role: str | None = None
    stroke: float = 1.0


@dataclass(frozen=True)
class Mesh2D:
    """Immutable collection of polygon facets anchored around a local pivot point."""

    mesh_id: str
    facets: tuple[PolyFacet, ...]
    pivot: Point2D = (0.0, 0.0)


def mirror_y_poly(half_pts: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
    """Mirror upper-half points (`y <= 0`) across `y = 0` to close a symmetric polygon."""
    lower = tuple(
        (x, -y)
        for x, y in reversed(half_pts)
        if y < 0.0
    )

    return half_pts + lower


def mirror_x_poly(half_pts: tuple[Point2D, ...]) -> tuple[Point2D, ...]:
    """Mirror left-half points (`x <= 0`) across `x = 0` to close a symmetric polygon."""
    right = tuple(
        (-x, y)
        for x, y in reversed(half_pts)
        if x < 0.0
    )

    return half_pts + right
