"""Neutral low-poly display mannequins, pedestals and garment placeholders.

All six mannequins share one figure mesh (about 1k triangles) standing on a
0.15 m pedestal sized to the scheduled footprint, so mannequin + pedestal fill
the CSV box (diameter x 1.90 m). Garment placeholders are empties at each
figure's origin (feet, pedestal top) so a future CLO garment fitted to the
figure can be dropped in without re-posing. Placeholders carry no garment
geometry, defects or evaluation content and are flagged as not validated.
"""
from __future__ import annotations

import bpy

from meshkit import Kit

BODY = "VAIC_Mannequin_Matte"
PED = "VAIC_Pedestal_White"
GOLD = "VAIC_Gold_Accent"

TORSO = [(0.76, 0.15, 0.10), (0.86, 0.175, 0.115), (0.98, 0.16, 0.105), (1.06, 0.135, 0.095),
         (1.18, 0.15, 0.105), (1.28, 0.165, 0.115), (1.38, 0.175, 0.10), (1.43, 0.18, 0.085),
         (1.47, 0.12, 0.07), (1.49, 0.055, 0.05)]
LEG = [(0.0, 0.045, 0.075, 0.03), (0.06, 0.04, 0.05, 0.01), (0.12, 0.035, 0.04, 0.0),
       (0.45, 0.05, 0.055, 0.0), (0.62, 0.065, 0.07, 0.0), (0.80, 0.085, 0.085, 0.0)]
ARM = [((0.19, 0.0, 1.40), 0.045), ((0.235, -0.01, 1.12), 0.036), ((0.26, 0.01, 0.86), 0.028),
       ((0.265, 0.02, 0.76), 0.03), ((0.265, 0.02, 0.72), 0.015)]


def figure_kit(height):
    k = Kit([BODY])
    k.loft([(0.0, 0.0, z, rx, ry) for z, rx, ry in TORSO], BODY, segments=16)
    for side in (-1, 1):
        k.loft([(side * 0.085, cy, z, rx, ry) for z, rx, ry, cy in LEG], BODY, segments=12)
        k.loft_path([((side * x, y, z), r) for (x, y, z), r in ARM], BODY, segments=10)
    k.loft([(0.0, 0.0, 1.47, 0.045, 0.045), (0.0, 0.0, 1.58, 0.042, 0.042)], BODY, segments=10)
    k.ellipsoid(0.0, 0.005, height - 0.09, 0.075, 0.09, 0.09, BODY, segments=12, rings=8)
    return k


def pedestal_kit(radius, height):
    k = Kit([PED, GOLD])
    k.stacked_cylinder(0.0, 0.0, [(0.0, 0.03, radius, GOLD), (0.03, height, radius, PED)], segments=24)
    return k


def place(interior, row):
    cfg = interior.p2["mannequins"]
    ph, fh = cfg["pedestal_height"], cfg["height"]
    if abs(row.size[2] - (ph + fh)) > 1e-6:
        raise ValueError(f"{row.object_id}: scheduled height {row.size[2]} != pedestal + figure {ph + fh}")
    facing = interior.facing(row)
    radius = min(row.size[0], row.size[1]) / 2
    cx, cy, _ = row.center
    station = interior.station_of(row) or "LECTURE"
    coll = "mannequins"
    ped_mesh = interior.mesh(f"Mannequin_Pedestal_r{radius:g}", lambda: pedestal_kit(radius, ph))
    fig_mesh = interior.mesh("Mannequin_Figure", lambda: figure_kit(fh))
    source = "CSV (Phase 2 corrected)" if row.corrected else "CSV"
    interior.place(f"{row.object_id}-PED", ped_mesh, coll, (cx, cy, 0.0), facing, "pedestal", row.room, source,
                   label=f"Mannequin pedestal for {row.object_id}", csv_id=row.object_id, station=station,
                   component="pedestal", mount="floor", origin="floor_center")
    return interior.place(row.object_id, fig_mesh, coll, (cx, cy, ph), facing, "mannequin", row.room, source,
                          label=f"Display mannequin {row.notes}".strip(), csv_id=row.object_id, station=station,
                          component="mannequin", row=row, mount="pedestal", origin="feet_center",
                          garment_anchor=True)


def place_garment_placeholders(interior):
    coll = interior.collection("garments")
    records = []
    for g in interior.p2["garments"]:
        host = interior.objects.get(g["mannequin"])
        if host is None:
            raise ValueError(f"garment {g['name']}: mannequin {g['mannequin']} not built")
        empty = bpy.data.objects.new(g["name"], None)
        empty.empty_display_type = "PLAIN_AXES"
        empty.empty_display_size = 0.35
        empty.location = host.location.copy()
        empty.rotation_euler = host.rotation_euler.copy()
        coll.objects.link(empty)
        props = {"vaic_id": g["name"], "vaic_role": "garment_placeholder", "vaic_layer": "interior",
                 "vaic_room": host["vaic_room"], "vaic_station": g["station"], "vaic_garment_id": g["garment_id"],
                 "vaic_mannequin": g["mannequin"], "vaic_validated": False,
                 "vaic_status": "PLACEHOLDER - NOT VALIDATED (SME review required)",
                 "vaic_purpose": g["purpose"], "vaic_source": "Phase 2 brief garment list"}
        for k, v in props.items():
            empty[k] = v
        interior.objects[g["name"]] = empty
        records.append({
            "garment_id": g["garment_id"], "name": g["name"], "object_name": empty.name,
            "mannequin": g["mannequin"], "station": g["station"], "room": host["vaic_room"],
            "world_x": round(empty.location.x, 4), "world_y": round(empty.location.y, 4),
            "world_z": round(empty.location.z, 4), "facing": host["vaic_facing"],
            "status": "PLACEHOLDER", "sme_validated": "NO", "garment_geometry": "none (empty anchor only)",
            "purpose": g["purpose"],
            "notes": "Anchor at mannequin feet origin; final CLO garment, fit/defect definition and feedback require SME validation.",
        })
    return records
