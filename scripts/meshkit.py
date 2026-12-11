"""Low-poly mesh assembly kit for Phase 2 interior assets.

A ``Kit`` accumulates closed solid pieces (boxes, beveled boxes, cylinders,
lofted tubes) in an asset's local frame and writes one multi-material mesh
with box-projected UVs (1 UV unit = 1 m). Local frame convention: origin at
the floor-level center of the footprint, +Z up, asset front toward local +Y.
"""
from __future__ import annotations

import math

import bmesh
import bpy


class Kit:
    def __init__(self, materials):
        self.materials = list(materials)
        self.verts = []
        self.faces = []
        self.face_mats = []
        self.face_uvs = {}

    def _mat(self, name):
        if name not in self.materials:
            self.materials.append(name)
        return self.materials.index(name)

    def _append_bm(self, bm, mat):
        mi = self._mat(mat)
        offset = len(self.verts)
        bm.verts.index_update()
        self.verts.extend(tuple(v.co) for v in bm.verts)
        for f in bm.faces:
            self.faces.append(tuple(offset + v.index for v in f.verts))
            self.face_mats.append(mi)
        bm.free()

    def box(self, mn, mx, mat, bevel=0.0, front=None, top=None, bottom=None):
        """Axis-aligned box.

        ``front`` / ``top`` give the +Y / +Z face its own material with a 0-1 UV
        (front: viewer's right = local -X; top: read from local -Y). ``bottom``
        gives the -Z face its own material.
        """
        if bevel <= 0:
            x0, y0, z0 = mn
            x1, y1, z1 = mx
            base = len(self.verts)
            self.verts += [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                           (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
            quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            for k, q in enumerate(quads):
                self.faces.append(tuple(base + i for i in q))
                face_mat = mat
                if k == 4 and front:
                    face_mat = front
                    self.face_uvs[len(self.faces) - 1] = ("front", x0, x1, z0, z1)
                elif k == 1 and top:
                    face_mat = top
                    self.face_uvs[len(self.faces) - 1] = ("top", x0, x1, y0, y1)
                elif k == 0 and bottom:
                    face_mat = bottom
                self.face_mats.append(self._mat(face_mat))
            return
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx, sy, sz = (mx[i] - mn[i] for i in range(3))
        cx, cy, cz = ((mx[i] + mn[i]) / 2 for i in range(3))
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=1, affect="EDGES",
                        profile=0.5, clamp_overlap=True)
        self._append_bm(bm, mat)

    def cylinder(self, cx, cy, z0, z1, radius, mat, segments=16, radius_top=None):
        bm = bmesh.new()
        r2 = radius if radius_top is None else radius_top
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                              radius1=radius, radius2=r2, depth=z1 - z0)
        bmesh.ops.translate(bm, vec=(cx, cy, (z0 + z1) / 2), verts=bm.verts)
        self._append_bm(bm, mat)

    def stacked_cylinder(self, cx, cy, bands, segments=24):
        """Closed cylinder made of stacked bands [(z0, z1, radius, material), ...] sharing rings."""
        rings = []
        for k, (z0, z1, r, _m) in enumerate(bands):
            if k == 0:
                rings.append((z0, r))
            rings.append((z1, r))
        base = len(self.verts)
        for z, r in rings:
            for s in range(segments):
                a = 2 * math.pi * s / segments
                self.verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        for k, (_z0, _z1, _r, m) in enumerate(bands):
            mi = self._mat(m)
            for s in range(segments):
                t = (s + 1) % segments
                a0, a1 = base + k * segments + s, base + k * segments + t
                self.faces.append((a0, a1, a1 + segments, a0 + segments))
                self.face_mats.append(mi)
        self.faces.append(tuple(base + s for s in reversed(range(segments))))
        self.face_mats.append(self._mat(bands[0][3]))
        top = base + (len(rings) - 1) * segments
        self.faces.append(tuple(top + s for s in range(segments)))
        self.face_mats.append(self._mat(bands[-1][3]))

    def loft(self, rings, mat, segments=12):
        """Closed tube through rings [(cx, cy, z, rx, ry), ...] ordered bottom to top."""
        base = len(self.verts)
        for cx, cy, z, rx, ry in rings:
            for s in range(segments):
                a = 2 * math.pi * s / segments
                self.verts.append((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
        mi = self._mat(mat)
        for k in range(len(rings) - 1):
            for s in range(segments):
                t = (s + 1) % segments
                a0, a1 = base + k * segments + s, base + k * segments + t
                self.faces.append((a0, a1, a1 + segments, a0 + segments))
                self.face_mats.append(mi)
        self.faces.append(tuple(base + s for s in reversed(range(segments))))
        self.face_mats.append(mi)
        top = base + (len(rings) - 1) * segments
        self.faces.append(tuple(top + s for s in range(segments)))
        self.face_mats.append(mi)

    def loft_path(self, rings, mat, segments=10):
        """Closed tube through rings [((x, y, z), radius), ...] oriented along the path."""
        from mathutils import Vector
        pts = [Vector(p) for p, _r in rings]
        base = len(self.verts)
        for k, (p, r) in enumerate(rings):
            d = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)]).normalized()
            ref = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 1, 0))
            u = d.cross(ref).normalized()
            v = d.cross(u).normalized()
            for s in range(segments):
                a = 2 * math.pi * s / segments
                q = pts[k] + (u * math.cos(a) + v * math.sin(a)) * r
                self.verts.append(tuple(q))
        mi = self._mat(mat)
        n = len(rings)
        for k in range(n - 1):
            for s in range(segments):
                t = (s + 1) % segments
                a0, a1 = base + k * segments + s, base + k * segments + t
                self.faces.append((a0, a1, a1 + segments, a0 + segments))
                self.face_mats.append(mi)
        self.faces.append(tuple(base + s for s in reversed(range(segments))))
        self.face_mats.append(mi)
        top = base + (n - 1) * segments
        self.faces.append(tuple(top + s for s in range(segments)))
        self.face_mats.append(mi)

    def ellipsoid(self, cx, cy, cz, rx, ry, rz, mat, segments=12, rings=8):
        loops = []
        for k in range(1, rings):
            phi = math.pi * k / rings
            loops.append((cx, cy, cz - rz * math.cos(phi), rx * math.sin(phi), ry * math.sin(phi)))
        base = len(self.verts)
        self.verts.append((cx, cy, cz - rz))
        for lx, ly, lz, rrx, rry in loops:
            for s in range(segments):
                a = 2 * math.pi * s / segments
                self.verts.append((lx + rrx * math.cos(a), ly + rry * math.sin(a), lz))
        self.verts.append((cx, cy, cz + rz))
        mi = self._mat(mat)
        bottom, top = base, base + 1 + len(loops) * segments
        for s in range(segments):
            t = (s + 1) % segments
            self.faces.append((bottom, base + 1 + t, base + 1 + s))
            self.face_mats.append(mi)
        for k in range(len(loops) - 1):
            r0 = base + 1 + k * segments
            for s in range(segments):
                t = (s + 1) % segments
                self.faces.append((r0 + s, r0 + t, r0 + segments + t, r0 + segments + s))
                self.face_mats.append(mi)
        last = base + 1 + (len(loops) - 1) * segments
        for s in range(segments):
            t = (s + 1) % segments
            self.faces.append((last + s, last + t, top))
            self.face_mats.append(mi)

    def triangle_count(self):
        return sum(len(f) - 2 for f in self.faces)

    def to_mesh(self, name, mats: dict):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.validate(clean_customdata=False)
        used = sorted(set(self.face_mats))
        remap = {old: new for new, old in enumerate(used)}
        for old in used:
            mesh.materials.append(mats[self.materials[old]])
        for poly, mi in zip(mesh.polygons, self.face_mats):
            poly.material_index = remap[mi]
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        uv = mesh.uv_layers.new(name="UVMap")
        for poly in mesh.polygons:
            explicit = self.face_uvs.get(poly.index)
            n = poly.normal
            ax = max(range(3), key=lambda i: abs(n[i]))
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                if explicit is not None:
                    kind, a0, a1, b0, b1 = explicit
                    if kind == "front":
                        uv.data[li].uv = ((a1 - co.x) / (a1 - a0), (co.z - b0) / (b1 - b0))
                    else:
                        uv.data[li].uv = ((co.x - a0) / (a1 - a0), (co.y - b0) / (b1 - b0))
                    continue
                if ax == 0:
                    uv.data[li].uv = (co.y, co.z)
                elif ax == 1:
                    uv.data[li].uv = (co.x, co.z)
                else:
                    uv.data[li].uv = (co.x, co.y)
        mesh.update()
        return mesh
