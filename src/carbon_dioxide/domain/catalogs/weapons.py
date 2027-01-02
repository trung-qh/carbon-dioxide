"""Five progressive classic fantasy swords (`tier_1` to `tier_5`) as pure Mesh2D data."""

from dataclasses import dataclass

from ..meshes import Mesh2D, Palette, PolyFacet, mirror_y_poly


@dataclass(frozen=True)
class WeaponDef:
    """Static mesh, palette, and display name for one weapon tier."""

    weapon_id: str
    name: str
    mesh: Mesh2D
    palette: Palette


def _build_tier_1_mesh() -> Mesh2D:
    """Build the short weathered iron starter sword with flat bar guard."""
    blade_top = (
        (2.4, -2.8),
        (26.0, -2.4),
        (33.4, 0.0),
        (2.4, 0.0),
    )
    blade_bot = (
        (2.4, 0.0),
        (33.4, 0.0),
        (26.0, 2.4),
        (2.4, 2.8),
    )
    guard = mirror_y_poly(((1.2, -5.5), (3.0, -5.5), (3.0, 0.0), (1.2, 0.0)))
    grip = mirror_y_poly(((-4.6, -1.2), (1.4, -1.2), (1.4, 0.0), (-4.6, 0.0)))
    pommel = mirror_y_poly(((-7.0, 0.0), (-6.4, -1.3), (-5.4, -1.6), (-4.4, -1.2), (-4.0, 0.0)))

    return Mesh2D(
        mesh_id="sword_tier_1",
        facets=(
            PolyFacet(pommel, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(grip, color_role="grip", outline_role="outline", stroke=1.0),
            PolyFacet(guard, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(blade_top, color_role="light", outline_role="outline", stroke=1.0),
            PolyFacet(blade_bot, color_role="shade", outline_role="outline", stroke=1.0),
        ),
        pivot=(0.0, 0.0),
    )


def _build_tier_2_mesh() -> Mesh2D:
    """Build the polished steel sword with fuller and shallow V-guard."""
    blade_top = (
        (2.5, -2.9),
        (26.6, -2.4),
        (34.2, 0.0),
        (2.5, 0.0),
    )
    blade_bot = (
        (2.5, 0.0),
        (34.2, 0.0),
        (26.6, 2.4),
        (2.5, 2.9),
    )
    fuller = mirror_y_poly(((4.0, -0.9), (24.5, -0.55), (27.0, 0.0)))
    guard = mirror_y_poly((
        (1.0, 0.0),
        (2.2, -5.65),
        (3.8, -5.5),
        (3.0, -1.8),
        (3.1, 0.0),
    ))
    grip = mirror_y_poly(((-4.6, -1.25), (1.4, -1.25), (1.4, 0.0), (-4.6, 0.0)))
    pommel = mirror_y_poly(((-7.0, 0.0), (-5.5, -1.8), (-4.0, 0.0)))

    return Mesh2D(
        mesh_id="sword_tier_2",
        facets=(
            PolyFacet(pommel, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(grip, color_role="grip", outline_role="outline", stroke=1.0),
            PolyFacet(blade_top, color_role="light", outline_role="outline", stroke=1.0),
            PolyFacet(blade_bot, color_role="shade", outline_role="outline", stroke=1.0),
            PolyFacet(fuller, color_role="base", outline_role=None),
            PolyFacet(guard, color_role="guard", outline_role="outline", stroke=1.0),
        ),
        pivot=(0.0, 0.0),
    )


def _build_tier_3_mesh() -> Mesh2D:
    """Build the silver-white sword with stepped ricasso and swept crimson/gold guard."""
    blade_top = (
        (2.6, -3.0),
        (7.2, -3.0),
        (8.0, -2.5),
        (27.2, -2.35),
        (35.0, 0.0),
        (2.6, 0.0),
    )
    blade_bot = (
        (2.6, 0.0),
        (35.0, 0.0),
        (27.2, 2.35),
        (8.0, 2.5),
        (7.2, 3.0),
        (2.6, 3.0),
    )
    fuller_top = (
        (4.4, -1.1),
        (25.2, -0.7),
        (28.0, 0.0),
        (4.4, 0.0),
    )
    fuller_bot = (
        (4.4, 0.0),
        (28.0, 0.0),
        (25.2, 0.7),
        (4.4, 1.1),
    )
    guard = mirror_y_poly((
        (0.9, 0.0),
        (1.6, -2.0),
        (0.8, -4.4),
        (2.6, -5.8),
        (4.4, -5.1),
        (3.2, -3.0),
        (3.4, 0.0),
    ))
    inlay = mirror_y_poly(((1.2, 0.0), (2.4, -1.4), (3.6, 0.0)))
    grip = mirror_y_poly(((-4.7, -1.3), (1.3, -1.3), (1.3, 0.0), (-4.7, 0.0)))
    pommel = mirror_y_poly(((-7.0, 0.0), (-6.0, -2.0), (-4.3, -1.5), (-4.0, 0.0)))

    return Mesh2D(
        mesh_id="sword_tier_3",
        facets=(
            PolyFacet(pommel, color_role="accent", outline_role="outline", stroke=1.0),
            PolyFacet(grip, color_role="grip", outline_role="outline", stroke=1.0),
            PolyFacet(blade_top, color_role="light", outline_role="outline", stroke=1.0),
            PolyFacet(blade_bot, color_role="shade", outline_role="outline", stroke=1.0),
            PolyFacet(fuller_top, color_role="base", outline_role=None),
            PolyFacet(fuller_bot, color_role="light", outline_role=None),
            PolyFacet(guard, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(inlay, color_role="accent", outline_role="outline", stroke=0.8),
        ),
        pivot=(0.0, 0.0),
    )


def _build_tier_4_mesh() -> Mesh2D:
    """Build the subtly flared dark gunmetal sword with teal fuller and horned gold guard."""
    blade_top = (
        (2.6, -2.75),
        (9.0, -2.6),
        (22.0, -3.05),
        (27.8, -2.55),
        (35.8, 0.0),
        (2.6, 0.0),
    )
    blade_bot = (
        (2.6, 0.0),
        (35.8, 0.0),
        (27.8, 2.55),
        (22.0, 3.05),
        (9.0, 2.6),
        (2.6, 2.75),
    )
    core_fuller = mirror_y_poly((
        (4.0, -0.85),
        (22.5, -0.95),
        (29.8, 0.0),
    ))
    guard = mirror_y_poly((
        (0.7, 0.0),
        (1.6, -2.0),
        (0.5, -4.8),
        (3.0, -5.9),
        (5.5, -5.4),
        (3.6, -3.8),
        (3.5, 0.0),
    ))
    collar = mirror_y_poly(((1.2, 0.0), (2.6, -1.6), (4.0, 0.0)))
    grip = mirror_y_poly(((-4.7, -1.35), (1.3, -1.35), (1.3, 0.0), (-4.7, 0.0)))
    pommel = mirror_y_poly(((-7.0, 0.0), (-6.1, -2.2), (-4.4, -1.6), (-4.0, 0.0)))

    return Mesh2D(
        mesh_id="sword_tier_4",
        facets=(
            PolyFacet(pommel, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(grip, color_role="grip", outline_role="outline", stroke=1.0),
            PolyFacet(blade_top, color_role="light", outline_role="outline", stroke=1.0),
            PolyFacet(blade_bot, color_role="shade", outline_role="outline", stroke=1.0),
            PolyFacet(core_fuller, color_role="accent", outline_role=None),
            PolyFacet(guard, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(collar, color_role="accent", outline_role="outline", stroke=0.8),
        ),
        pivot=(0.0, 0.0),
    )


def _build_tier_5_mesh() -> Mesh2D:
    """Build the celestial sword with wide ricasso, 3-tone fuller, and winged royal guard."""
    blade_top = (
        (2.6, -3.1),
        (8.0, -2.95),
        (10.0, -2.55),
        (27.8, -2.45),
        (36.4, 0.0),
        (2.6, 0.0),
    )
    blade_bot = (
        (2.6, 0.0),
        (36.4, 0.0),
        (27.8, 2.45),
        (10.0, 2.55),
        (8.0, 2.95),
        (2.6, 3.1),
    )
    fuller_mid = mirror_y_poly((
        (4.2, -1.45),
        (10.2, -1.2),
        (26.5, -0.95),
        (30.6, 0.0),
    ))
    fuller_core = mirror_y_poly((
        (5.0, -0.65),
        (24.0, -0.45),
        (28.4, 0.0),
    ))
    guard_wings = mirror_y_poly((
        (0.5, 0.0),
        (1.5, -2.1),
        (-0.2, -4.9),
        (2.4, -6.0),
        (6.4, -5.2),
        (4.3, -3.6),
        (3.6, -2.0),
        (4.0, 0.0),
    ))
    guard_trim = mirror_y_poly((
        (1.3, 0.0),
        (2.2, -2.8),
        (4.2, -4.8),
        (3.4, -3.0),
        (3.3, 0.0),
    ))
    crest_jewel = mirror_y_poly(((1.2, 0.0), (2.5, -1.5), (3.8, 0.0)))
    grip = mirror_y_poly(((-4.7, -1.35), (1.2, -1.35), (1.2, 0.0), (-4.7, 0.0)))
    pommel = mirror_y_poly(((-7.0, 0.0), (-6.3, -2.4), (-4.4, -1.7), (-4.0, 0.0)))

    return Mesh2D(
        mesh_id="sword_tier_5",
        facets=(
            PolyFacet(pommel, color_role="accent", outline_role="outline", stroke=1.0),
            PolyFacet(grip, color_role="grip", outline_role="outline", stroke=1.0),
            PolyFacet(blade_top, color_role="light", outline_role="outline", stroke=1.0),
            PolyFacet(blade_bot, color_role="shade", outline_role="outline", stroke=1.0),
            PolyFacet(fuller_mid, color_role="base", outline_role=None),
            PolyFacet(fuller_core, color_role="light", outline_role=None),
            PolyFacet(guard_wings, color_role="guard", outline_role="outline", stroke=1.0),
            PolyFacet(guard_trim, color_role="accent", outline_role=None),
            PolyFacet(crest_jewel, color_role="jewel", outline_role="outline", stroke=0.8),
        ),
        pivot=(0.0, 0.0),
    )


# Ordered sword catalog from humble starter blade (tier_1) to celestial sword (tier_5)
WEAPON_ORDER: tuple[str, ...] = ("tier_1", "tier_2", "tier_3", "tier_4", "tier_5")

WEAPONS: dict[str, WeaponDef] = {
    "tier_1": WeaponDef(
        weapon_id="tier_1",
        name="Tier 1",
        mesh=_build_tier_1_mesh(),
        palette={
            "light": (184, 190, 200),
            "base": (142, 150, 164),
            "shade": (100, 108, 122),
            "guard": (180, 123, 68),
            "accent": (212, 160, 104),
            "grip": (112, 74, 46),
            "outline": (38, 40, 46),
        },
    ),
    "tier_2": WeaponDef(
        weapon_id="tier_2",
        name="Tier 2",
        mesh=_build_tier_2_mesh(),
        palette={
            "light": (220, 230, 242),
            "base": (168, 184, 204),
            "shade": (116, 132, 154),
            "guard": (207, 160, 74),
            "accent": (232, 196, 114),
            "grip": (36, 48, 76),
            "outline": (34, 40, 50),
        },
    ),
    "tier_3": WeaponDef(
        weapon_id="tier_3",
        name="Tier 3",
        mesh=_build_tier_3_mesh(),
        palette={
            "light": (237, 244, 252),
            "base": (188, 200, 216),
            "shade": (132, 146, 166),
            "guard": (200, 62, 72),
            "accent": (228, 184, 82),
            "grip": (138, 38, 48),
            "outline": (36, 36, 44),
        },
    ),
    "tier_4": WeaponDef(
        weapon_id="tier_4",
        name="Tier 4",
        mesh=_build_tier_4_mesh(),
        palette={
            "light": (104, 116, 136),
            "base": (66, 74, 88),
            "shade": (40, 46, 56),
            "guard": (240, 196, 72),
            "accent": (82, 232, 200),
            "grip": (46, 54, 68),
            "outline": (22, 26, 32),
        },
    ),
    "tier_5": WeaponDef(
        weapon_id="tier_5",
        name="Tier 5",
        mesh=_build_tier_5_mesh(),
        palette={
            "light": (245, 250, 255),
            "base": (184, 220, 250),
            "shade": (120, 168, 216),
            "guard": (59, 110, 232),
            "accent": (245, 200, 76),
            "jewel": (56, 218, 138),
            "grip": (42, 62, 132),
            "outline": (30, 44, 72),
        },
    ),
}
