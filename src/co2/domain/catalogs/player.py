"""Three-tone flat-shaded low-poly Mesh2D definitions for the base player."""

from ..meshes import Mesh2D, PolyFacet

# All meshes are authored for a consistent top-left light source.

# Compact SFW briefs / pelvis anchored at hip_socket (0, 0)
BASE_PELVIS_MESH = Mesh2D(
    mesh_id="base_pelvis",
    facets=(
        # Left lower pelvis
        PolyFacet(
            points=((-5.2, -2.2), (0.0, -2.8), (0.0, 2.8), (-3.8, 2.2)),
            color_role="base",
        ),
        # Right lower pelvis shadow
        PolyFacet(
            points=((0.0, -2.8), (5.2, -2.2), (3.8, 2.2), (0.0, 2.8)),
            color_role="shade",
        ),
        # Left waistband highlight facing the top-left light
        PolyFacet(
            points=((-5.2, -2.4), (0.0, -3.1), (0.0, -1.9), (-4.9, -1.2)),
            color_role="light",
        ),
        # Right waistband mid-tone
        PolyFacet(
            points=((0.0, -3.1), (5.2, -2.4), (4.9, -1.2), (0.0, -1.9)),
            color_role="base",
        ),
    ),
)

# Bare athletic torso anchored at torso_socket (0, 0) near the lower chest
BASE_TORSO_MESH = Mesh2D(
    mesh_id="base_torso",
    facets=(
        # Left upper chest and shoulder highlight
        PolyFacet(
            points=((-6.8, -10.0), (-1.2, -11.4), (0.0, -4.6), (-5.4, -3.6)),
            color_role="light",
        ),
        # Right upper chest mid-tone
        PolyFacet(
            points=((-1.2, -11.4), (6.8, -9.8), (5.4, -3.6), (0.0, -4.6)),
            color_role="base",
        ),
        # Left midriff / waist taper
        PolyFacet(
            points=((-5.4, -3.6), (0.0, -4.6), (0.0, 3.6), (-4.2, 2.8)),
            color_role="base",
        ),
        # Right midriff shadow plane
        PolyFacet(
            points=((0.0, -4.6), (5.4, -3.6), (4.2, 2.8), (0.0, 3.6)),
            color_role="shade",
        ),
        # Cast shadow under the head and chin
        PolyFacet(
            points=((-2.1, -11.2), (0.0, -12.8), (2.1, -11.2), (0.0, -10.4)),
            color_role="shade",
        ),
    ),
)

# Faceted head anchored at head_socket (0, 0) near the chin/neck base
BASE_HEAD_MESH = Mesh2D(
    mesh_id="base_head",
    facets=(
        # Left forehead / temple highlight
        PolyFacet(
            points=((-4.8, -8.5), (0.0, -10.2), (0.6, -4.2), (-4.4, -4.0)),
            color_role="light",
        ),
        # Right forehead / cheek mid-tone
        PolyFacet(
            points=((0.0, -10.2), (4.8, -8.5), (4.6, -4.0), (0.6, -4.2)),
            color_role="base",
        ),
        # Left jaw plane
        PolyFacet(
            points=((-4.4, -4.0), (0.6, -4.2), (0.2, 0.8), (-2.8, -0.5)),
            color_role="base",
        ),
        # Right jaw shadow plane
        PolyFacet(
            points=((0.6, -4.2), (4.6, -4.0), (3.0, -0.5), (0.2, 0.8)),
            color_role="shade",
        ),
    ),
)

# Directional swept hair cap (+X is front) anchored at head_socket (0, 0)
BASE_HAIR_MESH = Mesh2D(
    mesh_id="base_hair",
    facets=(
        # Top-left crown highlight facing the light
        PolyFacet(
            points=((-4.6, -9.8), (0.4, -12.6), (5.2, -11.2), (3.2, -7.8), (-2.8, -7.8)),
            color_role="light",
        ),
        # Left back-side volume (mid-tone so it matches the lit side of the head)
        PolyFacet(
            points=((-5.8, -8.2), (-4.6, -9.8), (-2.8, -7.8), (-3.8, -3.6), (-5.8, -4.8)),
            color_role="base",
        ),
        # Main top/side hair sweep
        PolyFacet(
            points=((-2.8, -7.8), (3.2, -7.8), (5.8, -8.4), (5.2, -6.2), (-1.4, -5.8), (-3.8, -3.6)),
            color_role="base",
        ),
        # Right lower fringe in shadow
        PolyFacet(
            points=((2.4, -7.6), (5.2, -6.2), (4.2, -5.2), (1.8, -6.2)),
            color_role="shade",
        ),
    ),
)
