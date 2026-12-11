"""Procedural architectural shell for the Virtual Apparel Innovation Center.

Every scheduled architectural row becomes one Blender object named with its
architectural identifier. Openings are genuine gaps between scheduled wall
segments; circular openings are cut into square infill meshes; sliding door
panels travel into concealed pocket cavities cut into their host walls.
"""
from __future__ import annotations

import bmesh
import bpy

import vaic_utils as vu

EXTERIOR_TOL = 1e-6


DEFAULT_OPTIONS = {"ceiling_mode": "planes", "ramps": []}


class ShellBuilder:
    def __init__(self, env: dict, rows: list, change_log: list, options: dict | None = None):
        self.env = env
        self.options = {**DEFAULT_OPTIONS, **(options or {})}
        self.b = env["building"]
        self.o = env["openings"]
        self.rows = rows
        self.roles = env["schedule_type_roles"]
        self.changes = change_log
        self.objects = {}
        self.boxes = {}
        self.doors = []
        self.windows = []
        self.deferred = []
        self.root = vu.ensure_collection("VAIC_Shell")
        self._collections = {}

    # ------------------------------------------------------------------ utils
    def collection(self, key: str):
        if key not in self._collections:
            name = self.env["collections"][key]
            parent = None if key in ("context", "presentation") else self.root
            self._collections[key] = vu.ensure_collection(name, parent)
        return self._collections[key]

    def register(self, obj, object_id, role, room, source, label="", row=None, **extra):
        obj["vaic_id"] = object_id
        obj["vaic_role"] = role
        obj["vaic_room"] = room
        obj["vaic_source"] = source
        if label:
            obj["vaic_label"] = label
        if row is not None:
            obj["vaic_schedule_line"] = row.line
            obj["vaic_schedule_type"] = row.object_type
            obj["vaic_schedule_center"] = list(row.center)
            obj["vaic_schedule_size"] = list(row.size)
            obj["vaic_corrected"] = row.corrected
        for key, value in extra.items():
            obj[f"vaic_{key}"] = value
        self.objects[object_id] = obj
        return obj

    def add_change(self, object_id, change_type, field, original, revised, source, reason, phase="1"):
        self.changes.append({
            "object_id": object_id, "change_type": change_type, "field": field,
            "original_value": original, "revised_value": revised,
            "source": source, "reason": reason, "phase": phase,
        })

    def touches_exterior(self, mn, mx) -> bool:
        L, D = self.b["length_x"], self.b["depth_y"]
        return (mn[0] <= EXTERIOR_TOL or mx[0] >= L - EXTERIOR_TOL or
                mn[1] <= EXTERIOR_TOL or mx[1] >= D - EXTERIOR_TOL)

    # ------------------------------------------------------------------ build
    def build(self) -> dict:
        handlers = {
            "floor": self.build_box,
            "roof": self.build_box,
            "wall": self.build_box,
            "door_header": self.build_box,
            "wall_infill_circular": self.build_circular_infill,
            "door_panel": self.build_door_panel,
            "window_rect": self.build_rect_window,
            "window_circular": self.build_circular_window,
        }
        for row in self.rows:
            role = self.roles.get(row.object_type)
            if role is None:
                self.deferred.append(row)
                continue
            handlers[role](row, role)
        self.build_pockets()
        self.build_door_frames()
        self.build_ceilings()
        self.build_site()
        self.build_ramps()
        self.build_accents()
        self.build_context()
        return self.objects

    # ---------------------------------------------------------- scheduled rows
    def build_box(self, row, role):
        mn, mx = row.min, row.max
        if role == "wall":
            role = "wall_exterior" if self.touches_exterior(mn, mx) else "wall_interior"
        verts, faces = vu.box_geometry(mn, mx)
        obj = vu.mesh_object(row.object_id, verts, faces, self.collection(role))
        self.boxes[row.object_id] = (mn, mx, role)
        source = "CSV (corrected)" if row.corrected else "CSV"
        return self.register(obj, row.object_id, role, row.room, source, row.object_type, row)

    def build_circular_infill(self, row, role):
        along = 1 - row.thin_horizontal_axis
        thin = row.thin_horizontal_axis
        cu, cv, wc = row.center[along], row.center[2], row.center[thin]
        half = row.size[along] / 2.0
        if abs(row.size[along] - row.size[2]) > 1e-9:
            raise ValueError(f"{row.object_id}: circular infill must be square in elevation")
        n = self.o["circle_segments"]
        square = vu.square_uv_at_circle_angles(cu, cv, half, n)
        circle = vu.circle_uv(cu, cv, half, n)
        t = row.size[thin]
        # The circle is tangent to the square at 0/90/180/270 degrees, so the
        # infill is four separate curved corner pieces rather than one ring.
        q = n // 4
        pieces = []
        for k in range(4):
            idx = [(k * q + i) % n for i in range(q + 1)]
            outline = [square[i] for i in idx] + [circle[i] for i in reversed(idx[1:-1])]
            pieces.append(vu.prism_geometry(outline, along, wc - t / 2, wc + t / 2))
        verts, faces = vu.merge_geometry(*pieces)
        role = "wall_exterior" if self.touches_exterior(row.min, row.max) else "wall_interior"
        obj = vu.mesh_object(row.object_id, verts, faces, self.collection(role))
        self.boxes[row.object_id] = (row.min, row.max, role)
        return self.register(obj, row.object_id, role, row.room, "CSV", row.object_type, row,
                             shape="square_minus_circle", circle_diameter=row.size[along])

    def build_door_panel(self, row, role):
        slide = row.slide()
        if slide is None:
            raise ValueError(f"{row.object_id}: sliding door panel without 'Slide' note")
        axis, distance = slide
        thin = row.thin_horizontal_axis
        along = 1 - thin
        if axis != along:
            raise ValueError(f"{row.object_id}: slide axis must run along the wall")
        verts, faces = vu.box_geometry(row.min, row.max)
        obj = vu.mesh_object(row.object_id, verts, faces, self.collection("door_panel"))
        self._inset_panel_faces(obj, thin, self.o["door_panel_stile_width"])
        closed = list(row.center)
        opened = list(row.center)
        opened[axis] += distance
        label = self.o["door_labels"].get(row.object_id, "Sliding door")
        self.register(obj, row.object_id, "door_panel", row.room, "CSV", label, row,
                      interactive=True, door_type="sliding_pocket",
                      slide_axis=vu.AXIS_NAME[axis], slide_distance=distance,
                      closed_location=closed, open_location=opened, state="closed")
        self.doors.append({"row": row, "obj": obj, "along": along, "thin": thin,
                           "axis": axis, "distance": distance, "label": label})
        return obj

    @staticmethod
    def _inset_panel_faces(obj, thin_axis, stile):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.normal_update()
        big = [f for f in bm.faces if abs(f.normal[thin_axis]) > 0.99]
        bmesh.ops.inset_individual(bm, faces=big, thickness=stile, depth=0.0, use_even_offset=True)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

    def _window_common(self, row):
        thin = row.thin_horizontal_axis
        along = 1 - thin
        wall_t = self.b["wall_thickness"]
        wc = row.center[thin]
        return dict(thin=thin, along=along, wc=wc, cu=row.center[along], cv=row.center[2],
                    width=row.size[along], height=row.size[2], glass_t=row.size[thin],
                    frame_w=self.o["window_frame_width"], frame_d=self.o["window_frame_depth"],
                    wall_t=wall_t)

    def build_rect_window(self, row, role):
        w = self._window_common(row)
        a, cu, cv = w["along"], w["cu"], w["cv"]
        u0, u1 = cu - w["width"] / 2, cu + w["width"] / 2
        v0, v1 = cv - w["height"] / 2, cv + w["height"] / 2
        fw, fd, mw = w["frame_w"], w["frame_d"], self.o["window_mullion_width"]
        f0, f1 = w["wc"] - fd / 2, w["wc"] + fd / 2
        ring = vu.ring_geometry(vu.rect_uv(u0, v0, u1, v1),
                                vu.rect_uv(u0 + fw, v0 + fw, u1 - fw, v1 - fw), a, f0, f1)
        mullion = vu.prism_geometry(vu.rect_uv(cu - mw / 2, v0 + fw, cu + mw / 2, v1 - fw), a, f0, f1)
        fverts, ffaces = vu.merge_geometry(ring, mullion)
        frame = vu.mesh_object(f"{row.object_id}-FRAME", fverts, ffaces, self.collection("window_frame"))
        self.register(frame, f"{row.object_id}-FRAME", "window_frame", row.room, "Derived from CSV opening",
                      "Black metal window frame with center mullion", window=row.object_id)

        g0, g1 = w["wc"] - w["glass_t"] / 2, w["wc"] + w["glass_t"] / 2
        left = vu.prism_geometry(vu.rect_uv(u0 + fw, v0 + fw, cu - mw / 2, v1 - fw), a, g0, g1)
        right = vu.prism_geometry(vu.rect_uv(cu + mw / 2, v0 + fw, u1 - fw, v1 - fw), a, g0, g1)
        gverts, gfaces = vu.merge_geometry(left, right)
        glass = vu.mesh_object(row.object_id, gverts, gfaces, self.collection("window_glazing"))
        self.register(glass, row.object_id, "window_glazing", row.room, "CSV (opening) + derived panes",
                      row.object_type, row, window_shape="rectangular",
                      opening_size=[w["width"], w["height"]], opening_center=[cu, cv],
                      opening_axis=vu.AXIS_NAME[a], wall_line=w["wc"])
        pane_w = (w["width"] - 2 * fw - mw) / 2
        pane_h = w["height"] - 2 * fw
        self.add_change(row.object_id, "DERIVED_GLAZING_PANES", "glazing_pane_size",
                        f"{vu.fmt(w['width'])} x {vu.fmt(w['height'])} (single pane)",
                        f"2 panes {vu.fmt(pane_w)} x {vu.fmt(pane_h)} x {vu.fmt(w['glass_t'])}",
                        f"CSV line {row.line}",
                        "Opening size retained; panes inset inside the 0.06 m frame and split by a 0.05 m mullion (A02 elevation).")
        self.windows.append({"id": row.object_id, "shape": "rectangular", "row": row, **w})

    def build_circular_window(self, row, role):
        w = self._window_common(row)
        if abs(w["width"] - w["height"]) > 1e-9:
            raise ValueError(f"{row.object_id}: circular glazing must have equal width and height")
        a, cu, cv = w["along"], w["cu"], w["cv"]
        r = w["width"] / 2
        n = self.o["circle_segments"]
        fw, fd = w["frame_w"], w["frame_d"]
        ring = vu.ring_geometry(vu.circle_uv(cu, cv, r, n), vu.circle_uv(cu, cv, r - fw, n),
                                a, w["wc"] - fd / 2, w["wc"] + fd / 2)
        frame = vu.mesh_object(f"{row.object_id}-FRAME", *ring, self.collection("window_frame"))
        self.register(frame, f"{row.object_id}-FRAME", "window_frame", row.room, "Derived from CSV opening",
                      "Black metal circular window frame", window=row.object_id)
        disc = vu.prism_geometry(vu.circle_uv(cu, cv, r - fw, n), a,
                                 w["wc"] - w["glass_t"] / 2, w["wc"] + w["glass_t"] / 2)
        glass = vu.mesh_object(row.object_id, *disc, self.collection("window_glazing"))
        self.register(glass, row.object_id, "window_glazing", row.room, "CSV (opening) + derived pane",
                      row.object_type, row, window_shape="circular",
                      opening_size=[w["width"], w["height"]], opening_center=[cu, cv],
                      opening_axis=vu.AXIS_NAME[a], wall_line=w["wc"])
        self.add_change(row.object_id, "DERIVED_GLAZING_PANES", "glazing_pane_size",
                        f"dia {vu.fmt(w['width'])}", f"dia {vu.fmt(w['width'] - 2 * fw)} x {vu.fmt(w['glass_t'])}",
                        f"CSV line {row.line}",
                        "Opening diameter retained; pane inset inside the 0.06 m circular frame.")
        self.windows.append({"id": row.object_id, "shape": "circular", "row": row, **w})

    # ------------------------------------------------------------- door pockets
    def build_pockets(self):
        o = self.o
        for d in self.doors:
            row, along, thin = d["row"], d["along"], d["thin"]
            sign = 1 if d["distance"] > 0 else -1
            c0, c1 = row.min[along], row.max[along]
            o0, o1 = c0 + d["distance"], c1 + d["distance"]
            if sign > 0:
                cav = (c1 - o["pocket_open_end_overcut"], o1 + o["pocket_end_margin"])
            else:
                cav = (o0 - o["pocket_end_margin"], c0 + o["pocket_open_end_overcut"])
            half_t = row.size[thin] / 2 + o["pocket_side_clearance"]
            wc = row.center[thin]
            z_top = row.max[2] + o["pocket_head_clearance"]
            z_bot = row.min[2] - o["pocket_floor_overcut"]
            host = self._find_pocket_host(row, along, thin, cav, sign)
            hmn, hmx, _ = self.boxes[host]
            skin = min(wc - half_t - hmn[thin], hmx[thin] - (wc + half_t))
            if skin < o["min_pocket_skin"]:
                raise ValueError(f"{row.object_id}: pocket skin {skin:.3f} m below minimum")
            cmn = [0.0, 0.0, z_bot]
            cmx = [0.0, 0.0, z_top]
            cmn[along], cmx[along] = cav
            cmn[thin], cmx[thin] = wc - half_t, wc + half_t
            self._subtract_box(self.objects[host], cmn, cmx)
            host_obj = self.objects[host]
            pockets = list(host_obj.get("vaic_pocket_for", []))
            host_obj["vaic_pocket_for"] = pockets + [row.object_id]
            d["obj"]["vaic_pocket_host"] = host
            d["pocket"] = (cmn, cmx)
            d["host"] = host
            desc = (f"{vu.AXIS_NAME[along]} {vu.fmt_range(*cav)}, "
                    f"{vu.AXIS_NAME[thin]} {vu.fmt_range(wc - half_t, wc + half_t)}, "
                    f"Z {vu.fmt_range(z_bot, z_top)}")
            self.add_change(host, "POCKET_CAVITY", "geometry", "solid wall segment",
                            f"pocket for {row.object_id}: {desc}", f"CSV notes for {row.object_id}",
                            f"Scheduled slide {d['distance']:+.1f} m {vu.AXIS_NAME[along]} moves {row.object_id} into "
                            f"{host}; blueprint A02 directs a modeled pocket. Coordinates unchanged.")

    def _find_pocket_host(self, row, along, thin, cav, sign):
        inner = (cav[0] + 0.02, cav[1]) if sign > 0 else (cav[0], cav[1] - 0.02)
        for oid, (mn, mx, role) in self.boxes.items():
            if not role.startswith("wall_"):
                continue
            if (mn[along] <= inner[0] and mx[along] >= inner[1] and
                    mn[thin] <= row.min[thin] and mx[thin] >= row.max[thin] and
                    mn[2] <= row.min[2] and mx[2] >= row.max[2]):
                return oid
        raise ValueError(f"{row.object_id}: no host wall can contain the pocket {cav}")

    @staticmethod
    def _subtract_box(obj, cmn, cmx):
        verts, faces = vu.box_geometry(cmn, cmx)
        cutter = vu.mesh_object(f"_cutter_{obj.name}", verts, faces, bpy.context.scene.collection)
        mod = obj.modifiers.new("pocket", "BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = cutter
        depsgraph = bpy.context.evaluated_depsgraph_get()
        depsgraph.update()
        new_mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
        old_mesh = obj.data
        obj.modifiers.remove(mod)
        obj.data = new_mesh
        name = old_mesh.name
        bpy.data.meshes.remove(old_mesh)
        new_mesh.name = name
        cutter_mesh = cutter.data
        bpy.data.objects.remove(cutter)
        bpy.data.meshes.remove(cutter_mesh)

    # ------------------------------------------------------------- door frames
    def build_door_frames(self):
        cw, cd = self.o["door_casing_width"], self.o["door_casing_depth"]
        T = self.b["wall_thickness"]
        for d in self.doors:
            row, a, thin = d["row"], d["along"], d["thin"]
            u0, u1 = row.min[a], row.max[a]
            h = row.max[2]
            wc = row.center[thin]
            poly = [(u0 - cw, 0.0), (u0, 0.0), (u0, h), (u1, h), (u1, 0.0),
                    (u1 + cw, 0.0), (u1 + cw, h + cw), (u0 - cw, h + cw)]
            face_a = vu.prism_geometry(poly, a, wc - T / 2 - cd, wc - T / 2)
            face_b = vu.prism_geometry(poly, a, wc + T / 2, wc + T / 2 + cd)
            verts, faces = vu.merge_geometry(face_a, face_b)
            oid = f"{row.object_id}-FRAME"
            obj = vu.mesh_object(oid, verts, faces, self.collection("door_frame"))
            self.register(obj, oid, "door_frame", row.room, "Derived from CSV opening",
                          f"Door casing for {row.object_id} ({d['label']})", door=row.object_id)

    # ---------------------------------------------------------------- ceiling
    def build_ceilings(self):
        b = self.b
        T, H, px = b["wall_thickness"], b["ceiling_height"], b["partition_center_x"]
        L, D = b["length_x"], b["depth_y"]
        extents = {"Lecture": (T, px - T / 2), "Lab": (px + T / 2, L - T)}
        planes = self.options["ceiling_mode"] == "planes"
        for room, info in b["rooms"].items():
            x0, x1 = extents[room]
            y0, y1 = T, D - T
            verts = [(x0, y0, H), (x0, y1, H), (x1, y1, H), (x1, y0, H)]
            oid = info["ceiling_id"]
            if planes:
                obj = vu.mesh_object(oid, verts, [(0, 1, 2, 3)], self.collection("ceiling"), recalc_normals=False)
                self.register(obj, oid, "ceiling", room, "Supplemental (blueprint datum)",
                              f"{info['label']} ceiling finish plane", open_surface=True)
            self.add_change(oid, "ADDED_ELEMENT", "geometry", "not scheduled",
                            f"plane X {vu.fmt_range(x0, x1)}, Y {vu.fmt_range(y0, y1)}, Z {vu.fmt(H)} (faces down)",
                            "Blueprint A02 vertical datums",
                            "Ceiling underside Z=4.50 per blueprint; coincides with the R01 roof slab underside.")
            if not planes:
                self.add_change(oid, "CEILING_COPLANAR_FIX", "geometry",
                                f"plane at Z {vu.fmt(H)} coplanar with R01 underside", "removed",
                                "Phase 1 validation WARNING (ceiling coplanar with roof)",
                                "Redundant plane removed to eliminate z-fighting on export; the R01 underside "
                                "(VAIC_Ceiling_White) is the finished ceiling at Z 4.50 and hides with the roof.",
                                phase="2")

    # ------------------------------------------------------------------ ramps
    def build_ramps(self):
        for rp in self.options["ramps"]:
            x0, x1 = rp["x_range"]
            yh, yl, zh, zl = rp["y_high"], rp["y_low"], rp["z_high"], rp["z_low"]
            verts = [(x0, yh, zh), (x0, yh, zl), (x0, yl, zl), (x1, yh, zh), (x1, yh, zl), (x1, yl, zl)]
            faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]
            oid = rp["object_id"]
            obj = vu.mesh_object(oid, verts, faces, self.collection("site"))
            run, rise = abs(yh - yl), abs(zh - zl)
            self.register(obj, oid, "site", "Exterior", "Phase 2 refinement (config/phase2.json)", rp["label"],
                          serves=rp["serves"], ramp=True, ramp_rise=rise, ramp_run=run, ramp_width=x1 - x0)
            self.boxes[oid] = (vu.bounds(verts)[0], vu.bounds(verts)[1], "site")
            self.add_change(oid, "ADDED_ELEMENT", "geometry", "not scheduled",
                            f"wedge X {vu.fmt_range(x0, x1)}, Y {vu.fmt_range(yl, yh)}, Z {vu.fmt(zl)} to {vu.fmt(zh)} "
                            f"(rise {vu.fmt(rise)} m over run {vu.fmt(run)} m, 1:{run / rise:.0f})",
                            "Phase 2 brief (ramps at main entrance and emergency exit)",
                            f"Step-free connection from site grade (Z {vu.fmt(zl)}) to {rp['serves']} (Z {vu.fmt(zh)}).",
                            phase="2")

    # ------------------------------------------------------------------- site
    def build_site(self):
        for el in self.env["site_elements"]:
            c, s = el["center"], el["size"]
            mn = tuple(ci - si / 2 for ci, si in zip(c, s))
            mx = tuple(ci + si / 2 for ci, si in zip(c, s))
            verts, faces = vu.box_geometry(mn, mx)
            obj = vu.mesh_object(el["object_id"], verts, faces, self.collection("site"))
            self.register(obj, el["object_id"], "site", "Exterior", "Supplemental (floor plan preview)",
                          el["label"], serves=el["serves"])
            self.boxes[el["object_id"]] = (mn, mx, "site")
            self.add_change(el["object_id"], "ADDED_ELEMENT", "geometry", "not scheduled",
                            f"X {vu.fmt_range(mn[0], mx[0])}, Y {vu.fmt_range(mn[1], mx[1])}, "
                            f"Z {vu.fmt_range(mn[2], mx[2])}", "config/environment.json site_elements",
                            el["basis"])

    # ---------------------------------------------------------------- accents
    def build_accents(self):
        g = self.env["accents"]["gold_band"]
        L, D = self.b["length_x"], self.b["depth_y"]
        z0, z1, t = g["z_min"], g["z_max"], g["depth"]
        bands = {
            "ACC-GOLD-S": ((-t, -t, z0), (L + t, 0.0, z1)),
            "ACC-GOLD-N": ((-t, D, z0), (L + t, D + t, z1)),
            "ACC-GOLD-W": ((-t, 0.0, z0), (0.0, D, z1)),
            "ACC-GOLD-E": ((L, 0.0, z0), (L + t, D, z1)),
        }
        for oid, (mn, mx) in bands.items():
            verts, faces = vu.box_geometry(mn, mx)
            obj = vu.mesh_object(oid, verts, faces, self.collection("accent"))
            self.register(obj, oid, "accent", "Exterior", "Supplemental (material palette)",
                          "Gold facade reveal band")
        self.add_change("ACC-GOLD-S/N/E/W", "ADDED_ELEMENT", "geometry", "not scheduled",
                        f"{vu.fmt(t)} m deep face-mounted band, Z {vu.fmt_range(z0, z1)}, all facades",
                        "Blueprint A02 material palette", "Gold accent detail; face-mounted, no wall penetration.")

    # ---------------------------------------------------------------- context
    def build_context(self):
        c = self.env["context"]
        s = c["ground_size"] / 2
        cx, cy = self.b["length_x"] / 2, self.b["depth_y"] / 2
        z = c["ground_z"]
        verts = [(cx - s, cy - s, z), (cx + s, cy - s, z), (cx + s, cy + s, z), (cx - s, cy + s, z)]
        obj = vu.mesh_object("SITE-GROUND", verts, [(0, 1, 2, 3)], self.collection("context"),
                             recalc_normals=False)
        self.register(obj, "SITE-GROUND", "context", "Exterior", "Render context only",
                      "Neutral ground plane (not part of the shell export)", open_surface=True)


def build_shell(env: dict, rows: list, change_log: list, options: dict | None = None) -> ShellBuilder:
    builder = ShellBuilder(env, rows, change_log, options)
    builder.build()
    return builder
