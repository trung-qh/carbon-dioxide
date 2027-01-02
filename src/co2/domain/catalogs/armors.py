"""Five progressive Albion-inspired armor sets (`tier_1` to `tier_5`) as pure Mesh2D data."""

from dataclasses import dataclass

from ..meshes import Mesh2D, Palette, PolyFacet, mirror_x_poly


@dataclass(frozen=True)
class ArmorSetDef:
    """Static meshes, palette, and limb flags for one progressive armor tier."""

    # Identity and display label
    armor_id: str
    name: str

    # Socket meshes (pelvis, chest, head, optional cape)
    head_mesh: Mesh2D
    chest_mesh: Mesh2D
    pelvis_mesh: Mesh2D
    cape_mesh: Mesh2D | None

    # Shared flat-shading palette (consistent top-left light)
    palette: Palette

    # Optional back-facing meshes (visor-free helm and emblem-free back plate)
    back_head_mesh: Mesh2D | None = None
    back_chest_mesh: Mesh2D | None = None

    # Head visibility flags
    hides_hair: bool = False
    hides_eyes: bool = False

    # Limb styling toggles
    has_boots: bool = True
    has_greaves: bool = False
    has_gauntlets: bool = False


def _split_top_left_quad(
    top_y: float,
    bot_y: float,
    half_top_w: float,
    half_bot_w: float,
    left_role: str = "light",
    right_role: str = "shade",
    outline_role: str | None = "outline",
    stroke: float = 1.0,
) -> tuple[PolyFacet, PolyFacet]:
    """Build left/right flat-shaded facets split along `x = 0` for top-left lighting."""
    left = PolyFacet(
        points=((-half_top_w, top_y), (0.0, top_y), (0.0, bot_y), (-half_bot_w, bot_y)),
        color_role=left_role,
        outline_role=outline_role,
        stroke=stroke,
    )
    right = PolyFacet(
        points=((0.0, top_y), (half_top_w, top_y), (half_bot_w, bot_y), (0.0, bot_y)),
        color_role=right_role,
        outline_role=outline_role,
        stroke=stroke,
    )

    return left, right


# ---------------------------------------------------------------------------
# Tier 1 — Novice Swordsman (padded gambeson, leather straps, open headband)
# ---------------------------------------------------------------------------

def _build_tier_1_armor() -> ArmorSetDef:
    """Build starter padded leather/cloth tunic with headband and no cape."""
    head = Mesh2D(
        mesh_id="armor_head_tier_1",
        facets=(
            PolyFacet(
                points=((-5.0, -7.8), (0.0, -8.3), (0.0, -6.5), (-4.9, -6.1)),
                color_role="trim",
                outline_role="outline",
                stroke=0.9,
            ),
            PolyFacet(
                points=((0.0, -8.3), (5.0, -7.8), (4.9, -6.1), (0.0, -6.5)),
                color_role="shade",
                outline_role="outline",
                stroke=0.9,
            ),
        ),
    )
    chest_left, chest_right = _split_top_left_quad(
        top_y=-11.2,
        bot_y=3.4,
        half_top_w=7.0,
        half_bot_w=4.6,
        left_role="light",
        right_role="base",
    )
    chest = Mesh2D(
        mesh_id="armor_chest_tier_1",
        facets=(
            chest_left,
            chest_right,
            # Crossed novice leather baldric strap
            PolyFacet(
                points=((-5.4, -10.8), (-3.6, -11.0), (4.6, 2.8), (2.8, 3.0)),
                color_role="trim",
                outline_role="outline",
                stroke=0.8,
            ),
            # Simple collar opening
            PolyFacet(
                points=mirror_x_poly(((-2.4, -11.2), (0.0, -11.2), (0.0, -9.0))),
                color_role="cloth",
                outline_role="outline",
                stroke=0.8,
            ),
            # Leather waist belt
            PolyFacet(
                points=((-4.7, 1.4), (4.7, 1.4), (4.6, 3.2), (-4.6, 3.2)),
                color_role="trim",
                outline_role="outline",
                stroke=0.8,
            ),
            PolyFacet(
                points=((-1.1, 1.3), (1.1, 1.3), (1.1, 3.3), (-1.1, 3.3)),
                color_role="metal",
                outline_role="outline",
                stroke=0.7,
            ),
        ),
    )
    pelvis = Mesh2D(
        mesh_id="armor_pelvis_tier_1",
        facets=(
            *_split_top_left_quad(
                top_y=-3.0,
                bot_y=2.8,
                half_top_w=5.4,
                half_bot_w=4.8,
                left_role="base",
                right_role="shade",
            ),
            # Short leather belt flap
            PolyFacet(
                points=((-1.6, -2.6), (1.6, -2.6), (1.4, 1.8), (-1.4, 1.8)),
                color_role="trim",
                outline_role="outline",
                stroke=0.7,
            ),
        ),
    )

    return ArmorSetDef(
        armor_id="tier_1",
        name="Tier 1",
        head_mesh=head,
        chest_mesh=chest,
        pelvis_mesh=pelvis,
        cape_mesh=None,
        palette={
            "light": (146, 130, 108),
            "base": (114, 100, 82),
            "shade": (78, 68, 56),
            "trim": (142, 96, 56),
            "cloth": (72, 66, 58),
            "metal": (158, 166, 178),
            "outline": (36, 32, 28),
        },
        hides_hair=False,
        hides_eyes=False,
        has_boots=True,
        has_greaves=False,
        has_gauntlets=False,
    )


# ---------------------------------------------------------------------------
# Tier 2 — Iron Footman (nasal cap, riveted iron cuirass, small cops, short cloak)
# ---------------------------------------------------------------------------

def _build_tier_2_armor() -> ArmorSetDef:
    """Build brushed iron footman gear with open nasal cap and short slate cloak."""
    back_head_facets = (
        # Left lit iron dome
        PolyFacet(
            points=((-5.6, -6.2), (-4.6, -10.8), (0.0, -12.8), (0.0, -6.6)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        # Right shaded iron dome
        PolyFacet(
            points=((0.0, -12.8), (4.6, -10.8), (5.6, -6.2), (0.0, -6.6)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        # Brow rim band
        PolyFacet(
            points=((-5.8, -6.9), (5.8, -6.9), (5.8, -5.6), (-5.8, -5.6)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
    )
    front_head_facets = (
        # Classic nasal guard bar (leaves eyes clearly visible)
        PolyFacet(
            points=((-0.7, -6.0), (0.7, -6.0), (0.6, -2.8), (-0.6, -2.8)),
            color_role="base",
            outline_role="outline",
            stroke=0.7,
        ),
    )
    head = Mesh2D(
        mesh_id="armor_head_tier_2",
        facets=(*back_head_facets, *front_head_facets),
    )
    chest_left, chest_right = _split_top_left_quad(
        top_y=-11.2,
        bot_y=3.4,
        half_top_w=7.2,
        half_bot_w=4.9,
        left_role="light",
        right_role="base",
    )
    chest_pauldrons = (
        # Small rounded iron shoulder cops
        PolyFacet(
            points=((-8.2, -9.8), (-5.6, -11.4), (-4.8, -7.8), (-7.8, -7.0)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((5.6, -11.4), (8.2, -9.8), (7.8, -7.0), (4.8, -7.8)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
    )
    chest = Mesh2D(
        mesh_id="armor_chest_tier_2",
        facets=(
            *chest_pauldrons,
            chest_left,
            chest_right,
            # Riveted brass-trimmed chest band
            PolyFacet(
                points=((-6.4, -7.2), (6.4, -7.2), (6.0, -5.8), (-6.0, -5.8)),
                color_role="trim",
                outline_role="outline",
                stroke=0.7,
            ),
            # Slate under-belt
            PolyFacet(
                points=((-4.9, 1.3), (4.9, 1.3), (4.8, 3.2), (-4.8, 3.2)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.8,
            ),
            PolyFacet(
                points=((-1.3, 1.2), (1.3, 1.2), (1.3, 3.3), (-1.3, 3.3)),
                color_role="trim",
                outline_role="outline",
                stroke=0.7,
            ),
        ),
    )
    back_chest = Mesh2D(
        mesh_id="armor_chest_back_tier_2",
        facets=(*chest_pauldrons, chest_left, chest_right),
    )
    pelvis = Mesh2D(
        mesh_id="armor_pelvis_tier_2",
        facets=(
            # Dark chainmail skirt edge
            *_split_top_left_quad(
                top_y=-3.0,
                bot_y=3.0,
                half_top_w=5.5,
                half_bot_w=5.2,
                left_role="cloth",
                right_role="shade",
            ),
            # Iron side faulds
            PolyFacet(
                points=((-5.6, -2.4), (-1.8, -2.0), (-2.0, 2.2), (-5.0, 1.8)),
                color_role="base",
                outline_role="outline",
                stroke=0.8,
            ),
            PolyFacet(
                points=((1.8, -2.0), (5.6, -2.4), (5.0, 1.8), (2.0, 2.2)),
                color_role="shade",
                outline_role="outline",
                stroke=0.8,
            ),
        ),
    )
    cape = Mesh2D(
        mesh_id="armor_cape_tier_2",
        facets=(
            PolyFacet(
                points=((-6.0, -9.8), (6.0, -9.8), (7.6, 5.2), (-7.6, 5.2)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.9,
            ),
        ),
        pivot=(0.0, -9.8),
    )
    back_head = Mesh2D(
        mesh_id="armor_head_back_tier_2",
        facets=back_head_facets,
    )

    return ArmorSetDef(
        armor_id="tier_2",
        name="Tier 2",
        head_mesh=head,
        chest_mesh=chest,
        pelvis_mesh=pelvis,
        cape_mesh=cape,
        back_head_mesh=back_head,
        back_chest_mesh=back_chest,
        palette={
            "light": (184, 194, 206),
            "base": (138, 150, 166),
            "shade": (92, 102, 118),
            "trim": (184, 139, 74),
            "cloth": (76, 86, 100),
            "outline": (32, 36, 42),
        },
        hides_hair=True,
        hides_eyes=False,
        has_boots=True,
        has_greaves=True,
        has_gauntlets=False,
    )


# ---------------------------------------------------------------------------
# Tier 3 — Steel Knight (full T-visor helm, cobalt tabard, layered pauldrons)
# ---------------------------------------------------------------------------

def _build_tier_3_armor() -> ArmorSetDef:
    """Build classic Albion-inspired steel knight plate with cobalt tabard and cape."""
    back_head_facets = (
        # Left lit steel helm
        PolyFacet(
            points=((-5.4, -0.4), (-5.8, -8.2), (-3.8, -11.8), (0.0, -13.2), (0.0, 0.8), (-3.6, 0.6)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        # Right shaded steel helm
        PolyFacet(
            points=((0.0, -13.2), (3.8, -11.8), (5.8, -8.2), (5.4, -0.4), (3.6, 0.6), (0.0, 0.8)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        # Brass brow ridge
        PolyFacet(
            points=((-5.6, -7.2), (0.0, -6.2), (5.6, -7.2), (5.4, -5.8), (0.0, -4.8), (-5.4, -5.8)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
    )
    front_head_facets = (
        # Crisp dark T-visor slit
        PolyFacet(
            points=((-4.0, -5.2), (4.0, -5.2), (3.8, -3.9), (0.8, -3.9), (0.8, -0.2), (-0.8, -0.2), (-0.8, -3.9), (-3.8, -3.9)),
            color_role="visor",
            outline_role=None,
        ),
    )
    head = Mesh2D(
        mesh_id="armor_head_tier_3",
        facets=(*back_head_facets, *front_head_facets),
    )
    chest_left, chest_right = _split_top_left_quad(
        top_y=-11.4,
        bot_y=3.5,
        half_top_w=7.4,
        half_bot_w=5.1,
        left_role="light",
        right_role="base",
    )
    chest_pauldrons = (
        # Flanged knight pauldrons with brass lower trim
        PolyFacet(
            points=((-9.2, -9.2), (-6.0, -12.0), (-4.8, -7.6), (-8.8, -5.8)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((-8.8, -6.5), (-4.8, -8.2), (-4.8, -7.2), (-8.8, -5.5)),
            color_role="trim",
            outline_role=None,
        ),
        PolyFacet(
            points=((6.0, -12.0), (9.2, -9.2), (8.8, -5.8), (4.8, -7.6)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((4.8, -8.2), (8.8, -6.5), (8.8, -5.5), (4.8, -7.2)),
            color_role="trim",
            outline_role=None,
        ),
    )
    chest = Mesh2D(
        mesh_id="armor_chest_tier_3",
        facets=(
            *chest_pauldrons,
            chest_left,
            chest_right,
            # Cobalt center surcoat strip
            PolyFacet(
                points=((-1.8, -10.8), (1.8, -10.8), (1.5, 3.2), (-1.5, 3.2)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.7,
            ),
            # Brass waist belt & buckle
            PolyFacet(
                points=((-5.1, 1.3), (5.1, 1.3), (5.0, 3.3), (-5.0, 3.3)),
                color_role="trim",
                outline_role="outline",
                stroke=0.8,
            ),
        ),
    )
    back_chest = Mesh2D(
        mesh_id="armor_chest_back_tier_3",
        facets=(*chest_pauldrons, chest_left, chest_right),
    )
    pelvis = Mesh2D(
        mesh_id="armor_pelvis_tier_3",
        facets=(
            # Cobalt tabard center drop
            PolyFacet(
                points=((-2.1, -2.8), (2.1, -2.8), (2.4, 4.4), (-2.4, 4.4)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.8,
            ),
            # Angled steel hip tassets with brass edges
            PolyFacet(
                points=((-5.8, -2.8), (-1.8, -2.2), (-2.0, 3.0), (-5.2, 2.4)),
                color_role="light",
                outline_role="outline",
                stroke=0.8,
            ),
            PolyFacet(
                points=((1.8, -2.2), (5.8, -2.8), (5.2, 2.4), (2.0, 3.0)),
                color_role="shade",
                outline_role="outline",
                stroke=0.8,
            ),
        ),
    )
    cape = Mesh2D(
        mesh_id="armor_cape_tier_3",
        facets=(
            PolyFacet(
                points=((-6.8, -10.0), (6.8, -10.0), (8.8, 8.8), (-8.8, 8.8)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.9,
            ),
            # Bottom brass hem border
            PolyFacet(
                points=((-8.6, 7.2), (8.6, 7.2), (8.8, 8.8), (-8.8, 8.8)),
                color_role="trim",
                outline_role=None,
            ),
        ),
        pivot=(0.0, -10.0),
    )
    back_head = Mesh2D(
        mesh_id="armor_head_back_tier_3",
        facets=back_head_facets,
    )

    return ArmorSetDef(
        armor_id="tier_3",
        name="Tier 3",
        head_mesh=head,
        chest_mesh=chest,
        pelvis_mesh=pelvis,
        cape_mesh=cape,
        back_head_mesh=back_head,
        back_chest_mesh=back_chest,
        palette={
            "light": (212, 222, 232),
            "base": (158, 172, 192),
            "shade": (102, 116, 136),
            "trim": (212, 164, 76),
            "cloth": (56, 95, 164),
            "visor": (28, 34, 44),
            "outline": (30, 36, 46),
        },
        hides_hair=True,
        hides_eyes=True,
        has_boots=True,
        has_greaves=True,
        has_gauntlets=True,
    )


# ---------------------------------------------------------------------------
# Tier 4 — Heavy Vanguard (gunmetal plate, crimson plume & war cape, gold ridges)
# ---------------------------------------------------------------------------

def _build_tier_4_armor() -> ArmorSetDef:
    """Build heavy gunmetal vanguard plate with crimson plume, gorget, and tiered pauldrons."""
    back_head_facets = (
        # Swept crimson helmet plume
        PolyFacet(
            points=((-1.8, -13.0), (0.2, -17.6), (3.4, -16.8), (5.0, -13.8), (2.2, -12.2)),
            color_role="plume",
            outline_role="outline",
            stroke=0.9,
        ),
        # Left lit sculpted gunmetal helm
        PolyFacet(
            points=((-5.6, -0.2), (-6.0, -8.4), (-4.0, -12.4), (0.0, -13.8), (0.0, 1.0), (-3.8, 0.8)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        # Right shaded gunmetal helm
        PolyFacet(
            points=((0.0, -13.8), (4.0, -12.4), (6.0, -8.4), (5.6, -0.2), (3.8, 0.8), (0.0, 1.0)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        # Gold winged brow crest
        PolyFacet(
            points=((-6.8, -9.2), (-5.4, -7.2), (0.0, -5.6), (5.4, -7.2), (6.8, -9.2), (5.4, -5.6), (0.0, -4.0), (-5.4, -5.6)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
    )
    front_head_facets = (
        # Angular dark visor slit
        PolyFacet(
            points=((-4.4, -4.8), (0.0, -3.4), (4.4, -4.8), (4.0, -3.0), (0.0, -1.8), (-4.0, -3.0)),
            color_role="visor",
            outline_role=None,
        ),
    )
    head = Mesh2D(
        mesh_id="armor_head_tier_4",
        facets=(*back_head_facets, *front_head_facets),
    )
    chest_left, chest_right = _split_top_left_quad(
        top_y=-11.6,
        bot_y=3.6,
        half_top_w=7.8,
        half_bot_w=5.3,
        left_role="light",
        right_role="base",
    )
    chest_pauldrons = (
        # Broad multi-tiered pauldrons with gold ridges
        PolyFacet(
            points=((-10.0, -9.2), (-6.4, -12.6), (-5.0, -7.2), (-9.6, -5.2)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((-10.0, -9.4), (-6.4, -12.8), (-5.8, -11.4), (-9.2, -8.2)),
            color_role="trim",
            outline_role=None,
        ),
        PolyFacet(
            points=((6.4, -12.6), (10.0, -9.2), (9.6, -5.2), (5.0, -7.2)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((6.4, -12.8), (10.0, -9.4), (9.2, -8.2), (5.8, -11.4)),
            color_role="trim",
            outline_role=None,
        ),
    )
    chest = Mesh2D(
        mesh_id="armor_chest_tier_4",
        facets=(
            *chest_pauldrons,
            chest_left,
            chest_right,
            # Heavy steel gorget collar
            PolyFacet(
                points=((-5.4, -12.2), (5.4, -12.2), (4.6, -9.6), (-4.6, -9.6)),
                color_role="trim",
                outline_role="outline",
                stroke=0.8,
            ),
            # Crimson V surcoat chevron
            PolyFacet(
                points=((-3.2, -9.4), (3.2, -9.4), (1.4, 2.8), (-1.4, 2.8)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.8,
            ),
            # Ornate gold belt
            PolyFacet(
                points=((-5.4, 1.2), (5.4, 1.2), (5.3, 3.4), (-5.3, 3.4)),
                color_role="trim",
                outline_role="outline",
                stroke=0.8,
            ),
        ),
    )
    back_chest = Mesh2D(
        mesh_id="armor_chest_back_tier_4",
        facets=(*chest_pauldrons, chest_left, chest_right),
    )
    pelvis = Mesh2D(
        mesh_id="armor_pelvis_tier_4",
        facets=(
            # Crimson war skirt tabard
            PolyFacet(
                points=((-2.4, -2.8), (2.4, -2.8), (3.0, 5.2), (-3.0, 5.2)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.8,
            ),
            # Gold vertical border on skirt
            PolyFacet(
                points=((-0.6, -2.6), (0.6, -2.6), (0.6, 5.0), (-0.6, 5.0)),
                color_role="trim",
                outline_role=None,
            ),
            # Heavy layered gunmetal faulds
            PolyFacet(
                points=((-6.4, -2.8), (-1.9, -2.2), (-2.2, 3.6), (-5.8, 2.8)),
                color_role="light",
                outline_role="outline",
                stroke=0.9,
            ),
            PolyFacet(
                points=((1.9, -2.2), (6.4, -2.8), (5.8, 2.8), (2.2, 3.6)),
                color_role="shade",
                outline_role="outline",
                stroke=0.9,
            ),
        ),
    )
    cape = Mesh2D(
        mesh_id="armor_cape_tier_4",
        facets=(
            PolyFacet(
                points=((-7.6, -10.4), (7.6, -10.4), (10.2, 11.4), (-10.2, 11.4)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.9,
            ),
            PolyFacet(
                points=((-10.0, 9.6), (10.0, 9.6), (10.2, 11.4), (-10.2, 11.4)),
                color_role="trim",
                outline_role=None,
            ),
        ),
        pivot=(0.0, -10.4),
    )
    back_head = Mesh2D(
        mesh_id="armor_head_back_tier_4",
        facets=back_head_facets,
    )

    return ArmorSetDef(
        armor_id="tier_4",
        name="Tier 4",
        head_mesh=head,
        chest_mesh=chest,
        pelvis_mesh=pelvis,
        cape_mesh=cape,
        back_head_mesh=back_head,
        back_chest_mesh=back_chest,
        palette={
            "light": (154, 166, 182),
            "base": (100, 112, 130),
            "shade": (62, 70, 84),
            "trim": (224, 176, 70),
            "cloth": (176, 46, 56),
            "plume": (196, 54, 62),
            "visor": (24, 28, 36),
            "outline": (28, 30, 36),
        },
        hides_hair=True,
        hides_eyes=True,
        has_boots=True,
        has_greaves=True,
        has_gauntlets=True,
    )


# ---------------------------------------------------------------------------
# Tier 5 — Grand Knight (silver-ivory plate, gold filigree, winged crown helm)
# ---------------------------------------------------------------------------

def _build_tier_5_armor() -> ArmorSetDef:
    """Build sovereign silver-ivory & gold grand knight plate with winged crown helm."""
    back_head_facets = (
        # Tall sweeping royal plume
        PolyFacet(
            points=((-2.2, -13.4), (-0.4, -19.2), (3.8, -18.2), (6.0, -14.8), (2.4, -12.6)),
            color_role="plume",
            outline_role="outline",
            stroke=0.9,
        ),
        # Swept side cheek wings in burnished gold
        PolyFacet(
            points=((-5.2, -8.4), (-9.0, -12.8), (-6.8, -5.8), (-4.8, -5.0)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
        PolyFacet(
            points=((5.2, -8.4), (9.0, -12.8), (6.8, -5.8), (4.8, -5.0)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
        # Left lit silver-ivory great helm
        PolyFacet(
            points=((-5.8, -0.2), (-6.2, -8.6), (-4.0, -12.6), (0.0, -14.0), (0.0, 1.0), (-3.9, 0.8)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        # Right shaded silver-ivory great helm
        PolyFacet(
            points=((0.0, -14.0), (4.0, -12.6), (6.2, -8.6), (5.8, -0.2), (3.9, 0.8), (0.0, 1.0)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        # Gold crown band across the brow
        PolyFacet(
            points=((-5.8, -9.8), (-4.4, -12.2), (-2.2, -10.6), (0.0, -13.2), (2.2, -10.6), (4.4, -12.2), (5.8, -9.8), (5.8, -8.2), (-5.8, -8.2)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
    )
    front_head_facets = (
        # Crisp dark visor slit
        PolyFacet(
            points=((-4.6, -5.0), (0.0, -3.6), (4.6, -5.0), (4.2, -3.1), (0.0, -1.9), (-4.2, -3.1)),
            color_role="visor",
            outline_role=None,
        ),
    )
    head = Mesh2D(
        mesh_id="armor_head_tier_5",
        facets=(*back_head_facets, *front_head_facets),
    )
    chest_left, chest_right = _split_top_left_quad(
        top_y=-11.8,
        bot_y=3.6,
        half_top_w=8.0,
        half_bot_w=5.5,
        left_role="light",
        right_role="base",
    )
    chest_pauldrons = (
        # Upright sovereign haute-piece neck fins
        PolyFacet(
            points=((-6.8, -11.4), (-7.8, -15.2), (-4.6, -12.6), (-4.8, -10.6)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
        PolyFacet(
            points=((6.8, -11.4), (7.8, -15.2), (4.6, -12.6), (4.8, -10.6)),
            color_role="trim",
            outline_role="outline",
            stroke=0.8,
        ),
        # Grand layered wing pauldrons
        PolyFacet(
            points=((-10.8, -9.0), (-6.8, -13.0), (-5.2, -6.8), (-10.2, -4.4)),
            color_role="light",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((-10.8, -9.2), (-6.8, -13.2), (-6.0, -11.6), (-10.0, -7.8)),
            color_role="trim",
            outline_role=None,
        ),
        PolyFacet(
            points=((6.8, -13.0), (10.8, -9.0), (10.2, -4.4), (5.2, -6.8)),
            color_role="shade",
            outline_role="outline",
            stroke=0.9,
        ),
        PolyFacet(
            points=((6.8, -13.2), (10.8, -9.2), (10.0, -7.8), (6.0, -11.6)),
            color_role="trim",
            outline_role=None,
        ),
    )
    chest = Mesh2D(
        mesh_id="armor_chest_tier_5",
        facets=(
            *chest_pauldrons,
            chest_left,
            chest_right,
            # Royal blue sculpted chest shield & gold V-trim
            PolyFacet(
                points=((-3.6, -9.8), (3.6, -9.8), (0.0, -0.8)),
                color_role="cloth",
                outline_role="trim",
                stroke=1.2,
            ),
            # Gold waist girdle
            PolyFacet(
                points=((-5.6, 1.0), (5.6, 1.0), (5.4, 3.5), (-5.4, 3.5)),
                color_role="trim",
                outline_role="outline",
                stroke=0.9,
            ),
        ),
    )
    back_chest = Mesh2D(
        mesh_id="armor_chest_back_tier_5",
        facets=(*chest_pauldrons, chest_left, chest_right),
    )
    pelvis = Mesh2D(
        mesh_id="armor_pelvis_tier_5",
        facets=(
            # Royal blue sovereign tabard sash
            PolyFacet(
                points=((-2.6, -2.8), (2.6, -2.8), (3.3, 6.2), (0.0, 7.2), (-3.3, 6.2)),
                color_role="cloth",
                outline_role="trim",
                stroke=1.0,
            ),
            # Gilded overlapping grand tassets
            PolyFacet(
                points=((-6.8, -2.8), (-2.0, -2.2), (-2.4, 4.0), (-6.2, 3.2)),
                color_role="light",
                outline_role="outline",
                stroke=0.9,
            ),
            PolyFacet(
                points=((-6.2, 2.2), (-2.3, 3.0), (-2.4, 4.0), (-6.2, 3.2)),
                color_role="trim",
                outline_role=None,
            ),
            PolyFacet(
                points=((2.0, -2.2), (6.8, -2.8), (6.2, 3.2), (2.4, 4.0)),
                color_role="shade",
                outline_role="outline",
                stroke=0.9,
            ),
            PolyFacet(
                points=((2.3, 3.0), (6.2, 2.2), (6.2, 3.2), (2.4, 4.0)),
                color_role="trim",
                outline_role=None,
            ),
        ),
    )
    cape = Mesh2D(
        mesh_id="armor_cape_tier_5",
        facets=(
            PolyFacet(
                points=((-8.4, -10.8), (8.4, -10.8), (11.4, 13.0), (-11.4, 13.0)),
                color_role="cloth",
                outline_role="outline",
                stroke=0.9,
            ),
            # Side & bottom gold mantle borders
            PolyFacet(
                points=((-8.4, -10.8), (-6.8, -10.8), (-9.6, 13.0), (-11.4, 13.0)),
                color_role="trim",
                outline_role=None,
            ),
            PolyFacet(
                points=((6.8, -10.8), (8.4, -10.8), (11.4, 13.0), (9.6, 13.0)),
                color_role="trim",
                outline_role=None,
            ),
            PolyFacet(
                points=((-11.2, 11.2), (11.2, 11.2), (11.4, 13.0), (-11.4, 13.0)),
                color_role="trim",
                outline_role=None,
            ),
        ),
        pivot=(0.0, -10.8),
    )
    back_head = Mesh2D(
        mesh_id="armor_head_back_tier_5",
        facets=back_head_facets,
    )

    return ArmorSetDef(
        armor_id="tier_5",
        name="Tier 5",
        head_mesh=head,
        chest_mesh=chest,
        pelvis_mesh=pelvis,
        cape_mesh=cape,
        back_head_mesh=back_head,
        back_chest_mesh=back_chest,
        palette={
            "light": (238, 244, 250),
            "base": (188, 202, 219),
            "shade": (124, 142, 166),
            "trim": (240, 194, 75),
            "cloth": (44, 88, 184),
            "plume": (44, 88, 184),
            "visor": (24, 34, 52),
            "outline": (30, 40, 58),
        },
        hides_hair=True,
        hides_eyes=True,
        has_boots=True,
        has_greaves=True,
        has_gauntlets=True,
    )


# Ordered armor catalog from novice swordsman (tier_1) to grand knight (tier_5)
ARMOR_ORDER: tuple[str, ...] = ("tier_1", "tier_2", "tier_3", "tier_4", "tier_5")

ARMORS: dict[str, ArmorSetDef] = {
    "tier_1": _build_tier_1_armor(),
    "tier_2": _build_tier_2_armor(),
    "tier_3": _build_tier_3_armor(),
    "tier_4": _build_tier_4_armor(),
    "tier_5": _build_tier_5_armor(),
}
