"""Pure mesh definition for the single test standard longsword."""

from ..meshes import Mesh2D, Palette, PolyFacet

# Authored pointing along +X with grip centered at pivot (0, 0) for direct angle rotation.
STANDARD_LONGSWORD_MESH = Mesh2D(
    mesh_id="standard_longsword",
    facets=(
        # Steel pommel at the end of the grip
        PolyFacet(
            points=((-7.6, 0.0), (-5.8, -1.6), (-4.0, 0.0), (-5.8, 1.6)),
            color_role="guard",
            outline_role="outline",
            stroke=1.0,
        ),
        # Wrapped leather handle centered on the hand socket
        PolyFacet(
            points=((-4.4, -1.1), (1.8, -1.1), (1.8, 1.1), (-4.4, 1.1)),
            color_role="grip",
            outline_role="outline",
            stroke=1.0,
        ),
        # Simple steel crossguard
        PolyFacet(
            points=((1.6, -4.8), (3.4, -4.8), (3.4, 4.8), (1.6, 4.8)),
            color_role="guard",
            outline_role="outline",
            stroke=1.0,
        ),
        # Upper beveled blade edge (lit)
        PolyFacet(
            points=((3.4, -2.0), (22.5, -1.5), (27.5, 0.0), (3.4, 0.0)),
            color_role="light",
            outline_role="outline",
            stroke=1.0,
        ),
        # Lower beveled blade edge (shaded)
        PolyFacet(
            points=((3.4, 0.0), (27.5, 0.0), (22.5, 1.5), (3.4, 2.0)),
            color_role="shade",
            outline_role="outline",
            stroke=1.0,
        ),
    ),
    pivot=(0.0, 0.0),
)

STANDARD_LONGSWORD_PALETTE: Palette = {
    "light": (222, 232, 240),
    "base": (168, 182, 194),
    "shade": (118, 132, 146),
    "guard": (152, 134, 96),
    "grip": (92, 62, 42),
    "outline": (34, 38, 44),
}
