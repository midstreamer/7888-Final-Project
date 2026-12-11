"""Architectural camera rig for the VAIC presentation renders."""
from __future__ import annotations

import json
import math

import bpy
from mathutils import Euler, Vector


def look_at_rotation(location, target) -> Euler:
    direction = Vector(target) - Vector(location)
    return direction.to_track_quat("-Z", "Y").to_euler()


def apply_view(obj, view: dict):
    data = obj.data
    obj.location = view["location"]
    if "rotation_deg" in view:
        obj.rotation_euler = Euler([math.radians(a) for a in view["rotation_deg"]])
    else:
        obj.rotation_euler = look_at_rotation(view["location"], view["target"])
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36.0
    if view["type"] == "ORTHO":
        data.type = "ORTHO"
        data.ortho_scale = view["ortho_scale"]
        data.clip_start = 1.0
        data.clip_end = view["location"][2] + 20.0
    else:
        data.type = "PERSP"
        data.lens = view["lens_mm"]
        data.clip_start = 0.1
        data.clip_end = 500.0
    obj["vaic_view"] = json.dumps(view)


def build_cameras(env: dict, collection) -> list:
    cams = []
    for view in env["cameras"]:
        data = bpy.data.cameras.new(view["name"])
        obj = bpy.data.objects.new(view["name"], data)
        collection.objects.link(obj)
        apply_view(obj, view)
        obj["vaic_role"] = "camera"
        cams.append(obj)
    return cams


def ensure_camera(env: dict, view: dict):
    """Return the named camera, creating it if the saved model predates the view."""
    obj = bpy.data.objects.get(view["name"])
    if obj is None:
        coll = bpy.data.collections.get(env["collections"]["presentation"]) or bpy.context.scene.collection
        data = bpy.data.cameras.new(view["name"])
        obj = bpy.data.objects.new(view["name"], data)
        coll.objects.link(obj)
        obj["vaic_role"] = "camera"
    apply_view(obj, view)
    return obj
