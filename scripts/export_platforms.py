"""Preliminary FrameVR (GLB) and OpenSim (COLLADA) pilot exports with reimport checks.

    blender -b models/VAIC_Furnished.blend --factory-startup --python scripts/build_vaic.py -- --export-pilot

Reads the furnished model and never saves it. Outputs:

* exports/framevr/pilot/VAIC_Shell_Pilot.glb           shell + temporary site apron, doors excluded
* exports/framevr/pilot/VAIC_Shell_Pilot__nm.glb       custom navmesh for the shell (one mesh, plain material)
* exports/framevr/pilot/VAIC_Door_D0x.glb              each sliding door panel (closed position)
* exports/framevr/pilot/VAIC_Furnished_Preview(.glb, __nm.glb)  size/budget preview of the furnished model
* exports/opensim/pilot/VAIC_<module>.dae (+ _physics.dae) walls, floors, roof, windows, site, doors

FrameVR places the GLB origin at the space spawn point, so FrameVR files are
shifted by -spawn (the exterior spawn on site grade becomes 0,0,0). OpenSim
files keep Blender world meters (Z-up); the manifest lists rez positions.
Platform behavior is NOT TESTED: nothing is uploaded.
"""
from __future__ import annotations

import hashlib
import json
import math
import struct
import time

import bmesh
import bpy
from mathutils import Vector

import navigation
import vaic_utils as vu
from furnished import check_blender_version, load_phase2

OPENSIM_MODULES = {
    "Walls": ("wall_exterior", "wall_interior", "door_header", "accent"),
    "Floors": ("floor",),
    "Roof": ("roof",),
    "Windows": ("window_frame", "window_glazing"),
    "Door_Frames": ("door_frame",),
    "Site": ("site",),
}
NO_PHYSICS_ROLES = ("window_glazing", "accent")
BBOX_TOL = 0.001


def P(item_list, check, status, detail, category="Export integrity"):
    item_list.append({"category": category, "check": check, "status": status, "detail": detail})


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tri_count(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def world_bbox(obj, offset=Vector()):
    pts = [obj.matrix_world @ v.co + offset for v in obj.data.vertices]
    return ([min(p[i] for p in pts) for i in range(3)], [max(p[i] for p in pts) for i in range(3)])


def base_color(mat):
    if mat is None or not mat.use_nodes:
        return None
    bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        return None
    inp = bsdf.inputs["Base Color"]
    if inp.is_linked:
        return "texture"
    return [round(c, 4) for c in inp.default_value[:3]]


def snapshot(objs, offset=Vector()):
    out = {}
    for o in objs:
        if o.type != "MESH":
            out[o.name] = {"type": "EMPTY", "location": [round(c, 4) for c in o.matrix_world.translation + offset]}
            continue
        mn, mx = world_bbox(o, offset)
        out[o.name] = {"type": "MESH", "bbox_min": [round(c, 5) for c in mn], "bbox_max": [round(c, 5) for c in mx],
                       "triangles": tri_count(o),
                       "materials": sorted({m.name for m in o.data.materials if m}),
                       "colors": {m.name: base_color(m) for m in o.data.materials if m}}
    return out


def mesh_components(obj):
    """Connected components by shared vertex positions (robust to split vertices on reimport)."""
    key = {i: tuple(round(c, 4) for c in v.co) for i, v in enumerate(obj.data.vertices)}
    parent = {k: k for k in set(key.values())}

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p in obj.data.polygons:
        ks = [key[i] for i in p.vertices]
        for k in ks[1:]:
            ra, rb = find(ks[0]), find(k)
            if ra != rb:
                parent[ra] = rb
    return len({find(k) for k in parent})


def unhide_all():
    def walk(lc):
        lc.exclude = False
        lc.hide_viewport = False
        for c in lc.children:
            walk(c)
    walk(bpy.context.view_layer.layer_collection)
    for c in bpy.data.collections:
        c.hide_viewport = False
        c.hide_select = False
    for o in bpy.context.scene.objects:
        o.hide_viewport = False
        o.hide_select = False
        o.hide_set(False)


def select_only(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


class shifted:
    """Temporarily translate top-level objects (FrameVR spawn-origin frame)."""

    def __init__(self, objs, offset):
        self.objs, self.offset = list(objs), Vector(offset)

    def __enter__(self):
        for o in self.objs:
            o.location += self.offset
        bpy.context.view_layer.update()

    def __exit__(self, *exc):
        for o in self.objs:
            o.location -= self.offset
        bpy.context.view_layer.update()


def export_glb(path, objs):
    path.parent.mkdir(parents=True, exist_ok=True)
    select_only(objs)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", use_selection=True, export_apply=True,
                              export_yup=True, export_extras=True, export_cameras=False, export_lights=False,
                              export_animations=False)


def export_dae(path, objs):
    path.parent.mkdir(parents=True, exist_ok=True)
    select_only(objs)
    bpy.ops.wm.collada_export(filepath=str(path), selected=True, apply_modifiers=True, triangulate=True,
                              export_global_forward_selection="Y", export_global_up_selection="Z",
                              apply_global_orientation=False, use_texture_copies=True, include_children=False,
                              include_armatures=False, include_shapekeys=False, sort_by_name=True,
                              keep_bind_info=False)


def file_record(path, kind, objs, expected, extra=None):
    rec = {"path": str(path.relative_to(vu.PROJECT_ROOT)), "format": kind, "bytes": path.stat().st_size,
           "sha256": sha256(path), "objects": len(objs),
           "triangles": sum(v.get("triangles", 0) for v in expected.values()), "expected": expected}
    rec.update(extra or {})
    return rec


# --------------------------------------------------------------------------
# Helper geometry
# --------------------------------------------------------------------------

def make_apron(cfg, offset, mat, coll):
    (x0, y0), (x1, y1), z = cfg["min"], cfg["max"], cfg["z"]
    verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    me = bpy.data.meshes.new("VAIC_Site_Apron")
    me.from_pydata(verts, [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        x, y, _z = verts[loop.vertex_index]
        me.uv_layers[0].data[loop.index].uv = (x - x0, y - y0)
    me.materials.append(mat)
    o = bpy.data.objects.new("SITE-APRON", me)
    o["vaic_role"] = "site"
    o["vaic_source"] = "Temporary FrameVR pilot ground apron (replaces the 160 m render ground)"
    coll.objects.link(o)
    return o


def box_minus(mn, mx, omn, omx):
    """Axis-aligned slabs of box (mn, mx) lying outside box (omn, omx)."""
    out = []
    lo, hi = Vector(mn), Vector(mx)
    for ax in range(3):
        if lo[ax] < omn[ax]:
            a, b = lo.copy(), hi.copy()
            b[ax] = min(hi[ax], omn[ax])
            out.append((a, b))
            lo[ax] = min(hi[ax], omn[ax])
        if hi[ax] > omx[ax]:
            a, b = lo.copy(), hi.copy()
            a[ax] = max(lo[ax], omx[ax])
            out.append((a, b))
            hi[ax] = max(lo[ax], omx[ax])
    return [(a, b) for a, b in out if all(b[i] - a[i] > 1e-6 for i in range(3))]


def physics_proxy(obj, coll, openings=()):
    """<name>_PHYS: one convex hull per loose part of ``obj`` (world space).

    A part whose hull would fill a door opening (e.g. a U-shaped frame) is
    replaced by the boxes of its bounds outside that opening."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bm.verts.ensure_lookup_table()
    parts, seen = [], set()
    for v in bm.verts:
        if v.index in seen:
            continue
        stack, comp = [v], []
        seen.add(v.index)
        while stack:
            u = stack.pop()
            comp.append(u.co.copy())
            for e in u.link_edges:
                w = e.other_vert(u)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        parts.append(comp)
    bm.free()
    out = bmesh.new()
    hulls = []
    for comp in parts:
        mn = Vector([min(c[i] for c in comp) for i in range(3)])
        mx = Vector([max(c[i] for c in comp) for i in range(3)])
        hb = bmesh.new()
        hit = next((ob for ob in openings if overlaps((mn, mx), ob)), None)
        if hit is not None:
            for bmn, bmx in box_minus(mn, mx, *hit):
                geom = bmesh.ops.create_cube(hb, size=1.0)
                size, mid = bmx - bmn, (bmn + bmx) / 2
                for v in geom["verts"]:
                    v.co = Vector((v.co.x * size.x, v.co.y * size.y, v.co.z * size.z)) + mid
                hulls.append((bmn, bmx))
        else:
            for co in comp:
                hb.verts.new(co)
            res = bmesh.ops.convex_hull(hb, input=hb.verts[:])
            for g in res["geom_interior"] + res["geom_unused"]:
                if isinstance(g, bmesh.types.BMVert) and g.is_valid:
                    hb.verts.remove(g)
            hulls.append((mn, mx))
        tmp = bpy.data.meshes.new("_hull")
        hb.to_mesh(tmp)
        hb.free()
        out.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    bmesh.ops.triangulate(out, faces=out.faces[:])
    me = bpy.data.meshes.new(obj.name + "_PHYS")
    out.to_mesh(me)
    out.free()
    po = bpy.data.objects.new(obj.name + "_PHYS", me)
    coll.objects.link(po)
    return po, hulls


def door_openings(door_panels):
    """Clear doorway volumes (closed panel extents, through the wall) that physics must not block."""
    boxes = {}
    for p in door_panels:
        c = Vector(p["vaic_closed_location"])
        h = Vector(p.dimensions) / 2
        mn, mx = c - h, c + h
        thin = min(range(2), key=lambda i: p.dimensions[i])
        mn[thin] -= 0.5
        mx[thin] += 0.5
        boxes[p.name] = (mn, mx)
    return boxes


def overlaps(a, b, margin=0.02):
    return all(a[0][i] < b[1][i] - margin and b[0][i] + margin < a[1][i] for i in range(3))


# --------------------------------------------------------------------------
# GLB inspection (raw file, glTF Y-up)
# --------------------------------------------------------------------------

def glb_json(path):
    with open(path, "rb") as fh:
        magic, version, _length = struct.unpack("<4sII", fh.read(12))
        if magic != b"glTF":
            raise ValueError(f"{path} is not a GLB")
        clen, ctype = struct.unpack("<I4s", fh.read(8))
        return version, json.loads(fh.read(clen))


def glb_node_bounds(doc, node_name):
    node = next((n for n in doc["nodes"] if n.get("name") == node_name), None)
    if node is None or "mesh" not in node:
        return None
    t = node.get("translation", [0, 0, 0])
    if node.get("rotation", [0, 0, 0, 1]) != [0, 0, 0, 1] or node.get("scale", [1, 1, 1]) != [1, 1, 1]:
        return None
    mn, mx = [math.inf] * 3, [-math.inf] * 3
    for prim in doc["meshes"][node["mesh"]]["primitives"]:
        acc = doc["accessors"][prim["attributes"]["POSITION"]]
        for i in range(3):
            mn[i] = min(mn[i], acc["min"][i] + t[i])
            mx[i] = max(mx[i], acc["max"][i] + t[i])
    return mn, mx


# --------------------------------------------------------------------------
# Reimport verification
# --------------------------------------------------------------------------

def clean_name(name, fmt):
    base = name.split(".")[0] if fmt == "GLB" else name
    return base


def reimport(path, fmt):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if fmt == "GLB":
        bpy.ops.import_scene.gltf(filepath=str(path))
    else:
        bpy.ops.wm.collada_import(filepath=str(path))
    bpy.context.view_layer.update()
    got = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            mn, mx = world_bbox(o)
            mats = sorted({(m.name[:-9] if m.name.endswith("-material") else m.name).split(".")[0]
                           for m in o.data.materials if m})
            got[clean_name(o.name, fmt)] = {"type": "MESH", "bbox_min": mn, "bbox_max": mx,
                                            "triangles": tri_count(o), "materials": mats,
                                            "colors": {m.name.split(".")[0].removesuffix("-material"): base_color(m)
                                                       for m in o.data.materials if m},
                                            "obj": o}
        elif o.type == "EMPTY":
            got[clean_name(o.name, fmt)] = {"type": "EMPTY", "location": list(o.matrix_world.translation)}
    images = [i for i in bpy.data.images if i.size[0] > 0]
    return got, images


def compare(rec, items):
    """Reimport one exported file and compare against the pre-export snapshot."""
    path = vu.project_path(rec["path"])
    fmt = rec["format"]
    exp = rec["expected"]
    got, images = reimport(path, fmt)
    name = path.name
    exp_mesh = {k: v for k, v in exp.items() if v["type"] == "MESH"}
    got_mesh = {k: v for k, v in got.items() if v["type"] == "MESH"}
    missing = sorted(set(exp_mesh) - set(got_mesh))
    extra = sorted(set(got_mesh) - set(exp_mesh))
    worst, bad_dim, bad_tri, bad_mat, bad_col = 0.0, [], [], [], []
    for k in sorted(set(exp_mesh) & set(got_mesh)):
        e, g = exp_mesh[k], got_mesh[k]
        d = max(max(abs(a - b) for a, b in zip(e["bbox_min"], g["bbox_min"])),
                max(abs(a - b) for a, b in zip(e["bbox_max"], g["bbox_max"])))
        worst = max(worst, d)
        if d > BBOX_TOL:
            bad_dim.append(f"{k} ({d * 1000:.1f} mm)")
        if e["triangles"] != g["triangles"]:
            bad_tri.append(f"{k} ({e['triangles']}→{g['triangles']})")
        if e["materials"] != g["materials"]:
            bad_mat.append(f"{k} ({e['materials']}→{g['materials']})")
        for mname, col in e["colors"].items():
            gc = g["colors"].get(mname)
            if col == "texture":
                if gc != "texture":
                    bad_col.append(f"{mname} (texture lost)")
            elif col is not None and isinstance(gc, list):
                if max(abs(a - b) for a, b in zip(col, gc)) > 0.02:
                    bad_col.append(f"{mname} ({col}→{gc})")
    stats = {"objects_expected": len(exp_mesh), "objects_reimported": len(got_mesh),
             "max_bbox_deviation_m": round(worst, 6),
             "triangles_expected": sum(v["triangles"] for v in exp_mesh.values()),
             "triangles_reimported": sum(v["triangles"] for v in got_mesh.values()),
             "images_reimported": len(images)}
    rec["reimport"] = stats
    ok = not missing and not extra
    P(items, f"{name}: objects survive reimport", "PASS" if ok else "FAIL",
      f"{len(got_mesh)}/{len(exp_mesh)} mesh objects matched by name"
      + (f"; missing {missing[:6]}" if missing else "") + (f"; unexpected {extra[:6]}" if extra else ""))
    P(items, f"{name}: dimensions and placement", "PASS" if not bad_dim else "FAIL",
      f"Every reimported object's world bounds within {BBOX_TOL * 1000:.0f} mm of the export snapshot "
      f"(max deviation {worst * 1000:.3f} mm)" + (f"; deviations {bad_dim[:6]}" if bad_dim else ""))
    P(items, f"{name}: geometry (triangle counts)", "PASS" if not bad_tri else "FAIL",
      f"{stats['triangles_reimported']}/{stats['triangles_expected']} triangles; per-object counts identical"
      + (f"; changed {bad_tri[:6]}" if bad_tri else ""))
    status = "PASS" if not bad_mat and not bad_col else ("WARNING" if not bad_mat else "FAIL")
    P(items, f"{name}: materials", status,
      ("Material slots, names and base colors preserved" if fmt == "GLB" else
       "Material names and diffuse colors preserved (COLLADA carries Phong diffuse only; roughness/metal lost)")
      + (f"; image textures reimported: {len(images)}" if images else "")
      + (f"; slot changes {bad_mat[:4]}" if bad_mat else "") + (f"; color changes {bad_col[:4]}" if bad_col else ""))
    return got


def check_orientation(rec, items, offset, fmt):
    """Asymmetric test: RAMP-01 rises toward +Y (north) in Blender and maps to glTF -Z."""
    exp = rec["expected"].get("RAMP-01")
    if exp is None:
        return
    path = vu.project_path(rec["path"])
    if fmt == "GLB":
        version, doc = glb_json(path)
        gb = glb_node_bounds(doc, "RAMP-01")
        want = ([exp["bbox_min"][0], exp["bbox_min"][2], -exp["bbox_max"][1]],
                [exp["bbox_max"][0], exp["bbox_max"][2], -exp["bbox_min"][1]])
        dev = max(abs(a - b) for a, b in zip(gb[0] + gb[1], want[0] + want[1])) if gb else math.inf
        P(items, f"{path.name}: glTF axis convention (Y-up, -Z north)", "PASS" if dev <= BBOX_TOL else "FAIL",
          f"glTF {version}.0 container; RAMP-01 node bounds in file X {gb[0][0]:.3f}..{gb[1][0]:.3f}, "
          f"Y(up) {gb[0][1]:.3f}..{gb[1][1]:.3f}, Z {gb[0][2]:.3f}..{gb[1][2]:.3f} = Blender (x, z, -y) "
          f"after the spawn offset {tuple(round(c, 2) for c in offset)}" if gb else "RAMP-01 node bounds not found")


def check_ramp_rise(got, items, name):
    g = got.get("RAMP-01")
    if g is None:
        return
    o = g["obj"]
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    hi = max(pts, key=lambda p: (p.z, p.y))
    lo = min(pts, key=lambda p: (p.z, p.y))
    ok = hi.y > lo.y and abs((hi.z - lo.z) - 0.2) < 0.001
    P(items, f"{name}: orientation (no mirroring/rotation)", "PASS" if ok else "FAIL",
      f"Reimported RAMP-01 still rises 0.200 m toward +Y (north, toward the building): low edge Y {lo.y:.2f}, "
      f"high edge Y {hi.y:.2f}; all object bounds match, so the layout is not mirrored or rotated")


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------

def export_all(env):
    t0 = time.time()
    p2 = load_phase2()
    check_blender_version(env)
    if bpy.data.objects.get("L01_Media_Board_Screen") is None:
        raise RuntimeError("Open models/VAIC_Furnished.blend before exporting")
    blend = vu.project_path(p2["paths"]["furnished_blend"])
    blend_hash = sha256(blend)
    ecfg, ncfg = p2["export"], p2["navigation"]
    fdir = vu.project_path(p2["paths"]["framevr_pilot_dir"])
    odir = vu.project_path(p2["paths"]["opensim_pilot_dir"])
    unhide_all()
    navigation.set_doors_open(bpy.context.scene.objects, False)

    objs = [o for o in bpy.context.scene.objects]
    shell = [o for o in objs if o.type == "MESH" and o.get("vaic_layer") == "shell"]
    doors = sorted((o for o in shell if o.get("vaic_role") == "door_panel"), key=lambda o: o.name)
    shell_static = [o for o in shell if o.get("vaic_role") != "door_panel"]
    interior = [o for o in objs if o.get("vaic_layer") == "interior" and o.type in ("MESH", "EMPTY")]
    temp = bpy.data.collections.new("VAIC_Export_Temp")
    bpy.context.scene.collection.children.link(temp)

    spawn = ncfg["spawn"]
    offset = Vector((-spawn[0], -spawn[1], -ecfg["framevr_site_apron"]["z"]))
    apron = make_apron(ecfg["framevr_site_apron"], offset, bpy.data.materials["VAIC_Site_Ground"], temp)

    print("[VAIC-EXPORT] shell-only navigation for the pilot navmesh")
    grid = navigation.analyze(shell + [o for o in objs if o.get("vaic_role") == "context"], ncfg,
                              include_interior=False, doors_open=True)
    nm_shell, nm_shell_stats = navigation.build_navmesh(
        grid, "VAIC_Shell_NavMesh__nm", temp, bpy.data.materials["VAIC_NavMesh"],
        cell_factor=int(round(ncfg["navmesh_cell"] / ncfg["grid_step"])))
    nm_furn = bpy.data.objects["NAV-MESH"]
    nm_furn.name = "VAIC_Furnished_NavMesh__nm"
    bpy.context.view_layer.update()

    files, items = [], []
    framevr_sets = [
        ("VAIC_Shell_Pilot.glb", shell_static + [apron], "FrameVR pilot: refined shell + temporary site apron; "
                                                         "doors are separate files"),
        ("VAIC_Shell_Pilot__nm.glb", [nm_shell], "FrameVR custom navmesh for the shell pilot (doors open)"),
        *[(f"VAIC_Door_{d.name}.glb", [d], f"Sliding door {d.name} panel, closed position, spawn-origin frame")
          for d in doors],
        ("VAIC_Furnished_Preview.glb", shell_static + [apron] + interior,
         "Furnished preview (shell + interior + anchors) for size/budget review; doors are separate files"),
        ("VAIC_Furnished_Preview__nm.glb", [nm_furn], "Furniture-aware navmesh for the furnished preview"),
    ]
    movable = shell + interior + [apron, nm_shell, nm_furn]
    with shifted([o for o in movable if o.parent is None], offset):
        for fname, sel, purpose in framevr_sets:
            path = fdir / fname
            print(f"[VAIC-EXPORT] {path.name}")
            export_glb(path, sel)
            exp = snapshot(sel)
            radius = max(max(Vector(v["bbox_min"]).length, Vector(v["bbox_max"]).length,
                             Vector((v["bbox_min"][0], v["bbox_max"][1], v["bbox_min"][2])).length,
                             Vector((v["bbox_max"][0], v["bbox_min"][1], v["bbox_max"][2])).length)
                         for v in exp.values() if v["type"] == "MESH")
            files.append(file_record(path, "GLB", sel, exp, {"platform": "FrameVR", "purpose": purpose,
                                                             "max_radius_m": round(radius, 2)}))

    print("[VAIC-EXPORT] OpenSim COLLADA modules")
    openings = door_openings(doors)
    opensim_sets = [(f"VAIC_{m}", [o for o in shell_static if o.get("vaic_role") in roles])
                    for m, roles in OPENSIM_MODULES.items()]
    opensim_sets += [(f"VAIC_Door_{d.name}", [d]) for d in doors]
    covered = {o.name for _s, sel in opensim_sets for o in sel}
    left = sorted(o.name for o in shell if o.name not in covered)
    P(items, "OpenSim modules cover the shell", "PASS" if not left else "FAIL",
      f"All {len(shell)} shell objects assigned to one of {len(opensim_sets)} COLLADA modules "
      f"({', '.join(s.removeprefix('VAIC_') for s, _ in opensim_sets)})" + (f"; omitted {left}" if left else ""))
    physics_report = []
    for stem, sel in opensim_sets:
        path = odir / f"{stem}.dae"
        export_dae(path, sel)
        exp = snapshot(sel)
        mats = {o.name: len([m for m in o.data.materials if m]) for o in sel}
        dims = {o.name: max(o.dimensions) for o in sel}
        phys, blocked, hull_count = [], [], 0
        for o in sel:
            if o.get("vaic_role") in NO_PHYSICS_ROLES:
                continue
            po, hulls = physics_proxy(o, temp, () if o.get("vaic_role") == "door_panel" else openings.values())
            hull_count += len(hulls)
            if o.get("vaic_role") != "door_panel":
                for hb in hulls:
                    for door, ob in openings.items():
                        if overlaps(hb, ob):
                            blocked.append(f"{o.name}→{door}")
            phys.append(po)
        lo = [min(e["bbox_min"][i] for e in exp.values()) for i in range(3)]
        hi = [max(e["bbox_max"][i] for e in exp.values()) for i in range(3)]
        rec = file_record(path, "DAE", sel, exp, {
            "platform": "OpenSim", "module": stem.removeprefix("VAIC_"),
            "materials_per_object_max": max(mats.values()), "max_prim_dimension_m": round(max(dims.values()), 3),
            "rez_position_region_offset": [round((a + b) / 2, 3) for a, b in zip(lo, hi)]})
        files.append(rec)
        if phys:
            ppath = odir / f"{stem}_physics.dae"
            export_dae(ppath, phys)
            pexp = snapshot(phys)
            files.append(file_record(ppath, "DAE", phys, pexp, {
                "platform": "OpenSim", "module": stem.removeprefix("VAIC_") + " physics",
                "physics_for": path.name, "convex_hulls": hull_count}))
        physics_report.append({"module": stem, "visual_objects": len(sel), "physics_objects": len(phys),
                               "convex_hulls": hull_count, "doorways_blocked": blocked,
                               "phantom": [o.name for o in sel if o.get("vaic_role") in NO_PHYSICS_ROLES]})

    # ---------------- static checks (before reimport) ----------------
    limit_f, limit_o = ecfg["framevr_upload_limit_bytes"], ecfg["opensim_upload_limit_bytes"]
    for rec in files:
        lim = limit_f if rec["platform"] == "FrameVR" else limit_o
        P(items, f"{rec['path'].split('/')[-1]}: file size", "PASS" if rec["bytes"] < lim else "FAIL",
          f"{rec['bytes'] / 1e6:.2f} MB ({rec['objects']} objects, {rec['triangles']:,} triangles); "
          f"limit {lim / 1048576:.0f} MB")
    for rec in files:
        if rec["platform"] == "FrameVR":
            ok = rec["max_radius_m"] < ecfg["framevr_bounding_radius"]
            P(items, f"{rec['path'].split('/')[-1]}: FrameVR extent", "PASS" if ok else "FAIL",
              f"Farthest vertex {rec['max_radius_m']:.1f} m from the spawn origin "
              f"(limit {ecfg['framevr_bounding_radius']:.0f} m radius)")
    apron_top = ecfg["framevr_site_apron"]["z"] + offset.z
    P(items, "FrameVR spawn origin", "PASS" if abs(apron_top) < 1e-6 else "FAIL",
      f"Exterior spawn ({spawn[0]}, {spawn[1]}) on site grade maps to the GLB origin; apron top at "
      f"Y(up) {apron_top:.3f} in the spawn frame; building SW corner at ({offset.x:.1f}, {offset.y:.1f}) Blender XY")
    for nm in (nm_shell, nm_furn):
        mats = [m for m in nm.data.materials if m]
        plain = len(mats) == 1 and not any(n.type == "TEX_IMAGE" for n in mats[0].node_tree.nodes)
        comps = mesh_components(nm)
        ok = "__nm" in nm.name and plain and comps == 1
        area = sum(p.area for p in nm.data.polygons)
        P(items, f"{nm.name}: FrameVR navmesh requirements", "PASS" if ok else "FAIL",
          f"'__nm' in object and file name; one mesh, {len(nm.data.polygons)} triangles, {area:.0f} m² walkable, "
          f"{comps} connected component(s); single plain material ({mats[0].name if mats else None}, no textures)")
    for pr in physics_report:
        ok = not pr["doorways_blocked"]
        P(items, f"{pr['module']}: physics proxies keep doorways open", "PASS" if ok else "FAIL",
          f"{pr['physics_objects']} physics objects ({pr['convex_hulls']} convex pieces: one hull per loose part, "
          f"parts spanning a doorway split into boxes around it); "
          + ("no hull intrudes into a door opening" if ok else f"blocking hulls {pr['doorways_blocked']}")
          + (f"; phantom (no physics): {pr['phantom']}" if pr["phantom"] else ""))
    for rec in files:
        if rec["platform"] == "OpenSim" and "materials_per_object_max" in rec:
            ok = rec["materials_per_object_max"] <= ecfg["opensim_max_faces"] and \
                rec["max_prim_dimension_m"] <= ecfg["opensim_max_prim_size"]
            P(items, f"{rec['path'].split('/')[-1]}: OpenSim mesh limits", "PASS" if ok else "FAIL",
              f"Max {rec['materials_per_object_max']} materials per object (limit {ecfg['opensim_max_faces']} faces); "
              f"largest object dimension {rec['max_prim_dimension_m']:.2f} m (limit {ecfg['opensim_max_prim_size']:.0f} m)")

    # ---------------- reimport verification ----------------
    print("[VAIC-EXPORT] reimport verification")
    for rec in files:
        got = compare(rec, items)
        name = rec["path"].split("/")[-1]
        if "RAMP-01" in rec["expected"]:
            check_ramp_rise(got, items, name)
            if rec["format"] == "GLB":
                check_orientation(rec, items, offset, "GLB")
        if rec["format"] == "GLB" and "__nm" in name:
            o = next(v["obj"] for v in got.values() if v["type"] == "MESH")
            comps = mesh_components(o)
            P(items, f"{name}: navmesh survives reimport", "PASS" if len(got) == 1 and comps == 1 else "FAIL",
              f"One mesh object ({o.name}), {len(o.data.polygons)} triangles, {comps} connected component(s), "
              f"material {[m.name for m in o.data.materials]}")
        rec.pop("expected")

    manifest = {
        "project": env["project"], "phase": "Development Phase 2 - preliminary platform exports",
        "blender_version": bpy.app.version_string, "source_blend": p2["paths"]["furnished_blend"],
        "source_blend_sha256": blend_hash, "export_seconds": round(time.time() - t0, 1),
        "framevr": {"origin": f"spawn point ({spawn[0]}, {spawn[1]}, {-offset.z:.2f}) Blender world -> GLB origin",
                    "offset_applied_m": [round(c, 4) for c in offset], "axis": "glTF Y-up, right-handed; Blender +Y north -> glTF -Z",
                    "apron": ecfg["framevr_site_apron"], "navmesh_shell": nm_shell_stats},
        "opensim": {"units": "meters", "axis": "Z-up (Blender world coordinates preserved)",
                    "rez_note": "Upload each .dae as one linkset; rez its root at region_origin + "
                                "rez_position_region_offset (module bounding-box center in Blender world meters)",
                    "physics": physics_report},
        "files": files,
        "verification": items,
        "runtime_status": "NOT TESTED - files were not uploaded to FrameVR or OpenSim",
    }
    vu.write_json(p2["paths"]["export_manifest"], manifest)
    write_export_report(p2, manifest)
    counts = {s: sum(1 for i in items if i["status"] == s) for s in ("PASS", "FAIL", "WARNING")}
    print(f"[VAIC-EXPORT] {len(files)} files in {manifest['export_seconds']} s; verification {counts}")
    for i in items:
        if i["status"] != "PASS":
            print(f"[VAIC-EXPORT] {i['status']}: {i['check']} :: {i['detail']}")
    return manifest


# --------------------------------------------------------------------------
# Report
# --------------------------------------------------------------------------

LIMITATIONS = [
    ("FrameVR", "Doors are separate static GLBs in the closed position; FrameVR has no sliding-door behavior in "
                "the file. Opening/closing requires platform-side scripting or leaving the panels out (NOT TESTED)."),
    ("FrameVR", "The pilot GLB is shell-only per the brief; the furnished preview GLB is provided for size and "
                "budget review only and has not been loaded in Frame."),
    ("FrameVR", "Interaction anchors and garment placeholders export as empty glTF nodes with custom properties "
                "(extras). Frame does not consume them automatically; assets must be placed manually at those "
                "positions (see docs/interaction_anchor_manifest.json)."),
    ("FrameVR", "The navmesh is generated from a 0.1 m geometric avatar probe (0.6 m avatar, doors open) and "
                "decimated to a 0.2 m lattice; Frame's avatar collision and navmesh handling are NOT TESTED."),
    ("FrameVR", "Emissive display materials and EEVEE lighting do not transfer; Frame applies its own lighting. "
                "Glass uses glTF alpha blending, which may sort differently in Frame."),
    ("FrameVR", "The 48 x 42 m site apron replaces the 160 m presentation ground to keep the space compact."),
    ("OpenSim", "COLLADA carries Phong diffuse colors and diffuse textures only; roughness, metalness, emission "
                "and alpha settings must be re-set in-world."),
    ("OpenSim", "Physics files contain one convex hull per loose part. The uploader scales the physics model to "
                "the visual bounding box, which matches by construction. Glazing and accents are left phantom."),
    ("OpenSim", "Upload cost, land impact and the viewer's own physics decomposition are NOT TESTED."),
    ("OpenSim", "Sliding doors need an LSL script (llSetPos along the slide axis by the documented travel); "
                "none is provided."),
    ("Both", "Reimport into Blender verifies the files themselves (dimensions, orientation, geometry, material "
             "names). It does not demonstrate platform compatibility, which stays NOT TESTED."),
]


def write_export_report(p2, man):
    lines = ["# VAIC Phase 2 – Preliminary Export Report", "",
             f"Source: `{man['source_blend']}` (sha256 `{man['source_blend_sha256'][:16]}…`), "
             f"Blender {man['blender_version']}. Exports took {man['export_seconds']} s.", "",
             "Nothing was uploaded. **FrameVR and OpenSim runtime behavior, collision and navigation are NOT TESTED.** "
             "The checks below verify the exported files by reimporting them into Blender.", "",
             "## Files", "", "| File | Platform | Purpose / module | Objects | Triangles | Size |", "|---|---|---|---|---|---|"]
    for f in man["files"]:
        lines.append(f"| `{f['path']}` | {f['platform']} | {f.get('purpose', f.get('module', ''))} | {f['objects']} | "
                     f"{f['triangles']:,} | {f['bytes'] / 1e6:.2f} MB |")
    fv = man["framevr"]
    lines += ["", "## FrameVR conventions", "",
              f"- Origin: {fv['origin']}; offset applied {tuple(round(c, 3) for c in fv['offset_applied_m'])} m.",
              f"- Axes: {fv['axis']}.",
              f"- Shell navmesh: {fv['navmesh_shell']['triangles']} triangles on a "
              f"{fv['navmesh_shell']['cell_size_m']:.1f} m lattice (largest connected region only), "
              f"file `VAIC_Shell_Pilot__nm.glb`.",
              "- Upload order (when authorized): the pilot GLB as the environment, then the `__nm` GLB as the custom "
              "navmesh, then the three door GLBs at the origin (they are pre-positioned).", "",
              "## OpenSim conventions", "",
              f"- Units {man['opensim']['units']}, axes {man['opensim']['axis']}.",
              f"- {man['opensim']['rez_note']}.", "",
              "| Module | Visual objects | Physics objects | Convex hulls | Phantom | Rez offset (m) |", "|---|---|---|---|---|---|"]
    offs = {f["module"]: f.get("rez_position_region_offset") for f in man["files"] if f["platform"] == "OpenSim"}
    for pr in man["opensim"]["physics"]:
        mod = pr["module"].removeprefix("VAIC_")
        lines.append(f"| {mod} | {pr['visual_objects']} | {pr['physics_objects']} | {pr['convex_hulls']} | "
                     f"{', '.join(pr['phantom']) or '–'} | {tuple(offs.get(mod) or ())} |")
    lines += ["", "Physics recommendation: use the `_physics.dae` files (convex hulls, doorways open) as the physics "
                  "model, set glazing to phantom or a single thin box, and keep door panels as their own linksets "
                  "so a script can slide them.", "",
              "## Verification", "", "| Status | Check | Detail |", "|---|---|---|"]
    for i in man["verification"]:
        lines.append(f"| {i['status']} | {i['check']} | {i['detail']} |")
    lines += ["", "## Limitations", "", "| Platform | Limitation |", "|---|---|"]
    lines += [f"| {a} | {b} |" for a, b in LIMITATIONS]
    lines += ["", "## Platform status", "", "| Item | Status |", "|---|---|",
              "| FrameVR upload, rendering, navmesh, collision | NOT TESTED |",
              "| OpenSim upload, physics, land impact | NOT TESTED |", ""]
    path = vu.project_path(p2["paths"]["export_report"])
    path.write_text("\n".join(lines), encoding="utf-8")
