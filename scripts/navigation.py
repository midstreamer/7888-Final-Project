"""Furniture-aware navigation analysis and navmesh generation.

The site is sampled on a regular grid. Walkable surface heights come from
downward rays against floors, walkway, landing, ramps and site ground; a
height jump larger than ``max_step`` between neighboring cells is a step edge
(e.g. the 0.20 m walkway edge), so only ramps connect grade to floor level.
Clearance at a cell is the distance to the nearest obstacle (walls, doors,
frames, glazing, furniture, mannequins, signage, ...) probed at several
heights above the local floor, or to the nearest step edge, capped at
``cap``. A cell is walkable for the avatar when clearance >= avatar radius.

Route width uses a widest-path (max-bottleneck) search: the reported width is
twice the smallest clearance along the best route, i.e. the narrowest
corridor the route must pass. Route length uses Dijkstra over walkable cells.
"""
from __future__ import annotations

import heapq
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

WALKABLE_ROLES = ("floor", "site", "context")
SHELL_OBSTACLE_ROLES = ("wall_exterior", "wall_interior", "door_header", "door_panel", "door_frame",
                        "window_frame", "window_glazing", "accent")
INTERIOR_OBSTACLE_ROLES = ("furniture", "display", "media_screen", "sign", "mannequin", "pedestal",
                           "accessory", "control", "fixture")
SQRT2 = math.sqrt(2.0)


def bvh_from(objects):
    verts, polys = [], []
    for obj in objects:
        mw = obj.matrix_world
        off = len(verts)
        verts.extend(mw @ v.co for v in obj.data.vertices)
        polys.extend([off + i for i in p.vertices] for p in obj.data.polygons)
    return BVHTree.FromPolygons(verts, polys, epsilon=0.0) if polys else None


def scene_sets(objs, include_interior=True):
    meshes = [o for o in objs if o.type == "MESH"]
    walk = [o for o in meshes if o.get("vaic_role") in WALKABLE_ROLES]
    roles = SHELL_OBSTACLE_ROLES + (INTERIOR_OBSTACLE_ROLES if include_interior else ())
    obs = [o for o in meshes if o.get("vaic_role") in roles]
    return walk, obs


class NavGrid:
    def __init__(self, ncfg, cap=1.2):
        self.cfg = ncfg
        self.step = ncfg["grid_step"]
        self.x0, self.y0 = ncfg["grid_min"]
        x1, y1 = ncfg["grid_max"]
        self.nx = int(round((x1 - self.x0) / self.step)) + 1
        self.ny = int(round((y1 - self.y0) / self.step)) + 1
        self.radius = ncfg["avatar_radius"]
        self.heights = ncfg["probe_heights"]
        self.max_step = ncfg["max_step"]
        self.cap = cap
        self.n = self.nx * self.ny
        self.h = [None] * self.n
        self.clear = [-1.0] * self.n

    def xy(self, idx):
        j, i = divmod(idx, self.nx)
        return self.x0 + i * self.step, self.y0 + j * self.step

    def index(self, x, y):
        i = int(round((x - self.x0) / self.step))
        j = int(round((y - self.y0) / self.step))
        if not (0 <= i < self.nx and 0 <= j < self.ny):
            return None
        return j * self.nx + i

    def compute(self, walk_bvh, obs_bvh):
        nx, ny, s = self.nx, self.ny, self.step
        down = Vector((0, 0, -1))
        for j in range(ny):
            y = self.y0 + j * s
            for i in range(nx):
                hit = walk_bvh.ray_cast(Vector((self.x0 + i * s, y, 10.0)), down, 30.0)
                if hit[0] is not None:
                    self.h[j * nx + i] = hit[0].z
        edges = []
        for j in range(ny):
            for i in range(nx):
                a = self.h[j * nx + i]
                for di, dj in ((1, 0), (0, 1)):
                    ii, jj = i + di, j + dj
                    if ii >= nx or jj >= ny:
                        continue
                    b = self.h[jj * nx + ii]
                    if (a is None) != (b is None) or (a is not None and abs(a - b) > self.max_step):
                        edges.append((self.x0 + (i + di / 2) * s, self.y0 + (j + dj / 2) * s))
        kd = KDTree(max(1, len(edges)))
        for k, (ex, ey) in enumerate(edges):
            kd.insert((ex, ey, 0.0), k)
        kd.balance()
        self.edge_count = len(edges)
        for idx in range(self.n):
            z = self.h[idx]
            if z is None:
                continue
            x, y = self.xy(idx)
            c = self.cap
            if edges:
                _co, _i, d = kd.find((x, y, 0.0))
                c = min(c, d)
            if obs_bvh is not None:
                for hz in self.heights:
                    loc, _n, _f, d = obs_bvh.find_nearest(Vector((x, y, z + hz)), c)
                    if loc is not None and d < c:
                        c = d
            self.clear[idx] = c
        return self

    def walkable(self, idx):
        return self.clear[idx] >= self.radius - 1e-9

    def _neighbors(self, idx):
        nx = self.nx
        j, i = divmod(idx, nx)
        hz = self.h[idx]
        for di, dj, cost in ((1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                             (1, 1, SQRT2), (1, -1, SQRT2), (-1, 1, SQRT2), (-1, -1, SQRT2)):
            ii, jj = i + di, j + dj
            if not (0 <= ii < nx and 0 <= jj < self.ny):
                continue
            v = jj * nx + ii
            if not self.walkable(v) or abs(self.h[v] - hz) > self.max_step:
                continue
            if di and dj and not (self.walkable(j * nx + ii) and self.walkable(jj * nx + i)):
                continue
            yield v, cost * self.step

    def start_index(self, xy):
        idx = self.index(*xy)
        if idx is None or not self.walkable(idx):
            raise ValueError(f"navigation start {xy} is not walkable")
        return idx

    def widest(self, start):
        best = [-1.0] * self.n
        best[start] = self.clear[start]
        heap = [(-best[start], start)]
        while heap:
            nb, u = heapq.heappop(heap)
            b = -nb
            if b < best[u]:
                continue
            for v, _c in self._neighbors(u):
                w = min(b, self.clear[v])
                if w > best[v]:
                    best[v] = w
                    heapq.heappush(heap, (-w, v))
        return best

    def shortest(self, start):
        dist = {start: 0.0}
        heap = [(0.0, start)]
        while heap:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            for v, c in self._neighbors(u):
                nd = d + c
                if nd < dist.get(v, 1e18):
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
        return dist

    def cells_near(self, xy, radius):
        x, y = xy
        r = int(math.ceil(radius / self.step))
        ci = self.index(x, y)
        if ci is None:
            return []
        j0, i0 = divmod(ci, self.nx)
        out = []
        for j in range(max(0, j0 - r), min(self.ny, j0 + r + 1)):
            for i in range(max(0, i0 - r), min(self.nx, i0 + r + 1)):
                idx = j * self.nx + i
                cx, cy = self.xy(idx)
                if (cx - x) ** 2 + (cy - y) ** 2 <= radius * radius + 1e-9:
                    out.append(idx)
        return out

    def route_to(self, xy, radius, best, dist):
        """Best reachable cell near ``xy``: (width_m, length_m, cell) or None."""
        cand = [c for c in self.cells_near(xy, radius) if c in dist]
        if not cand:
            return None
        c = max(cand, key=lambda k: (round(best[k], 4), -dist[k]))
        return 2.0 * best[c], dist[c], c

    def nearest_reachable(self, xy, dist, search=2.0):
        x, y = xy
        cand = [c for c in self.cells_near(xy, search) if c in dist]
        if not cand:
            return None
        return min(math.hypot(self.xy(c)[0] - x, self.xy(c)[1] - y) for c in cand)


def set_doors_open(objs, open_=True):
    for o in objs:
        if o.get("vaic_role") == "door_panel":
            o.location = Vector(o["vaic_open_location" if open_ else "vaic_closed_location"])
    bpy.context.view_layer.update()


def analyze(objs, ncfg, include_interior=True, doors_open=True):
    objs = list(objs)
    set_doors_open(objs, doors_open)
    walk, obs = scene_sets(objs, include_interior)
    grid = NavGrid(ncfg).compute(bvh_from(walk), bvh_from(obs))
    start = grid.start_index(ncfg["spawn"])
    grid.best = grid.widest(start)
    grid.dist = grid.shortest(start)
    set_doors_open(objs, False)
    return grid


def build_navmesh(grid, name, collection, material, cell_factor=2):
    """Connected walkable surface mesh from the reachable cells (FrameVR custom navmesh)."""
    s = grid.step
    nx = grid.nx
    cells = [c for c in grid.dist if (c % nx) % cell_factor == 0 and (c // nx) % cell_factor == 0]
    half = cell_factor / 2
    corner_z = {}
    for c in cells:
        j, i = divmod(c, nx)
        for ci in (i - half, i + half):
            for cj in (j - half, j + half):
                corner_z.setdefault((ci, cj), []).append(grid.h[c])
    bm = bmesh.new()
    verts = {}
    for key, zs in corner_z.items():
        ci, cj = key
        verts[key] = bm.verts.new((grid.x0 + ci * s, grid.y0 + cj * s, sum(zs) / len(zs)))
    for c in cells:
        j, i = divmod(c, nx)
        q = [verts[(i - half, j - half)], verts[(i + half, j - half)], verts[(i + half, j + half)],
             verts[(i - half, j + half)]]
        bm.faces.new(q)
    bm.normal_update()
    bm.faces.index_update()
    # keep the largest connected component (FrameVR requires one connected navmesh)
    comp, seen = [], set()
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, group = [f], []
        seen.add(f.index)
        while stack:
            g = stack.pop()
            group.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen:
                        seen.add(h.index)
                        stack.append(h)
        comp.append(group)
    comp.sort(key=len, reverse=True)
    removed = sum(len(g) for g in comp[1:])
    if len(comp) > 1:
        bmesh.ops.delete(bm, geom=[f for g in comp[1:] for f in g], context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(1.0), use_dissolve_boundaries=False,
                             verts=list(bm.verts), edges=list(bm.edges), delimit=set())
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="BEAUTY", ngon_method="BEAUTY")
    for f in bm.faces:
        if f.normal.z < 0:
            f.normal_flip()
    mesh = bpy.data.meshes.new(f"{name}_mesh")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(material)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    stats = {"source_cells": len(cells), "cell_size_m": s * cell_factor, "islands_removed_cells": removed,
             "components_before": len(comp), "triangles": len(mesh.polygons),
             "vertices": len(mesh.vertices)}
    return obj, stats
