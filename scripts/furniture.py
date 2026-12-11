"""Interior registry and procedural furniture for VAIC Phase 2.

``Interior`` owns the Phase 2 collections, a mesh cache (identical furniture
shares one mesh datablock, i.e. linked duplicates) and object registration
(``vaic_*`` custom properties). Furniture generators build low-poly assets in a
local frame: origin at the floor-level footprint center, +Z up, the asset's
working/viewing front toward local +Y. Wall-mounted displays use their
geometric center as origin. Every generator fills its scheduled bounding box
exactly so placement can be validated against the CSV.
"""
from __future__ import annotations

import math

import bpy

import signage
import vaic_utils as vu
from meshkit import Kit

WOOD = "VAIC_Wood_Natural"
CHAR = "VAIC_Metal_Charcoal"
UPH = "VAIC_Upholstery_Gray"
GOLD = "VAIC_Gold_Accent"
WHITE = "VAIC_Wall_WarmWhite"
FOLIAGE = "VAIC_Plant_Foliage"
PLANTER = "VAIC_Planter_Charcoal"
BOOK_A = "VAIC_Book_Muted"
BOOK_B = "VAIC_Book_Slate"

WALL_MOUNTED = {"wall display", "poster"}


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------

class Interior:
    def __init__(self, env, p2, mats, textures, rows_by_id, presentation_coll):
        self.env, self.p2 = env, p2
        self.mats = mats
        self.textures = textures
        self.rows = rows_by_id
        self.objects = {}
        self.mesh_cache = {}
        self._colls = {}
        self.presentation = presentation_coll
        self.root = vu.ensure_collection(p2["collections"]["interior_root"])

    def collection(self, key):
        if key not in self._colls:
            name = self.p2["collections"][key]
            parent = self.presentation if key == "render_lights" else (
                None if key == "navigation" else self.root)
            self._colls[key] = vu.ensure_collection(name, parent)
        return self._colls[key]

    def all_mats(self):
        return self.mats

    def mesh(self, key, factory):
        """Return a cached mesh; ``factory`` returns a Kit (or a ready mesh)."""
        if key not in self.mesh_cache:
            built = factory()
            mesh = built.to_mesh(f"VAIC_{key}_mesh", self.mats) if isinstance(built, Kit) else built
            self.mesh_cache[key] = mesh
        return self.mesh_cache[key]

    def display_mat(self, content_key):
        mat = signage.display_material(content_key, self.textures)
        self.mats[mat.name] = mat
        return mat.name

    def place(self, name, mesh, coll_key, location, facing, role, room, source, label="",
              csv_id=None, station=None, component=None, row=None, **extra):
        obj = bpy.data.objects.new(name, mesh)
        obj.location = location
        obj.rotation_euler = (0.0, 0.0, math.radians(signage.YAW_DEG[facing]))
        self.collection(coll_key).objects.link(obj)
        obj["vaic_id"] = name
        obj["vaic_role"] = role
        obj["vaic_room"] = room
        obj["vaic_source"] = source
        obj["vaic_layer"] = "interior"
        obj["vaic_facing"] = facing
        if label:
            obj["vaic_label"] = label
        if csv_id:
            obj["vaic_csv_id"] = csv_id
        if station:
            obj["vaic_station"] = station
        if component:
            obj["vaic_component"] = component
        if row is not None:
            obj["vaic_schedule_line"] = row.line
            obj["vaic_schedule_type"] = row.object_type
            obj["vaic_schedule_center"] = list(row.center)
            obj["vaic_schedule_size"] = list(row.size)
            obj["vaic_corrected"] = row.corrected
        for k, v in extra.items():
            obj[f"vaic_{k}"] = v
        self.objects[name] = obj
        return obj

    # -- schedule helpers ---------------------------------------------------
    def facing(self, row):
        f = self.p2["facings"]
        return f["by_id"].get(row.object_id) or f["default_by_type"].get(row.object_type, "N")

    @staticmethod
    def local_dims(row, facing):
        sx, sy, sz = row.size
        return (sx, sy, sz) if facing in ("N", "S") else (sy, sx, sz)

    def station_of(self, row):
        return self.p2["station_members"].get(row.object_id)

    def component_of(self, row):
        return self.p2["component_by_id"].get(row.object_id) or self.p2["furniture_types"].get(row.object_type)


# --------------------------------------------------------------------------
# Generators (local frame, dims w x d x h)
# --------------------------------------------------------------------------

def student_desk(w, d, h):
    k = Kit([WOOD, CHAR])
    t, leg, ins = 0.03, 0.04, 0.03
    k.box((-w / 2, -d / 2, h - t), (w / 2, d / 2, h), WOOD, bevel=0.006)
    for x in (-w / 2 + ins, w / 2 - ins - leg):
        for y in (-d / 2 + ins, d / 2 - ins - leg):
            k.box((x, y, 0.0), (x + leg, y + leg, h - t), CHAR)
    for y in (-d / 2 + ins, d / 2 - ins - 0.02):
        k.box((-w / 2 + ins + leg, y, h - t - 0.07), (w / 2 - ins - leg, y + 0.02, h - t), CHAR)
    k.box((-w / 2 + ins + leg, d / 2 - ins - 0.015, 0.32), (w / 2 - ins - leg, d / 2 - ins - 0.003, h - t - 0.07), CHAR)
    return k


def chair(w, d, h, arms=False):
    k = Kit([UPH, CHAR])
    lw, seat = 0.03, 0.46
    for x in (-w / 2, w / 2 - lw):
        k.box((x, d / 2 - lw, 0.0), (x + lw, d / 2, seat - 0.06), CHAR)
        k.box((x, -d / 2, 0.0), (x + lw, -d / 2 + lw, h - 0.03), CHAR)
        k.box((x, -d / 2 + lw, seat - 0.09), (x + lw, d / 2 - lw, seat - 0.06), CHAR)
    k.box((-w / 2 + lw, -d / 2 + lw, seat - 0.075), (w / 2 - lw, d / 2 - lw, seat - 0.055), CHAR)
    k.box((-w / 2 + 0.012, -d / 2 + lw + 0.005, seat - 0.055), (w / 2 - 0.012, d / 2 - 0.004, seat + 0.02), UPH, bevel=0.012)
    k.box((-w / 2 + lw + 0.004, -d / 2 + 0.004, 0.6), (w / 2 - lw - 0.004, -d / 2 + 0.045, h - 0.04), UPH, bevel=0.01)
    k.box((-w / 2, -d / 2, h - 0.03), (w / 2, -d / 2 + lw, h), CHAR)
    if arms:
        for x in (-w / 2, w / 2 - 0.035):
            k.box((x, -d / 2 + lw, 0.64), (x + 0.035, d / 2 - 0.09, 0.67), CHAR)
            k.box((x + 0.005, d / 2 - 0.15, seat + 0.02), (x + 0.03, d / 2 - 0.12, 0.64), CHAR)
    return k


def instructor_desk(w, d, h):
    k = Kit([WOOD, CHAR, GOLD])
    t = 0.04
    k.box((-w / 2, -d / 2, h - t), (w / 2, d / 2, h), WOOD, bevel=0.008)
    for x in (-w / 2, w / 2 - 0.04):
        k.box((x, -d / 2 + 0.02, 0.0), (x + 0.04, d / 2 - 0.02, h - t), CHAR)
    k.box((-w / 2 + 0.04, d / 2 - 0.06, 0.25), (w / 2 - 0.04, d / 2 - 0.04, h - t), CHAR)
    k.box((w / 2 - 0.5, -d / 2 + 0.05, 0.02), (w / 2 - 0.04, d / 2 - 0.06, h - t), CHAR)
    for z in (0.25, 0.5):
        k.box((w / 2 - 0.35, -d / 2 + 0.045, z), (w / 2 - 0.19, -d / 2 + 0.05, z + 0.02), GOLD)
    return k


def podium(w, d, h):
    k = Kit([WOOD, CHAR, GOLD])
    k.box((-w / 2 + 0.04, -d / 2 + 0.04, 0.0), (w / 2 - 0.04, d / 2 - 0.05, 0.05), CHAR)
    k.box((-w / 2 + 0.02, -d / 2 + 0.02, 0.05), (w / 2 - 0.02, d / 2 - 0.01, h - 0.05), CHAR, bevel=0.01)
    k.box((-w / 2, -d / 2, h - 0.05), (w / 2, d / 2, h), WOOD, bevel=0.008)
    k.box((-w / 2 + 0.08, d / 2 - 0.01, h - 0.32), (w / 2 - 0.08, d / 2, h - 0.27), GOLD)
    return k


def bookshelf(w, d, h):
    k = Kit([CHAR, WOOD, BOOK_A, BOOK_B])
    s = 0.025
    for x in (-w / 2, w / 2 - s):
        k.box((x, -d / 2, 0.0), (x + s, d / 2, h), CHAR)
    k.box((-w / 2 + s, -d / 2, h - s), (w / 2 - s, d / 2, h), CHAR)
    k.box((-w / 2 + s, -d / 2, 0.0), (w / 2 - s, d / 2 - 0.02, 0.08), CHAR)
    k.box((-w / 2 + s, -d / 2, 0.08), (w / 2 - s, -d / 2 + 0.015, h - s), CHAR)
    n = 4
    pitch = (h - s - 0.08) / n
    widths = [0.032, 0.046, 0.036, 0.052, 0.04, 0.03, 0.044]
    heights = [0.74, 0.86, 0.78, 0.92, 0.7, 0.82, 0.88]
    idx = 0
    for c in range(n):
        base = 0.08 + c * pitch
        if c:
            k.box((-w / 2 + s, -d / 2 + 0.015, base - 0.02), (w / 2 - s, d / 2 - 0.01, base), WOOD)
        x = -w / 2 + s + 0.03 + 0.06 * (c % 2)
        limit = w / 2 - s - 0.03 - (0.35 if c % 2 else 0.2)
        while x + 0.05 < limit:
            bw = widths[idx % len(widths)]
            bh = min(0.32, (pitch - 0.05) * heights[idx % len(heights)])
            k.box((x, -d / 2 + 0.02, base), (x + bw, -d / 2 + 0.02 + 0.6 * d, base + bh),
                  BOOK_A if idx % 3 else BOOK_B)
            x += bw + 0.004
            idx += 1
            if idx % 9 == 0:
                x += 0.12
    return k


def plant(w, d, h):
    k = Kit([PLANTER, FOLIAGE])
    k.cylinder(0.0, 0.0, 0.0, 0.38, 0.17, PLANTER, segments=16, radius_top=0.19)
    k.cylinder(0.0, 0.0, 0.38, 0.48, 0.02, FOLIAGE, segments=6)
    k.ellipsoid(0.0, 0.0, 0.79, w / 2, d / 2, h - 0.79, FOLIAGE, segments=12, rings=8)
    k.ellipsoid(0.07, -0.06, 0.6, 0.15, 0.14, 0.13, FOLIAGE, segments=8, rings=6)
    k.ellipsoid(-0.08, 0.07, 0.64, 0.14, 0.15, 0.12, FOLIAGE, segments=8, rings=6)
    return k


def workstation(w, d, h):
    k = Kit([WOOD, CHAR, GOLD])
    t = 0.04
    k.box((-w / 2, -d / 2, h - t), (w / 2, d / 2, h), WOOD, bevel=0.008)
    k.box((-w / 2 + 0.03, -d / 2 + 0.08, 0.1), (w / 2 - 0.03, d / 2 - 0.03, h - t), CHAR)
    k.box((-w / 2 + 0.06, -d / 2 + 0.12, 0.0), (w / 2 - 0.06, d / 2 - 0.06, 0.1), CHAR)
    k.box((-w / 2 + 0.03, -d / 2 + 0.075, h - t - 0.05), (w / 2 - 0.03, -d / 2 + 0.08, h - t - 0.03), GOLD)
    return k


def collaboration_table(w, d, h):
    k = Kit([WOOD, CHAR])
    t = 0.045
    k.box((-w / 2, -d / 2, h - t), (w / 2, d / 2, h), WOOD, bevel=0.01)
    for x in (-w / 2 + 0.4, w / 2 - 0.4):
        k.box((x - 0.04, -d / 2 + 0.25, 0.04), (x + 0.04, d / 2 - 0.25, h - t), CHAR)
        k.box((x - 0.05, -d / 2 + 0.15, 0.0), (x + 0.05, d / 2 - 0.15, 0.04), CHAR)
    k.box((-w / 2 + 0.44, -0.04, h - t - 0.08), (w / 2 - 0.44, 0.04, h - t), CHAR)
    return k


def cabinet(w, d, h):
    k = Kit([CHAR, WOOD, GOLD])
    k.box((-w / 2 + 0.03, -d / 2 + 0.03, 0.0), (w / 2 - 0.03, d / 2 - 0.06, 0.06), CHAR)
    k.box((-w / 2, -d / 2, 0.06), (w / 2, d / 2 - 0.03, h), CHAR)
    gap = 0.006
    for x0, x1 in ((-w / 2 + 0.01, -gap), (gap, w / 2 - 0.01)):
        k.box((x0, d / 2 - 0.03, 0.07), (x1, d / 2 - 0.01, h - 0.01), WOOD)
    zc = 0.06 + (h - 0.06) * 0.55
    for x0 in (-0.035, 0.02):
        k.box((x0, d / 2 - 0.01, zc - 0.15), (x0 + 0.015, d / 2, zc + 0.15), GOLD)
    return k


def wall_panel(w, d, h, content_mat, frame_mat=CHAR, border=0.04, base_mat=CHAR):
    """Framed wall display/poster centered on its origin; front (+Y) carries the content."""
    k = Kit([base_mat, frame_mat])
    lip = min(0.01, d * 0.25)
    k.box((-w / 2, -d / 2, -h / 2), (w / 2, d / 2 - lip, h / 2), base_mat, front=content_mat)
    y0, y1 = d / 2 - lip, d / 2
    k.box((-w / 2, y0, h / 2 - border), (w / 2, y1, h / 2), frame_mat)
    k.box((-w / 2, y0, -h / 2), (w / 2, y1, -h / 2 + border), frame_mat)
    k.box((-w / 2, y0, -h / 2 + border), (-w / 2 + border, y1, h / 2 - border), frame_mat)
    k.box((w / 2 - border, y0, -h / 2 + border), (w / 2, y1, h / 2 - border), frame_mat)
    return k


GENERATORS = {
    "student desk": student_desk,
    "chair": chair,
    "instructor desk": instructor_desk,
    "podium": podium,
    "bookshelf": bookshelf,
    "plant": plant,
    "workstation": workstation,
    "collaboration table": collaboration_table,
    "cabinet": cabinet,
}


def _r(v):
    return round(v, 4)


def place_row(interior: Interior, row, coll_key, label=None):
    """Place one scheduled furniture row using its generator; returns the object."""
    import mannequins

    if row.object_type == "mannequin":
        return mannequins.place(interior, row)
    facing = interior.facing(row)
    w, d, h = interior.local_dims(row, facing)
    station = interior.station_of(row)
    component = interior.component_of(row)
    source = "CSV (Phase 2 corrected)" if row.corrected else "CSV"
    cx, cy, cz = row.center
    label = label or row.object_type
    if row.object_type in WALL_MOUNTED:
        content = interior.p2["display_content"][row.object_id]
        disp = interior.display_mat(content)
        if row.object_type == "poster":
            kit = wall_panel(w, d, h, disp, frame_mat=GOLD, border=0.03)
        elif content == "whiteboard":
            kit = wall_panel(w, d, h, disp, frame_mat="VAIC_Metal_Charcoal", border=0.035, base_mat=WHITE)
        else:
            kit = wall_panel(w, d, h, disp)
        mesh = interior.mesh(f"Display_{row.object_id}", lambda: kit)
        return interior.place(row.object_id, mesh, coll_key, (cx, cy, cz), facing, "display", row.room, source,
                              label=f"{label} ({content})", csv_id=row.object_id, station=station,
                              component=component or "wall_display", row=row, display_content=content,
                              mount="wall", origin="center")
    variant = interior.p2.get("variants", {}).get(row.object_id)
    gen = GENERATORS[row.object_type]
    key = f"{row.object_type.title().replace(' ', '')}_{_r(w)}x{_r(d)}x{_r(h)}" + (f"_{variant}" if variant else "")
    if variant == "task_chair":
        mesh = interior.mesh(key, lambda: chair(w, d, h, arms=True))
    else:
        mesh = interior.mesh(key, lambda: gen(w, d, h))
    return interior.place(row.object_id, mesh, coll_key, (cx, cy, cz - row.size[2] / 2), facing, "furniture",
                          row.room, source, label=label, csv_id=row.object_id, station=station,
                          component=component, row=row, mount="floor", origin="floor_center")
