"""VAIC Phase 2 build: refined shell + furnished interior -> models/VAIC_Furnished.blend.

    blender -b --factory-startup --python scripts/build_vaic.py -- --build-furnished
    blender -b models/VAIC_Furnished.blend --factory-startup --python scripts/build_vaic.py -- --render-furnished

The Phase 1 baseline (models/VAIC_Shell.blend, config/environment.json and
its outputs) is never written. Phase 2 settings live in config/phase2.json.
"""
from __future__ import annotations

import csv
import time

import bpy

import architecture
import cameras
import garment_laboratory
import interaction_anchors
import interior_lighting
import lecture_studio
import lighting
import mannequins
import materials
import navigation
import signage
import vaic_utils as vu
from furniture import Interior

CHANGE_FIELDS = ["phase", "object_id", "change_type", "field", "original_value", "revised_value", "source", "reason"]
INVENTORY_FIELDS = ["object_name", "csv_id", "role", "component", "schedule_type", "room", "station", "collection",
                    "mesh_datablock", "mesh_shared_by", "location_x", "location_y", "location_z", "facing",
                    "yaw_deg", "bbox_min", "bbox_max", "size", "triangles", "materials", "source", "corrected", "label"]
GARMENT_FIELDS = ["garment_id", "name", "object_name", "mannequin", "station", "room", "world_x", "world_y", "world_z",
                  "facing", "status", "sme_validated", "garment_geometry", "purpose", "notes"]


def load_phase2():
    return vu.load_json("config/phase2.json")


def merged_collections(env, p2):
    return {**env["collections"], **p2["collections"]}


def check_blender_version(env):
    required = env["blender"]["required_version"]
    actual = "{}.{}".format(*bpy.app.version[:2])
    if actual != required:
        raise RuntimeError(f"Blender {required} required, running {bpy.app.version_string}")


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "VAIC_Furnished"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene.frame_start = scene.frame_end = scene.frame_current = 1
    bpy.context.preferences.filepaths.save_version = 0


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def world_bounds(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])


def write_csv(rel, fields, rows):
    path = vu.project_path(rel)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path


def inventory_rows(interior):
    rows = []
    users = {}
    for o in interior.objects.values():
        if o.type == "MESH":
            users.setdefault(o.data.name, []).append(o.name)
    for name in sorted(interior.objects):
        o = interior.objects[name]
        if o.type != "MESH":
            continue
        mn, mx = world_bounds(o)
        rows.append({
            "object_name": o.name, "csv_id": o.get("vaic_csv_id", ""), "role": o["vaic_role"],
            "component": o.get("vaic_component", ""), "schedule_type": o.get("vaic_schedule_type", ""),
            "room": o["vaic_room"], "station": o.get("vaic_station", ""),
            "collection": o.users_collection[0].name, "mesh_datablock": o.data.name,
            "mesh_shared_by": len(users[o.data.name]),
            "location_x": round(o.location.x, 4), "location_y": round(o.location.y, 4),
            "location_z": round(o.location.z, 4), "facing": o.get("vaic_facing", ""),
            "yaw_deg": signage.YAW_DEG.get(o.get("vaic_facing", "N"), 0.0),
            "bbox_min": " ".join(f"{v:.3f}" for v in mn), "bbox_max": " ".join(f"{v:.3f}" for v in mx),
            "size": " x ".join(f"{b - a:.3f}" for a, b in zip(mn, mx)), "triangles": triangles(o),
            "materials": "; ".join(sorted({m.name for m in o.data.materials if m})),
            "source": o["vaic_source"], "corrected": bool(o.get("vaic_corrected", False)),
            "label": o.get("vaic_label", ""),
        })
    return rows


def build_furnished(env):
    t0 = time.time()
    p2 = load_phase2()
    check_blender_version(env)
    reset_scene()
    paths = p2["paths"]

    raw = vu.read_schedule(vu.project_path(env["paths"]["coordinate_schedule"]))
    corr1 = vu.load_json(env["paths"]["coordinate_corrections"])
    rows1, changes = vu.apply_corrections(raw, corr1["corrections"])
    rows2, changes2 = vu.apply_corrections(rows1, p2["coordinate_corrections"])
    for c in changes2:
        c["phase"] = "2"
    p2_corrected = {c["object_id"] for c in p2["coordinate_corrections"]}
    roles = env["schedule_type_roles"]
    furniture_rows = {r.object_id: r for r in rows2 if r.object_type not in roles}
    for r in list(furniture_rows.values()):
        if r.corrected and r.object_id not in p2_corrected:
            raise RuntimeError(f"unexpected correction flag on {r.object_id}")

    print("[VAIC-P2] generating signage textures")
    requests = signage.collect_requests(p2, furniture_rows)
    textures = signage.generate_textures(p2, requests, paths["signage_dir"])

    print("[VAIC-P2] building refined shell")
    arch = p2["architecture"]
    builder = architecture.build_shell(env, rows2, changes,
                                       options={"ceiling_mode": arch["ceiling_mode"], "ramps": arch["ramps"]})
    mat_cfg = vu.load_json(env["paths"]["materials"])
    mats = materials.build_materials(mat_cfg)
    mats.update(materials.build_materials(vu.load_json(paths["materials"])))
    materials.assign_materials(builder.objects, mat_cfg, mats, env)
    for o in builder.objects.values():
        o["vaic_layer"] = "context" if o["vaic_role"] == "context" else "shell"

    print("[VAIC-P2] furnishing interior")
    presentation = builder.collection("presentation")
    interior = Interior(env, p2, mats, textures, furniture_rows, presentation)
    lecture_studio.build(interior)
    garment_laboratory.build(interior)
    signage.place_signs(interior)
    garment_records = mannequins.place_garment_placeholders(interior)
    fixtures, render_lights = interior_lighting.build(interior)
    anchor_records = interaction_anchors.build(interior, builder.objects)

    missing = sorted(set(furniture_rows) - {o.get("vaic_csv_id") for o in interior.objects.values()})
    if missing:
        raise RuntimeError(f"scheduled furniture rows not built: {missing}")

    cameras.build_cameras({"cameras": p2["cameras"]}, presentation)
    lighting.build_lighting(env, presentation)
    bpy.context.view_layer.update()

    print("[VAIC-P2] navigation analysis and navmesh")
    tn = time.time()
    all_objs = list(builder.objects.values()) + list(interior.objects.values())
    grid = navigation.analyze(all_objs, p2["navigation"], include_interior=True)
    nav_coll = interior.collection("navigation")
    navmesh, nav_stats = navigation.build_navmesh(grid, "NAV-MESH", nav_coll, mats["VAIC_NavMesh"],
                                                  cell_factor=int(round(p2["navigation"]["navmesh_cell"] /
                                                                        p2["navigation"]["grid_step"])))
    for k, v in {"vaic_id": "NAV-MESH", "vaic_role": "navmesh", "vaic_layer": "navigation", "vaic_room": "Site",
                 "vaic_source": "Generated by scripts/navigation.py (furnished, doors open)",
                 "vaic_open_surface": True}.items():
        navmesh[k] = v
    nav_coll.hide_render = True
    bpy.context.view_layer.layer_collection.children[nav_coll.name].hide_viewport = True
    nav_seconds = round(time.time() - tn, 1)

    shell = [o for o in builder.objects.values() if o["vaic_role"] != "context"]
    fingerprint_shell = vu.geometry_fingerprint(shell)
    fingerprint_interior = vu.geometry_fingerprint([o for o in interior.objects.values() if o.type == "MESH"])

    blend_path = vu.project_path(paths["furnished_blend"])
    if blend_path.resolve() == vu.project_path(env["paths"]["blend_file"]).resolve():
        raise RuntimeError("refusing to overwrite the Phase 1 baseline model")
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    all_changes = [{"phase": c.get("phase", "1"), **c} for c in changes] + changes2
    write_csv(paths["coordinate_changes"], CHANGE_FIELDS, all_changes)
    inv = inventory_rows(interior)
    write_csv(paths["furniture_inventory"], INVENTORY_FIELDS, inv)
    write_csv(paths["garment_manifest"], GARMENT_FIELDS, garment_records)
    vu.write_json(paths["anchor_manifest"], {
        "project": env["project"]["name"], "phase": "Development Phase 2",
        "coordinate_system": "Blender world, meters; origin at the SW exterior building corner, +X east, +Y north, +Z up",
        "rotation_convention": "rotation_euler_deg is XYZ Euler; the anchor arrow (empty local +Z) points along 'facing'",
        "runtime_status": "NOT TESTED - anchors are placement metadata only",
        "anchors": anchor_records})

    mesh_objs = [o for o in interior.objects.values() if o.type == "MESH"]
    unique_meshes = {o.data.name for o in mesh_objs}
    manifest = {
        "project": env["project"], "phase": "Development Phase 2 - interior development",
        "blender_version": bpy.app.version_string, "blend_file": paths["furnished_blend"],
        "build_seconds": round(time.time() - t0, 1), "navigation_seconds": nav_seconds,
        "shell_fingerprint_sha256": fingerprint_shell, "interior_fingerprint_sha256": fingerprint_interior,
        "phase1_baseline_untouched": env["paths"]["blend_file"],
        "architecture_options": {"ceiling_mode": arch["ceiling_mode"], "ramps": [r["object_id"] for r in arch["ramps"]]},
        "phase2_corrections": [c["object_id"] for c in p2["coordinate_corrections"]],
        "change_count": {"phase1": sum(1 for c in all_changes if c["phase"] == "1"),
                         "phase2": sum(1 for c in all_changes if c["phase"] == "2")},
        "shell_objects": len(builder.objects),
        "interior_objects": {"mesh": len(mesh_objs), "unique_meshes": len(unique_meshes),
                             "empties": sum(1 for o in interior.objects.values() if o.type == "EMPTY")},
        "render_lights": len(render_lights), "fixtures": len(fixtures),
        "textures": {k: {"path": v["path"], "resolution": v["resolution"], "size_m": [round(s, 3) for s in v["size_m"]],
                         "template": v["template"]} for k, v in textures.items()},
        "navmesh": nav_stats,
        "navigation_grid": {"cells": grid.n, "step": grid.step, "reachable_cells": len(grid.dist),
                            "step_edges": grid.edge_count},
        "garments": garment_records, "anchors": [a["identifier"] for a in anchor_records],
    }
    vu.write_json(paths["build_manifest"], manifest)
    import phase2_report
    phase2_report.write_build_report(env, p2)
    print(f"[VAIC-P2] built {len(builder.objects)} shell + {len(interior.objects)} interior objects in "
          f"{manifest['build_seconds']} s; saved {blend_path}")
    return manifest


def render_furnished(env, only=None):
    import render_views
    p2 = load_phase2()
    check_blender_version(env)
    if bpy.data.objects.get("L01_Media_Board_Screen") is None:
        raise RuntimeError("Open models/VAIC_Furnished.blend before rendering")
    manifest = render_views.render_all(env, only, views=p2["cameras"], renders_rel=p2["paths"]["renders_dir"],
                                       collections=merged_collections(env, p2))
    manifest["note"] = ("Blender EEVEE presentation renders of models/VAIC_Furnished.blend. These are not FrameVR or "
                        "OpenSim screenshots; platform appearance is NOT TESTED.")
    path = vu.project_path(p2["paths"]["render_manifest"])
    if only and path.exists():
        old = vu.load_json(p2["paths"]["render_manifest"])
        keep = [v for v in old.get("views", []) if v["file"].split("/")[-1] not in only]
        manifest["views"] = sorted(keep + manifest["views"], key=lambda v: v["file"])
    vu.write_json(p2["paths"]["render_manifest"], manifest)
