"""
Phase 2: Cambodia Ride-Hailing Economic Artery — Vehicles, Detailed Props & Characters
Builds on top of cambodia_ridehailing_street_phase1.blend (auto-runs Phase 1 if missing).

Run headlessly in Blender 4.x:
  /Applications/Blender.app/Contents/MacOS/Blender --background --python \
    /Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street/scripts/phase2_vehicles_props_characters.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Euler

BASE_DIR = "/Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street"
SCRIPT_DIR = os.path.join(BASE_DIR, "scripts")
PREV_DIR = os.path.join(BASE_DIR, "previews")
PHASE1_BLEND = os.path.join(BASE_DIR, "cambodia_ridehailing_street_phase1.blend")
PHASE2_BLEND = os.path.join(BASE_DIR, "cambodia_ridehailing_street_phase2.blend")

os.makedirs(PREV_DIR, exist_ok=True)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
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


def make_mat(name, color, roughness=0.70, metallic=0.0, emission=None, emission_strength=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(mat, "blend_method"):
            mat.blend_method = 'BLEND'
    if emission is not None and emission_strength > 0.0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def add_box(name, size, loc, col, mat, rot=(0.0, 0.0, 0.0), bevel=0.0, parent=None):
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
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_cyl(name, r1, r2, depth, loc, col, mat, segs=16, rot=(0.0, 0.0, 0.0), parent=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    if mat:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def add_sphere(name, radius, loc, col, mat, scale=(1.0, 1.0, 1.0), parent=None):
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=14, v_segments=10, radius=radius)
    for v in bm.verts:
        v.co.x *= scale[0]
        v.co.y *= scale[1]
        v.co.z *= scale[2]
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    if mat:
        obj.data.materials.append(mat)
    link_obj(obj, col)
    if parent is not None:
        obj.parent = parent
    return obj


def make_root(name, loc, yaw_deg, col):
    root = bpy.data.objects.new(name, None)
    root.empty_display_type = 'PLAIN_AXES'
    root.empty_display_size = 0.4
    root.location = loc
    root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    return link_obj(root, col)


# ---------------------------------------------------------------------------
# Phase 2 Palette
# ---------------------------------------------------------------------------
def build_p2_palette():
    return {
        "tire": make_mat("P2_Tire", (0.08, 0.08, 0.09), roughness=0.88),
        "rim": make_mat("P2_Rim", (0.72, 0.74, 0.76), roughness=0.28, metallic=0.85),
        "chrome": make_mat("P2_Chrome", (0.82, 0.84, 0.86), roughness=0.18, metallic=0.92),
        "dark_metal": make_mat("P2_DarkMetal", (0.14, 0.15, 0.17), roughness=0.45, metallic=0.72),
        "seat_black": make_mat("P2_SeatBlack", (0.12, 0.12, 0.13), roughness=0.72),
        "glass_veh": make_mat("P2_GlassVeh", (0.16, 0.24, 0.30), roughness=0.08, metallic=0.20, alpha=0.58),
        "headlight": make_mat("P2_Headlight", (0.98, 0.96, 0.88), roughness=0.15, emission=(1.0, 0.96, 0.86), emission_strength=0.6),
        "taillight": make_mat("P2_Taillight", (0.78, 0.10, 0.08), roughness=0.22),
        # Vehicle paint colors
        "tuktuk_blue": make_mat("P2_TukTukBlue", (0.10, 0.34, 0.64), roughness=0.35, metallic=0.25),
        "tuktuk_green": make_mat("P2_TukTukGreen", (0.12, 0.48, 0.30), roughness=0.35, metallic=0.25),
        "tuktuk_yellow": make_mat("P2_TukTukYellow", (0.86, 0.66, 0.12), roughness=0.35, metallic=0.20),
        "tuktuk_red": make_mat("P2_TukTukRed", (0.68, 0.14, 0.14), roughness=0.35, metallic=0.25),
        "canopy_cream": make_mat("P2_CanopyCream", (0.86, 0.83, 0.75), roughness=0.80),
        "canopy_navy": make_mat("P2_CanopyNavy", (0.12, 0.18, 0.32), roughness=0.80),
        "moto_red": make_mat("P2_MotoRed", (0.66, 0.12, 0.12), roughness=0.32, metallic=0.30),
        "moto_white": make_mat("P2_MotoWhite", (0.88, 0.88, 0.86), roughness=0.30, metallic=0.20),
        "taxi_silver": make_mat("P2_TaxiSilver", (0.74, 0.76, 0.79), roughness=0.26, metallic=0.55),
        # Props
        "embers": make_mat("P2_Embers", (0.90, 0.32, 0.08), roughness=0.6, emission=(1.0, 0.35, 0.06), emission_strength=1.5),
        "pork": make_mat("P2_Pork", (0.58, 0.28, 0.14), roughness=0.55),
        "foam_box": make_mat("P2_FoamBox", (0.94, 0.94, 0.92), roughness=0.70),
        "iced_coffee": make_mat("P2_IcedCoffee", (0.48, 0.28, 0.14), roughness=0.22),
        "cup_clear": make_mat("P2_CupClear", (0.88, 0.92, 0.94), roughness=0.14, alpha=0.45),
        "comp_red": make_mat("P2_CompRed", (0.72, 0.16, 0.14), roughness=0.38, metallic=0.45),
        "drum_blue": make_mat("P2_DrumBlue", (0.12, 0.32, 0.58), roughness=0.46, metallic=0.45),
        "phone_glow": make_mat("P2_PhoneGlow", (0.55, 0.82, 0.98), roughness=0.15, emission=(0.50, 0.80, 1.0), emission_strength=1.2),
        # Characters
        "skin_a": make_mat("P2_SkinA", (0.68, 0.50, 0.37), roughness=0.65),
        "skin_b": make_mat("P2_SkinB", (0.60, 0.43, 0.31), roughness=0.65),
        "hair": make_mat("P2_Hair", (0.07, 0.06, 0.06), roughness=0.75),
        "shirt_white": make_mat("P2_ShirtWhite", (0.88, 0.87, 0.84), roughness=0.80),
        "shirt_green": make_mat("P2_ShirtGreen", (0.15, 0.50, 0.30), roughness=0.78),
        "shirt_blue": make_mat("P2_ShirtBlue", (0.18, 0.36, 0.62), roughness=0.78),
        "shirt_orange": make_mat("P2_ShirtOrange", (0.86, 0.44, 0.12), roughness=0.78),
        "shirt_maroon": make_mat("P2_ShirtMaroon", (0.54, 0.16, 0.18), roughness=0.78),
        "pants_dark": make_mat("P2_PantsDark", (0.16, 0.18, 0.22), roughness=0.84),
        "pants_khaki": make_mat("P2_PantsKhaki", (0.54, 0.47, 0.36), roughness=0.84),
        "apron_red": make_mat("P2_ApronRed", (0.68, 0.16, 0.16), roughness=0.82),
        "helmet_white": make_mat("P2_HelmetWhite", (0.90, 0.90, 0.88), roughness=0.28),
    }


# ---------------------------------------------------------------------------
# Vehicle Builders (Local +X = Forward)
# ---------------------------------------------------------------------------
def build_tuktuk(name, loc, yaw_deg, body_mat, canopy_mat, col, pal):
    """Cambodian PassApp-style 3-wheel auto-rickshaw (កង់បី), ~2.6m long x 1.3m wide."""
    root = make_root(name, loc, yaw_deg, col)
    # 1 front wheel + 2 rear wheels
    wheel_specs = [("WheelF", (1.02, 0.0, 0.24)), ("WheelRL", (-0.82, 0.56, 0.24)), ("WheelRR", (-0.82, -0.56, 0.24))]
    for wname, wloc in wheel_specs:
        add_cyl(f"{name}_{wname}", 0.24, 0.24, 0.14, wloc, col, pal["tire"], segs=18, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
        add_cyl(f"{name}_{wname}_Rim", 0.13, 0.13, 0.15, wloc, col, pal["rim"], segs=12, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)

    # Chassis floor
    add_box(f"{name}_Chassis", (2.15, 1.18, 0.12), (0.0, 0.0, 0.34), col, pal["dark_metal"], parent=root)
    # Front curved cowling & mudguard
    add_box(f"{name}_FrontBody", (0.68, 1.08, 0.72), (0.86, 0.0, 0.74), col, body_mat, bevel=0.06, parent=root)
    add_box(f"{name}_FrontFender", (0.48, 0.26, 0.14), (1.04, 0.0, 0.48), col, body_mat, bevel=0.02, parent=root)
    # Windshield frame & glass
    add_box(f"{name}_Windshield", (0.06, 0.98, 0.54), (0.98, 0.0, 1.34), col, pal["glass_veh"], rot=(0.0, math.radians(-14), 0.0), parent=root)
    add_box(f"{name}_WindFrameTop", (0.08, 1.06, 0.06), (0.91, 0.0, 1.61), col, body_mat, parent=root)
    # Headlight & bumper
    add_cyl(f"{name}_Headlight", 0.10, 0.10, 0.08, (1.21, 0.0, 0.78), col, pal["headlight"], segs=14, rot=(0.0, math.pi * 0.5, 0.0), parent=root)
    add_box(f"{name}_Bumper", (0.08, 1.12, 0.07), (1.23, 0.0, 0.42), col, pal["chrome"], parent=root)

    # Rear body shell & engine cover
    add_box(f"{name}_RearBody", (1.28, 1.24, 0.66), (-0.54, 0.0, 0.72), col, body_mat, bevel=0.04, parent=root)
    add_box(f"{name}_DriverSeat", (0.42, 0.56, 0.14), (0.28, 0.0, 0.68), col, pal["seat_black"], parent=root)
    add_box(f"{name}_DriverBack", (0.12, 0.54, 0.46), (0.08, 0.0, 0.94), col, pal["seat_black"], parent=root)
    add_box(f"{name}_PassSeat", (0.48, 1.08, 0.14), (-0.68, 0.0, 0.72), col, pal["seat_black"], parent=root)
    add_box(f"{name}_PassBack", (0.14, 1.08, 0.52), (-0.94, 0.0, 1.02), col, pal["seat_black"], parent=root)

    # Canopy pillars & soft canvas roof
    for px, py in ((0.88, 0.50), (0.88, -0.50), (-0.05, 0.56), (-0.05, -0.56), (-1.10, 0.56), (-1.10, -0.56)):
        add_cyl(f"{name}_Strut_{px:.1f}_{py:.1f}", 0.02, 0.02, 0.62, (px, py, 1.34), col, pal["dark_metal"], segs=8, parent=root)
    add_box(f"{name}_CanopyRoof", (2.18, 1.24, 0.22), (-0.12, 0.0, 1.70), col, canopy_mat, bevel=0.08, parent=root)
    # Taillights
    for ty in (-0.48, 0.48):
        add_box(f"{name}_Tail_{ty:.1f}", (0.05, 0.16, 0.08), (-1.19, ty, 0.68), col, pal["taillight"], parent=root)
    return root


def build_moto(name, loc, yaw_deg, body_mat, col, pal):
    """Cambodian step-through motorbike (ម៉ូតូឌុប), ~1.9m long."""
    root = make_root(name, loc, yaw_deg, col)
    for wname, wx in (("WheelF", 0.62), ("WheelR", -0.62)):
        add_cyl(f"{name}_{wname}", 0.28, 0.28, 0.09, (wx, 0.0, 0.28), col, pal["tire"], segs=18, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
        add_cyl(f"{name}_{wname}_Rim", 0.18, 0.18, 0.10, (wx, 0.0, 0.28), col, pal["rim"], segs=12, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
    # Frame, leg shield, seat, handlebars & phone mount
    add_box(f"{name}_LowerFrame", (1.05, 0.24, 0.26), (-0.05, 0.0, 0.44), col, pal["dark_metal"], parent=root)
    add_box(f"{name}_RearFairing", (0.76, 0.30, 0.28), (-0.42, 0.0, 0.66), col, body_mat, bevel=0.04, parent=root)
    add_box(f"{name}_LegShield", (0.28, 0.46, 0.60), (0.46, 0.0, 0.68), col, body_mat, rot=(0.0, math.radians(-18), 0.0), bevel=0.03, parent=root)
    add_box(f"{name}_Seat", (0.72, 0.28, 0.14), (-0.28, 0.0, 0.82), col, pal["seat_black"], bevel=0.03, parent=root)
    add_cyl(f"{name}_Fork", 0.035, 0.035, 0.68, (0.54, 0.0, 0.64), col, pal["chrome"], segs=10, rot=(0.0, math.radians(-20), 0.0), parent=root)
    add_cyl(f"{name}_Handlebar", 0.02, 0.02, 0.68, (0.38, 0.0, 1.00), col, pal["dark_metal"], segs=8, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
    add_box(f"{name}_Headlight", (0.14, 0.20, 0.14), (0.50, 0.0, 0.98), col, pal["headlight"], bevel=0.02, parent=root)
    # Ride-hailing smartphone mount on handlebar
    add_box(f"{name}_PhoneMount", (0.03, 0.08, 0.13), (0.36, 0.14, 1.08), col, pal["phone_glow"], rot=(0.0, math.radians(25), 0.0), parent=root)
    return root


def build_taxi_sedan(name, loc, yaw_deg, body_mat, col, pal):
    """Compact ride-hailing taxi sedan (តាក់ស៊ី), ~4.3m long x 1.75m wide."""
    root = make_root(name, loc, yaw_deg, col)
    for wname, wx, wy in (
        ("WFL", 1.32, 0.84), ("WFR", 1.32, -0.84),
        ("WRL", -1.28, 0.84), ("WRR", -1.28, -0.84),
    ):
        add_cyl(f"{name}_{wname}", 0.31, 0.31, 0.20, (wx, wy, 0.31), col, pal["tire"], segs=20, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
        add_cyl(f"{name}_{wname}_Rim", 0.19, 0.19, 0.21, (wx, wy, 0.31), col, pal["rim"], segs=12, rot=(math.pi * 0.5, 0.0, 0.0), parent=root)
    # Lower body & cabin greenhouse
    add_box(f"{name}_LowerBody", (4.26, 1.74, 0.62), (0.0, 0.0, 0.62), col, body_mat, bevel=0.08, parent=root)
    add_box(f"{name}_Cabin", (2.18, 1.48, 0.56), (-0.14, 0.0, 1.18), col, body_mat, bevel=0.07, parent=root)
    add_box(f"{name}_GlassSide", (1.96, 1.52, 0.42), (-0.14, 0.0, 1.18), col, pal["glass_veh"], parent=root)
    add_box(f"{name}_WindshieldF", (0.08, 1.36, 0.46), (0.94, 0.0, 1.15), col, pal["glass_veh"], rot=(0.0, math.radians(-30), 0.0), parent=root)
    add_box(f"{name}_WindshieldR", (0.08, 1.36, 0.44), (-1.22, 0.0, 1.15), col, pal["glass_veh"], rot=(0.0, math.radians(28), 0.0), parent=root)
    # Headlights, grille & taillights
    add_box(f"{name}_Grille", (0.06, 0.88, 0.22), (2.13, 0.0, 0.58), col, pal["dark_metal"], parent=root)
    for hy in (-0.64, 0.64):
        add_box(f"{name}_Headlight_{hy:.1f}", (0.08, 0.32, 0.14), (2.12, hy, 0.68), col, pal["headlight"], parent=root)
        add_box(f"{name}_Taillight_{hy:.1f}", (0.08, 0.34, 0.14), (-2.12, hy, 0.72), col, pal["taillight"], parent=root)
    return root


# ---------------------------------------------------------------------------
# Stylized Documentary Character Builder
# ---------------------------------------------------------------------------
def build_person(name, loc, yaw_deg, shirt_mat, pants_mat, skin_mat, col, pal,
                 pose="stand", helmet=False, apron=False, holding_phone=False):
    root = make_root(name, loc, yaw_deg, col)
    crouch = (pose == "crouch")
    sit = (pose == "sit")

    hip_z = 0.56 if crouch else (0.52 if sit else 0.88)
    torso_z = hip_z + (0.28 if crouch else 0.34)
    head_z = torso_z + 0.36

    # Legs
    for side, ly in (("L", 0.10), ("R", -0.10)):
        if crouch:
            add_cyl(f"{name}_Thigh{side}", 0.075, 0.065, 0.38, (0.14, ly, 0.44), col, pants_mat, segs=10, rot=(0.0, math.radians(65), 0.0), parent=root)
            add_cyl(f"{name}_Shin{side}", 0.06, 0.05, 0.38, (0.18, ly, 0.20), col, pants_mat, segs=10, rot=(0.0, math.radians(-25), 0.0), parent=root)
        elif sit:
            add_cyl(f"{name}_Thigh{side}", 0.075, 0.065, 0.40, (0.18, ly, 0.50), col, pants_mat, segs=10, rot=(0.0, math.radians(88), 0.0), parent=root)
            add_cyl(f"{name}_Shin{side}", 0.06, 0.05, 0.44, (0.36, ly, 0.24), col, pants_mat, segs=10, parent=root)
        else:
            add_cyl(f"{name}_Leg{side}", 0.075, 0.055, 0.84, (0.0, ly, 0.44), col, pants_mat, segs=10, parent=root)

    # Torso & optional apron
    torso_pitch = math.radians(24) if crouch else 0.0
    add_box(f"{name}_Torso", (0.24, 0.38, 0.54), (0.04 if crouch else 0.0, 0.0, torso_z), col, shirt_mat, rot=(0.0, torso_pitch, 0.0), bevel=0.05, parent=root)
    if apron:
        add_box(f"{name}_Apron", (0.04, 0.34, 0.58), (0.13, 0.0, torso_z - 0.14), col, pal["apron_red"], parent=root)

    # Arms
    for side, ly in (("L", 0.24), ("R", -0.24)):
        if crouch or (holding_phone and side == "R") or pose == "serve":
            add_cyl(f"{name}_Arm{side}", 0.05, 0.042, 0.50, (0.18, ly, torso_z + 0.02), col, shirt_mat, segs=10, rot=(0.0, math.radians(60), 0.0), parent=root)
        else:
            add_cyl(f"{name}_Arm{side}", 0.05, 0.042, 0.54, (0.0, ly, torso_z - 0.02), col, shirt_mat, segs=10, parent=root)

    if holding_phone:
        add_box(f"{name}_Phone", (0.02, 0.07, 0.13), (0.36, -0.14, torso_z + 0.12), col, pal["phone_glow"], rot=(0.0, math.radians(30), 0.0), parent=root)

    # Head & hair/helmet
    head_x = 0.14 if crouch else 0.0
    add_sphere(f"{name}_Head", 0.115, (head_x, 0.0, head_z), col, skin_mat, scale=(0.95, 0.90, 1.08), parent=root)
    if helmet:
        add_sphere(f"{name}_Helmet", 0.132, (head_x - 0.01, 0.0, head_z + 0.03), col, pal["helmet_white"], scale=(1.02, 0.98, 0.92), parent=root)
    else:
        add_sphere(f"{name}_Hair", 0.120, (head_x - 0.015, 0.0, head_z + 0.035), col, pal["hair"], scale=(0.98, 0.94, 0.85), parent=root)
    return root


# ---------------------------------------------------------------------------
# Detailed Zone Props
# ---------------------------------------------------------------------------
def build_zone_props(col, pal):
    # Zone 1: Bai Srob cart details (X = -20)
    add_cyl("Z1_RicePot", 0.19, 0.17, 0.28, (-19.65, 2.20, 0.16 + 1.12), col, pal["chrome"], segs=16)
    add_box("Z1_GrillEmbers", (0.72, 0.36, 0.05), (-18.85, 2.15, 0.16 + 0.98), col, pal["embers"])
    for si in range(5):
        add_box(f"Z1_PorkSkewer_{si+1}", (0.10, 0.32, 0.03), (-19.12 + si * 0.14, 2.15, 0.16 + 1.03), col, pal["pork"])
    for bi in range(3):
        add_box(f"Z1_TakeoutBox_{bi+1}", (0.18, 0.14, 0.06), (-20.85, 2.05, 0.16 + 1.01 + bi * 0.065), col, pal["foam_box"])
    add_box("Z1_TablePlate1", (0.22, 0.22, 0.03), (-17.95, 2.85, 0.16 + 0.78), col, pal["foam_box"])
    add_cyl("Z1_TableCup1", 0.04, 0.035, 0.11, (-17.65, 2.78, 0.16 + 0.82), col, pal["iced_coffee"], segs=10)

    # Zone 2: Coffee stall props (X = -10)
    for ci in range(4):
        cx = -10.85 + ci * 0.24
        add_cyl(f"Z2_IcedCoffeeCup_{ci+1}", 0.042, 0.032, 0.15, (cx, 1.98, 0.16 + 1.16), col, pal["iced_coffee"], segs=12)
        add_cyl(f"Z2_CupLid_{ci+1}", 0.045, 0.045, 0.02, (cx, 1.98, 0.16 + 1.24), col, pal["cup_clear"], segs=12)
    for mi in range(3):
        add_cyl(f"Z2_MilkCan_{mi+1}", 0.045, 0.045, 0.10, (-9.45 + mi * 0.11, 2.15, 0.16 + 1.14), col, pal["chrome"], segs=12)
    add_cyl("Z2_CoffeeKettle", 0.09, 0.07, 0.22, (-9.85, 2.38, 0.16 + 1.20), col, pal["chrome"], segs=14)

    # Zone 3: Tuk-Tuk repair shop props (X = 0)
    add_cyl("Z3_AirCompressorTank", 0.20, 0.20, 0.82, (-2.85, 5.45, 0.16 + 0.34), col, pal["comp_red"], segs=16, rot=(0.0, math.pi * 0.5, 0.0))
    add_box("Z3_AirCompressorMotor", (0.30, 0.24, 0.22), (-2.85, 5.45, 0.16 + 0.62), col, pal["dark_metal"])
    add_cyl("Z3_OilDrum1", 0.28, 0.28, 0.88, (-3.45, 6.40, 0.16 + 0.44), col, pal["drum_blue"], segs=18)
    add_box("Z3_ToolBox", (0.56, 0.28, 0.30), (1.85, 4.85, 0.16 + 0.15), col, pal["comp_red"], bevel=0.015)
    add_box("Z3_FloorJack", (0.52, 0.24, 0.12), (1.05, 3.85, 0.16 + 0.06), col, pal["comp_red"])

    # Zone 4: Cellcard phone shop interior display & sidewalk promo stand (X = 10.6)
    add_box("Z4_PhoneDisplayCounter", (3.6, 0.72, 1.05), (10.6, 5.85, 0.16 + 0.525), col, pal["shirt_white"], bevel=0.02)
    for pi in range(5):
        add_box(f"Z4_DisplayPhone_{pi+1}", (0.09, 0.04, 0.16), (9.2 + pi * 0.70, 5.80, 0.16 + 1.15), col, pal["phone_glow"], rot=(math.radians(-18), 0.0, 0.0))

    # Zone 5: Canadia Bank entrance planters & ATM keypad (X = 22.8)
    for px in (21.1, 26.3):
        add_box(f"Z5_EntryPlanter_{px:.1f}", (0.62, 0.62, 0.55), (px, 3.65, 0.16 + 0.275), col, pal["dark_metal"])
        add_sphere(f"Z5_EntryBush_{px:.1f}", 0.38, (px, 3.65, 0.16 + 0.82), col, pal["tuktuk_green"], scale=(1.0, 1.0, 1.15))


# ---------------------------------------------------------------------------
# Cameras & Render
# ---------------------------------------------------------------------------
def add_camera(name, loc, target, lens, col):
    if name in bpy.data.objects:
        bpy.data.objects.remove(bpy.data.objects[name], do_unlink=True)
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
# Main Phase 2 Build
# ---------------------------------------------------------------------------
def main():
    if os.path.exists(PHASE1_BLEND):
        bpy.ops.wm.open_mainfile(filepath=PHASE1_BLEND)
    else:
        import phase1_street_shell
        phase1_street_shell.main()

    pal = build_p2_palette()
    col_veh = get_or_create_collection("Vehicles_RideHailing")
    col_props = get_or_create_collection("Props_Detail")
    col_chars = get_or_create_collection("Characters")
    col_cams = get_or_create_collection("Cameras")

    # 1. Ride-hailing vehicles parked in front of each of the 5 stops
    # Zone 1 (Bai Srob): Moto-taxi parked curbside
    build_moto("Veh_Z1_MotoTaxi", (-20.4, -1.05, 0.0), 16.0, pal["moto_red"], col_veh, pal)

    # Zone 2 (Coffee Stall): PassApp-style Tuk-Tuk pulled up curbside
    build_tuktuk("Veh_Z2_TukTuk_Coffee", (-10.2, -1.45, 0.0), 8.0, pal["tuktuk_blue"], pal["canopy_cream"], col_veh, pal)

    # Zone 3 (Repair Shop): Tuk-Tuk nose-in at the open garage apron being serviced
    build_tuktuk("Veh_Z3_TukTuk_Repair", (0.2, 3.95, 0.16), 82.0, pal["tuktuk_yellow"], pal["canopy_navy"], col_veh, pal)

    # Zone 4 (Cellcard Phone Shop): Moto-taxi + Tuk-Tuk parked outside for data top-up
    build_moto("Veh_Z4_MotoTaxi", (8.6, -1.10, 0.0), 12.0, pal["moto_white"], col_veh, pal)
    build_tuktuk("Veh_Z4_TukTuk_Cellcard", (12.1, -1.50, 0.0), -6.0, pal["tuktuk_green"], pal["canopy_cream"], col_veh, pal)

    # Zone 5 (Canadia Bank): Ride-hailing Taxi Sedan + Tuk-Tuk outside bank & ATM
    build_tuktuk("Veh_Z5_TukTuk_ATM", (19.0, -1.45, 0.0), 6.0, pal["tuktuk_red"], pal["canopy_cream"], col_veh, pal)
    build_taxi_sedan("Veh_Z5_TaxiSedan_Bank", (24.4, -1.85, 0.0), 0.0, pal["taxi_silver"], col_veh, pal)

    # 2. Detailed zone props
    build_zone_props(col_props, pal)

    # 3. Posed documentary characters
    # Zone 1: Bai Srob vendor + moto-taxi driver picking up food + seated diner
    build_person("Char_Z1_Vendor", (-20.35, 2.95, 0.16), -90.0, pal["shirt_white"], pal["pants_dark"], pal["skin_a"], col_chars, pal, pose="serve", apron=True)
    build_person("Char_Z1_MotoDriver", (-20.45, 1.25, 0.16), 85.0, pal["shirt_green"], pal["pants_dark"], pal["skin_b"], col_chars, pal, pose="stand", helmet=True)
    build_person("Char_Z1_Diner", (-17.75, 2.38, 0.16), 90.0, pal["shirt_blue"], pal["pants_khaki"], pal["skin_a"], col_chars, pal, pose="sit")

    # Zone 2: Coffee vendor + tuk-tuk driver receiving iced coffee
    build_person("Char_Z2_CoffeeVendor", (-10.2, 2.85, 0.16), -90.0, pal["shirt_maroon"], pal["pants_dark"], pal["skin_a"], col_chars, pal, pose="serve", apron=True)
    build_person("Char_Z2_TukTukDriver", (-10.2, 1.20, 0.16), 90.0, pal["shirt_blue"], pal["pants_khaki"], pal["skin_b"], col_chars, pal, pose="stand")

    # Zone 3: Mechanic crouching beside tuk-tuk wheel + driver watching
    build_person("Char_Z3_Mechanic", (1.28, 3.25, 0.16), 170.0, pal["shirt_blue"], pal["pants_dark"], pal["skin_b"], col_chars, pal, pose="crouch")
    build_person("Char_Z3_DriverWatching", (-1.35, 2.75, 0.16), 25.0, pal["shirt_white"], pal["pants_khaki"], pal["skin_a"], col_chars, pal, pose="stand")

    # Zone 4: Moto/Tuk-tuk driver outside Cellcard checking smartphone + staff inside
    build_person("Char_Z4_DriverPhone", (9.95, 1.85, 0.16), 65.0, pal["shirt_green"], pal["pants_dark"], pal["skin_b"], col_chars, pal, pose="stand", holding_phone=True)
    build_person("Char_Z4_ShopStaff", (10.6, 6.45, 0.16), -90.0, pal["shirt_orange"], pal["pants_dark"], pal["skin_a"], col_chars, pal, pose="stand")

    # Zone 5: Driver using Canadia Bank ATM + taxi driver/customer near entrance
    build_person("Char_Z5_DriverATM", (18.75, 2.78, 0.16), 90.0, pal["shirt_blue"], pal["pants_dark"], pal["skin_b"], col_chars, pal, pose="serve")
    build_person("Char_Z5_BankVisitor", (23.4, 2.25, 0.16), 110.0, pal["shirt_white"], pal["pants_dark"], pal["skin_a"], col_chars, pal, pose="stand")

    # 4. Close-up verification cameras for all 5 beats + wide overview
    c1 = add_camera("Cam_Zone1_BaiSrob", (-20.8, -7.2, 1.85), (-19.8, 2.0, 1.65), 35.0, col_cams)
    c2 = add_camera("Cam_Zone2_Coffee", (-10.5, -7.2, 1.85), (-10.0, 1.8, 1.65), 35.0, col_cams)
    c3 = add_camera("Cam_Zone3_Repair", (-0.8, -8.5, 2.05), (0.2, 3.8, 2.15), 34.0, col_cams)
    c4 = add_camera("Cam_Zone4_Cellcard", (10.2, -9.2, 2.10), (10.6, 3.4, 2.35), 32.0, col_cams)
    c5 = add_camera("Cam_Zone5_CanadiaBank", (21.8, -11.5, 2.35), (22.4, 3.8, 2.95), 30.0, col_cams)
    cw = add_camera("Cam_Phase2_WideStreet", (-6.0, -34.0, 9.5), (3.5, 4.0, 2.8), 28.0, col_cams)

    bpy.context.scene.camera = cw
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=PHASE2_BLEND)
    print(f"Saved {PHASE2_BLEND}")

    render_cam(cw, os.path.join(PREV_DIR, "phase2_wide_street.png"))
    render_cam(c1, os.path.join(PREV_DIR, "phase2_z1_baisrob.png"))
    render_cam(c2, os.path.join(PREV_DIR, "phase2_z2_coffee.png"))
    render_cam(c3, os.path.join(PREV_DIR, "phase2_z3_repair.png"))
    render_cam(c4, os.path.join(PREV_DIR, "phase2_z4_cellcard.png"))
    render_cam(c5, os.path.join(PREV_DIR, "phase2_z5_canadia.png"))
    print("Phase 2 build and preview renders complete.")


if __name__ == "__main__":
    main()
