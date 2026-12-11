"""Material palette and face-level material assignment for the VAIC shell.

Materials are plain Principled BSDF setups (no procedural textures) so they
carry through future glTF / COLLADA export for FrameVR and OpenSim.
"""
from __future__ import annotations

import bpy

import vaic_utils as vu

PRINCIPLED_INPUTS = {
    "roughness": "Roughness",
    "metallic": "Metallic",
    "ior": "IOR",
    "transmission": "Transmission Weight",
    "alpha": "Alpha",
}


def _set_input(node, name, value):
    socket = node.inputs.get(name)
    if socket is not None:
        socket.default_value = value


def _set_attr(target, name, value):
    if hasattr(target, name):
        try:
            setattr(target, name, value)
        except (TypeError, AttributeError):
            pass


def build_materials(cfg: dict) -> dict:
    mats = {}
    for name, spec in cfg["materials"].items():
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nodes = mat.node_tree.nodes
        bsdf = nodes.get("Principled BSDF")
        linear = [vu.srgb_to_linear(c) for c in spec["base_color"]]
        _set_input(bsdf, "Base Color", (*linear, 1.0))
        for key, socket in PRINCIPLED_INPUTS.items():
            if key in spec:
                _set_input(bsdf, socket, float(spec[key]))
        mat.diffuse_color = (*linear, 0.35 if spec.get("glass") else 1.0)
        mat.roughness = float(spec.get("roughness", 0.5))
        mat.metallic = float(spec.get("metallic", 0.0))
        if spec.get("emission_strength"):
            _set_input(bsdf, "Emission Color", (*linear, 1.0))
            _set_input(bsdf, "Emission Strength", float(spec["emission_strength"]))
        if spec.get("glass"):
            _set_attr(mat, "use_raytrace_refraction", True)
            _set_attr(mat, "thickness_mode", "SLAB")
            _set_attr(mat, "use_screen_refraction", True)
        mat["vaic_material"] = True
        mats[name] = mat
    return mats


def _face_selector_matches(selector, poly, obj, ctx):
    if selector == "default":
        return True
    n = poly.normal
    if selector == "top":
        return n.z > 0.5
    if selector == "bottom":
        return n.z < -0.5
    if selector == "exterior":
        c = obj.matrix_world @ poly.center
        tol = 1e-4
        return c.x < -tol or c.y < -tol or c.x > ctx["L"] + tol or c.y > ctx["D"] + tol
    if selector == "inset":
        thin = ctx["thin_axis"]
        return abs(n[thin]) > 0.99 and poly.area > 0.5 * ctx["max_thin_area"]
    raise ValueError(f"Unknown material selector '{selector}'")


def assign_materials(objects: dict, cfg: dict, mats: dict, env: dict) -> dict:
    """Assign materials per face; returns {object_id: [material names]}."""
    by_id = cfg["assignments"]["by_id"]
    by_role = cfg["assignments"]["by_role"]
    L, D = env["building"]["length_x"], env["building"]["depth_y"]
    summary = {}
    for oid, obj in objects.items():
        rules = by_id.get(oid) or by_role.get(obj["vaic_role"])
        if rules is None:
            raise ValueError(f"No material rule for {oid} (role {obj['vaic_role']})")
        mesh = obj.data
        mesh.materials.clear()
        slot_names = []
        for name in rules.values():
            if name not in slot_names:
                slot_names.append(name)
        for name in slot_names:
            mesh.materials.append(mats[name])
        dims = obj.dimensions
        thin_axis = min(range(3), key=lambda i: dims[i])
        max_thin_area = max((p.area for p in mesh.polygons if abs(p.normal[thin_axis]) > 0.99), default=0.0)
        ctx = {"L": L, "D": D, "thin_axis": thin_axis, "max_thin_area": max_thin_area}
        for poly in mesh.polygons:
            for selector, name in rules.items():
                if _face_selector_matches(selector, poly, obj, ctx):
                    poly.material_index = slot_names.index(name)
                    break
        used = sorted({slot_names[p.material_index] for p in mesh.polygons})
        summary[oid] = used
    return summary
