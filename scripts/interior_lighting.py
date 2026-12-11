"""Interior lighting: deployable fixture geometry and render-only Blender lights.

Fixture meshes (linear ceiling luminaires, accent spot heads, instructor
spots, collaboration pendant) are environment geometry in
``VAIC_26_Light_Fixtures`` with emissive diffusers. The Blender area/spot
lights that illuminate the presentation renders live in
``VAIC_Render_Lights`` under ``VAIC_Presentation`` and are never exported.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

import signage
import vaic_utils as vu
from meshkit import Kit

DIFFUSER = "VAIC_Fixture_Diffuser"
HOUSING = "VAIC_Wall_WarmWhite"
CHAR = "VAIC_Metal_Charcoal"


def linear_kit(size):
    w, d, t = size
    k = Kit([HOUSING, DIFFUSER])
    k.box((-w / 2, -d / 2, -t), (w / 2, d / 2, 0.0), HOUSING, bottom=DIFFUSER)
    return k


def spot_kit():
    k = Kit([CHAR, DIFFUSER])
    k.cylinder(0.0, 0.0, -0.03, 0.0, 0.035, CHAR, segments=12)
    k.stacked_cylinder(0.0, 0.0, [(-0.15, -0.145, 0.06, DIFFUSER), (-0.145, -0.03, 0.06, CHAR)], segments=12)
    return k


def pendant_kit(size, drop):
    w, d, t = size
    k = Kit([CHAR, DIFFUSER])
    k.box((-w / 2, -d / 2, -t), (w / 2, d / 2, 0.0), CHAR, bottom=DIFFUSER)
    for x in (-w / 2 + 0.2, w / 2 - 0.2):
        k.box((x - 0.006, -0.006, 0.0), (x + 0.006, 0.006, drop), CHAR)
    return k


def _light(interior, name, kind, loc, energy, color, target=None, size=None, spot_deg=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size, data.size_y = size
    if kind == "SPOT":
        data.spot_size = math.radians(spot_deg)
        data.spot_blend = 0.5
        data.shadow_soft_size = 0.05
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    if target is not None:
        obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    interior.collection("render_lights").objects.link(obj)
    obj["vaic_role"] = "render_light"
    obj["vaic_deployable"] = False
    return obj


def build(interior):
    cfg = interior.p2["lighting"]
    H = interior.env["building"]["ceiling_height"]
    color = [vu.srgb_to_linear(c) for c in cfg["fixture_color_srgb"]]
    lin = interior.mesh("Fixture_Linear", lambda: linear_kit(cfg["fixture_size"]))
    spot = interior.mesh("Fixture_Spot", spot_kit)
    t = cfg["fixture_size"][2]
    fixtures, lights = [], []

    for room, key, prefix in (("Lecture", "lecture_fixtures", "FIX-LEC"), ("Lab", "lab_fixtures", "FIX-LAB")):
        grid = cfg[key]
        n = 0
        for y in grid["y"]:
            for x in grid["x"]:
                n += 1
                name = f"{prefix}-{n:02d}"
                fixtures.append(interior.place(name, lin, "fixtures", (x, y, H), "N", "fixture", room,
                                               "Phase 2 lighting layout", label="Linear LED ceiling luminaire",
                                               component="ceiling_fixture", mount="ceiling", origin="top_center"))
                lights.append(_light(interior, f"RL_{name}", "AREA", (x, y, H - t - 0.005), cfg["fixture_power_w"],
                                     color, size=cfg["fixture_size"][:2]))

    for oid in ("L21", "L22", "S1A", "S1B", "S3B", "S4B"):
        m = interior.objects[oid]
        fx, fy = signage.FACING_VEC[m["vaic_facing"]]
        pos = (m.location.x + 1.2 * fx, m.location.y + 1.2 * fy, H)
        name = f"FIX-ACC-{oid}"
        fixtures.append(interior.place(name, spot, "fixtures", pos, "N", "fixture", m["vaic_room"],
                                       "Phase 2 lighting layout", label=f"Garment accent spot for {oid}",
                                       station=m.get("vaic_station"), component="accent_light", mount="ceiling",
                                       origin="top_center", aims_at=oid))
        lights.append(_light(interior, f"RL_{name}", "SPOT", (pos[0], pos[1], H - 0.16), cfg["accent_power_w"],
                             color, target=(m.location.x, m.location.y, 1.25), spot_deg=cfg["accent_spot_deg"]))

    podium = interior.objects["L02"]
    for k, dx in enumerate((-0.8, 0.8), start=1):
        pos = (podium.location.x + dx, podium.location.y - 1.2, H)
        name = f"FIX-INSTR-{k}"
        fixtures.append(interior.place(name, spot, "fixtures", pos, "N", "fixture", "Lecture",
                                       "Phase 2 lighting layout", label="Instructor presentation spot",
                                       station="LECTURE", component="presentation_light", mount="ceiling",
                                       origin="top_center"))
        lights.append(_light(interior, f"RL_{name}", "SPOT", (pos[0], pos[1], H - 0.16), cfg["instructor_power_w"],
                             color, target=(podium.location.x, podium.location.y + 0.6, 1.3), spot_deg=45.0))

    pc = cfg["collab_pendant"]
    drop = H - pc["z"]
    pend = interior.mesh("Fixture_Pendant", lambda: pendant_kit(pc["size"], drop))
    fixtures.append(interior.place("FIX-COLLAB", pend, "fixtures", (pc["center"][0], pc["center"][1], pc["z"]), "N",
                                   "fixture", "Lab", "Phase 2 lighting layout",
                                   label="Collaboration pendant luminaire", station="COLLAB",
                                   component="collaboration_light", mount="suspended", origin="top_center"))
    lights.append(_light(interior, "RL_FIX-COLLAB", "AREA", (pc["center"][0], pc["center"][1], pc["z"] - pc["size"][2] - 0.005),
                         pc["power_w"], color, size=pc["size"][:2]))
    return fixtures, lights
