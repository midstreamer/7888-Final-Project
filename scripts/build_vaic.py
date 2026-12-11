"""VAIC Phase 1 entry point (run inside Blender 4.5 in background mode).

    blender -b --factory-startup --python scripts/build_vaic.py -- --build
    blender -b models/VAIC_Shell.blend --factory-startup --python scripts/build_vaic.py -- --render
    blender -b --factory-startup --python scripts/build_vaic.py -- --report
"""
from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bpy  # noqa: E402

import architecture  # noqa: E402
import cameras  # noqa: E402
import lighting  # noqa: E402
import materials  # noqa: E402
import report  # noqa: E402
import vaic_utils as vu  # noqa: E402

CHANGE_FIELDS = ["phase", "object_id", "change_type", "field", "original_value", "revised_value", "source", "reason"]


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="VAIC architectural shell pipeline")
    parser.add_argument("--build", action="store_true", help="generate the shell and save the .blend")
    parser.add_argument("--render", action="store_true", help="render presentation views from the loaded .blend")
    parser.add_argument("--report", action="store_true", help="regenerate docs/build_report.md")
    parser.add_argument("--only", nargs="*", help="render only these output file names")
    parser.add_argument("--verify-phase1", action="store_true",
                        help="rebuild the Phase 1 shell in memory and compare its fingerprint (writes nothing)")
    parser.add_argument("--build-furnished", action="store_true",
                        help="Phase 2: build models/VAIC_Furnished.blend (Phase 1 files untouched)")
    parser.add_argument("--render-furnished", action="store_true",
                        help="Phase 2: render renders/phase2/ from the loaded VAIC_Furnished.blend")
    parser.add_argument("--preview", action="store_true",
                        help="render at 40%% resolution (sets VAIC_RENDER_PERCENT=40 unless already set)")
    parser.add_argument("--export-pilot", action="store_true",
                        help="Phase 2: FrameVR GLB + OpenSim COLLADA pilot exports and reimport verification "
                             "(reads models/VAIC_Furnished.blend, never saves it)")
    return parser.parse_args(argv)


def check_blender_version(env):
    required = env["blender"]["required_version"]
    actual = "{}.{}".format(*bpy.app.version[:2])
    if actual != required:
        raise RuntimeError(f"Blender {required} required, running {bpy.app.version_string}")


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "VAIC_Shell"
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene.frame_start = scene.frame_end = scene.frame_current = 1


def write_changes_csv(env, changes, keep_phases=()):
    """Write the change log; rows of ``keep_phases`` already in the file are preserved."""
    path = vu.project_path(env["paths"]["coordinate_changes"])
    path.parent.mkdir(parents=True, exist_ok=True)
    kept = []
    if keep_phases and path.exists():
        with open(path, newline="", encoding="utf-8") as fh:
            kept = [r for r in csv.DictReader(fh) if r.get("phase") in keep_phases]
    rows = [{"phase": "1", **c} for c in changes] + kept
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CHANGE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    return path


def object_record(obj, mat_summary):
    mw = obj.matrix_world
    pts = [mw @ v.co for v in obj.data.vertices]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    return {
        "id": obj.name,
        "role": obj["vaic_role"],
        "room": obj["vaic_room"],
        "collection": obj.users_collection[0].name,
        "source": obj["vaic_source"],
        "label": obj.get("vaic_label", ""),
        "location": [round(v, 4) for v in obj.location],
        "bbox_min": [round(v, 4) for v in mn],
        "bbox_max": [round(v, 4) for v in mx],
        "size": [round(b - a, 4) for a, b in zip(mn, mx)],
        "vertices": len(obj.data.vertices),
        "faces": len(obj.data.polygons),
        "materials": mat_summary.get(obj.name, []),
        "corrected": bool(obj.get("vaic_corrected", False)),
    }


def build(env, save=True):
    t0 = time.time()
    check_blender_version(env)
    reset_scene()
    bpy.context.preferences.filepaths.save_version = 0

    schedule_path = vu.project_path(env["paths"]["coordinate_schedule"])
    rows = vu.read_schedule(schedule_path)
    corr_cfg = vu.load_json(env["paths"]["coordinate_corrections"])
    corrected, changes = vu.apply_corrections(rows, corr_cfg["corrections"])
    roles = env["schedule_type_roles"]
    raw_audit = vu.audit_schedule_overlaps(rows, roles)
    corrected_audit = vu.audit_schedule_overlaps(corrected, roles)

    builder = architecture.build_shell(env, corrected, changes)

    mat_cfg = vu.load_json(env["paths"]["materials"])
    mats = materials.build_materials(mat_cfg)
    mat_summary = materials.assign_materials(builder.objects, mat_cfg, mats, env)

    presentation = builder.collection("presentation")
    cameras.build_cameras(env, presentation)
    lighting.build_lighting(env, presentation)
    bpy.context.view_layer.update()

    shell = [o for o in builder.objects.values() if o["vaic_role"] != "context"]
    fingerprint = vu.geometry_fingerprint(shell)

    if not save:
        recorded = vu.load_json(env["paths"]["build_manifest"]).get("geometry_fingerprint_sha256")
        match = recorded == fingerprint
        print(f"[VAIC] Phase 1 dry-run fingerprint {fingerprint} "
              f"{'MATCHES' if match else 'DIFFERS FROM'} recorded {recorded}")
        if not match:
            raise SystemExit(1)
        return {"geometry_fingerprint_sha256": fingerprint, "matches_recorded": match}

    blend_path = vu.project_path(env["paths"]["blend_file"])
    blend_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend_path), compress=True)

    write_changes_csv(env, changes, keep_phases=("2",))

    collections = {}
    for obj in builder.objects.values():
        collections.setdefault(obj.users_collection[0].name, []).append(obj.name)

    deferred_by_type = {}
    for row in builder.deferred:
        deferred_by_type.setdefault(row.object_type, []).append(row.object_id)

    manifest = {
        "project": env["project"],
        "blender_version": bpy.app.version_string,
        "blend_file": env["paths"]["blend_file"],
        "build_seconds": round(time.time() - t0, 2),
        "geometry_fingerprint_sha256": fingerprint,
        "schedule": {
            "path": env["paths"]["coordinate_schedule"],
            "rows": len(rows),
            "architectural_rows": len(rows) - len(builder.deferred),
            "deferred_rows": len(builder.deferred),
            "deferred_by_type": deferred_by_type,
            "raw_overlap_audit": raw_audit,
            "corrected_overlap_audit": corrected_audit,
        },
        "corrections_applied": [c["object_id"] for c in corr_cfg["corrections"]],
        "change_count": len(changes),
        "documented_inconsistencies": corr_cfg["documented_inconsistencies"],
        "collections": {k: sorted(v) for k, v in sorted(collections.items())},
        "doors": [{
            "id": d["row"].object_id,
            "label": d["label"],
            "closed_location": list(d["obj"]["vaic_closed_location"]),
            "open_location": list(d["obj"]["vaic_open_location"]),
            "slide": f"{d['distance']:+.2f} m {vu.AXIS_NAME[d['axis']]}",
            "pocket_host": d["host"],
            "pocket_min": [round(v, 4) for v in d["pocket"][0]],
            "pocket_max": [round(v, 4) for v in d["pocket"][1]],
        } for d in builder.doors],
        "windows": [{"id": w["id"], "shape": w["shape"], "opening_width": w["width"],
                     "opening_height": w["height"], "center_along": w["cu"], "center_z": w["cv"]}
                    for w in builder.windows],
        "materials": sorted(mats),
        "objects": [object_record(o, mat_summary) for o in sorted(builder.objects.values(), key=lambda o: o.name)],
    }
    vu.write_json(env["paths"]["build_manifest"], manifest)
    print(f"[VAIC] built {len(builder.objects)} objects in {manifest['build_seconds']} s; "
          f"saved {blend_path}; fingerprint {fingerprint[:16]}")
    return manifest


def render(env, only=None):
    import render_views
    check_blender_version(env)
    if "vaic_id" not in {k for o in bpy.data.objects for k in o.keys()}:
        raise RuntimeError("Open models/VAIC_Shell.blend before rendering")
    manifest = render_views.render_all(env, only)
    vu.write_json(env["paths"]["render_manifest"], manifest)


def main():
    args = parse_args()
    env = vu.load_environment()
    if args.verify_phase1:
        build(env, save=False)
        return
    if args.preview:
        os.environ.setdefault("VAIC_RENDER_PERCENT", "40")
    if args.export_pilot:
        import export_platforms
        export_platforms.export_all(env)
        return
    if args.build_furnished or args.render_furnished:
        import furnished
        if args.build_furnished:
            furnished.build_furnished(env)
        if args.render_furnished:
            furnished.render_furnished(env, args.only)
        return
    if not (args.build or args.render or args.report):
        args.build = True
    if args.build:
        build(env)
    if args.render:
        render(env, args.only)
    report.write_build_report(env)


if __name__ == "__main__":
    main()
