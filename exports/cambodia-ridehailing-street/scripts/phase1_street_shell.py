"""
Phase 1: Cambodia Ride-Hailing Economic Artery — Street Shell, 5 Storefronts & Signage
Run headlessly in Blender 4.x:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    /Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street/scripts/phase1_street_shell.py
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

BASE_DIR = "/Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street"
TEX_DIR = os.path.join(BASE_DIR, "textures")
PREV_DIR = os.path.join(BASE_DIR, "previews")
BLEND_OUT = os.path.join(BASE_DIR, "cambodia_ridehailing_street_phase1.blend")

os.makedirs(PREV_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Scene Reset & Collection Helpers
# ---------------------------------------------------------------------------
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 576  # 24 seconds @ 24 fps
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'

    # EEVEE Next in Blender 4.2+ (fallback to EEVEE)
    try:
        scene.render.engine = 'BLENDER_EEVEE_NEXT'
    except Exception:
        scene.render.engine = 'BLENDER_EEVEE'

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    return scene


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


# ---------------------------------------------------------------------------
# Material Helpers
# ---------------------------------------------------------------------------
MAT_CACHE = {}


def make_mat(name, color, roughness=0.75, metallic=0.0, emission=None, emission_strength=0.0, alpha=1.0):
    if name in MAT_CACHE:
        return MAT_CACHE[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'
    if emission is not None and emission_strength > 0.0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
    MAT_CACHE[name] = mat
    return mat


def make_image_sign_mat(name, img_path, roughness=0.42, emission_strength=0.18):
    if name in MAT_CACHE:
        return MAT_CACHE[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexImage")
    img = bpy.data.images.load(img_path, check_existing=True)
    img.colorspace_settings.name = 'sRGB'
    tex.image = img
    tex.extension = 'EXTEND'
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs and emission_strength > 0.0:
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    MAT_CACHE[name] = mat
    return mat


# ---------------------------------------------------------------------------
# Geometry Primitives
# ---------------------------------------------------------------------------
def add_box(name, size, loc, col, mat, rot=(0.0, 0.0, 0.0), bevel=0.0):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect='EDGES', clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    return link_obj(obj, col)


def add_cylinder(name, radius, depth, loc, col, mat, vertices=20, rot=(0.0, 0.0, 0.0)):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=vertices,
        radius1=radius,
        radius2=radius,
        depth=depth,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    return link_obj(obj, col)


def add_sign_panel(name, width, height, loc, col, mat, thickness=0.08, frame_mat=None):
    """Creates a clean front-facing (-Y) UV-mapped signboard with optional backing box."""
    if frame_mat is not None:
        add_box(
            name + "_Backing",
            (width + 0.08, thickness, height + 0.08),
            (loc[0], loc[1] + thickness * 0.52, loc[2]),
            col,
            frame_mat,
            bevel=0.01,
        )

    mesh = bpy.data.meshes.new(name + "_Mesh")
    hw, hh = width * 0.5, height * 0.5
    # Facing -Y: bottom-left (-hw, 0, -hh), bottom-right (+hw, 0, -hh), top-right (+hw, 0, +hh), top-left (-hw, 0, +hh)
    verts = [(-hw, 0.0, -hh), (hw, 0.0, -hh), (hw, 0.0, hh), (-hw, 0.0, hh)]
    faces = [(0, 1, 2, 3)]
    mesh.from_pydata(verts, [], faces)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop_idx, uv in enumerate(uvs):
        uv_layer.data[loop_idx].uv = uv
    mesh.update()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    return link_obj(obj, col)


def add_window_grid(prefix, center_x, front_y, base_z, width, height, cols, rows, col, frame_mat, glass_mat):
    add_box(f"{prefix}_Glass", (width - 0.08, 0.04, height - 0.08), (center_x, front_y + 0.03, base_z + height * 0.5), col, glass_mat)
    t = 0.06
    # Outer frame
    add_box(f"{prefix}_FrameTop", (width, 0.09, t), (center_x, front_y, base_z + height - t * 0.5), col, frame_mat)
    add_box(f"{prefix}_FrameBot", (width, 0.09, t), (center_x, front_y, base_z + t * 0.5), col, frame_mat)
    add_box(f"{prefix}_FrameL", (t, 0.09, height), (center_x - width * 0.5 + t * 0.5, front_y, base_z + height * 0.5), col, frame_mat)
    add_box(f"{prefix}_FrameR", (t, 0.09, height), (center_x + width * 0.5 - t * 0.5, front_y, base_z + height * 0.5), col, frame_mat)
    for c in range(1, cols):
        mx = center_x - width * 0.5 + (width / cols) * c
        add_box(f"{prefix}_MullionV_{c}", (0.045, 0.08, height), (mx, front_y, base_z + height * 0.5), col, frame_mat)
    for r in range(1, rows):
        mz = base_z + (height / rows) * r
        add_box(f"{prefix}_MullionH_{r}", (width, 0.08, 0.045), (center_x, front_y, mz), col, frame_mat)


# ---------------------------------------------------------------------------
# Palette
# ---------------------------------------------------------------------------
def build_palette():
    return {
        "asphalt": make_mat("Mat_Asphalt", (0.14, 0.145, 0.155), roughness=0.88),
        "lane_white": make_mat("Mat_LaneWhite", (0.86, 0.85, 0.80), roughness=0.65),
        "curb_concrete": make_mat("Mat_CurbConcrete", (0.52, 0.51, 0.48), roughness=0.85),
        "curb_yellow": make_mat("Mat_CurbYellow", (0.76, 0.60, 0.16), roughness=0.72),
        "sidewalk": make_mat("Mat_SidewalkTile", (0.64, 0.61, 0.56), roughness=0.82),
        "sidewalk_accent": make_mat("Mat_SidewalkAccent", (0.55, 0.51, 0.46), roughness=0.84),
        "plaster_cream": make_mat("Mat_PlasterCream", (0.84, 0.80, 0.72), roughness=0.82),
        "plaster_warm": make_mat("Mat_PlasterWarm", (0.78, 0.72, 0.62), roughness=0.84),
        "plaster_ochre": make_mat("Mat_PlasterOchre", (0.76, 0.67, 0.50), roughness=0.82),
        "plaster_sage": make_mat("Mat_PlasterSage", (0.66, 0.72, 0.67), roughness=0.84),
        "plaster_white": make_mat("Mat_PlasterWhite", (0.91, 0.90, 0.88), roughness=0.75),
        "travertine": make_mat("Mat_Travertine", (0.83, 0.79, 0.73), roughness=0.58),
        "stone_dark": make_mat("Mat_StoneDark", (0.24, 0.24, 0.26), roughness=0.62),
        "concrete_raw": make_mat("Mat_ConcreteRaw", (0.46, 0.45, 0.43), roughness=0.88),
        "metal_dark": make_mat("Mat_MetalDark", (0.16, 0.17, 0.19), roughness=0.45, metallic=0.72),
        "metal_steel": make_mat("Mat_MetalSteel", (0.70, 0.72, 0.74), roughness=0.28, metallic=0.88),
        "metal_corrugated": make_mat("Mat_Corrugated", (0.48, 0.53, 0.58), roughness=0.52, metallic=0.58),
        "bronze": make_mat("Mat_Bronze", (0.24, 0.20, 0.15), roughness=0.38, metallic=0.75),
        "wood_warm": make_mat("Mat_WoodWarm", (0.42, 0.26, 0.14), roughness=0.72),
        "wood_dark": make_mat("Mat_WoodDark", (0.24, 0.14, 0.08), roughness=0.74),
        "glass_shop": make_mat("Mat_GlassShop", (0.36, 0.48, 0.54), roughness=0.10, metallic=0.15, alpha=0.42),
        "glass_tinted": make_mat("Mat_GlassTinted", (0.16, 0.24, 0.30), roughness=0.08, metallic=0.22, alpha=0.55),
        "awning_red": make_mat("Mat_AwningRed", (0.64, 0.16, 0.14), roughness=0.78),
        "awning_cream": make_mat("Mat_AwningCream", (0.89, 0.84, 0.74), roughness=0.80),
        "awning_brown": make_mat("Mat_AwningBrown", (0.30, 0.19, 0.12), roughness=0.80),
        "cellcard_orange": make_mat("Mat_CellcardOrange", (0.95, 0.56, 0.08), roughness=0.42),
        "canadia_red": make_mat("Mat_CanadiaRed", (0.62, 0.10, 0.13), roughness=0.46),
        "canadia_gold": make_mat("Mat_CanadiaGold", (0.84, 0.68, 0.20), roughness=0.32, metallic=0.82),
        "atm_glow": make_mat("Mat_ATMGlow", (0.68, 0.86, 0.96), roughness=0.2, emission=(0.55, 0.82, 0.98), emission_strength=1.4),
        "plastic_red": make_mat("Mat_PlasticRed", (0.72, 0.15, 0.14), roughness=0.42),
        "plastic_blue": make_mat("Mat_PlasticBlue", (0.14, 0.34, 0.68), roughness=0.42),
        "rubber_tire": make_mat("Mat_RubberTire", (0.09, 0.09, 0.10), roughness=0.88),
        "foliage": make_mat("Mat_Foliage", (0.20, 0.38, 0.17), roughness=0.82),
        "trunk": make_mat("Mat_Trunk", (0.30, 0.22, 0.15), roughness=0.88),
        "bg_city_a": make_mat("Mat_BgCityA", (0.66, 0.65, 0.62), roughness=0.90),
        "bg_city_b": make_mat("Mat_BgCityB", (0.58, 0.60, 0.62), roughness=0.90),
        "bg_city_c": make_mat("Mat_BgCityC", (0.70, 0.67, 0.62), roughness=0.90),
    }


# ---------------------------------------------------------------------------
# Road, Sidewalk & Street Furniture
# ---------------------------------------------------------------------------
def build_road_and_sidewalk(col, pal):
    # Continuous road (X: -38 to +42 -> length 80m, Y: -10 to 0)
    add_box("Road_Asphalt", (84.0, 11.0, 0.16), (2.0, -5.5, -0.08), col, pal["asphalt"])
    # Dashed white center lane markings at Y = -4.8
    for i in range(-11, 13):
        add_box(f"Road_LaneDash_{i+12}", (2.1, 0.16, 0.015), (i * 3.6, -4.8, 0.008), col, pal["lane_white"])
    # Solid curb edge line at Y = -0.35
    add_box("Road_EdgeLine", (82.0, 0.12, 0.015), (2.0, -0.35, 0.008), col, pal["lane_white"])

    # Concrete curb along Y = 0.0
    add_box("Sidewalk_Curb", (84.0, 0.22, 0.18), (2.0, 0.11, 0.09), col, pal["curb_concrete"])
    # Subtle yellow no-parking curb accent near Canadia Bank corner
    add_box("Sidewalk_CurbYellow_Bank", (4.0, 0.23, 0.185), (27.0, 0.11, 0.092), col, pal["curb_yellow"])

    # Pedestrian sidewalk (Y: 0.22 to 4.4)
    add_box("Sidewalk_Main", (84.0, 4.3, 0.16), (2.0, 2.35, 0.08), col, pal["sidewalk"])
    # Subtle tile joints / walkway strip
    add_box("Sidewalk_Strip", (84.0, 0.9, 0.165), (2.0, 1.15, 0.082), col, pal["sidewalk_accent"])
    # Ground plane extending behind buildings so no void ever shows
    add_box("Ground_BackBase", (100.0, 32.0, 0.12), (2.0, 20.0, -0.06), col, pal["concrete_raw"])

    # Streetlamps & Phnom Penh utility poles positioned between zones (never blocking signs)
    pole_xs = [-25.5, -14.8, -5.2, 5.2, 15.8, 30.0]
    for idx, px in enumerate(pole_xs):
        add_cylinder(f"StreetLamp_Pole_{idx+1}", 0.075, 6.8, (px, 0.45, 3.55), col, pal["metal_dark"], vertices=12)
        add_box(f"StreetLamp_Arm_{idx+1}", (0.10, 1.35, 0.08), (px, -0.18, 6.85), col, pal["metal_dark"])
        add_box(f"StreetLamp_Head_{idx+1}", (0.28, 0.45, 0.10), (px, -0.78, 6.80), col, pal["metal_steel"])

    # Tropical street trees in curb planters between zones (kept clear of hero signs)
    tree_xs = [-26.8, -15.3, 15.4, 30.8]
    for idx, tx in enumerate(tree_xs):
        add_box(f"Tree_Planter_{idx+1}", (1.05, 1.05, 0.26), (tx, 0.72, 0.24), col, pal["curb_concrete"])
        add_cylinder(f"Tree_Trunk_{idx+1}", 0.11, 2.6, (tx, 0.72, 1.65), col, pal["trunk"], vertices=10)
        # Layered organic-ish canopy clusters
        for ci, (ox, oy, oz, sx, sy, sz) in enumerate([
            (0.0, 0.0, 3.4, 1.8, 1.7, 1.25),
            (-0.6, 0.2, 3.1, 1.2, 1.1, 0.95),
            (0.65, -0.15, 3.2, 1.25, 1.15, 0.95),
            (0.0, 0.15, 4.1, 1.3, 1.2, 0.85),
        ]):
            add_box(f"Tree_Canopy_{idx+1}_{ci+1}", (sx, sy, sz), (tx + ox, 0.72 + oy, oz), col, pal["foliage"], bevel=0.32)


# ---------------------------------------------------------------------------
# Helper: Classic Phnom Penh 2-Story Shophouse Shell
# ---------------------------------------------------------------------------
def build_shophouse_shell(prefix, cx, width, depth, h1, h2, front_y, col, wall_mat, trim_mat, glass_mat, metal_mat):
    total_h = h1 + h2
    add_box(f"{prefix}_Body", (width, depth, total_h), (cx, front_y + depth * 0.5, 0.16 + total_h * 0.5), col, wall_mat)
    # Floor cornice / balcony ledge between 1F and 2F
    add_box(f"{prefix}_Ledge2F", (width + 0.18, 0.55, 0.18), (cx, front_y - 0.22, 0.16 + h1), col, trim_mat)
    # Roof parapet
    add_box(f"{prefix}_Parapet", (width + 0.16, depth + 0.16, 0.38), (cx, front_y + depth * 0.5, 0.16 + total_h + 0.19), col, trim_mat)
    # 2F balcony railing + French window
    rail_z = 0.16 + h1 + 0.55
    add_box(f"{prefix}_BalconyTop", (width - 0.6, 0.06, 0.06), (cx, front_y - 0.44, rail_z + 0.42), col, metal_mat)
    for bx in range(-2, 3):
        add_box(f"{prefix}_BalconyPost_{bx+3}", (0.04, 0.04, 0.90), (cx + bx * (width * 0.18), front_y - 0.44, rail_z), col, metal_mat)
    add_window_grid(f"{prefix}_Win2F", cx, front_y - 0.02, 0.16 + h1 + 0.35, width * 0.56, 2.0, 2, 2, col, metal_mat, glass_mat)


# ---------------------------------------------------------------------------
# Zone 1: Street Bai Srob Vendor (X = -20 m)
# ---------------------------------------------------------------------------
def build_zone1_bai_srob(col, pal):
    cx = -20.0
    # Background shophouse behind the sidewalk stall
    build_shophouse_shell("Z1_Shophouse", cx, 8.2, 6.2, 3.6, 3.2, 4.4, col, pal["plaster_ochre"], pal["plaster_cream"], pal["glass_shop"], pal["metal_dark"])
    # Closed metal rolling shutter on shophouse 1F
    add_box("Z1_Shutter", (5.2, 0.08, 3.0), (cx, 4.38, 1.66), col, pal["metal_corrugated"])

    # Iconic stainless steel Bai Srob street cart on sidewalk (Y = 2.0)
    add_box("Z1_Cart_Base", (2.1, 0.95, 0.85), (cx - 0.5, 2.15, 0.16 + 0.55), col, pal["metal_steel"], bevel=0.015)
    add_box("Z1_Cart_GlassCase", (1.65, 0.68, 0.72), (cx - 0.65, 2.12, 0.16 + 1.33), col, pal["glass_shop"])
    add_box("Z1_Cart_CaseTop", (1.72, 0.74, 0.05), (cx - 0.65, 2.12, 0.16 + 1.70), col, pal["metal_steel"])
    # Cart wheels
    for wx in (-1.3, 0.3):
        add_cylinder(f"Z1_Cart_Wheel_{wx:.1f}", 0.18, 0.08, (cx + wx, 2.15, 0.16 + 0.18), col, pal["rubber_tire"], rot=(math.pi * 0.5, 0.0, 0.0))

    # Charcoal pork grill beside cart
    add_box("Z1_Grill_Body", (0.85, 0.48, 0.24), (cx + 1.15, 2.15, 0.16 + 0.84), col, pal["metal_dark"])
    for lx in (-0.36, 0.36):
        for ly in (-0.18, 0.18):
            add_box(f"Z1_Grill_Leg_{lx:.1f}_{ly:.1f}", (0.04, 0.04, 0.74), (cx + 1.15 + lx, 2.15 + ly, 0.16 + 0.37), col, pal["metal_dark"])

    # Overhead street stall canopy & posts
    for px in (-2.4, 2.2):
        for py in (1.35, 3.45):
            add_cylinder(f"Z1_CanopyPost_{px:.1f}_{py:.1f}", 0.035, 2.75, (cx + px, py, 0.16 + 1.375), col, pal["metal_dark"], vertices=10)
    add_box("Z1_CanopyRoof", (5.1, 2.55, 0.07), (cx - 0.1, 2.40, 0.16 + 2.82), col, pal["awning_red"], rot=(math.radians(8), 0.0, 0.0))

    # Hanging Khmer Bai Srob Signboard facing -Y
    sign_mat = make_image_sign_mat("Mat_Sign_BaiSrob", os.path.join(TEX_DIR, "sign_bai_srob.png"))
    add_sign_panel("Z1_Sign_BaiSrob", 3.1, 1.08, (cx - 0.1, 1.30, 0.16 + 2.58), col, sign_mat, frame_mat=pal["metal_dark"])

    # Simple street eating table & plastic stools footprint
    add_box("Z1_TableTop", (1.15, 0.72, 0.04), (cx + 2.25, 2.95, 0.16 + 0.74), col, pal["metal_steel"])
    add_box("Z1_TableLegL", (0.04, 0.62, 0.74), (cx + 1.75, 2.95, 0.16 + 0.37), col, pal["metal_dark"])
    add_box("Z1_TableLegR", (0.04, 0.62, 0.74), (cx + 2.75, 2.95, 0.16 + 0.37), col, pal["metal_dark"])
    for si, (sx, sy, smat) in enumerate([
        (1.65, 2.38, pal["plastic_red"]),
        (2.30, 2.38, pal["plastic_blue"]),
        (2.85, 2.95, pal["plastic_red"]),
    ]):
        add_box(f"Z1_Stool_{si+1}", (0.30, 0.30, 0.44), (cx + sx, sy, 0.16 + 0.22), col, smat, bevel=0.02)


# ---------------------------------------------------------------------------
# Zone 2: Roadside Coffee Stall (X = -10 m)
# ---------------------------------------------------------------------------
def build_zone2_coffee_stall(col, pal):
    cx = -10.0
    build_shophouse_shell("Z2_Shophouse", cx, 8.2, 6.2, 3.6, 3.4, 4.4, col, pal["plaster_sage"], pal["plaster_cream"], pal["glass_shop"], pal["metal_dark"])
    add_window_grid("Z2_ShopDoor", cx + 1.4, 4.38, 0.16, 2.8, 2.8, 2, 1, col, pal["wood_dark"], pal["glass_shop"])

    # Wooden iced-coffee kiosk on sidewalk (Y = 2.15)
    add_box("Z2_Kiosk_Counter", (2.5, 1.05, 1.02), (cx - 0.2, 2.25, 0.16 + 0.51), col, pal["wood_warm"], bevel=0.02)
    add_box("Z2_Kiosk_CounterTop", (2.68, 1.20, 0.07), (cx - 0.2, 2.25, 0.16 + 1.05), col, pal["wood_dark"], bevel=0.01)
    add_box("Z2_Kiosk_BackShelf", (2.3, 0.42, 1.95), (cx - 0.2, 3.35, 0.16 + 0.98), col, pal["wood_dark"])
    # Cool ice chest beside counter
    add_box("Z2_IceBox", (0.72, 0.52, 0.58), (cx + 1.55, 2.30, 0.16 + 0.29), col, pal["plastic_blue"], bevel=0.02)

    # Kiosk canopy frame & striped warm awning
    for px in (-1.55, 1.15):
        for py in (1.72, 3.35):
            add_cylinder(f"Z2_Post_{px:.1f}_{py:.1f}", 0.04, 2.75, (cx + px, py, 0.16 + 1.375), col, pal["wood_dark"], vertices=10)
    add_box("Z2_Awning", (3.35, 2.20, 0.08), (cx - 0.2, 2.45, 0.16 + 2.86), col, pal["awning_brown"], rot=(math.radians(9), 0.0, 0.0))

    # Khmer Coffee Signboard facing -Y
    sign_mat = make_image_sign_mat("Mat_Sign_Coffee", os.path.join(TEX_DIR, "sign_coffee_stall.png"))
    add_sign_panel("Z2_Sign_Coffee", 3.15, 1.10, (cx - 0.2, 1.62, 0.16 + 2.66), col, sign_mat, frame_mat=pal["wood_dark"])


# ---------------------------------------------------------------------------
# Zone 3: Tuk-Tuk & Moto Repair Shop (X = 0 m)
# ---------------------------------------------------------------------------
def build_zone3_repair_shop(col, pal):
    cx = 0.0
    width = 8.4
    depth = 6.6
    h1, h2 = 4.0, 3.3
    front_y = 4.4

    # Open-bay shophouse: left wall, right wall, back wall, upper 2F volume
    add_box("Z3_WallLeft", (0.35, depth, h1), (cx - width * 0.5 + 0.175, front_y + depth * 0.5, 0.16 + h1 * 0.5), col, pal["plaster_warm"])
    add_box("Z3_WallRight", (0.35, depth, h1), (cx + width * 0.5 - 0.175, front_y + depth * 0.5, 0.16 + h1 * 0.5), col, pal["plaster_warm"])
    add_box("Z3_WallBack", (width, 0.35, h1), (cx, front_y + depth - 0.175, 0.16 + h1 * 0.5), col, pal["concrete_raw"])
    add_box("Z3_BayFloor", (width - 0.4, depth - 0.2, 0.18), (cx, front_y + depth * 0.5, 0.10), col, pal["concrete_raw"])
    # 2F block above open garage bay
    add_box("Z3_UpperFloor", (width, depth, h2), (cx, front_y + depth * 0.5, 0.16 + h1 + h2 * 0.5), col, pal["plaster_warm"])
    add_box("Z3_Parapet", (width + 0.16, depth + 0.16, 0.36), (cx, front_y + depth * 0.5, 0.16 + h1 + h2 + 0.18), col, pal["plaster_cream"])
    add_window_grid("Z3_Win2F", cx, front_y - 0.02, 0.16 + h1 + 0.65, 4.4, 1.8, 3, 2, col, pal["metal_dark"], pal["glass_shop"])

    # Projecting corrugated metal garage awning
    add_box("Z3_Awning", (width + 0.3, 2.3, 0.08), (cx, front_y - 1.05, 0.16 + 3.45), col, pal["metal_corrugated"], rot=(math.radians(10), 0.0, 0.0))
    for ax in (-width * 0.46, width * 0.46):
        add_cylinder(f"Z3_AwningPost_{ax:.1f}", 0.045, 3.28, (cx + ax, front_y - 2.05, 0.16 + 1.64), col, pal["metal_dark"], vertices=10)

    # Large Khmer Repair Shop Signboard mounted above bay
    sign_mat = make_image_sign_mat("Mat_Sign_Repair", os.path.join(TEX_DIR, "sign_repair_shop.png"))
    add_sign_panel("Z3_Sign_RepairShop", 6.2, 1.65, (cx, front_y - 1.15, 0.16 + 4.38), col, sign_mat, thickness=0.14, frame_mat=pal["metal_dark"])

    # Interior repair workbench & tire stack silhouette (more props added in Phase 2)
    add_box("Z3_WorkBench", (3.2, 0.78, 0.90), (cx - 1.6, front_y + 5.6, 0.16 + 0.45), col, pal["metal_dark"])
    for ti in range(4):
        add_cylinder(f"Z3_SpareTire_{ti+1}", 0.32, 0.20, (cx + 3.25, front_y + 1.2, 0.16 + 0.10 + ti * 0.21), col, pal["rubber_tire"], vertices=16)


# ---------------------------------------------------------------------------
# Zone 4: Phone Shop with Cellcard Signage (X = +11 m)
# ---------------------------------------------------------------------------
def build_zone4_cellcard_shop(col, pal):
    cx = 10.6
    width = 8.4
    depth = 6.8
    h1, h2 = 3.9, 3.6
    front_y = 4.4

    # Clean modern white/light-gray shophouse
    add_box("Z4_Body", (width, depth, h1 + h2), (cx, front_y + depth * 0.5, 0.16 + (h1 + h2) * 0.5), col, pal["plaster_white"])
    add_box("Z4_Parapet", (width + 0.16, depth + 0.16, 0.40), (cx, front_y + depth * 0.5, 0.16 + h1 + h2 + 0.20), col, pal["cellcard_orange"])
    # Cellcard orange accent frame around 1F storefront
    add_box("Z4_OrangePillarL", (0.42, 0.24, h1), (cx - width * 0.5 + 0.21, front_y - 0.08, 0.16 + h1 * 0.5), col, pal["cellcard_orange"])
    add_box("Z4_OrangePillarR", (0.42, 0.24, h1), (cx + width * 0.5 - 0.21, front_y - 0.08, 0.16 + h1 * 0.5), col, pal["cellcard_orange"])

    # Glass storefront & entrance door
    add_window_grid("Z4_StorefrontGlass", cx, front_y - 0.02, 0.16, 7.2, 3.15, 4, 1, col, pal["metal_dark"], pal["glass_shop"])
    add_window_grid("Z4_Win2F", cx, front_y - 0.02, 0.16 + h1 + 0.75, 5.4, 2.0, 3, 2, col, pal["metal_dark"], pal["glass_tinted"])

    # Main Cellcard Fascia Signboard (using user's Cellcard branding)
    cc_mat = make_image_sign_mat("Mat_Sign_Cellcard", os.path.join(TEX_DIR, "sign_cellcard.png"), emission_strength=0.22)
    add_sign_panel("Z4_Sign_CellcardMain", 6.6, 1.95, (cx, front_y - 0.22, 0.16 + 4.35), col, cc_mat, thickness=0.18, frame_mat=pal["cellcard_orange"])

    # Roadside Cellcard lightbox totem on sidewalk (X = cx - 3.6, Y = 1.15)
    add_box("Z4_Totem_Base", (0.75, 0.45, 0.35), (cx - 3.5, 1.15, 0.16 + 0.175), col, pal["metal_dark"])
    add_box("Z4_Totem_Body", (0.56, 0.22, 2.10), (cx - 3.5, 1.15, 0.16 + 1.40), col, pal["cellcard_orange"], bevel=0.02)
    add_sign_panel("Z4_Totem_Face", 0.52, 0.22, (cx - 3.5, 1.03, 0.16 + 2.05), col, cc_mat, thickness=0.02)


# ---------------------------------------------------------------------------
# Zone 5: Canadia Bank Branch (X = +23 m)
# ---------------------------------------------------------------------------
def build_zone5_canadia_bank(col, pal):
    cx = 22.8
    width = 11.6
    depth = 8.2
    total_h = 9.2
    front_y = 4.4

    # Prestigious 2-story travertine bank massing
    add_box("Z5_BankBody", (width, depth, total_h), (cx, front_y + depth * 0.5, 0.16 + total_h * 0.5), col, pal["travertine"])
    # Dark stone plinth & top cornice
    add_box("Z5_Plinth", (width + 0.18, depth + 0.18, 0.55), (cx, front_y + depth * 0.5, 0.16 + 0.275), col, pal["stone_dark"])
    add_box("Z5_RoofCornice", (width + 0.36, depth + 0.36, 0.52), (cx, front_y + depth * 0.5, 0.16 + total_h + 0.26), col, pal["stone_dark"])

    # Deep red architectural frieze band across facade
    add_box("Z5_RedFrieze", (width + 0.22, 0.26, 2.15), (cx, front_y - 0.10, 0.16 + 4.95), col, pal["canadia_red"])
    add_box("Z5_GoldTrimTop", (width + 0.28, 0.30, 0.08), (cx, front_y - 0.12, 0.16 + 6.04), col, pal["canadia_gold"])
    add_box("Z5_GoldTrimBot", (width + 0.28, 0.30, 0.08), (cx, front_y - 0.12, 0.16 + 3.86), col, pal["canadia_gold"])

    # Main Canadia Bank Signboard (mapped with user's Canadia Bank branding)
    cb_mat = make_image_sign_mat("Mat_Sign_CanadiaBank", os.path.join(TEX_DIR, "sign_canadia_bank.png"), emission_strength=0.20)
    add_sign_panel("Z5_Sign_CanadiaBank", 7.6, 2.05, (cx, front_y - 0.25, 0.16 + 4.95), col, cb_mat, thickness=0.06)

    # Lobby glass entrance & upper curtain wall
    add_window_grid("Z5_LobbyGlass", cx + 0.9, front_y - 0.02, 0.42, 6.2, 3.2, 4, 1, col, pal["bronze"], pal["glass_tinted"])
    add_box("Z5_EntrySteps", (4.4, 1.05, 0.24), (cx + 0.9, front_y - 0.52, 0.16 + 0.12), col, pal["stone_dark"])
    add_window_grid("Z5_UpperCurtainWall", cx, front_y - 0.02, 0.16 + 6.35, 9.6, 2.25, 6, 1, col, pal["bronze"], pal["glass_tinted"])

    # Exterior ATM Booth on left flank of bank facade
    atm_x = cx - 4.05
    add_box("Z5_ATM_Booth", (2.1, 1.05, 2.95), (atm_x, front_y - 0.45, 0.16 + 1.475), col, pal["canadia_red"], bevel=0.02)
    add_box("Z5_ATM_Machine", (0.88, 0.42, 1.55), (atm_x, front_y - 0.88, 0.16 + 0.95), col, pal["stone_dark"])
    add_box("Z5_ATM_Screen", (0.56, 0.04, 0.42), (atm_x, front_y - 1.10, 0.16 + 1.38), col, pal["atm_glow"])

    # Stone bollards along bank frontage
    for bi in range(5):
        bx = cx - 4.8 + bi * 2.4
        add_cylinder(f"Z5_Bollard_{bi+1}", 0.09, 0.78, (bx, 1.65, 0.16 + 0.39), col, pal["stone_dark"], vertices=12)


# ---------------------------------------------------------------------------
# Background City Silhouettes (Muted Documentary Context)
# ---------------------------------------------------------------------------
def build_background_city(col, pal):
    bg_specs = [
        # Left continuation
        ("Bg_Left_1", -30.0, 6.8, 7.5, 6.5, 7.4, pal["bg_city_a"]),
        ("Bg_Left_2", -38.0, 7.2, 8.0, 6.8, 9.5, pal["bg_city_b"]),
        # Right continuation
        ("Bg_Right_1", 34.0, 7.2, 8.5, 7.2, 10.8, pal["bg_city_c"]),
        # Distant skyline behind hero shophouses (Y > 15m)
        ("Bg_Rear_1", -22.0, 21.0, 12.0, 9.0, 13.5, pal["bg_city_b"]),
        ("Bg_Rear_2", -6.0, 22.5, 13.0, 9.5, 16.5, pal["bg_city_a"]),
        ("Bg_Rear_3", 10.0, 22.0, 12.5, 9.5, 18.0, pal["bg_city_c"]),
        ("Bg_Rear_4", 26.0, 21.5, 13.0, 9.5, 21.0, pal["bg_city_b"]),
    ]
    for name, x, y, w, d, h, mat in bg_specs:
        add_box(name, (w, d, h), (x, y, h * 0.5), col, mat)


# ---------------------------------------------------------------------------
# Morning Daylight Lighting & Phase 1 Verification Cameras
# ---------------------------------------------------------------------------
def setup_morning_daylight(col):
    # Sky World
    world = bpy.data.worlds.new("World_PhnomPenhMorning")
    bpy.context.scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.sky_type = 'NISHITA'
    sky.sun_disc = False
    sky.sun_elevation = math.radians(28)
    sky.sun_rotation = math.radians(-38)
    sky.air_density = 1.2
    sky.dust_density = 1.4
    bg.inputs["Strength"].default_value = 0.55
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Warm Morning Key Sun
    sun_data = bpy.data.lights.new("Light_MorningSun", type='SUN')
    sun_data.energy = 3.8
    sun_data.color = (1.0, 0.92, 0.80)
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("Light_MorningSun", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(52), math.radians(-12), math.radians(-32)), 'XYZ')
    link_obj(sun_obj, col)

    # Gentle cool sky bounce fill from street side so awnings/interiors read clearly
    fill_data = bpy.data.lights.new("Light_StreetFill", type='AREA')
    fill_data.shape = 'RECTANGLE'
    fill_data.size = 46.0
    fill_data.size_y = 6.0
    fill_data.energy = 1400.0
    fill_data.color = (0.86, 0.92, 1.0)
    fill_obj = bpy.data.objects.new("Light_StreetFill", fill_data)
    fill_obj.location = (2.0, -14.0, 6.5)
    fill_obj.rotation_euler = Euler((math.radians(74), 0.0, 0.0), 'XYZ')
    link_obj(fill_obj, col)


def add_camera(name, loc, target, lens, col):
    cam_data = bpy.data.cameras.new(name + "_Data")
    cam_data.lens = lens
    cam_data.clip_end = 300.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = Vector(loc)
    direction = Vector(target) - Vector(loc)
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return link_obj(cam_obj, col)


def render_cam(cam_obj, out_path):
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {out_path}")


# ---------------------------------------------------------------------------
# Main Build
# ---------------------------------------------------------------------------
def main():
    reset_scene()
    pal = build_palette()

    col_road = get_or_create_collection("Road_And_Sidewalk")
    col_z1 = get_or_create_collection("Zone1_BaiSrob")
    col_z2 = get_or_create_collection("Zone2_CoffeeStall")
    col_z3 = get_or_create_collection("Zone3_RepairShop")
    col_z4 = get_or_create_collection("Zone4_CellcardShop")
    col_z5 = get_or_create_collection("Zone5_CanadiaBank")
    col_bg = get_or_create_collection("Background_City")
    col_light = get_or_create_collection("Lighting")
    col_cams = get_or_create_collection("Cameras")

    build_road_and_sidewalk(col_road, pal)
    build_zone1_bai_srob(col_z1, pal)
    build_zone2_coffee_stall(col_z2, pal)
    build_zone3_repair_shop(col_z3, pal)
    build_zone4_cellcard_shop(col_z4, pal)
    build_zone5_canadia_bank(col_z5, pal)
    build_background_city(col_bg, pal)
    setup_morning_daylight(col_light)

    cam_wide = add_camera("Cam_Phase1_WideStreet", (-6.0, -34.0, 9.5), (3.5, 4.0, 2.8), 28.0, col_cams)
    cam_left = add_camera("Cam_Phase1_LeftZones", (-12.5, -13.5, 2.4), (-10.0, 3.2, 2.3), 30.0, col_cams)
    cam_right = add_camera("Cam_Phase1_RightZones", (13.5, -15.5, 2.8), (14.5, 4.2, 3.2), 28.0, col_cams)

    bpy.context.scene.camera = cam_wide
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print(f"Saved {BLEND_OUT}")

    render_cam(cam_wide, os.path.join(PREV_DIR, "phase1_wide_street.png"))
    render_cam(cam_left, os.path.join(PREV_DIR, "phase1_left_zones.png"))
    render_cam(cam_right, os.path.join(PREV_DIR, "phase1_right_zones.png"))
    print("Phase 1 build and preview renders complete.")


if __name__ == "__main__":
    main()
