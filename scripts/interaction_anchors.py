"""Interaction anchors (empties) for future platform interactions.

Each anchor is an empty named with its interaction identifier, positioned
relative to its target object's world bounding-box center. The arrow (local
+Z, rotation X -90 deg then yaw) points in the configured facing, i.e. toward
the side a learner interacts from. No
runtime behavior is implemented; platform notes describe the intended hookup.
"""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

import signage


def world_bbox(obj):
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    mn = Vector([min(p[i] for p in pts) for i in range(3)])
    mx = Vector([max(p[i] for p in pts) for i in range(3)])
    return mn, mx


def build(interior, shell_objects):
    coll = interior.collection("anchors")
    bpy.context.view_layer.update()
    records = []
    for a in interior.p2["anchors"]:
        target = interior.objects.get(a["target"]) or shell_objects.get(a["target"])
        if target is None:
            raise ValueError(f"anchor {a['id']}: target {a['target']} not found")
        if target.get("vaic_role") == "door_panel":
            closed = Vector(target["vaic_closed_location"])
            half = Vector(target.dimensions) / 2
            mn, mx = closed - half, closed + half
        else:
            mn, mx = world_bbox(target)
        center = (mn + mx) / 2
        loc = center + Vector(a["offset"])
        empty = bpy.data.objects.new(a["id"], None)
        empty.empty_display_type = "SINGLE_ARROW"
        empty.empty_display_size = 0.4
        empty.location = loc
        yaw = math.radians(signage.YAW_DEG[a["facing"]])
        # SINGLE_ARROW points along local +Z; rotate so it points along the facing direction.
        empty.rotation_euler = (math.radians(-90.0), 0.0, yaw)
        coll.objects.link(empty)
        props = {"vaic_id": a["id"], "vaic_role": "interaction_anchor", "vaic_layer": "interior",
                 "vaic_room": a["room"], "vaic_station": a["station"], "vaic_target": a["target"],
                 "vaic_interaction": a["interaction"], "vaic_framevr": a["framevr"], "vaic_opensim": a["opensim"],
                 "vaic_facing": a["facing"], "vaic_runtime": "NOT IMPLEMENTED (Phase 2 placeholder)"}
        for k, v in props.items():
            empty[k] = v
        interior.objects[a["id"]] = empty
        records.append({
            "identifier": a["id"],
            "object_name": empty.name,
            "target_object": a["target"],
            "room": a["room"],
            "station": a["station"],
            "world_position": [round(c, 4) for c in loc],
            "rotation_euler_deg": [round(math.degrees(c), 3) for c in empty.rotation_euler],
            "facing": a["facing"],
            "facing_yaw_deg": signage.YAW_DEG[a["facing"]],
            "intended_interaction": a["interaction"],
            "platform_notes": {"framevr": a["framevr"], "opensim": a["opensim"]},
            "runtime_status": "NOT TESTED - no runtime behavior implemented",
        })
    return records
