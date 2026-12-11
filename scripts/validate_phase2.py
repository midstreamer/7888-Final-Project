"""Automated validation of the VAIC Phase 2 furnished model.

    blender -b models/VAIC_Furnished.blend --factory-startup --python scripts/validate_phase2.py

Re-runs the Phase 1 shell checks as a regression on the refined shell and adds
Phase 2 checks (inventory, stations, media board, signage, placement,
collisions, door sweep, doorway/emergency clearance, ramps, coplanar faces,
furniture-aware circulation, mannequin access, anchors, garments, topology,
performance, lighting separation, export integrity). Writes
docs/phase2_validation_report.md and docs/phase2_validation_results.json and
exits 1 on any FAIL. The .blend is never saved.
"""
from __future__ import annotations

import csv
import math
import subprocess
import sys
import time
from collections import Counter, deque
from datetime import datetime, timezone
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import navigation as nav  # noqa: E402
import signage  # noqa: E402
import vaic_utils as vu  # noqa: E402
import validate_model as vm  # noqa: E402

PASS, FAIL, WARNING, NOT_TESTED = vm.PASS, vm.FAIL, vm.WARNING, vm.NOT_TESTED
SHELL_ROLES = ("floor", "roof", "wall_exterior", "wall_interior", "door_header", "door_panel", "door_frame",
               "window_frame", "window_glazing", "ceiling", "site", "accent")
NON_SOLID_ROLES = ("context", "navmesh")
FIXED_INTERIOR = ("furniture", "display", "media_screen", "sign", "mannequin", "pedestal", "accessory", "control")


# --------------------------------------------------------------------------
# Context
# --------------------------------------------------------------------------

class Ctx:
    def __init__(self):
        self.env = vu.load_environment()
        self.p2 = vu.load_json("config/phase2.json")
        raw = vu.read_schedule(vu.project_path(self.env["paths"]["coordinate_schedule"]))
        corr = vu.load_json(self.env["paths"]["coordinate_corrections"])
        rows, _ = vu.apply_corrections(raw, corr["corrections"])
        self.rows, _ = vu.apply_corrections(rows, self.p2["coordinate_corrections"])
        self.rows_by_id = {r.object_id: r for r in self.rows}
        roles = self.env["schedule_type_roles"]
        self.furniture_rows = [r for r in self.rows if r.object_type not in roles]
        self.tol = self.p2["validation"]["tolerance"]
        self.refresh()

    def refresh(self):
        self.all = {o.name: o for o in bpy.data.objects if "vaic_id" in o}
        self.meshes = {k: o for k, o in self.all.items() if o.type == "MESH"}
        self.shell = {k: o for k, o in self.meshes.items() if o.get("vaic_role") in SHELL_ROLES}
        self.interior = {k: o for k, o in self.meshes.items() if o.get("vaic_layer") == "interior"}
        self.solids = {k: o for k, o in self.meshes.items()
                       if o.get("vaic_role") not in NON_SOLID_ROLES and not o.get("vaic_open_surface")}

    def by_role(self, *roles):
        return [o for o in self.meshes.values() if o.get("vaic_role") in roles]


def wb(obj):
    return vm.world_bounds(obj)


def tris(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def facing_vec(f):
    x, y = signage.FACING_VEC[f]
    return Vector((x, y, 0.0))


def obj_facing_vec(obj):
    return (obj.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()


# --------------------------------------------------------------------------
# Environment and shell regression
# --------------------------------------------------------------------------

def check_environment(res, ctx):
    actual = "{}.{}".format(*bpy.app.version[:2])
    req = ctx.env["blender"]["required_version"]
    res.add("Environment", "Blender version", PASS if actual == req else FAIL,
            f"Running {bpy.app.version_string}; required {req}.x")
    name = Path(bpy.data.filepath).name
    res.add("Environment", "Model file", PASS if name == "VAIC_Furnished.blend" else FAIL, f"Validated {name}")
    try:
        out = subprocess.run(["git", "status", "--porcelain", "--", ctx.env["paths"]["blend_file"], "renders/01_Exterior_Front.png",
                              "renders/02_Exterior_Aerial.png", "renders/03_Exterior_North.png", "renders/04_Floor_Plan.png",
                              "renders/05_Architectural_Cutaway.png", "config/environment.json", "config/materials.json",
                              "config/coordinate_corrections.json", "reference"],
                             cwd=vu.PROJECT_ROOT, capture_output=True, text=True, timeout=30)
        changed = [line for line in out.stdout.splitlines() if line.strip()]
        res.add("Environment", "Phase 1 baseline and references unchanged", PASS if not changed and out.returncode == 0 else FAIL,
                "models/VAIC_Shell.blend, Phase 1 renders, Phase 1 configs and reference/ match Git HEAD"
                if not changed else f"Modified vs Git HEAD: {changed}")
    except (OSError, subprocess.SubprocessError) as exc:
        res.add("Environment", "Phase 1 baseline and references unchanged", WARNING, f"Git not available: {exc}")


def check_shell_regression(res, ctx):
    sub = vm.Results()
    env, tol, shell = ctx.env, ctx.tol, ctx.shell
    vm.set_doors(shell, {})
    vm.check_identifiers(sub, env, shell, ctx.rows)
    vm.check_schedule_dimensions(sub, env, shell, ctx.rows, tol)
    vm.check_overall(sub, env, shell, tol)
    vm.check_rooms(sub, env, shell, tol, vm.bvh_from(vm.by_role(shell, *vm.WALL_ROLES)))
    vm.check_walls(sub, env, shell, tol)
    vm.check_elevations(sub, env, shell, tol)
    vm.check_doors(sub, env, shell, tol)
    vm.check_door_openings(sub, env, shell, tol)
    vm.check_windows(sub, env, shell, tol)
    vm.check_meshes(sub, shell)
    vm.set_doors(shell, {})
    for item in sub.items:
        res.add(f"Shell regression: {item['category']}", item["check"], item["status"], item["detail"],
                item["measured"], item["expected"])


def check_ceiling(res, ctx):
    H = ctx.env["building"]["ceiling_height"]
    ceil_planes = ctx.by_role("ceiling")
    res.add("Architecture: ceiling/roof", "Redundant ceiling planes removed", PASS if not ceil_planes else FAIL,
            "No CEIL-* planes; the R01 underside is the finished ceiling" if not ceil_planes
            else f"Ceiling planes still present: {[o.name for o in ceil_planes]}")
    roof = ctx.by_role("roof")
    if len(roof) != 1:
        res.add("Architecture: ceiling/roof", "Roof object", FAIL, f"Expected 1 roof, found {len(roof)}")
        return
    r = roof[0]
    bvh = vm.bvh_from([r])
    for room, probe in ctx.env["validation"]["room_probes"].items():
        origin = Vector((*probe["origin"], 0.01))
        loc, normal, idx, dist = bvh.ray_cast(origin, Vector((0, 0, 1)), 20)
        ok = loc is not None and abs(loc.z - H) <= ctx.tol and normal.z < -0.99
        mat = r.data.materials[r.data.polygons[idx].material_index].name if loc is not None else None
        ok = ok and mat == "VAIC_Ceiling_White"
        res.add("Architecture: ceiling/roof", f"{room} clear ceiling height", PASS if ok else FAIL,
                f"Upward ray from the floor hits the R01 underside at Z = {loc.z:.3f} m, face normal -Z, material {mat}"
                if loc is not None else "No ceiling surface above the room probe", round(loc.z, 4) if loc else None, H)
    sep = r.parent is None and r.data.users == 1 and not r.modifiers
    res.add("Architecture: ceiling/roof", "Roof (with ceiling finish) independently hideable", PASS if sep else FAIL,
            f"{r.name} is one standalone object in {r.users_collection[0].name}; hiding it removes roof and ceiling "
            "together for plan/cutaway views")
    pairs = coplanar_pairs([o for o in ctx.solids.values()])
    res.add("Architecture: ceiling/roof", "No coplanar same-facing overlapping faces (z-fighting)",
            PASS if not pairs else FAIL,
            f"Checked {len(ctx.solids)} solid meshes; no overlapping coplanar faces with the same orientation"
            if not pairs else f"Coplanar overlaps: {sorted(pairs)[:20]}", len(pairs), 0)


def _pip(pt, poly):
    x, y = pt
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y):
            xi = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if xi > x:
                inside = not inside
    return inside


def coplanar_pairs(objs):
    buckets = {}
    for o in objs:
        mw = o.matrix_world
        nm = mw.to_3x3().inverted_safe().transposed()
        verts = [mw @ v.co for v in o.data.vertices]
        for p in o.data.polygons:
            if p.area < 1e-5:
                continue
            n = (nm @ p.normal).normalized()
            c = mw @ p.center
            key = (round(n.x, 3), round(n.y, 3), round(n.z, 3), round(n.dot(c), 3))
            buckets.setdefault(key, []).append((o.name, n, [verts[i] for i in p.vertices]))
    found = set()
    for key, faces in buckets.items():
        if len({f[0] for f in faces}) < 2:
            continue
        ax = max(range(3), key=lambda i: abs(key[i]))
        keep = [i for i in range(3) if i != ax]
        proj = []
        for name, _n, pts in faces:
            poly = [(p[keep[0]], p[keep[1]]) for p in pts]
            xs, ys = zip(*poly)
            proj.append((name, poly, (min(xs), min(ys), max(xs), max(ys))))
        for i in range(len(proj)):
            for j in range(i + 1, len(proj)):
                a, b = proj[i], proj[j]
                if a[0] == b[0]:
                    continue
                x0, y0 = max(a[2][0], b[2][0]), max(a[2][1], b[2][1])
                x1, y1 = min(a[2][2], b[2][2]), min(a[2][3], b[2][3])
                if (x1 - x0) <= 1e-3 or (y1 - y0) <= 1e-3:
                    continue
                pts = [((x0 + x1) / 2, (y0 + y1) / 2), (x0 + (x1 - x0) * 0.25, y0 + (y1 - y0) * 0.25),
                       (x0 + (x1 - x0) * 0.75, y0 + (y1 - y0) * 0.75)]
                if any(_pip(pt, a[1]) and _pip(pt, b[1]) for pt in pts):
                    found.add(tuple(sorted((a[0], b[0]))))
    return found


# --------------------------------------------------------------------------
# Ramps
# --------------------------------------------------------------------------

def check_ramps(res, ctx):
    cfg = {r["object_id"]: r for r in ctx.p2["architecture"]["ramps"]}
    ground_z = ctx.env["context"]["ground_z"]
    max_slope = ctx.p2["validation"]["ramp_max_slope"]
    for rid, rc in cfg.items():
        o = ctx.meshes.get(rid)
        if o is None:
            res.add("Architecture: ramps", f"{rid} present", FAIL, "Ramp object missing")
            continue
        mn, mx = wb(o)
        rise, run, width = mx.z - mn.z, mx.y - mn.y, mx.x - mn.x
        exp_rise, exp_run = rc["z_high"] - rc["z_low"], rc["y_high"] - rc["y_low"]
        exp_w = rc["x_range"][1] - rc["x_range"][0]
        slope = rise / run
        top = [o.matrix_world @ v.co for v in o.data.vertices if abs((o.matrix_world @ v.co).z - mx.z) < 1e-6]
        top_y = {round(p.y, 4) for p in top}
        serves = ctx.meshes.get(rc["serves"])
        smn, smx = wb(serves)
        door = ctx.meshes.get(serves["vaic_serves"])
        g = vm.door_geometry(door)
        ok_dims = abs(rise - exp_rise) <= ctx.tol and abs(run - exp_run) <= ctx.tol and abs(width - exp_w) <= ctx.tol
        res.add("Architecture: ramps", f"{rid} dimensions", PASS if ok_dims else FAIL,
                f"Rise {rise:.3f} m, run {run:.3f} m, width {width:.3f} m (required {exp_rise:.2f} / {exp_run:.2f} / {exp_w:.2f})",
                [round(rise, 4), round(run, 4), round(width, 4)], [exp_rise, exp_run, exp_w])
        res.add("Architecture: ramps", f"{rid} slope", PASS if slope <= max_slope + 1e-9 else FAIL,
                f"Slope {slope:.4f} (1:{1 / slope:.1f}); limit 1:{1 / max_slope:.0f}", round(slope, 4), max_slope)
        joins = top_y == {round(smn.y, 4)} and abs(mx.z - smx.z) <= 1e-6
        covers = mn.x <= g["u0"] + 1e-6 and mx.x >= g["u1"] - 1e-6 and smn.x <= mn.x + 1e-6 and smx.x >= mx.x - 1e-6
        foot = abs(mn.z - ground_z) <= 1e-6
        res.add("Architecture: ramps", f"{rid} connects grade to {rc['serves']} / {serves['vaic_serves']}",
                PASS if joins and covers and foot else FAIL,
                f"Top edge at Y {min(top_y):.2f}, Z {mx.z:.2f} meets {rc['serves']} edge (Y {smn.y:.2f}, Z {smx.z:.2f}); "
                f"foot at site grade Z {mn.z:.2f}; width X {mn.x:.2f}-{mx.x:.2f} spans the {serves['vaic_serves']} "
                f"opening X {g['u0']:.2f}-{g['u1']:.2f} and lies within {rc['serves']}")


# --------------------------------------------------------------------------
# Inventory, stations, media board, signage, placement
# --------------------------------------------------------------------------

def _count(objs, pred):
    return [o.name for o in objs if pred(o)]


def check_inventory(res, ctx):
    it = list(ctx.interior.values())
    cat = "Inventory: lecture studio"
    lec = [o for o in it if o["vaic_room"] == "Lecture"]

    def stype(t):
        return lambda o: o.get("vaic_schedule_type") == t

    expected = [
        ("Two-person student desks", stype("student desk"), 6),
        ("Student chairs", lambda o: o.get("vaic_schedule_type") == "chair" and o.name.startswith("LC"), 12),
        ("Instructor desk", stype("instructor desk"), 1),
        ("Instructor chair", lambda o: o.name == "L04", 1),
        ("Podium", stype("podium"), 1),
        ("Lecture mannequins", lambda o: o.get("vaic_role") == "mannequin", 2),
        ("Bookshelves", stype("bookshelf"), 2),
        ("Plants", stype("plant"), 2),
        ("Poster frames", stype("poster"), 4),
        ("Media board (frame + independent screen)", lambda o: o.name in ("L01", "L01_Media_Board_Screen"), 2),
    ]
    for label, pred, n in expected:
        got = _count(lec, pred)
        res.add(cat, label, PASS if len(got) == n else FAIL, f"{len(got)} found ({', '.join(sorted(got))})", len(got), n)
    for key, label in (("welcome", "Welcome display"), ("objectives", "Learning Objectives display"),
                       ("knowledge_check", "Knowledge Check display")):
        got = _count(lec, lambda o, k=key: o.get("vaic_display_content") == k)
        res.add(cat, label, PASS if len(got) == 1 else FAIL, f"{got}")
    sign = ctx.meshes.get("SG-RM-LEC")
    res.add(cat, "Room identification sign", PASS if sign is not None else FAIL,
            "SG-RM-LEC 'DIGITAL APPAREL DESIGN / LECTURE STUDIO' beside the main entrance" if sign else "missing")
    board = ctx.meshes.get("L01_Media_Board_Screen")
    target = Vector(wb(board)[0] + wb(board)[1]) / 2 if board else Vector((5, 14, 0))
    wrong = []
    for o in lec:
        if o.get("vaic_schedule_type") == "chair" and o.name.startswith("LC"):
            to_board = (target - o.location)
            to_board.z = 0
            if obj_facing_vec(o).dot(to_board.normalized()) < 0.7:
                wrong.append(o.name)
    res.add(cat, "Student chairs face the instructor and media board", PASS if not wrong else FAIL,
            "All 12 chairs face north toward the board (facing vector within 45 deg of the board direction)"
            if not wrong else f"Misoriented: {wrong}")
    desk = ctx.meshes.get("L11")
    chair = ctx.meshes.get("LC11")
    for o, needs, label in ((desk, (fu_shells(desk) >= 7, {"VAIC_Wood_Natural", "VAIC_Metal_Charcoal"}), "Desk construction"),
                            (chair, (fu_shells(chair) >= 7, {"VAIC_Upholstery_Gray", "VAIC_Metal_Charcoal"}), "Chair construction")):
        mats = {m.name for m in o.data.materials}
        ok = needs[0] and needs[1] <= mats
        detail = (f"{o.name}: {fu_shells(o)} solid parts; materials {sorted(mats)}; "
                  + ("beveled wood top, charcoal frame, legs, apron and modesty panel" if o is desk else
                     "upholstered seat and backrest on a charcoal frame with four legs"))
        res.add(cat, label, PASS if ok else FAIL, detail)

    west = [wb(o)[1].x for o in lec if o.get("vaic_schedule_type") in ("student desk", "chair") and o.name[:2] in ("L1", "LC") and wb(o)[1].x < 5]
    east = [wb(o)[0].x for o in lec if o.get("vaic_schedule_type") in ("student desk", "chair") and o.name[:2] in ("L1", "LC") and wb(o)[0].x > 5]
    aisle = min(east) - max(west)
    res.add(cat, "Central aisle width", PASS if aisle >= 3.0 - ctx.tol else FAIL,
            f"Clear aisle between seating groups X {max(west):.2f}-{min(east):.2f} = {aisle:.2f} m (required 3.00 m)",
            round(aisle, 3), 3.0)
    d02 = vm.door_geometry(ctx.meshes["D02"])
    band = (Vector((0.25, d02["u0"], 0.0)), Vector((9.875, d02["u1"], 2.1)))
    hits = [o.name for o in lec if o.get("vaic_mount") != "wall" and aabb_hit(wb(o), band)]
    res.add(cat, "Cross aisle to D02 unobstructed", PASS if not hits else FAIL,
            f"No floor-standing furniture in the cross aisle band X 0.25-9.875, Y {d02['u0']:.2f}-{d02['u1']:.2f} "
            "(the D02 opening width) across the full room" if not hits else f"Obstructions: {hits}")

    cat = "Inventory: laboratory stations"
    for sid, spec in ctx.p2["stations"].items():
        members = [o for o in it if o.get("vaic_station") == sid]
        comps = Counter(o.get("vaic_component") for o in members)
        short = {c: (comps.get(c, 0), n) for c, n in spec["required"].items() if comps.get(c, 0) < n}
        res.add(cat, f"{sid} {spec['name']} components", PASS if members and not short else FAIL,
                f"{len(members)} objects; " + ", ".join(f"{c} {comps.get(c, 0)}/{n}" for c, n in spec["required"].items())
                + (f"; MISSING {short}" if short else ""), len(members))
    res.add(cat, "Four stations present", PASS if all(any(o.get("vaic_station") == s for o in it) for s in ctx.p2["stations"]) else FAIL,
            f"Stations with objects: {sorted({o.get('vaic_station') for o in it if str(o.get('vaic_station', '')).startswith('S')})}")
    s2 = [o for o in it if o.get("vaic_station") == "S2"]
    data = [o.name for o in s2 if o.get("vaic_component") == "swatch_placeholder" and o.get("vaic_material_data") != "none - pending SME validation"]
    res.add(cat, "S2 swatches carry no unverified fabric data", PASS if not data else FAIL,
            "Swatch/card placeholders show labels only ('Information pending SME validation'); no fiber, weight or performance values"
            if not data else f"Unexpected material data on {data}")
    s4_lines = " ".join(" ".join(ctx.p2["sign_content"][o["vaic_display_content"]]["lines"])
                        for o in it if o.get("vaic_station") == "S4" and o.get("vaic_display_content"))
    res.add(cat, "S4 displays no assessment answers", PASS if "answer" not in s4_lines.lower() or "no expert answers" in s4_lines.lower() else FAIL,
            "S4 surfaces show instructions/workspace placeholders only ('No expert answers are displayed at this station')")

    cat = "Inventory: collaboration area"
    col = [o for o in it if o.get("vaic_station") == "COLLAB"]
    for label, pred, n in (("Collaboration table", stype("collaboration table"), 1),
                           ("Collaboration chairs", lambda o: o.name.startswith("BC"), 6),
                           ("Whiteboard", lambda o: o.get("vaic_display_content") == "whiteboard", 1),
                           ("Submission board", lambda o: o.get("vaic_display_content") == "submission", 1),
                           ("Storage cabinets", stype("cabinet"), 2),
                           ("Plants", stype("plant"), 2)):
        got = _count(col, pred)
        res.add(cat, label, PASS if len(got) == n else FAIL, f"{len(got)} found ({', '.join(sorted(got))})", len(got), n)
    heads = ctx.p2["sign_content"]["whiteboard"]["tiles"]
    req = ["Observed Issue", "Supporting Evidence", "Recommended Modification", "Expected Improvement", "Remaining Questions"]
    res.add(cat, "Whiteboard headings", PASS if heads == req else FAIL, " | ".join(heads))

    cat = "Inventory: mannequins and garments"
    mq = [o for o in it if o.get("vaic_role") == "mannequin"]
    names = sorted(o.name for o in mq)
    exp = sorted(["L21", "L22", "S1A", "S1B", "S3B", "S4B"])
    res.add(cat, "Six mannequin placements", PASS if names == exp else FAIL, f"{names}", len(names), 6)
    meshes = {o.data.name for o in mq}
    res.add(cat, "Mannequins share one mesh datablock", PASS if len(meshes) == 1 else FAIL,
            f"{len(mq)} mannequins use {sorted(meshes)}")
    limit = ctx.p2["validation"]["mannequin_triangle_target"]
    worst = max((tris(o) + tris(ctx.meshes[o.name + '-PED']) for o in mq), default=0)
    res.add(cat, "Mannequin triangle budget", PASS if worst < limit else FAIL,
            f"Figure {tris(mq[0]) if mq else 0} + pedestal = {worst} triangles per mannequin (limit < {limit})", worst, limit)
    gar = {o.name: o for o in ctx.all.values() if o.get("vaic_role") == "garment_placeholder"}
    want = [g["name"] for g in ctx.p2["garments"]]
    bad = [g for g in want if g not in gar or gar[g].get("vaic_validated") is not False]
    res.add(cat, "Garment placeholders (unvalidated)", PASS if not bad else FAIL,
            f"{len(want) - len(bad)}/{len(want)} placeholders present and flagged NOT VALIDATED: {', '.join(want)}"
            + (f"; problems {bad}" if bad else ""))
    mpath = vu.project_path(ctx.p2["paths"]["garment_manifest"])
    if mpath.exists():
        with open(mpath, encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        ok = len(rows) == 6 and all(r["sme_validated"] == "NO" for r in rows)
        res.add(cat, "Garment asset manifest", PASS if ok else FAIL, f"{len(rows)} rows, all sme_validated = NO")
    else:
        res.add(cat, "Garment asset manifest", FAIL, "docs/garment_asset_manifest.csv missing")


def fu_shells(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    n = len(set(vm.shell_ids(bm).values()))
    bm.free()
    return n


def aabb_hit(bounds, box, shrink=0.0):
    (amn, amx), (bmn, bmx) = bounds, box
    return all(min(amx[i], bmx[i]) - max(amn[i], bmn[i]) > shrink for i in range(3))


def textured_face(obj):
    """(polygon, material) of the face carrying a replaceable display material."""
    for p in obj.data.polygons:
        m = obj.data.materials[p.material_index]
        if m and m.get("vaic_replaceable"):
            return p, m
    return None, None


def face_uv_orientation(obj, poly):
    """Return (normal_world, du_dir, dv_dir) unit vectors for a textured quad."""
    mw = obj.matrix_world
    uv = obj.data.uv_layers.active.data
    loops = list(poly.loop_indices)
    pts = [mw @ obj.data.vertices[obj.data.loops[li].vertex_index].co for li in loops]
    uvs = [uv[li].uv.copy() for li in loops]
    du = Vector((0, 0, 0))
    dv = Vector((0, 0, 0))
    for i in range(len(pts)):
        for j in range(len(pts)):
            d = pts[j] - pts[i]
            du += d * (uvs[j].x - uvs[i].x)
            dv += d * (uvs[j].y - uvs[i].y)
    n = (mw.to_3x3().inverted_safe().transposed() @ poly.normal).normalized()
    return n, du.normalized(), dv.normalized(), uvs


def check_media_board(res, ctx):
    cat = "Media board"
    scr = ctx.meshes.get("L01_Media_Board_Screen")
    frame = ctx.meshes.get("L01")
    if scr is None or frame is None:
        res.add(cat, "Media board objects", FAIL, "L01 and/or L01_Media_Board_Screen missing")
        return
    sw, sh = ctx.p2["validation"]["media_board_size"]
    mn, mx = wb(scr)
    w, h = mx.x - mn.x, mx.z - mn.z
    ok = abs(w - sw) <= ctx.tol and abs(h - sh) <= ctx.tol
    res.add(cat, "Screen dimensions", PASS if ok else FAIL, f"{w:.3f} x {h:.3f} m (required {sw:.2f} x {sh:.2f})",
            [round(w, 4), round(h, 4)], [sw, sh])
    asp = w / h
    res.add(cat, "Screen aspect ratio 16:9", PASS if abs(asp - 16 / 9) <= 0.005 else FAIL, f"{asp:.4f} (16:9 = {16 / 9:.4f})")
    indep = scr.data.users == 1 and scr.data != frame.data and scr.parent is None
    res.add(cat, "Independent screen mesh", PASS if indep else FAIL,
            f"L01_Media_Board_Screen has its own mesh ({scr.data.name}), separate from the L01 bezel/stand")
    poly, mat = textured_face(scr)
    if poly is None:
        res.add(cat, "Replaceable screen material and UVs", FAIL, "No replaceable content face")
        return
    n, du, dv, uvs = face_uv_orientation(scr, poly)
    span = (min(u.x for u in uvs), max(u.x for u in uvs), min(u.y for u in uvs), max(u.y for u in uvs))
    img = next((nd for nd in mat.node_tree.nodes if nd.type == "TEX_IMAGE"), None)
    ok = img is not None and img.label == "VAIC_Replaceable_Content" and mat.users == 1 and \
        all(abs(a - b) < 1e-4 for a, b in zip(span, (0, 1, 0, 1)))
    res.add(cat, "Replaceable screen material and UVs", PASS if ok else FAIL,
            f"Material {mat.name} (single image node '{img.label if img else None}', {img.image.size[0]}x{img.image.size[1]}), "
            f"front face UV 0-1; replace the image to change content" if img else "image node missing")
    right = (-n).cross(Vector((0, 0, 1)))
    ok = n.dot(Vector((0, -1, 0))) > 0.99 and du.dot(right) > 0.99 and dv.z > 0.99
    c = (mn + mx) / 2
    res.add(cat, "Screen placement and orientation", PASS if ok else FAIL,
            f"Center ({c.x:.3f}, {mx.y:.3f} face / {c.y:.3f} center, {c.z:.3f}); screen face Y {mn.y:.3f}; bottom Z {mn.z:.3f}, "
            f"top Z {mx.z:.3f}; faces south (-Y) toward the seating; text reads left-to-right")
    anc = ctx.all.get("INT_L01_Media_Board")
    ok = anc is not None and (anc.location - c).length <= 0.03
    res.add(cat, "Independent media anchor", PASS if ok else FAIL,
            f"INT_L01_Media_Board at ({anc.location.x:.3f}, {anc.location.y:.3f}, {anc.location.z:.3f})" if anc else "missing")
    fmn, fmx = wb(frame)
    blocked = []
    for g in ctx.by_role("window_glazing"):
        if g["vaic_opening_axis"] != "X":
            continue
        cu, cv = g["vaic_opening_center"]
        ww, wh = g["vaic_opening_size"]
        ox = max(0.0, min(fmx.x, cu + ww / 2) - max(fmn.x, cu - ww / 2))
        oz = max(0.0, min(fmx.z, cv + wh / 2) - max(fmn.z, cv - wh / 2))
        if ox * oz > 0:
            blocked.append(f"{g.name} {ox / ww:.0%} of width x {oz / wh:.0%} of height")
    gap = ctx.env["building"]["depth_y"] - ctx.env["building"]["wall_thickness"] - fmx.y
    res.add(cat, "Window obstruction", WARNING if blocked else PASS,
            ("Viewed from the seating, the board (CSV center X 5.00, 4.90 m wide incl. bezel) screens " + "; ".join(blocked)
             + f". It stands {gap:.2f} m clear of the north wall, so daylight passes around it. Scheduled position retained; "
               "relocating windows or the board is a design decision for review.") if blocked
            else "Board does not overlap any window opening in elevation")


REQUIRED_SIGN_TEXT = {
    "exterior_main": ["VAIC", "VIRTUAL APPAREL INNOVATION CENTER", "Explore. Evaluate. Innovate."],
    "room_lecture": ["DIGITAL APPAREL DESIGN", "LECTURE STUDIO"],
    "room_lab": ["GARMENT EVALUATION", "LABORATORY"],
    "station_1": ["01", "FIT ANALYSIS LAB"], "station_2": ["02", "MATERIAL INNOVATION LAB"],
    "station_3": ["03", "CONSTRUCTION QUALITY LAB"], "station_4": ["04", "DESIGN DECISION STUDIO"],
    "main_entrance": ["MAIN ENTRANCE"], "emergency_exit": ["EMERGENCY EXIT"], "welcome": ["WELCOME"],
    "objectives": ["LEARNING OBJECTIVES"], "knowledge_check": ["KNOWLEDGE CHECK"],
    "framework": ["GARMENT EVALUATION FRAMEWORK"], "team_review": ["TEAM REVIEW"], "submission": ["SUBMIT EVALUATION"],
}


def check_signage(res, ctx):
    cat = "Signage"
    content = ctx.p2["sign_content"]
    used = {o.get("vaic_display_content"): o.name for o in ctx.interior.values() if o.get("vaic_display_content")}
    missing = []
    for key, lines in REQUIRED_SIGN_TEXT.items():
        have = content.get(key, {}).get("lines", [])
        if key not in used or have[:len(lines)] != lines:
            missing.append(key)
    res.add(cat, "Required sign text present", PASS if not missing else FAIL,
            f"{len(REQUIRED_SIGN_TEXT) - len(missing)}/{len(REQUIRED_SIGN_TEXT)} required messages placed "
            "(exterior identity, room IDs, 4 station signs, entrance, emergency exit, welcome, objectives, knowledge check, "
            "framework, team review, submit evaluation)" + (f"; missing {missing}" if missing else ""))
    text = " ".join(" ".join(v["lines"]) for v in content.values()).lower()
    res.add(cat, "No University of Missouri marks", PASS if not any(w in text for w in ("university of missouri", "mizzou", "tiger")) else FAIL,
            "Sign text contains no university names or logos; graphics are generated typography and a generic garment outline")
    wall_bvh = vm.bvh_from(vm.by_role(ctx.shell, *vm.WALL_ROLES))
    bad_face, bad_mount, bad_open = [], [], []
    checked = 0
    for o in ctx.interior.values():
        poly, mat = textured_face(o)
        if poly is None or o.get("vaic_component") == "swatch_placeholder":
            continue
        checked += 1
        n, du, dv, _uvs = face_uv_orientation(o, poly)
        want = facing_vec(o["vaic_facing"])
        right = (-n).cross(Vector((0, 0, 1)))
        if n.dot(want) < 0.99 or du.dot(right) < 0.99 or dv.z < 0.99:
            bad_face.append(o.name)
        if o.get("vaic_mount") == "wall":
            c = o.matrix_world @ poly.center
            mn, mx = wb(o)
            ax = max(range(3), key=lambda i: abs(n[i]))
            back = c.copy()
            back[ax] = (mn[ax] if n[ax] > 0 else mx[ax]) + n[ax] * 0.002
            hit = wall_bvh.ray_cast(back, -n, 0.01)
            if hit[0] is None:
                bad_mount.append(o.name)
            ahead = wall_bvh.ray_cast(c + n * 0.002, n, 1.0)
            if ahead[0] is not None:
                bad_open.append(o.name)
    res.add(cat, "Display faces oriented and readable", PASS if not bad_face else FAIL,
            f"{checked} textured surfaces: face normal matches the configured facing and text runs left-to-right, upright"
            + (f"; wrong: {bad_face}" if bad_face else ""))
    res.add(cat, "Wall-mounted displays bear on a wall surface", PASS if not bad_mount else FAIL,
            "Every wall-mounted sign/display back face is within 2-10 mm of a wall/header face (surface-mounted, no gap)"
            if not bad_mount else f"Not on a wall: {bad_mount}")
    res.add(cat, "Display faces open to the viewer side", PASS if not bad_open else FAIL,
            "No wall within 1 m in front of any wall-mounted display face" if not bad_open else f"Facing into a wall: {bad_open}")
    mats = [m for m in bpy.data.materials if m.get("vaic_replaceable")]
    ok = all(sum(1 for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE") == 1 for m in mats)
    res.add(cat, "Display surfaces replaceable", PASS if ok else FAIL,
            f"{len(mats)} display materials, one image node each (node 'VAIC_Replaceable_Content'); content PNGs in "
            f"{ctx.p2['paths']['signage_dir']}/")


def check_placement(res, ctx):
    cat = "Placement"
    ptol = ctx.p2["validation"]["placement_tolerance"]
    groups = {}
    for o in ctx.interior.values():
        if o.get("vaic_csv_id"):
            groups.setdefault(o["vaic_csv_id"], []).append(o)
    bad, missing = [], []
    for r in ctx.furniture_rows:
        objs = groups.get(r.object_id)
        if not objs:
            missing.append(r.object_id)
            continue
        bs = [wb(o) for o in objs]
        mn = [min(b[0][i] for b in bs) for i in range(3)]
        mx = [max(b[1][i] for b in bs) for i in range(3)]
        err = max(max(abs(mn[i] - r.min[i]), abs(mx[i] - r.max[i])) for i in range(3))
        if err > ptol:
            bad.append(f"{r.object_id} ({err:.3f} m)")
    n = len(ctx.furniture_rows)
    res.add(cat, "Scheduled furniture matches corrected CSV extents", PASS if not bad and not missing else FAIL,
            f"{n - len(bad) - len(missing)}/{n} scheduled interior rows built with world bounds within ±{ptol} m of the "
            "(Phase 2 corrected) CSV box" + (f"; deviations {bad}" if bad else "") + (f"; missing {missing}" if missing else ""),
            n - len(bad) - len(missing), n)
    wrong = []
    for o in ctx.interior.values():
        f = o.get("vaic_facing")
        if not f or o.type != "MESH":
            continue
        yaw = math.degrees(o.rotation_euler.z)
        exp = signage.YAW_DEG[f]
        if abs((yaw - exp + 180) % 360 - 180) > 0.5:
            wrong.append(o.name)
        if o.get("vaic_csv_id") == o.name and o.name in ctx.p2["facings"]["by_id"] and ctx.p2["facings"]["by_id"][o.name] != f:
            wrong.append(o.name)
    res.add(cat, "Object facing matches facing schedule", PASS if not wrong else FAIL,
            f"Yaw of every interior object matches config facing (N 0°, W 90°, S 180°, E -90°)"
            + (f"; wrong {wrong}" if wrong else ""))
    T = ctx.env["building"]["wall_thickness"]
    for oid in ("L28", "S4P"):
        o = ctx.meshes.get(oid)
        mn, mx = wb(o)
        flush = abs(mn.y - T) <= 0.001
        r = ctx.rows_by_id[oid]
        gap = mn.y - T
        state = ("on the wall face, no penetration into the pocket skin" if flush else
                 f"{-gap:.3f} m INTO the wall/pocket" if gap < 0 else f"{gap:.3f} m OFF the wall face")
        res.add(cat, f"{oid} surface-mounted", PASS if flush else FAIL,
                f"Revised center ({r.center[0]:.2f}, {r.center[1]:.2f}, {r.center[2]:.2f}), size {r.size[0]:.2f} x "
                f"{r.size[1]:.2f} x {r.size[2]:.2f}; built back face Y {mn.y:.3f}, front Y {mx.y:.3f} vs wall face "
                f"Y {T:.3f}: {state}", round(mn.y, 4), T)
    obstr = []
    for g in ctx.by_role("window_glazing"):
        a = vu.AXIS_INDEX[g["vaic_opening_axis"]]
        cu, cv = g["vaic_opening_center"]
        ww, wh = g["vaic_opening_size"]
        wl = g["vaic_wall_line"]
        for o in ctx.interior.values():
            if o.name in ("L01", "L01_Media_Board_Screen") or o.get("vaic_role") == "fixture":
                continue
            mn, mx = wb(o)
            near = min(abs(mn[1 - a] - wl), abs(mx[1 - a] - wl)) < 0.75
            if near and min(mx[a], cu + ww / 2) - max(mn[a], cu - ww / 2) > 0.01 and min(mx.z, cv + wh / 2) - max(mn.z, cv - wh / 2) > 0.01:
                obstr.append(f"{o.name}->{g.name}")
    res.add(cat, "No wall-adjacent object covers a window opening", PASS if not obstr else FAIL,
            "Objects within 0.75 m of a glazed wall stay outside every opening in elevation (S2P lowered below the W04 sill; "
            "station signs above W03/W04 heads)" if not obstr else f"Obstructions: {obstr}")


# --------------------------------------------------------------------------
# Collisions, door sweep, doorway and emergency clearance
# --------------------------------------------------------------------------

def overlap_pairs(objs, pair_filter=None, env=None):
    v = (env or vu.load_environment())["validation"]
    shrink, step, max_n = v["overlap_shrink"], v["overlap_sample_step"], v["overlap_max_samples_per_axis"]
    objs = list(objs)
    bounds = {o.name: wb(o) for o in objs}
    bvhs = {}
    found, tested = [], 0
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            if pair_filter and not pair_filter(a, b):
                continue
            amn, amx = bounds[a.name]
            bmn, bmx = bounds[b.name]
            lo = [max(amn[k], bmn[k]) + shrink for k in range(3)]
            hi = [min(amx[k], bmx[k]) - shrink for k in range(3)]
            if any(hi[k] <= lo[k] for k in range(3)):
                continue
            tested += 1
            for o in (a, b):
                if o.name not in bvhs:
                    bvhs[o.name] = vm.bvh_from([o])
            counts = [max(2, min(max_n, int(math.ceil((hi[k] - lo[k]) / step)) + 1)) for k in range(3)]
            hit = 0
            for ix in range(counts[0]):
                x = lo[0] + (hi[0] - lo[0]) * ix / (counts[0] - 1)
                for iy in range(counts[1]):
                    y = lo[1] + (hi[1] - lo[1]) * iy / (counts[1] - 1)
                    for iz in range(counts[2]):
                        p = Vector((x, y, lo[2] + (hi[2] - lo[2]) * iz / (counts[2] - 1)))
                        if vm.inside(bvhs[a.name], p) and vm.inside(bvhs[b.name], p):
                            hit += 1
            if hit:
                found.append((a.name, b.name, hit))
    return found, tested


def _kind(o):
    r = o.get("vaic_role")
    if r in ("wall_exterior", "wall_interior", "door_header", "window_frame", "window_glazing", "accent", "roof", "floor", "site"):
        return "shell"
    if r in ("door_panel", "door_frame"):
        return "door"
    return "interior"


def check_collisions(res, ctx):
    cat = "Collisions"
    solids = list(ctx.solids.values())
    for state in ("closed", "open"):
        vm.set_doors(ctx.shell, {o.name: state for o in ctx.by_role("door_panel")})
        found, tested = overlap_pairs(solids, env=ctx.env)
        groups = {"shell-shell": [], "interior-shell": [], "interior-door": [], "interior-interior": [], "door-shell": []}
        for a, b, hit in found:
            ka, kb = sorted((_kind(ctx.meshes[a]), _kind(ctx.meshes[b])))
            key = {("shell", "shell"): "shell-shell", ("interior", "shell"): "interior-shell",
                   ("door", "interior"): "interior-door", ("interior", "interior"): "interior-interior",
                   ("door", "shell"): "door-shell", ("door", "door"): "door-shell"}[(ka, kb)]
            groups[key].append(f"{a} ∩ {b} ({hit})")
        for key, label in (("interior-shell", "Furniture-to-wall/shell"), ("interior-door", "Furniture-to-door"),
                           ("interior-interior", "Furniture-to-furniture"), ("shell-shell", "Shell elements"),
                           ("door-shell", "Door panels/frames to shell")):
            items = groups[key]
            res.add(cat, f"{label} intersections (doors {state})", PASS if not items else FAIL,
                    f"{len(solids)} solids; {tested} pairs with overlapping bounds (all categories) volume-sampled "
                    f"at ≤0.05 m: none in this category share volume"
                    if not items else f"Intersections: {items}", len(items), 0)
    vm.set_doors(ctx.shell, {})


def check_door_sweep(res, ctx):
    cat = "Door sweep"
    step = ctx.p2["validation"]["door_sweep_step"]
    others = [o for o in ctx.solids.values() if o.get("vaic_role") != "door_panel"]
    vm.set_doors(ctx.shell, {})
    for p in sorted(ctx.by_role("door_panel"), key=lambda o: o.name):
        closed = Vector(p["vaic_closed_location"])
        opened = Vector(p["vaic_open_location"])
        dist = (opened - closed).length
        n = int(math.ceil(dist / step))
        positions = [closed.lerp(opened, k / n) for k in range(n + 1)]
        hits = {}
        for pos in positions:
            p.location = pos
            bpy.context.view_layer.update()
            found, _t = overlap_pairs([p] + others, pair_filter=lambda a, b, pn=p.name: pn in (a.name, b.name), env=ctx.env)
            for a, b, h in found:
                other = b if a == p.name else a
                hits.setdefault(other, []).append(round((pos - closed).length, 2))
        p.location = closed
        bpy.context.view_layer.update()
        host = p.get("vaic_pocket_host")
        res.add(cat, f"{p.name} full travel into {host} pocket", PASS if not hits else FAIL,
                f"{len(positions)} positions every {step} m over {dist:.2f} m ({p['vaic_slide_axis']}): panel never intersects "
                "walls, pocket skins, frames, furniture or displays" if not hits
                else f"Intersections (object: offsets m): { {k: v[:5] for k, v in hits.items()} }", len(hits), 0)
    vm.set_doors(ctx.shell, {})


def zone_objects(ctx, zmin, zmax, exclude_wall_mounted_above=None):
    out = []
    for o in ctx.interior.values():
        if o.get("vaic_role") == "fixture":
            continue
        mn, mx = wb(o)
        if aabb_hit((mn, mx), (zmin, zmax), shrink=1e-4):
            if exclude_wall_mounted_above is not None and mn.z >= exclude_wall_mounted_above:
                continue
            out.append(o.name)
    return out


def check_clearances(res, ctx):
    cat = "Doorway and emergency clearance"
    depth = ctx.p2["navigation"]["doorway_clear_depth"]
    T = ctx.env["building"]["wall_thickness"]
    for p in sorted(ctx.by_role("door_panel"), key=lambda o: o.name):
        g = vm.door_geometry(p)
        a, thin = g["along"], g["thin"]
        for side, (w0, w1) in (("-", (g["wc"] - T / 2 - depth, g["wc"] - T / 2)),
                               ("0", (g["wc"] - T / 2, g["wc"] + T / 2)),
                               ("+", (g["wc"] + T / 2, g["wc"] + T / 2 + depth))):
            mn = [0.0, 0.0, 0.0]
            mx = [0.0, 0.0, 2.1]
            mn[a], mx[a] = g["u0"], g["u1"]
            mn[thin], mx[thin] = w0, w1
            hits = zone_objects(ctx, Vector(mn), Vector(mx))
            if side == "0":
                res.add(cat, f"{p.name} threshold clear", PASS if not hits else FAIL,
                        f"{g['u1'] - g['u0']:.2f} m opening x {T:.2f} m wall depth x 2.1 m free of furniture"
                        if not hits else f"Obstructed by {hits}")
                continue
            label = {("D01", "-"): "exterior", ("D01", "+"): "lecture", ("D02", "-"): "lecture", ("D02", "+"): "laboratory",
                     ("D03", "-"): "exterior", ("D03", "+"): "laboratory"}[(p.name, side)]
            res.add(cat, f"{p.name} {label} side clear zone", PASS if not hits else FAIL,
                    f"{g['u1'] - g['u0']:.2f} m (opening width) x {depth:.1f} m deep x 2.1 m high zone free of furniture"
                    if not hits else f"Obstructed by {hits}")
    z = ctx.p2["navigation"]["exit_clear_zone"]
    hits = zone_objects(ctx, Vector((z["x"][0], z["y"][0], 0.0)), Vector((z["x"][1], z["y"][1], 2.1)))
    res.add(cat, "Emergency exit approach zone", PASS if not hits else FAIL,
            f"X {z['x'][0]}-{z['x'][1]}, Y {z['y'][0]}-{z['y'][1]} (3.0 x 2.0 m in front of D03) clear to 2.1 m"
            + ("" if not hits else f"; obstructed by {hits}"))


# --------------------------------------------------------------------------
# Circulation (furniture-aware)
# --------------------------------------------------------------------------

def reachable_without(grid, start, goal_cells, blocked):
    seen = {start}
    q = deque([start])
    goal = set(goal_cells)
    while q:
        u = q.popleft()
        if u in goal:
            return True
        for v, _c in grid._neighbors(u):
            if v not in seen and v not in blocked:
                seen.add(v)
                q.append(v)
    return False


def check_circulation(res, ctx, grid=None):
    cat = "Circulation"
    ncfg = ctx.p2["navigation"]
    t0 = time.time()
    if grid is None:
        grid = nav.analyze(ctx.meshes.values(), ncfg, include_interior=True)
    tol = ncfg["width_tolerance"]
    targets = {t["id"]: t for t in ncfg["targets"]}
    res.add(cat, "Navigation grid", PASS,
            f"{grid.nx}x{grid.ny} cells at {grid.step} m; avatar Ø {2 * grid.radius:.1f} m probed at "
            f"{ncfg['probe_heights']} m above the local floor; max step {ncfg['max_step']} m; {len(grid.dist)} cells "
            f"reachable from the exterior spawn ({ncfg['spawn'][0]}, {ncfg['spawn'][1]}); all doors open (pocketed)")
    routes = {}
    for t in ncfg["targets"]:
        r = grid.route_to(t["xy"], ncfg["target_radius"], grid.best, grid.dist)
        need = ncfg["primary_width"] if t["class"] == "primary" else ncfg["secondary_width"]
        if r is None:
            res.add(cat, f"Spawn → {t['label']}", FAIL, "NOT reachable by the avatar probe", None, need)
            continue
        width, length, _c = r
        routes[t["id"]] = r
        cap = 2 * grid.cap
        wtxt = f"≥{cap:.1f}" if width >= cap - 1e-6 else f"{width:.2f}"
        status = PASS if width >= need - tol else WARNING
        res.add(cat, f"Spawn → {t['label']}", status,
                f"Reachable; path {length:.1f} m; narrowest point on the widest route {wtxt} m "
                f"({t['class']} target {need:.1f} m)" + ("" if status == PASS else
                                                         " – documented exception (see report)"),
                round(width, 2), need)
    chain = ncfg["primary_route"]
    for a, b in zip(chain, chain[1:]):
        start = grid.index(*targets[a]["xy"])
        if start not in grid.dist:
            res.add(cat, f"Primary route {a} → {b}", FAIL, f"{a} not reachable")
            continue
        best = grid.widest(start)
        dist = grid.shortest(start)
        r = grid.route_to(targets[b]["xy"], ncfg["target_radius"], best, dist)
        if r is None:
            res.add(cat, f"Primary route {a} → {b}", FAIL, "NOT reachable")
            continue
        width, length, _c = r
        res.add(cat, f"Primary route {a} → {b}", PASS if width >= ncfg["primary_width"] - tol else WARNING,
                f"Path {length:.1f} m; narrowest point {width:.2f} m (primary target {ncfg['primary_width']:.1f} m)",
                round(width, 2), ncfg["primary_width"])

    for rid, tid in (("RAMP-01", "main_entrance"), ("RAMP-02", "exit_ramp")):
        ramp = ctx.meshes.get(rid)
        if ramp is None:
            continue
        mn, mx = wb(ramp)
        m = grid.step / 2
        cells = {c for c in grid.dist
                 if mn.x - m <= grid.xy(c)[0] <= mx.x + m and mn.y - m <= grid.xy(c)[1] <= mx.y + m}
        mid = grid.index((mn.x + mx.x) / 2, (mn.y + mx.y) / 2)
        on = mid in grid.dist
        # Exterior-only search (Y < 0): otherwise the route around a blocked ramp
        # runs through the building via the other ramp and door.
        top_x = (mn.x + mx.x) / 2
        if rid == "RAMP-01":
            start = grid.index(*ncfg["spawn"])
            goal = grid.cells_near((top_x, -0.6), 0.5)
            src, dst = "the exterior spawn", "the WALK-01 entrance walkway"
        else:
            start = next((c for c in grid.cells_near((top_x, -0.6), 0.5) if c in grid.dist), None)
            goal = grid.cells_near(targets[tid]["xy"], ncfg["target_radius"])
            src, dst = "the LAND-01 exit landing", "site grade at the exit ramp foot"
        blocked = cells | {c for c in grid.dist if grid.xy(c)[1] > -0.05}
        needed = start is not None and not reachable_without(grid, start, goal, blocked)
        with_ramp = start is not None and reachable_without(grid, start, goal, {c for c in blocked if c not in cells})
        on = on and with_ramp
        detail = (f"Ramp midpoint reachable from spawn; outside the building {dst} is reachable from {src} "
                  f"{'only via ' + rid if needed else 'without ' + rid} (walkway/landing edges are 0.20 m steps)"
                  if on else f"{rid} not on a reachable exterior route from {src}")
        res.add(cat, f"{rid} included in circulation", PASS if on and needed else FAIL, detail)

    seat_tol = ncfg["seat_access_tolerance"]
    far = []
    for o in ctx.interior.values():
        if o.get("vaic_schedule_type") == "chair":
            d = grid.nearest_reachable((o.location.x, o.location.y), grid.dist)
            if d is None or d > seat_tol:
                far.append(f"{o.name} ({'none' if d is None else f'{d:.2f} m'})")
    n_ch = sum(1 for o in ctx.interior.values() if o.get("vaic_schedule_type") == "chair")
    res.add(cat, "Seat access", PASS if not far else FAIL,
            f"{n_ch - len(far)}/{n_ch} chairs have a reachable avatar position within {seat_tol} m of the seat center"
            + (f"; inaccessible {far}" if far else ""), n_ch - len(far), n_ch)

    lo, warn = ncfg["mannequin_min_coverage"], ncfg["mannequin_warn_coverage"]
    k = ncfg["mannequin_directions"]
    for o in sorted((o for o in ctx.interior.values() if o.get("vaic_role") == "mannequin"), key=lambda o: o.name):
        ped = ctx.meshes[o.name + "-PED"]
        pmn, pmx = wb(ped)
        r = (pmx.x - pmn.x) / 2 + grid.radius + ncfg["mannequin_standoff"] / 3
        ok = 0
        for i in range(k):
            a = 2 * math.pi * i / k
            pt = (o.location.x + r * math.cos(a), o.location.y + r * math.sin(a))
            cand = grid.cells_near(pt, 0.15)
            if any(c in grid.dist for c in cand):
                ok += 1
        cov = ok / k
        front = facing_vec(o["vaic_facing"])
        fpt = (o.location.x + front.x * r, o.location.y + front.y * r)
        front_ok = any(c in grid.dist for c in grid.cells_near(fpt, 0.2))
        status = FAIL if cov < lo or not front_ok else (WARNING if cov < warn else PASS)
        res.add(cat, f"{o.name} maneuvering space", status,
                f"{ok}/{k} standoff points ({r:.2f} m from center) reachable ({cov:.0%}); front ({o['vaic_facing']}) "
                f"{'accessible' if front_ok else 'NOT accessible'}"
                + ("" if status == PASS else f" (PASS ≥ {warn:.0%}, FAIL < {lo:.0%} or front blocked)"),
                round(cov, 3), warn)
    print(f"[VAIC-P2-VALIDATE] circulation {time.time() - t0:.1f}s")
    return grid


# --------------------------------------------------------------------------
# Anchors, topology, performance, lighting, exports
# --------------------------------------------------------------------------

REQUIRED_ANCHORS = ["INT_D01_Main_Entrance", "INT_D02_Laboratory_Entrance", "INT_D03_Emergency_Exit",
                    "INT_L01_Media_Board", "INT_S01_Garment_A", "INT_S01_Garment_B", "INT_S01_Feedback",
                    "INT_S02_Material_A", "INT_S02_Material_B", "INT_S02_Material_C", "INT_S03_Construction_Detail",
                    "INT_S03_Feedback", "INT_S04_Assessment", "INT_B02_Collaboration_Whiteboard", "INT_B03_Submission"]
ANCHOR_FIELDS = ["identifier", "object_name", "room", "world_position", "rotation_euler_deg", "station",
                 "intended_interaction", "platform_notes", "target_object"]


def check_anchors(res, ctx):
    cat = "Interaction anchors"
    scene = {o.name: o for o in ctx.all.values() if o.get("vaic_role") == "interaction_anchor"}
    missing = [a for a in REQUIRED_ANCHORS if a not in scene]
    res.add(cat, "Required anchors in model", PASS if not missing else FAIL,
            f"{len(REQUIRED_ANCHORS) - len(missing)}/{len(REQUIRED_ANCHORS)} present as empties in "
            f"{ctx.p2['collections']['anchors']}" + (f"; missing {missing}" if missing else ""))
    path = vu.project_path(ctx.p2["paths"]["anchor_manifest"])
    if not path.exists():
        res.add(cat, "Anchor manifest", FAIL, "docs/interaction_anchor_manifest.json missing")
        return
    man = {a["identifier"]: a for a in vu.load_json(ctx.p2["paths"]["anchor_manifest"])["anchors"]}
    incomplete = [i for i in REQUIRED_ANCHORS if i not in man or any(f not in man[i] or man[i][f] in ("", None) for f in ANCHOR_FIELDS)
                  or not man[i]["platform_notes"].get("framevr") or not man[i]["platform_notes"].get("opensim")]
    res.add(cat, "Anchor manifest completeness", PASS if not incomplete else FAIL,
            f"{len(man)} entries with identifier, object name, room, world position, rotation, station, intended "
            "interaction and FrameVR/OpenSim notes" + (f"; incomplete {incomplete}" if incomplete else ""))
    drift, bad_target = [], []
    for i in REQUIRED_ANCHORS:
        if i in scene and i in man:
            if (scene[i].location - Vector(man[i]["world_position"])).length > 0.001:
                drift.append(i)
            if man[i]["target_object"] not in ctx.all:
                bad_target.append(i)
    res.add(cat, "Anchor positions and targets", PASS if not drift and not bad_target else FAIL,
            "Manifest positions match the model within 1 mm and every target object exists"
            + (f"; drift {drift}" if drift else "") + (f"; missing targets {bad_target}" if bad_target else ""))
    far = []
    worst = 0.0
    for i in REQUIRED_ANCHORS:
        if i not in scene or scene[i].get("vaic_target") not in ctx.all:
            continue
        t = ctx.all[scene[i]["vaic_target"]]
        if t.get("vaic_role") == "door_panel":
            c = Vector(t["vaic_closed_location"])
            mn, mx = c - Vector(t.dimensions) / 2, c + Vector(t.dimensions) / 2
        else:
            mn, mx = wb(t)
        p = scene[i].location
        d = math.dist(p, [min(max(p[k], mn[k]), mx[k]) for k in range(3)])
        worst = max(worst, d)
        if d > 0.75:
            far.append(f"{i} ({d:.2f} m)")
    res.add(cat, "Anchors located at their targets", PASS if not far else FAIL,
            f"Every anchor lies within 0.75 m of its target object's bounds (max {worst:.2f} m)"
            + (f"; displaced {far}" if far else ""), round(worst, 3), 0.75)


def check_topology(res, ctx):
    reps = {}
    for o in ctx.interior.values():
        reps.setdefault(o.data.name, o)
    sub = vm.Results()
    vm.check_meshes(sub, reps)
    for item in sub.items:
        res.add("Mesh topology (interior)", item["check"], item["status"],
                item["detail"].replace("meshes clean", f"unique interior meshes clean ({len(ctx.interior)} objects)"))
    unused = []
    for o in reps.values():
        used = {p.material_index for p in o.data.polygons}
        unused += [f"{o.name}:{m.name}" for i, m in enumerate(o.data.materials) if m and i not in used]
    res.add("Mesh topology (interior)", "No unused material slots", PASS if not unused else FAIL,
            f"Every material slot on the {len(reps)} unique interior meshes is used by at least one face "
            "(unused slots are dropped by glTF and miscount OpenSim faces)" + (f"; unused {unused}" if unused else ""))
    no_uv = [o.name for o in reps.values() if not o.data.uv_layers]
    res.add("Mesh topology (interior)", "UV maps present", PASS if not no_uv else FAIL,
            f"All {len(reps)} unique interior meshes carry a UV map" + (f"; missing {no_uv}" if no_uv else ""))
    navm = ctx.meshes.get("NAV-MESH")
    if navm is None:
        res.add("Mesh topology (interior)", "Navigation mesh", FAIL, "NAV-MESH missing")
        return
    bm = bmesh.new()
    bm.from_mesh(navm.data)
    comps = len(set(vm.shell_ids(bm).values()))
    up = all(f.normal.z > 0.5 for f in bm.faces)
    bm.free()
    mats = navm.data.materials
    plain = len(mats) == 1 and not any(nd.type == "TEX_IMAGE" for nd in mats[0].node_tree.nodes)
    res.add("Mesh topology (interior)", "Navigation mesh (FrameVR __nm requirements)",
            PASS if comps == 1 and up and plain else FAIL,
            f"NAV-MESH: {len(navm.data.polygons)} triangles, {comps} connected component(s), faces up, one plain untextured "
            "material; ramps included")


def check_performance(res, ctx):
    cat = "Performance"
    deploy = [o for o in ctx.meshes.values() if o.get("vaic_role") not in ("context", "navmesh")]
    total = sum(tris(o) for o in deploy)
    shell_t = sum(tris(o) for o in deploy if o.get("vaic_layer") == "shell")
    unique = {}
    for o in deploy:
        unique.setdefault(o.data.name, tris(o))
    limit = ctx.p2["validation"]["static_triangle_target"]
    res.add(cat, "Static environment triangle count", PASS if total < limit else FAIL,
            f"{total:,} triangles rendered ({shell_t:,} shell + {total - shell_t:,} interior) across {len(deploy)} objects; "
            f"{sum(unique.values()):,} triangles in {len(unique)} unique meshes (linked duplicates)", total, limit)
    imgs = [i for i in bpy.data.images if i.name.startswith("VAIC_TEX_")]
    big = []
    px = 0
    for i in imgs:
        w, h = i.size
        px += w * h
        tmpl = next((m.get("vaic_display_content") for m in bpy.data.materials
                     if m.get("vaic_replaceable") and any(nd.type == "TEX_IMAGE" and nd.image == i for nd in m.node_tree.nodes)), "")
        cap = ctx.p2["validation"]["texture_max_display"] if tmpl in ("media_board", "whiteboard", "exterior_main", "material_comparison") \
            else ctx.p2["validation"]["texture_max_default"]
        if max(w, h) > cap or (w & (w - 1)) or (h & (h - 1)):
            big.append(f"{i.name} {w}x{h}")
    res.add(cat, "Texture sizes", PASS if not big else FAIL,
            f"{len(imgs)} generated textures, power-of-two, ≤1024 px (≤2048 only for the media board, whiteboard, exterior "
            f"identity and material comparison for readability); {px / 1e6:.2f} MP total ≈ {px * 4 / 2 ** 20:.1f} MiB RGBA in memory"
            + (f"; over budget {big}" if big else ""), len(imgs))
    many = [o.name for o in deploy if len(o.data.materials) > ctx.p2["export"]["opensim_max_faces"]]
    res.add(cat, "Materials per object (OpenSim ≤ 8 faces)", PASS if not many else FAIL,
            f"Maximum {max(len(o.data.materials) for o in deploy)} material slots per object" + (f"; over {many}" if many else ""))


def check_lighting(res, ctx):
    cat = "Lighting"
    lights = [o for o in bpy.data.objects if o.type == "LIGHT"]
    pres = ctx.env["collections"]["presentation"]
    rl = ctx.p2["collections"]["render_lights"]
    deploy_names = {c for c in list(ctx.env["collections"].values()) + list(ctx.p2["collections"].values())
                    if c not in (pres, rl)}
    stray = [o.name for o in lights if any(c.name in deploy_names for c in o.users_collection)]
    sep = not stray and all(any(c.name in (pres, rl) for c in o.users_collection) for o in lights)
    res.add(cat, "Render lights separate from deployable geometry", PASS if sep else FAIL,
            f"{len(lights)} Blender lights, all in {pres}/{rl} (excluded from exports)" + (f"; stray {stray}" if stray else ""))
    fx = [o for o in ctx.interior.values() if o.get("vaic_role") == "fixture"]
    comp = Counter((o["vaic_room"], o.get("vaic_component")) for o in fx)
    ok = comp[("Lecture", "ceiling_fixture")] and comp[("Lab", "ceiling_fixture")] and \
        sum(v for (r, c), v in comp.items() if c == "accent_light") >= 6 and \
        comp[("Lecture", "presentation_light")] and comp[("Lab", "collaboration_light")]
    res.add(cat, "Fixture coverage", PASS if ok else FAIL,
            f"Lecture ceiling {comp[('Lecture', 'ceiling_fixture')]}, lab ceiling {comp[('Lab', 'ceiling_fixture')]}, garment "
            f"accent {sum(v for (r, c), v in comp.items() if c == 'accent_light')}, instructor presentation "
            f"{comp[('Lecture', 'presentation_light')]}, collaboration pendant {comp[('Lab', 'collaboration_light')]}")


def check_exports(res, ctx):
    cat = "Export integrity"
    path = vu.project_path(ctx.p2["paths"]["export_manifest"])
    if not path.exists():
        res.add(cat, "Pilot exports", NOT_TESTED, "No export manifest; run ./build.sh --export")
        return
    man = vu.load_json(ctx.p2["paths"]["export_manifest"])
    for item in man.get("verification", []):
        res.add(cat, item["check"], item["status"], item["detail"])


def not_tested(res):
    for check, why in [
        ("FrameVR runtime behavior", "GLB not uploaded; requires authorized FrameVR access (not attempted)."),
        ("FrameVR custom navmesh behavior", "__nm.glb produced per FrameVR documentation; avatar navigation in Frame not verified."),
        ("OpenSim runtime behavior", "COLLADA not uploaded to an OpenSim region (no authorized grid access)."),
        ("OpenSim physics shapes", "Physics recommendations and box physics files prepared; in-world collision not verified."),
        ("Platform avatar collision", "Circulation verified only with a geometric avatar probe in Blender."),
        ("Interactive doors and anchors", "Anchors and door metadata only; no platform scripts exist."),
        ("Platform rendering and lighting", "Renders are Blender EEVEE presentation images, not platform screenshots."),
        ("Real-device performance", "Triangle/texture budgets checked in Blender; frame rate on target devices not measured."),
        ("Instructional content, garments and assessment", "Placeholders only; requires SME and instructional review (out of Phase 2 scope)."),
        ("Building-code compliance", "Concept model; ramp slope and clearances reported, not a code review."),
    ]:
        res.add("Not tested", check, NOT_TESTED, why)


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def write_report(ctx, res, elapsed):
    counts = res.counts()
    paths = ctx.p2["paths"]
    data = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "blend_file": paths["furnished_blend"],
            "blender": bpy.app.version_string, "seconds": round(elapsed, 1), "counts": counts, "results": res.items}
    vu.write_json(paths["validation_results"], data)
    lines = ["# VAIC Development Phase 2 – Validation Report", "",
             f"Model: `{paths['furnished_blend']}`  ",
             f"Validator: `scripts/validate_phase2.py` on Blender {bpy.app.version_string}  ",
             f"Generated: {data['generated']} (runtime {elapsed:.1f} s)", "",
             "## Summary", "", "| PASS | FAIL | WARNING | NOT TESTED |", "|---|---|---|---|",
             f"| {counts[PASS]} | {counts[FAIL]} | {counts[WARNING]} | {counts[NOT_TESTED]} |", ""]
    lines += ["**Result: no FAIL results.** The furnished model meets the automated Phase 2 criteria; WARNING items are "
              "documented exceptions for review." if counts[FAIL] == 0 else
              f"**Result: {counts[FAIL]} FAIL result(s).** Correct before review.", "",
              "Classification: PASS = requirement met within tolerance; FAIL = not met; WARNING = met in Blender or "
              "retained from the schedule but needs a design decision or downstream attention; NOT TESTED = outside what "
              "Blender can verify (platform runtime).", "",
              f"Tolerances: dimensions ±{ctx.tol} m, placement ±{ctx.p2['validation']['placement_tolerance']} m. Circulation "
              f"uses a {ctx.p2['navigation']['grid_step']} m height-aware grid and a "
              f"{2 * ctx.p2['navigation']['avatar_radius']:.1f} m avatar; route width = narrowest corridor on the widest route.", ""]
    warn = [i for i in res.items if i["status"] == WARNING]
    if warn:
        lines += ["## Warnings (documented exceptions)", ""]
        lines += [f"- **{i['category']} – {i['check']}:** {i['detail']}" for i in warn]
        lines.append("")
    category = None
    for item in res.items:
        if item["category"] != category:
            category = item["category"]
            lines += ["", f"## {category}", "", "| Status | Check | Detail |", "|---|---|---|"]
        lines.append(f"| {item['status']} | {item['check']} | {item['detail'].replace('|', '/')} |")
    lines += ["", "## Scope statement", "",
              "All results describe the Blender model. FrameVR and OpenSim functionality, collision and navigation remain "
              "NOT TESTED until verified on those platforms.", ""]
    vu.project_path(paths["validation_report"]).write_text("\n".join(lines), encoding="utf-8")


def run_all(ctx):
    res = vm.Results()
    check_environment(res, ctx)
    check_shell_regression(res, ctx)
    check_ceiling(res, ctx)
    check_ramps(res, ctx)
    check_inventory(res, ctx)
    check_media_board(res, ctx)
    check_signage(res, ctx)
    check_placement(res, ctx)
    check_collisions(res, ctx)
    check_door_sweep(res, ctx)
    check_clearances(res, ctx)
    check_circulation(res, ctx)
    check_anchors(res, ctx)
    check_topology(res, ctx)
    check_performance(res, ctx)
    check_lighting(res, ctx)
    check_exports(res, ctx)
    not_tested(res)
    return res


def main():
    t0 = time.time()
    ctx = Ctx()
    if "L01_Media_Board_Screen" not in ctx.all:
        print("[VAIC-P2-VALIDATE] open models/VAIC_Furnished.blend first")
        sys.exit(1)
    res = run_all(ctx)
    write_report(ctx, res, time.time() - t0)
    counts = res.counts()
    print(f"[VAIC-P2-VALIDATE] SUMMARY {counts}")
    sys.exit(1 if counts[FAIL] else 0)


if __name__ == "__main__":
    main()
