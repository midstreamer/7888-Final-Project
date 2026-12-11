"""World, sun and color management for architectural presentation renders."""
from __future__ import annotations

import math

import bpy
from mathutils import Euler

import vaic_utils as vu

SUN_NAME = "VAIC_Sun"


def set_sun_rotation(sun, rotation_deg):
    sun.rotation_euler = Euler([math.radians(a) for a in rotation_deg])


def build_lighting(env: dict, collection):
    cfg = env["lighting"]
    scene = bpy.context.scene

    world = bpy.data.worlds.get("VAIC_World") or bpy.data.worlds.new("VAIC_World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (*[vu.srgb_to_linear(c) for c in cfg["world_color_srgb"]], 1.0)
    bg.inputs["Strength"].default_value = cfg["world_strength"]
    scene.world = world

    data = bpy.data.lights.new(SUN_NAME, "SUN")
    data.energy = cfg["sun_strength"]
    data.angle = math.radians(cfg["sun_angle_deg"])
    data.color = [vu.srgb_to_linear(c) for c in cfg["sun_color_srgb"]]
    sun = bpy.data.objects.new(SUN_NAME, data)
    sun.location = (12.0, 8.0, 30.0)
    set_sun_rotation(sun, cfg["sun_rotation_deg"])
    sun["vaic_role"] = "light"
    collection.objects.link(sun)

    view = scene.view_settings
    try:
        view.view_transform = cfg["view_transform"]
        view.look = cfg["look"]
    except TypeError:
        view.view_transform = "Filmic"
    view.exposure = cfg["exposure"]
    return sun
