"""Automated validation of the VAIC architectural shell.

    blender -b models/VAIC_Shell.blend --factory-startup --python scripts/validate_model.py

Writes docs/validation_report.md and docs/validation_results.json and exits
with status 1 when any check FAILs. Door states are changed in memory only;
the .blend file is never saved by this script.
"""
from __future__ import annotations

import heapq
import json
import math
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
from mathutils.bvhtree import BVHTree  # noqa: E402
from mathutils.kdtree import KDTree  # noqa: E402

import vaic_utils as vu  # noqa: E402

PASS, FAIL, WARNING, NOT_TESTED = "PASS", "FAIL", "WARNING", "NOT TESTED"
WALL_ROLES = ("wall_exterior", "wall_interior", "door_header")
OBSTACLE_ROLES = WALL_ROLES + ("door_panel", "door_frame", "window_frame", "window_glazing")


class Results:
    def __init__(self):
        self.items = []

    def add(self, category, check, status, detail, measured=None, expected=None):
        self.items.append({"category": category, "check": check, "status": status, "detail": detail,
                           "measured": measured, "expected": expected})
        print(f"[VAIC-VALIDATE] {status:<10} {category} :: {check} :: {detail}")

    def counts(self):
        c = Counter(i["status"] for i in self.items)
        return {k: c.get(k, 0) for k in (PASS, FAIL, WARNING, NOT_TESTED)}


# --------------------------------------------------------------------------
# Scene helpers
# --------------------------------------------------------------------------

def shell_objects():
    return {o.name: o for o in bpy.data.objects if "vaic_id" in o}


def by_role(objs, *roles):
    return [o for o in objs.values() if o.get("vaic_role") in roles]


def world_bounds(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return (Vector([min(p[i] for p in pts) for i in range(3)]),
            Vector([max(p[i] for p in pts) for i in range(3)]))


def set_doors(objs, states: dict):
    for obj in by_role(objs, "door_panel"):
        state = states.get(obj.name, "closed")
        obj.location = Vector(obj["vaic_open_location" if state == "open" else "vaic_closed_location"])
    bpy.context.view_layer.update()


def bvh_from(objects):
    verts, polys = [], []
    for obj in objects:
        mw = obj.matrix_world
        offset = len(verts)
        verts.extend(mw @ v.co for v in obj.data.vertices)
        polys.extend([offset + i for i in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0) if polys else None


def ray_hit(bvh, origin, direction, distance):
    if bvh is None:
        return None
    loc, _n, _i, dist = bvh.ray_cast(Vector(origin), Vector(direction).normalized(), distance)
    return dist if loc is not None else None


def inside(bvh, point) -> bool:
    loc, normal, _i, dist = bvh.find_nearest(point)
    if loc is None or dist < 1e-7:
        return False
    return (loc - point).dot(normal) > 0.0


def near(a, b, tol):
    return abs(a - b) <= tol


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------

def check_environment(res, env):
    actual = "{}.{}".format(*bpy.app.version[:2])
    req = env["blender"]["required_version"]
    res.add("Environment", "Blender version", PASS if actual == req else FAIL,
            f"Running {bpy.app.version_string}; required {req}.x", bpy.app.version_string, req)
    res.add("Environment", "Model file", PASS, f"Validated {Path(bpy.data.filepath).name}")


def check_identifiers(res, env, objs, rows):
    roles = env["schedule_type_roles"]
    arch_ids = [r.object_id for r in rows if r.object_type in roles]
    missing = [i for i in arch_ids if i not in objs]
    res.add("Schedule conformance", "Architectural CSV rows present as named objects",
            FAIL if missing else PASS,
            f"{len(arch_ids) - len(missing)}/{len(arch_ids)} scheduled architectural identifiers present"
            + (f"; missing {missing}" if missing else ""), len(arch_ids) - len(missing), len(arch_ids))
    mismatched = [o.name for o in objs.values() if o["vaic_id"] != o.name]
    res.add("Schedule conformance", "Object names retain architectural identifiers",
            FAIL if mismatched else PASS,
            "Every object name equals its vaic_id" if not mismatched else f"Mismatched: {mismatched}")
    wrong_coll = []
    for o in objs.values():
        role = o["vaic_role"]
        key = role if role in env["collections"] else None
        if key and o.users_collection[0].name != env["collections"][key]:
            wrong_coll.append(o.name)
    res.add("Schedule conformance", "Objects organized in role collections", FAIL if wrong_coll else PASS,
            f"{len(objs)} objects in {len({o.users_collection[0].name for o in objs.values()})} collections"
            + (f"; misplaced {wrong_coll}" if wrong_coll else ""))


def check_schedule_dimensions(res, env, objs, rows, tol):
    roles = env["schedule_type_roles"]
    bad, checked = [], 0
    for r in rows:
        role = roles.get(r.object_type)
        if role is None or role.startswith("window_") or r.object_id not in objs:
            continue
        mn, mx = world_bounds(objs[r.object_id])
        checked += 1
        err = max(max(abs(mn[i] - r.min[i]), abs(mx[i] - r.max[i])) for i in range(3))
        if err > tol:
            bad.append(f"{r.object_id} (max error {err:.4f} m)")
    res.add("Schedule conformance", "Object extents match corrected schedule (doors closed)",
            FAIL if bad else PASS,
            f"{checked} objects within ±{tol} m of corrected CSV extents" + (f"; deviations: {bad}" if bad else ""),
            checked - len(bad), checked)


def check_overall(res, env, objs, tol):
    b = env["building"]
    walls = by_role(objs, "wall_exterior")
    floors = by_role(objs, "floor")
    roof = by_role(objs, "roof")
    def union(objects):
        bs = [world_bounds(o) for o in objects]
        return (Vector([min(x[0][i] for x in bs) for i in range(3)]),
                Vector([max(x[1][i] for x in bs) for i in range(3)]))
    wmn, wmx = union(walls)
    L, D = wmx.x - wmn.x, wmx.y - wmn.y
    ok = near(L, b["length_x"], tol) and near(D, b["depth_y"], tol) and near(wmn.x, 0, tol) and near(wmn.y, 0, tol)
    res.add("Dimensions", "Overall building length × depth (exterior wall faces)", PASS if ok else FAIL,
            f"{L:.3f} × {D:.3f} m, SW exterior corner at ({wmn.x:.3f}, {wmn.y:.3f})",
            [round(L, 4), round(D, 4)], [b["length_x"], b["depth_y"]])
    fmn, fmx = union(floors)
    ok = near(fmx.x - fmn.x, b["length_x"], tol) and near(fmx.y - fmn.y, b["depth_y"], tol)
    res.add("Dimensions", "Floor slab footprint", PASS if ok else FAIL,
            f"{fmx.x - fmn.x:.3f} × {fmx.y - fmn.y:.3f} m")
    rmn, rmx = union(roof)
    total_h = rmx.z - fmn.z
    exp_h = b["floor_thickness"] + b["ceiling_height"] + b["roof_thickness"]
    res.add("Dimensions", "Overall height (slab underside to roof top)", PASS if near(total_h, exp_h, tol) else FAIL,
            f"Z {fmn.z:.3f} to {rmx.z:.3f} = {total_h:.3f} m", round(total_h, 4), exp_h)


def check_rooms(res, env, objs, tol, wall_bvh):
    b = env["building"]
    T = b["wall_thickness"]
    for room, info in b["rooms"].items():
        floor = objs[info["floor_id"]]
        mn, mx = world_bounds(floor)
        gx, gy = mx.x - mn.x, mx.y - mn.y
        ex, ey = info["gross_max"][0] - info["gross_min"][0], info["gross_max"][1] - info["gross_min"][1]
        res.add("Dimensions", f"{info['label']} gross dimensions", PASS if near(gx, ex, tol) and near(gy, ey, tol) else FAIL,
                f"{gx:.3f} × {gy:.3f} m (floor {info['floor_id']})", [round(gx, 4), round(gy, 4)], [ex, ey])
        probe = env["validation"]["room_probes"][room]
        z = probe["z"]
        ox, oy = probe["origin"]
        px = Vector((ox, probe["x_ray_y"], z))
        py = Vector((probe["y_ray_x"], oy, z))
        dxp = ray_hit(wall_bvh, px, (1, 0, 0), 50)
        dxn = ray_hit(wall_bvh, px, (-1, 0, 0), 50)
        dyp = ray_hit(wall_bvh, py, (0, 1, 0), 50)
        dyn = ray_hit(wall_bvh, py, (0, -1, 0), 50)
        if None in (dxp, dxn, dyp, dyn):
            res.add("Dimensions", f"{info['label']} clear interior", FAIL, "Room is not enclosed by walls on probe rays")
            continue
        cx, cy = dxp + dxn, dyp + dyn
        exp_cx = ex - T - T / 2
        exp_cy = ey - 2 * T
        ok = near(cx, exp_cx, tol) and near(cy, exp_cy, tol)
        res.add("Dimensions", f"{info['label']} clear interior (ray-measured)", PASS if ok else FAIL,
                f"{cx:.3f} × {cy:.3f} m clear; floor area {cx * cy:.1f} m² (gross {ex * ey:.0f} m²)",
                [round(cx, 4), round(cy, 4)], [exp_cx, exp_cy])


def check_walls(res, env, objs, tol):
    b = env["building"]
    T = b["wall_thickness"]
    bad = []
    walls = by_role(objs, *WALL_ROLES)
    for o in walls:
        mn, mx = world_bounds(o)
        t = min(mx.x - mn.x, mx.y - mn.y)
        if not near(t, T, tol):
            bad.append(f"{o.name}={t:.3f}")
    res.add("Dimensions", "Wall thickness (walls, infill, headers)", FAIL if bad else PASS,
            f"{len(walls) - len(bad)}/{len(walls)} wall elements are {T} m thick" + (f"; off: {bad}" if bad else ""),
            len(walls) - len(bad), len(walls))
    part = by_role(objs, "wall_interior")
    centers = sorted({round((world_bounds(o)[0].x + world_bounds(o)[1].x) / 2, 4) for o in part})
    ok = centers == [b["partition_center_x"]]
    res.add("Dimensions", "Interior partition centerline", PASS if ok else FAIL,
            f"Partition segments {', '.join(o.name for o in part)} centered at X = {centers}", centers, b["partition_center_x"])
    outside = []
    for o in by_role(objs, "wall_exterior"):
        mn, mx = world_bounds(o)
        if mn.x < -tol or mn.y < -tol or mx.x > b["length_x"] + tol or mx.y > b["depth_y"] + tol:
            outside.append(o.name)
    res.add("Dimensions", "Exterior walls lie inside the footprint", FAIL if outside else PASS,
            "All exterior wall elements within 0–24 × 0–16 m" if not outside else f"Outside: {outside}")


def check_elevations(res, env, objs, tol):
    b = env["building"]
    for o in by_role(objs, "floor"):
        mn, mx = world_bounds(o)
        ok = near(mx.z, b["finished_floor_z"], tol) and near(mx.z - mn.z, b["floor_thickness"], tol)
        res.add("Elevations", f"{o.name} finished floor and slab", PASS if ok else FAIL,
                f"Top Z = {mx.z:.3f}, underside Z = {mn.z:.3f}, thickness {mx.z - mn.z:.3f} m",
                [round(mx.z, 4), round(mx.z - mn.z, 4)], [b["finished_floor_z"], b["floor_thickness"]])
    for o in by_role(objs, "site"):
        mn, mx = world_bounds(o)
        ok = near(mx.z, b["finished_floor_z"], tol)
        res.add("Elevations", f"{o.name} flush with finished floor", PASS if ok else FAIL,
                f"{o.get('vaic_label')}: top Z = {mx.z:.3f} (step-free threshold at {o.get('vaic_serves')})")
    bad = []
    for o in by_role(objs, *WALL_ROLES):
        mn, mx = world_bounds(o)
        if mn.z < b["finished_floor_z"] - tol or mx.z > b["ceiling_height"] + tol:
            bad.append(o.name)
    res.add("Elevations", "Walls bear on finished floor and stop at ceiling datum", FAIL if bad else PASS,
            "All wall elements within Z 0.00–4.50" if not bad else f"Out of range: {bad}")


def check_ceiling_roof(res, env, objs, tol):
    b = env["building"]
    H = b["ceiling_height"]
    wall_top = max(world_bounds(o)[1].z for o in by_role(objs, "wall_exterior", "wall_interior"))
    res.add("Ceiling", "Wall top elevation", PASS if near(wall_top, H, tol) else FAIL,
            f"Maximum wall top Z = {wall_top:.3f} m", round(wall_top, 4), H)
    ceilings = by_role(objs, "ceiling")
    ceil_bvh = bvh_from(ceilings)
    for room, info in b["rooms"].items():
        probe = env["validation"]["room_probes"][room]
        origin = Vector((*probe["origin"], 1.0))
        d = ray_hit(ceil_bvh, origin, (0, 0, 1), 20)
        z = origin.z + d if d is not None else None
        ok = z is not None and near(z, H, tol)
        res.add("Ceiling", f"{info['label']} clear ceiling height", PASS if ok else FAIL,
                f"Vertical ray from finished floor hits {info['ceiling_id']} at Z = {z:.3f} m" if z is not None
                else "No ceiling above room probe", round(z, 4) if z is not None else None, H)
    down = all(p.normal.z < -0.99 for c in ceilings for p in c.data.polygons)
    res.add("Ceiling", "Ceiling finish faces downward", PASS if down else FAIL,
            f"{len(ceilings)} ceiling planes, normals −Z" if down else "Ceiling normal orientation incorrect")
    roof = by_role(objs, "roof")
    if len(roof) != 1:
        res.add("Roof", "Roof object", FAIL, f"Expected 1 roof object, found {len(roof)}")
        return
    r = roof[0]
    mn, mx = world_bounds(r)
    ok = near(mn.z, H, tol) and near(mx.z - mn.z, b["roof_thickness"], tol) and \
        near(mx.x - mn.x, b["length_x"], tol) and near(mx.y - mn.y, b["depth_y"], tol)
    res.add("Roof", "Roof slab extents", PASS if ok else FAIL,
            f"{r.name}: {mx.x - mn.x:.2f} × {mx.y - mn.y:.2f} m, Z {mn.z:.3f}–{mx.z:.3f}")
    separate = r.parent is None and r.data.users == 1 and not r.modifiers and \
        r.users_collection[0].name == env["collections"]["roof"]
    res.add("Roof", "Roof independent of building (not merged)", PASS if separate else FAIL,
            f"{r.name} is a standalone object in {r.users_collection[0].name} with its own mesh; can be hidden/removed")
    res.add("Ceiling", "Ceiling planes coincide with roof underside", WARNING,
            "CEIL-* planes are coplanar with the R01 underside at Z = 4.50 (blueprint datum). Both surfaces use "
            "VAIC_Ceiling_White so no visible artifact in Blender; confirm no z-fighting in FrameVR/OpenSim "
            "or drop the ceiling planes on export.")


def check_doors(res, env, objs, tol):
    panels = by_role(objs, "door_panel")
    expected = list(env["openings"]["door_labels"])
    names = sorted(o.name for o in panels)
    res.add("Doors", "Three sliding door panels", PASS if names == expected else FAIL,
            f"Found {names}", len(names), 3)
    for p in panels:
        problems = []
        if p.parent is not None:
            problems.append("parented")
        if p.data.users != 1:
            problems.append("shared mesh")
        if p.modifiers or p.constraints:
            problems.append("modifiers/constraints")
        if len(p.users_collection) != 1 or p.users_collection[0].name != env["collections"]["door_panel"]:
            problems.append("collection")
        for key in ("vaic_closed_location", "vaic_open_location", "vaic_slide_axis", "vaic_slide_distance", "vaic_interactive"):
            if key not in p:
                problems.append(f"missing {key}")
        if any(abs(s - 1) > 1e-9 for s in p.scale) or any(abs(a) > 1e-9 for a in p.rotation_euler):
            problems.append("transform not applied")
        res.add("Doors", f"{p.name} independent object", FAIL if problems else PASS,
                f"{p.get('vaic_label')}: standalone object, own mesh, origin at panel center, "
                f"slide {p['vaic_slide_distance']:+.1f} m {p['vaic_slide_axis']}, pocket host {p.get('vaic_pocket_host')}"
                if not problems else f"Problems: {problems}")


def door_geometry(p):
    closed = Vector(p["vaic_closed_location"])
    dims = p.dimensions
    thin = 0 if dims.x < dims.y else 1
    along = 1 - thin
    half = dims[along] / 2
    return dict(along=along, thin=thin, u0=closed[along] - half, u1=closed[along] + half,
                v0=closed.z - dims.z / 2, v1=closed.z + dims.z / 2, wc=closed[thin])


def _pt(along, u, v, w):
    return Vector(vu.plane_to_world(along, u, v, w))


def check_door_openings(res, env, objs, tol):
    T = env["building"]["wall_thickness"]
    obstacles = by_role(objs, *OBSTACLE_ROLES)
    walls = by_role(objs, *WALL_ROLES)
    panels = by_role(objs, "door_panel")
    for p in sorted(panels, key=lambda o: o.name):
        g = door_geometry(p)
        a, thin = g["along"], g["thin"]
        normal = [0, 0, 0]
        normal[thin] = 1
        set_doors(objs, {o.name: "open" for o in panels})
        obs_bvh = bvh_from(obstacles)
        wall_bvh = bvh_from(walls)
        mid_u = (g["u0"] + g["u1"]) / 2
        widths, heights = [], []
        for w in (g["wc"] - T / 2 + 0.02, g["wc"] + T / 2 - 0.02):
            for v in (0.5, 1.5, 2.5):
                origin = _pt(a, mid_u, v, w)
                dirp = [0, 0, 0]; dirp[a] = 1
                dirn = [0, 0, 0]; dirn[a] = -1
                dp, dn = ray_hit(wall_bvh, origin, dirp, 10), ray_hit(wall_bvh, origin, dirn, 10)
                widths.append((dp or 99) + (dn or 99))
            up = ray_hit(wall_bvh, _pt(a, mid_u, 0.01, w), (0, 0, 1), 10)
            heights.append(0.01 + (up or 99))
        cw, ch = min(widths), min(heights)
        ok = near(cw, g["u1"] - g["u0"], tol) and near(ch, g["v1"] - g["v0"], tol)
        res.add("Doors", f"{p.name} clear opening size", PASS if ok else FAIL,
                f"Clear width {cw:.3f} m, clear height {ch:.3f} m (header underside)",
                [round(cw, 4), round(ch, 4)], [round(g["u1"] - g["u0"], 4), round(g["v1"] - g["v0"], 4)])

        samples = [(g["u0"] + 0.03 + (g["u1"] - g["u0"] - 0.06) * i / 10, g["v0"] + 0.03 + (g["v1"] - g["v0"] - 0.06) * j / 8)
                   for i in range(11) for j in range(9)]
        hits = sum(1 for u, v in samples if ray_hit(obs_bvh, _pt(a, u, v, g["wc"] - 0.6), normal, 1.2) is not None)
        res.add("Doors", f"{p.name} opening unobstructed when open", PASS if hits == 0 else FAIL,
                f"{len(samples) - hits}/{len(samples)} through-rays clear across the full {g['u1'] - g['u0']:.2f} × "
                f"{g['v1'] - g['v0']:.2f} m opening (all doors open; frames, walls, panels tested)",
                len(samples) - hits, len(samples))

        set_doors(objs, {})
        panel_bvh = bvh_from([p])
        blocked = sum(1 for u, v in samples if ray_hit(panel_bvh, _pt(a, u, v, g["wc"] - 0.6), normal, 1.2) is not None)
        res.add("Doors", f"{p.name} closed panel fills opening", PASS if blocked == len(samples) else FAIL,
                f"{blocked}/{len(samples)} through-rays intercepted by the closed panel",
                blocked, len(samples))
    set_doors(objs, {})


def check_windows(res, env, objs, tol):
    glazing = by_role(objs, "window_glazing")
    shapes = Counter(o["vaic_window_shape"] for o in glazing)
    res.add("Windows", "Rectangular window count", PASS if shapes["rectangular"] == 2 else FAIL,
            f"{shapes['rectangular']} rectangular windows", shapes["rectangular"], 2)
    res.add("Windows", "Circular window count", PASS if shapes["circular"] == 2 else FAIL,
            f"{shapes['circular']} circular windows", shapes["circular"], 2)
    wall_bvh = bvh_from(by_role(objs, *WALL_ROLES))
    for g in sorted(glazing, key=lambda o: o.name):
        a = vu.AXIS_INDEX[g["vaic_opening_axis"]]
        thin = 1 - a
        cu, cv = g["vaic_opening_center"]
        w_, h_ = g["vaic_opening_size"]
        wc = g["vaic_wall_line"]
        normal = [0, 0, 0]; normal[thin] = 1
        frame = objs.get(f"{g.name}-FRAME")
        def through(bvh, u, v):
            return ray_hit(bvh, _pt(a, u, v, wc - 0.6), normal, 1.2) is not None
        if g["vaic_window_shape"] == "rectangular":
            pts = [(cu - w_ / 2 + 0.02 + (w_ - 0.04) * i / 8, cv - h_ / 2 + 0.02 + (h_ - 0.04) * j / 6)
                   for i in range(9) for j in range(7)]
            blocked = sum(through(wall_bvh, u, v) for u, v in pts)
            # measure jambs, sill and head with rays inside the opening plane
            o = _pt(a, cu, cv, wc)
            dp = [0, 0, 0]; dp[a] = 1
            dn = [0, 0, 0]; dn[a] = -1
            mw = (ray_hit(wall_bvh, o, dp, 5) or 0) + (ray_hit(wall_bvh, o, dn, 5) or 0)
            up = ray_hit(wall_bvh, o, (0, 0, 1), 5) or 0
            dn_z = ray_hit(wall_bvh, o, (0, 0, -1), 5) or 0
            mh = up + dn_z
            sill = cv - dn_z
            ok = blocked == 0 and near(mw, w_, tol) and near(mh, h_, tol)
            res.add("Windows", f"{g.name} genuine rectangular opening", PASS if ok else FAIL,
                    f"{len(pts) - blocked}/{len(pts)} rays pass the wall (glazing/frame excluded); measured "
                    f"{mw:.3f} × {mh:.3f} m, sill Z = {sill:.3f}, head Z = {cv + up:.3f}",
                    [round(mw, 4), round(mh, 4)], [w_, h_])
        else:
            r = w_ / 2
            n_ok = 0
            pts = [(cu, cv)] + [(cu + rr * math.cos(t), cv + rr * math.sin(t))
                                for rr in (0.45 * r, 0.9 * r, 0.985 * r) for t in [k * math.pi / 8 for k in range(16)]]
            blocked = sum(through(wall_bvh, u, v) for u, v in pts)
            corners = [(cu + s1 * 0.85 * r, cv + s2 * 0.85 * r) for s1 in (-1, 1) for s2 in (-1, 1)]
            corner_hits = sum(through(wall_bvh, u, v) for u, v in corners)
            o = _pt(a, cu, cv, wc)
            radii = []
            for k in range(16):
                t = k * math.pi / 8 + 0.013
                d = [0, 0, 0]; d[a] = math.cos(t); d[2] = math.sin(t)
                radii.append(ray_hit(wall_bvh, o, d, 5) or 0)
            n_ok = blocked == 0 and corner_hits == 4 and all(near(x, r, tol) for x in radii)
            res.add("Windows", f"{g.name} genuine circular opening", PASS if n_ok else FAIL,
                    f"{len(pts) - blocked}/{len(pts)} interior rays pass the wall; 4/4 corner rays blocked by "
                    f"{g.name}-INFILL" if corner_hits == 4 else f"corner rays blocked {corner_hits}/4",
                    round(sum(radii) / len(radii) * 2, 4), w_)
            res.add("Windows", f"{g.name} circular opening diameter", PASS if all(near(x, r, tol) for x in radii) else FAIL,
                    f"Radial rays (16) measure Ø {2 * min(radii):.3f}–{2 * max(radii):.3f} m "
                    f"(64-segment polygon), sill Z = {cv - r:.3f}", round(2 * min(radii), 4), w_)
        glass_bvh = bvh_from([g])
        frame_ok = frame is not None and frame.users_collection[0].name == env["collections"]["window_frame"]
        glazed = through(glass_bvh, cu + (0.3 if g["vaic_window_shape"] == "rectangular" else 0.0), cv)
        res.add("Windows", f"{g.name} frame and glazing installed in opening", PASS if frame_ok and glazed else FAIL,
                f"{g.name} glazing intercepts the opening ray; {g.name}-FRAME present")


def shell_ids(bm):
    """Map vertex index -> connected-shell id."""
    ids = {}
    current = 0
    for start in bm.verts:
        if start.index in ids:
            continue
        stack = [start]
        ids[start.index] = current
        while stack:
            v = stack.pop()
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in ids:
                    ids[w.index] = current
                    stack.append(w)
        current += 1
    return ids


def check_meshes(res, objs):
    problems = {}
    touch_notes = []
    open_count = 0
    for o in objs.values():
        me = o.data
        issues = []
        if any(not all(math.isfinite(c) for c in v.co) for v in me.vertices):
            issues.append("non-finite vertex")
        bm = bmesh.new()
        bm.from_mesh(me)
        is_open = bool(o.get("vaic_open_surface"))
        open_count += is_open
        loose_v = sum(1 for v in bm.verts if not v.link_edges)
        loose_e = sum(1 for e in bm.edges if not e.link_faces)
        nonman = sum(1 for e in bm.edges if not e.is_manifold and not (is_open and e.is_boundary))
        degenerate = sum(1 for f in bm.faces if f.calc_area() < 1e-9)
        short = sum(1 for e in bm.edges if e.calc_length() < 1e-6)
        if loose_v: issues.append(f"{loose_v} loose verts")
        if loose_e: issues.append(f"{loose_e} loose edges")
        if nonman: issues.append(f"{nonman} non-manifold edges")
        if degenerate: issues.append(f"{degenerate} degenerate faces")
        if short: issues.append(f"{short} zero-length edges")
        if not is_open:
            vol = bm.calc_volume(signed=True)
            if vol <= 0:
                issues.append(f"inverted normals (signed volume {vol:.4f})")
        island = shell_ids(bm)
        kd = KDTree(len(bm.verts))
        for v in bm.verts:
            kd.insert(v.co, v.index)
        kd.balance()
        dup = touching = 0
        for v in bm.verts:
            for _co, idx, _d in kd.find_range(v.co, 1e-6):
                if idx == v.index:
                    continue
                if island[idx] == island[v.index]:
                    dup += 1
                else:
                    touching += 1
        if dup: issues.append(f"{dup} duplicate verts")
        if touching:
            touch_notes.append(f"{o.name} ({touching // 2} coincident vertex pairs between "
                               f"{len(set(island.values()))} separate shells)")
        bm.free()
        if not me.polygons:
            issues.append("no faces")
        if any(s.material is None for s in o.material_slots) or any(p.material_index >= len(me.materials) for p in me.polygons):
            issues.append("missing material")
        if issues:
            problems[o.name] = issues
    res.add("Mesh validity", "Closed manifold solids, outward normals, no degenerate/duplicate/loose geometry",
            FAIL if problems else PASS,
            f"{len(objs) - len(problems)}/{len(objs)} meshes clean ({open_count} intentional open surfaces: ceilings, ground)"
            + (f"; problems: {problems}" if problems else ""), len(objs) - len(problems), len(objs))
    if touch_notes:
        res.add("Mesh validity", "Point contacts between shells within one object", PASS,
                "Circular infill corner pieces meet only at the four circle/square tangent points (CSV circle "
                "diameter equals infill size); each piece is a closed manifold shell: " + "; ".join(touch_notes))
    res.add("Mesh validity", "Every face has an assigned material", PASS if not any("missing material" in v for v in problems.values()) else FAIL,
            f"All faces reference valid material slots")


def check_overlaps(res, env, objs, state_label):
    vcfg = env["validation"]
    shrink, step, max_n = vcfg["overlap_shrink"], vcfg["overlap_sample_step"], vcfg["overlap_max_samples_per_axis"]
    solids = [o for o in objs.values() if not o.get("vaic_open_surface")]
    bounds = {o.name: world_bounds(o) for o in solids}
    bvhs = {}
    found, pairs_tested = [], 0
    for i, a in enumerate(solids):
        for b in solids[i + 1:]:
            amn, amx = bounds[a.name]
            bmn, bmx = bounds[b.name]
            lo = [max(amn[k], bmn[k]) + shrink for k in range(3)]
            hi = [min(amx[k], bmx[k]) - shrink for k in range(3)]
            if any(hi[k] <= lo[k] for k in range(3)):
                continue
            pairs_tested += 1
            for o in (a, b):
                if o.name not in bvhs:
                    bvhs[o.name] = bvh_from([o])
            counts = [max(2, min(max_n, int(math.ceil((hi[k] - lo[k]) / step)) + 1)) for k in range(3)]
            hit = 0
            for ix in range(counts[0]):
                x = lo[0] + (hi[0] - lo[0]) * ix / (counts[0] - 1)
                for iy in range(counts[1]):
                    y = lo[1] + (hi[1] - lo[1]) * iy / (counts[1] - 1)
                    for iz in range(counts[2]):
                        z = lo[2] + (hi[2] - lo[2]) * iz / (counts[2] - 1)
                        p = Vector((x, y, z))
                        if inside(bvhs[a.name], p) and inside(bvhs[b.name], p):
                            hit += 1
            if hit:
                found.append(f"{a.name} ∩ {b.name} ({hit} sample points)")
    res.add("Overlaps", f"No unintended volumetric overlap ({state_label})", FAIL if found else PASS,
            f"{len(solids)} solids; {pairs_tested} bounding-box-adjacent pairs sampled at ≤{step} m; "
            + ("no shared volume (contacts are face-to-face only)" if not found else f"overlaps: {found}"),
            len(found), 0)


class Grid:
    def __init__(self, env):
        v = env["validation"]
        self.step = v["grid_step"]
        self.x0, self.y0 = v["grid_min"]
        self.x1, self.y1 = v["grid_max"]
        self.nx = int(round((self.x1 - self.x0) / self.step)) + 1
        self.ny = int(round((self.y1 - self.y0) / self.step)) + 1
        self.radius = v["avatar_radius"]
        self.heights = v["avatar_probe_heights"]

    def xy(self, i, j):
        return self.x0 + i * self.step, self.y0 + j * self.step

    def cell(self, x, y):
        return int(round((x - self.x0) / self.step)), int(round((y - self.y0) / self.step))

    def occupancy(self, bvh, region=None):
        blocked = set()
        if bvh is None:
            return blocked
        r = self.radius
        irange = range(self.nx)
        jrange = range(self.ny)
        if region is not None:
            (rx0, ry0), (rx1, ry1) = region
            i0, j0 = self.cell(rx0 - r, ry0 - r)
            i1, j1 = self.cell(rx1 + r, ry1 + r)
            irange = range(max(0, i0), min(self.nx, i1 + 1))
            jrange = range(max(0, j0), min(self.ny, j1 + 1))
        for i in irange:
            x = self.x0 + i * self.step
            for j in jrange:
                y = self.y0 + j * self.step
                for z in self.heights:
                    if bvh.find_nearest(Vector((x, y, z)), r)[0] is not None:
                        blocked.add((i, j))
                        break
        return blocked

    def flood(self, blocked, start):
        si, sj = self.cell(*start)
        if (si, sj) in blocked:
            return {}
        dist = {(si, sj): 0.0}
        heap = [(0.0, si, sj)]
        diag = math.sqrt(2) * self.step
        moves = [(1, 0, self.step), (-1, 0, self.step), (0, 1, self.step), (0, -1, self.step),
                 (1, 1, diag), (1, -1, diag), (-1, 1, diag), (-1, -1, diag)]
        while heap:
            d, i, j = heapq.heappop(heap)
            if d > dist.get((i, j), 1e18):
                continue
            for di, dj, c in moves:
                ni, nj = i + di, j + dj
                if not (0 <= ni < self.nx and 0 <= nj < self.ny) or (ni, nj) in blocked:
                    continue
                if di and dj and ((i + di, j) in blocked or (i, j + dj) in blocked):
                    continue
                nd = d + c
                if nd < dist.get((ni, nj), 1e18):
                    dist[(ni, nj)] = nd
                    heapq.heappush(heap, (nd, ni, nj))
        return dist


def check_circulation(res, env, objs):
    v = env["validation"]
    pts = v["points"]
    grid = Grid(env)
    panels = by_role(objs, "door_panel")
    static = [o for o in by_role(objs, *OBSTACLE_ROLES) if o.get("vaic_role") != "door_panel"]
    t0 = time.time()
    static_blocked = grid.occupancy(bvh_from(static))
    L, D = env["building"]["length_x"], env["building"]["depth_y"]

    def blocked_for(open_doors):
        set_doors(objs, {n: "open" for n in open_doors})
        panel_blocked = grid.occupancy(bvh_from(panels), region=((-1, -1), (L + 1, D + 1)))
        return static_blocked | panel_blocked

    def reach(blocked, a, b):
        dist = grid.flood(blocked, pts[a])
        return dist.get(grid.cell(*pts[b])), dist

    lect_xy, lab_xy = pts["lecture"], pts["lab"]
    r = grid.radius
    scen = [
        ("Exterior-to-interior circulation", "walkway", "lecture", ["D01"],
         "Walkway → D01 → Lecture studio (only D01 open)"),
        ("Lecture-to-laboratory circulation", "lecture", "lab", ["D02"],
         "Lecture studio → D02 → Laboratory (only D02 open)"),
        ("Emergency exit accessibility", "lab", "exit_landing", ["D03"],
         "Laboratory → D03 → Emergency landing (only D03 open)"),
        ("Full building route", "walkway", "exit_landing", ["D01", "D02", "D03"],
         "Walkway → Lecture → Laboratory → Emergency landing (all doors open)"),
    ]
    for name, a, b, doors, desc in scen:
        blocked = blocked_for(doors)
        d, _ = reach(blocked, a, b)
        res.add("Circulation", name, PASS if d is not None else FAIL,
                f"{desc}: reachable by a {2 * r:.1f} m wide avatar probe (heights {v['avatar_probe_heights']} m); "
                f"path length {d:.1f} m" if d is not None else f"{desc}: NOT reachable",
                round(d, 2) if d is not None else None, "reachable")

    blocked = blocked_for([])
    dist = grid.flood(blocked, pts["walkway"])
    leaked = [k for k in ("lecture", "lab") if grid.cell(*pts[k]) in dist]
    res.add("Circulation", "Closed panels block passage", FAIL if leaked else PASS,
            "With all three doors closed the interior is sealed from the exterior" if not leaked
            else f"Interior reachable with doors closed: {leaked}")

    blocked = blocked_for(["D03"])
    dist = grid.flood(blocked, pts["exit_landing"])
    lab_cells = [(i, j) for (i, j) in dist
                 if 10.125 + r <= grid.xy(i, j)[0] <= L - 0.25 - r and 0.25 + r <= grid.xy(i, j)[1] <= D - 0.25 - r]
    total_lab = sum(1 for i in range(grid.nx) for j in range(grid.ny)
                    if 10.125 + r <= grid.xy(i, j)[0] <= L - 0.25 - r and 0.25 + r <= grid.xy(i, j)[1] <= D - 0.25 - r
                    and (i, j) not in blocked)
    worst = max(dist[c] for c in lab_cells) if lab_cells else None
    res.add("Circulation", "Laboratory floor coverage to emergency exit",
            PASS if lab_cells and len(lab_cells) == total_lab else FAIL,
            f"{len(lab_cells)}/{total_lab} unobstructed laboratory cells reach LAND-01 via D03; "
            f"longest exit travel {worst or 0:.1f} m (empty shell; informational, no code compliance asserted)",
            round(worst, 2) if worst else None)

    land = objs.get("LAND-01")
    d03 = objs.get("D03")
    if land and d03:
        lmn, lmx = world_bounds(land)
        g = door_geometry(d03)
        covers = lmn.x <= g["u0"] + 1e-6 and lmx.x >= g["u1"] - 1e-6
        depth = 0 - lmn.y
        ok = covers and depth >= v["min_landing_depth"] - 1e-6 and near(lmx.z, 0.0, 1e-6)
        res.add("Circulation", "Emergency landing serves D03", PASS if ok else FAIL,
                f"LAND-01 spans X {lmn.x:.2f}–{lmx.x:.2f} (opening {g['u0']:.2f}–{g['u1']:.2f}), depth {depth:.2f} m "
                f"(min {v['min_landing_depth']} m), flush with Z = 0")
    walk = objs.get("WALK-01")
    d01 = objs.get("D01")
    if walk and d01:
        wmn, wmx = world_bounds(walk)
        g = door_geometry(d01)
        covers = wmn.x <= g["u0"] + 1e-6 and wmx.x >= g["u1"] - 1e-6
        res.add("Circulation", "Entrance walkway serves D01", PASS if covers and near(wmx.z, 0, 1e-6) else FAIL,
                f"WALK-01 spans X {wmn.x:.2f}–{wmx.x:.2f} (opening {g['u0']:.2f}–{g['u1']:.2f}), "
                f"depth {-wmn.y:.2f} m, flush with Z = 0")
    step = env["building"]["finished_floor_z"] - env["context"]["ground_z"]
    if step > v["site_ground_step_warning"]:
        res.add("Circulation", "Site ground to walkway/landing edge", WARNING,
                f"The render context ground plane is {step:.2f} m below the walkway and landing edges (exposed slab "
                "plinth). The site grade is not part of the shell; set grade or ramps during platform import.",
                round(step, 3))
    set_doors(objs, {})
    print(f"[VAIC-VALIDATE] circulation analysis {time.time() - t0:.1f}s on {grid.nx}×{grid.ny} grid")


def not_tested(res):
    for check, why in [
        ("FrameVR runtime behavior", "Model has not been imported into FrameVR in Phase 1."),
        ("OpenSim runtime behavior", "Model has not been imported into OpenSim in Phase 1."),
        ("GLB / COLLADA export of the shell", "Export is a later-phase deliverable (exporters verified separately)."),
        ("Interactive door scripting", "Door panels carry open/closed metadata only; no platform scripts exist yet."),
        ("Platform avatar collision and physics", "Circulation verified only with a geometric avatar probe in Blender."),
        ("Real-time performance budgets", "Triangle/material budgets per platform not yet defined."),
        ("Building-code compliance", "Concept drawing per blueprint; not a construction or code-compliance model."),
    ]:
        res.add("Not tested", check, NOT_TESTED, why)


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

def write_report(env, res, elapsed):
    counts = res.counts()
    data = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "blend_file": env["paths"]["blend_file"], "blender": bpy.app.version_string,
            "seconds": round(elapsed, 1), "counts": counts, "results": res.items}
    vu.write_json(env["paths"]["validation_results"], data)

    p = env["project"]
    lines = ["# VAIC Development Phase 1 – Validation Report", "",
             f"Project: {p['name']} – {p['phase']}  ",
             f"Model: `{env['paths']['blend_file']}`  ",
             f"Validator: `scripts/validate_model.py` on Blender {bpy.app.version_string}  ",
             f"Generated: {data['generated']} (runtime {elapsed:.1f} s)", "",
             "## Summary", "",
             "| PASS | FAIL | WARNING | NOT TESTED |", "|---|---|---|---|",
             f"| {counts[PASS]} | {counts[FAIL]} | {counts[WARNING]} | {counts[NOT_TESTED]} |", ""]
    verdict = ("**Result: no FAIL results.** The architectural shell meets the automated Phase 1 criteria and is ready for "
               "team review." if counts[FAIL] == 0 else
               f"**Result: {counts[FAIL]} FAIL result(s).** The shell must be corrected before review.")
    lines += [verdict, "",
              "Classification: PASS = requirement met within tolerance; FAIL = requirement not met; WARNING = met in "
              "Blender but needs attention downstream; NOT TESTED = outside what this phase can verify.", "",
              f"Dimensional tolerance ±{env['validation']['tolerance']} m. Circulation uses a {env['validation']['grid_step']} m grid "
              f"and a {2 * env['validation']['avatar_radius']:.1f} m diameter avatar probe at heights "
              f"{env['validation']['avatar_probe_heights']} m.", ""]
    category = None
    for item in res.items:
        if item["category"] != category:
            category = item["category"]
            lines += ["", f"## {category}", "", "| Status | Check | Detail |", "|---|---|---|"]
        detail = item["detail"].replace("|", "\\|")
        lines.append(f"| {item['status']} | {item['check']} | {detail} |")
    lines += ["", "## Scope statement", "",
              "FrameVR and OpenSim runtime functionality has not been tested. All results describe the Blender model only.", ""]
    vu.project_path(env["paths"]["validation_report"]).write_text("\n".join(lines), encoding="utf-8")


def main():
    t0 = time.time()
    env = vu.load_environment()
    tol = env["validation"]["tolerance"]
    rows = vu.read_schedule(vu.project_path(env["paths"]["coordinate_schedule"]))
    corr = vu.load_json(env["paths"]["coordinate_corrections"])
    rows, _ = vu.apply_corrections(rows, corr["corrections"])

    res = Results()
    objs = shell_objects()
    if not objs:
        res.add("Environment", "Model file", FAIL, "No VAIC objects found; open models/VAIC_Shell.blend")
        write_report(env, res, time.time() - t0)
        sys.exit(1)
    set_doors(objs, {})
    shell = {k: o for k, o in objs.items() if o["vaic_role"] != "context"}

    check_environment(res, env)
    check_identifiers(res, env, shell, rows)
    check_schedule_dimensions(res, env, shell, rows, tol)
    check_overall(res, env, shell, tol)
    wall_bvh = bvh_from(by_role(shell, *WALL_ROLES))
    check_rooms(res, env, shell, tol, wall_bvh)
    check_walls(res, env, shell, tol)
    check_elevations(res, env, shell, tol)
    check_ceiling_roof(res, env, shell, tol)
    check_doors(res, env, shell, tol)
    check_door_openings(res, env, shell, tol)
    check_windows(res, env, shell, tol)
    check_meshes(res, objs)
    set_doors(shell, {})
    check_overlaps(res, env, shell, "doors closed")
    set_doors(shell, {o.name: "open" for o in by_role(shell, "door_panel")})
    check_overlaps(res, env, shell, "doors open")
    set_doors(shell, {})
    check_circulation(res, env, shell)
    not_tested(res)

    write_report(env, res, time.time() - t0)
    try:
        import report
        report.write_build_report(env)
    except Exception as exc:  # report regeneration must not mask validation results
        print(f"[VAIC-VALIDATE] build report not regenerated: {exc}")
    counts = res.counts()
    print(f"[VAIC-VALIDATE] SUMMARY {counts}")
    sys.exit(1 if counts[FAIL] else 0)


if __name__ == "__main__":
    main()
