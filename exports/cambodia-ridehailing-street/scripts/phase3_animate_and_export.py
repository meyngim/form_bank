"""
Phase 3: Cambodia Ride-Hailing Economic Artery — 24s Tracking Camera, Final .blend, Light-Free .glb & Beat Renders
Builds on top of cambodia_ridehailing_street_phase2.blend (auto-runs Phase 2 & Phase 1 if missing).

Does NOT publish to Formbank (.asset-library/) yet — saves all outputs inside:
  exports/cambodia-ridehailing-street/
"""

import math
import os
import sys
import bpy
from mathutils import Vector

BASE_DIR = "/Users/HaruMalik/Desktop/AnajakSoftware-Products/3d-listing/exports/cambodia-ridehailing-street"
SCRIPT_DIR = os.path.join(BASE_DIR, "scripts")
PREV_DIR = os.path.join(BASE_DIR, "previews")
PHASE2_BLEND = os.path.join(BASE_DIR, "cambodia_ridehailing_street_phase2.blend")
FINAL_BLEND = os.path.join(BASE_DIR, "cambodia_ridehailing_street.blend")
FINAL_GLB = os.path.join(BASE_DIR, "cambodia_ridehailing_street.glb")
COVER_OUT = os.path.join(BASE_DIR, "cover_cambodia_street.png")

os.makedirs(PREV_DIR, exist_ok=True)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def set_smooth_bezier(obj):
    if not obj.animation_data or not obj.animation_data.action:
        return
    action = obj.animation_data.action
    # Blender 4.4+ layered actions or legacy fcurves
    fcurves = getattr(action, "fcurves", None)
    if fcurves is None and hasattr(action, "layers"):
        fcurves = []
        for layer in action.layers:
            for strip in layer.strips:
                for bag in getattr(strip, "channelbags", []):
                    fcurves.extend(bag.fcurves)
    if not fcurves:
        return
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.handle_left_type = 'AUTO_CLAMPED'
            kp.handle_right_type = 'AUTO_CLAMPED'


def build_24s_tracking_camera(col_cams):
    scene = bpy.context.scene
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 576  # 24 seconds @ 24 fps

    for old_name in ("Cam_Hero_24s_Track", "Cam_Track_Target"):
        if old_name in bpy.data.objects:
            bpy.data.objects.remove(bpy.data.objects[old_name], do_unlink=True)

    # Animated Track Target Empty
    target = bpy.data.objects.new("Cam_Track_Target", None)
    target.empty_display_type = 'SPHERE'
    target.empty_display_size = 0.5
    link_obj(target, col_cams)

    # Animated Hero Camera
    cam_data = bpy.data.cameras.new("Cam_Hero_24s_Track_Data")
    cam_data.lens = 32.0
    cam_data.clip_end = 350.0
    cam = bpy.data.objects.new("Cam_Hero_24s_Track", cam_data)
    link_obj(cam, col_cams)

    track_con = cam.constraints.new(type='TRACK_TO')
    track_con.target = target
    track_con.track_axis = 'TRACK_NEGATIVE_Z'
    track_con.up_axis = 'UP_Y'

    # 24-second choreography (576 frames @ 24 fps):
    # Beat 1 (0-4s):   Bai Srob cart + moto-taxi
    # Beat 2 (4-8s):   Coffee stall + blue tuk-tuk
    # Beat 3 (8-12s):  Tuk-tuk repair shop + mechanic + yellow tuk-tuk
    # Beat 4 (12-16s): Cellcard phone shop + moto-taxi + green tuk-tuk
    # Beat 5 (16-20s): Canadia Bank + ATM + red tuk-tuk + silver taxi
    # Beat 6 (20-24s): Crane-up wide establishing pull-back across the whole street
    keyframes = [
        # (frame, cam_loc, target_loc, lens)
        (1,   (-21.2, -7.8, 1.85), (-19.8, 2.0, 1.65), 34.0),
        (78,  (-18.6, -7.8, 1.85), (-19.2, 2.1, 1.65), 34.0),
        (108, (-11.6, -7.8, 1.85), (-10.0, 1.9, 1.65), 34.0),
        (178, (-9.0,  -7.8, 1.90), (-9.6,  2.1, 1.70), 34.0),
        (206, (-1.8,  -8.8, 2.05), (0.2,   3.5, 2.10), 33.0),
        (274, (1.4,   -8.8, 2.05), (0.6,   3.5, 2.10), 33.0),
        (304, (8.8,   -9.4, 2.15), (10.6,  3.5, 2.35), 32.0),
        (372, (12.0,  -9.4, 2.15), (11.0,  3.5, 2.35), 32.0),
        (402, (19.6, -11.2, 2.35), (22.2,  3.8, 2.95), 30.0),
        (472, (23.6, -11.4, 2.40), (22.8,  3.8, 3.00), 30.0),
        (576, (2.5,  -35.5, 10.2), (3.0,   3.8, 2.60), 27.0),
    ]

    for frame, cam_loc, tgt_loc, lens in keyframes:
        scene.frame_set(frame)
        cam.location = Vector(cam_loc)
        cam.keyframe_insert(data_path="location", frame=frame)
        cam_data.lens = lens
        cam_data.keyframe_insert(data_path="lens", frame=frame)
        target.location = Vector(tgt_loc)
        target.keyframe_insert(data_path="location", frame=frame)

    set_smooth_bezier(cam)
    set_smooth_bezier(target)
    scene.frame_set(1)
    scene.camera = cam
    return cam


def render_frame(cam_obj, frame, out_path):
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.frame_set(frame)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"Rendered frame {frame} -> {out_path}")


def main():
    if os.path.exists(PHASE2_BLEND):
        bpy.ops.wm.open_mainfile(filepath=PHASE2_BLEND)
    else:
        import phase2_vehicles_props_characters
        phase2_vehicles_props_characters.main()

    col_cams = get_or_create_collection("Cameras")
    hero_cam = build_24s_tracking_camera(col_cams)

    # Pack all textures and save final editable .blend
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=FINAL_BLEND)
    print(f"Saved final .blend -> {FINAL_BLEND}")

    # Export Formbank-ready light-free, uncompressed GLB (prevents Three.js lighting blowout)
    bpy.ops.export_scene.gltf(
        filepath=FINAL_GLB,
        export_format='GLB',
        export_texcoords=True,
        export_normals=True,
        export_materials='EXPORT',
        export_lights=False,
        export_cameras=False,
        export_draco_mesh_compression_enable=False,
        export_apply=True,
    )
    print(f"Exported Formbank-ready GLB -> {FINAL_GLB}")

    # Render cover image (final wide reveal frame) + 5 beat keyframe previews
    render_frame(hero_cam, 576, COVER_OUT)
    beat_frames = [
        (36,  "beat1_baisrob.png"),
        (140, "beat2_coffee.png"),
        (240, "beat3_repair.png"),
        (338, "beat4_cellcard.png"),
        (438, "beat5_canadia.png"),
        (576, "beat6_wide_reveal.png"),
    ]
    for frame, fname in beat_frames:
        render_frame(hero_cam, frame, os.path.join(PREV_DIR, fname))

    print("Phase 3 complete: final .blend, .glb, cover, and all 6 beat previews generated.")


if __name__ == "__main__":
    main()
