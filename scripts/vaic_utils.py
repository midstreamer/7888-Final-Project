"""Shared helpers for the VAIC Blender build pipeline.

Config loading, coordinate-schedule parsing, reviewed corrections and pure
geometry primitives (vertex/face lists in world coordinates). Functions that
touch Blender import ``bpy`` lazily so the parsing code also runs under a
plain Python interpreter.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import re
from dataclasses import dataclass, replace
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
AXIS_INDEX = {"X": 0, "Y": 1, "Z": 2}
AXIS_NAME = "XYZ"
SLIDE_PATTERN = re.compile(r"slide\s*([+-]?\d+(?:\.\d+)?)\s*([xyz])", re.IGNORECASE)
REQUIRED_COLUMNS = (
    "object_id", "room", "object_type",
    "center_x_m", "center_y_m", "center_z_m",
    "size_x_m", "size_y_m", "size_z_m", "notes",
)


# --------------------------------------------------------------------------
# Configuration
# --------------------------------------------------------------------------

def project_path(relative: str) -> Path:
    return PROJECT_ROOT / relative


def load_json(relative: str) -> dict:
    with open(project_path(relative), encoding="utf-8") as fh:
        return json.load(fh)


def load_environment() -> dict:
    return load_json("config/environment.json")


def write_json(relative: str, data) -> Path:
    path = project_path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=False)
        fh.write("\n")
    return path


# --------------------------------------------------------------------------
# Coordinate schedule
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ScheduleRow:
    object_id: str
    room: str
    object_type: str
    center: tuple
    size: tuple
    notes: str
    line: int
    corrected: bool = False

    @property
    def min(self) -> tuple:
        return tuple(c - s / 2.0 for c, s in zip(self.center, self.size))

    @property
    def max(self) -> tuple:
        return tuple(c + s / 2.0 for c, s in zip(self.center, self.size))

    @property
    def thin_horizontal_axis(self) -> int:
        """Index of the thinner horizontal axis (0 = X, 1 = Y)."""
        return 0 if self.size[0] < self.size[1] else 1

    def slide(self):
        """Parse 'Slide +2.2 X' style notes into (axis_index, distance)."""
        match = SLIDE_PATTERN.search(self.notes)
        if not match:
            return None
        return AXIS_INDEX[match.group(2).upper()], float(match.group(1))


def read_schedule(path: Path) -> list:
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED_COLUMNS if c not in header]
        if missing:
            raise ValueError(f"Coordinate schedule is missing columns: {missing}")
        for line_number, raw in enumerate(reader, start=2):
            record = {(k or "").strip(): (v or "").strip() for k, v in raw.items()}
            if not record.get("object_id"):
                continue
            try:
                center = tuple(float(record[f"center_{a}_m"]) for a in "xyz")
                size = tuple(float(record[f"size_{a}_m"]) for a in "xyz")
            except ValueError as exc:
                raise ValueError(f"Non-numeric coordinate on schedule line {line_number}: {exc}") from exc
            if any(s <= 0 for s in size):
                raise ValueError(f"Non-positive size on schedule line {line_number}")
            rows.append(ScheduleRow(
                object_id=record["object_id"],
                room=record["room"],
                object_type=record["object_type"].lower(),
                center=center,
                size=size,
                notes=record.get("notes", ""),
                line=line_number,
            ))
    seen = set()
    for row in rows:
        if row.object_id in seen:
            raise ValueError(f"Duplicate object_id in schedule: {row.object_id}")
        seen.add(row.object_id)
    return rows


def apply_corrections(rows: list, corrections: list):
    """Return (corrected_rows, change_records)."""
    by_id = {c["object_id"]: c for c in corrections}
    unknown = sorted(set(by_id) - {r.object_id for r in rows})
    if unknown:
        raise ValueError(f"Corrections reference unknown schedule ids: {unknown}")
    out, changes = [], []
    for row in rows:
        corr = by_id.get(row.object_id)
        if corr is None:
            out.append(row)
            continue
        center = tuple(float(v) for v in corr.get("center", row.center))
        size = tuple(float(v) for v in corr.get("size", row.size))
        for field, old, new in (("center", row.center, center), ("size", row.size, size)):
            for axis, o, n in zip("xyz", old, new):
                if abs(o - n) > 1e-9:
                    changes.append({
                        "object_id": row.object_id,
                        "change_type": corr["change_type"],
                        "field": f"{field}_{axis}_m",
                        "original_value": fmt(o),
                        "revised_value": fmt(n),
                        "source": f"CSV line {row.line}",
                        "reason": corr["reason"],
                    })
        out.append(replace(row, center=center, size=size, corrected=True))
    return out, changes


def aabb_overlap_volume(amin, amax, bmin, bmax) -> float:
    vol = 1.0
    for i in range(3):
        d = min(amax[i], bmax[i]) - max(amin[i], bmin[i])
        if d <= 0:
            return 0.0
        vol *= d
    return vol


def audit_schedule_overlaps(rows: list, roles: dict, tol: float = 1e-6) -> list:
    """Box-level overlaps between architectural schedule rows.

    Circular glazing inside its own square infill is excluded because the
    infill is a square-minus-circle mesh, not a solid box.
    """
    arch = [r for r in rows if r.object_type in roles]
    findings = []
    for i, a in enumerate(arch):
        for b in arch[i + 1:]:
            pair_roles = {roles[a.object_type], roles[b.object_type]}
            if pair_roles == {"wall_infill_circular", "window_circular"} and \
                    a.object_id.split("-")[0] == b.object_id.split("-")[0]:
                continue
            vol = aabb_overlap_volume(a.min, a.max, b.min, b.max)
            if vol > tol:
                findings.append({"a": a.object_id, "b": b.object_id, "volume_m3": round(vol, 6)})
    return findings


def fmt(value: float, digits: int = 4) -> str:
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def fmt_range(lo: float, hi: float) -> str:
    return f"{fmt(lo)}–{fmt(hi)}"


# --------------------------------------------------------------------------
# Geometry primitives (world coordinates; faces are vertex index tuples)
# --------------------------------------------------------------------------

def box_geometry(mn, mx):
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return verts, faces


def plane_to_world(along_axis: int, u: float, v: float, w: float) -> tuple:
    """Map wall-plane coordinates (u along wall, v vertical, w through wall) to XYZ."""
    p = [0.0, 0.0, 0.0]
    p[along_axis] = u
    p[1 - along_axis] = w
    p[2] = v
    return tuple(p)


def prism_geometry(polygon_uv, along_axis, w0, w1):
    """Extrude a simple (possibly concave) polygon through the wall thickness."""
    n = len(polygon_uv)
    verts = [plane_to_world(along_axis, u, v, w0) for u, v in polygon_uv]
    verts += [plane_to_world(along_axis, u, v, w1) for u, v in polygon_uv]
    faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    faces += [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)]
    return verts, faces


def ring_geometry(outer_uv, inner_uv, along_axis, w0, w1):
    """Extruded band between two loops with matching vertex counts."""
    n = len(outer_uv)
    if len(inner_uv) != n:
        raise ValueError("ring loops must have the same vertex count")
    verts = [plane_to_world(along_axis, u, v, w0) for u, v in outer_uv]
    verts += [plane_to_world(along_axis, u, v, w0) for u, v in inner_uv]
    verts += [plane_to_world(along_axis, u, v, w1) for u, v in outer_uv]
    verts += [plane_to_world(along_axis, u, v, w1) for u, v in inner_uv]
    of, inf, ob, ib = 0, n, 2 * n, 3 * n
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append((of + i, of + j, inf + j, inf + i))
        faces.append((ob + i, ib + i, ib + j, ob + j))
        faces.append((of + i, ob + i, ob + j, of + j))
        faces.append((inf + i, inf + j, ib + j, ib + i))
    return verts, faces


def rect_uv(u0, v0, u1, v1):
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def circle_uv(cu, cv, radius, segments):
    return [(cu + radius * math.cos(2 * math.pi * k / segments),
             cv + radius * math.sin(2 * math.pi * k / segments)) for k in range(segments)]


def square_uv_at_circle_angles(cu, cv, half, segments):
    """Points on a square boundary along the same rays as circle_uv.

    ``segments`` must be divisible by 8 so the square corners are included.
    """
    if segments % 8:
        raise ValueError("segments must be divisible by 8")
    pts = []
    for k in range(segments):
        a = 2 * math.pi * k / segments
        c, s = math.cos(a), math.sin(a)
        t = half / max(abs(c), abs(s))
        pu, pv = t * c, t * s
        pu = max(-half, min(half, pu))
        pv = max(-half, min(half, pv))
        pts.append((cu + pu, cv + pv))
    return pts


def merge_geometry(*parts):
    verts, faces = [], []
    for pv, pf in parts:
        offset = len(verts)
        verts.extend(pv)
        faces.extend(tuple(i + offset for i in f) for f in pf)
    return verts, faces


def bounds(verts):
    xs, ys, zs = zip(*verts)
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


# --------------------------------------------------------------------------
# Blender helpers
# --------------------------------------------------------------------------

def ensure_collection(name: str, parent=None):
    import bpy
    coll = bpy.data.collections.get(name)
    if coll is None:
        coll = bpy.data.collections.new(name)
    parent = parent if parent is not None else bpy.context.scene.collection
    if coll.name not in parent.children:
        parent.children.link(coll)
    return coll


def mesh_object(name, verts, faces, collection, recalc_normals=True, origin=None):
    """Create a mesh object whose origin sits at the bounding-box center."""
    import bpy
    import bmesh

    if origin is None:
        mn, mx = bounds(verts)
        origin = tuple((a + b) / 2.0 for a, b in zip(mn, mx))
    local = [tuple(c - o for c, o in zip(v, origin)) for v in verts]
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    mesh.from_pydata(local, [], [tuple(f) for f in faces])
    mesh.validate(clean_customdata=False)
    if recalc_normals:
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    collection.objects.link(obj)
    return obj


def geometry_fingerprint(objects) -> str:
    """SHA-256 over rounded world-space vertices of the given objects (sorted by name)."""
    digest = hashlib.sha256()
    for obj in sorted(objects, key=lambda o: o.name):
        if obj.type != "MESH":
            continue
        digest.update(obj.name.encode())
        mw = obj.matrix_world
        for v in obj.data.vertices:
            co = mw @ v.co
            digest.update(f"{co.x:.5f},{co.y:.5f},{co.z:.5f};".encode())
        for p in obj.data.polygons:
            digest.update((",".join(str(i) for i in p.vertices) + "|").encode())
    return digest.hexdigest()


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
