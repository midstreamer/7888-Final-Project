"""Render the five VAIC presentation views from the saved shell model.

Each camera carries a visibility profile (hidden collections, door state,
optional plan section cut). Render-only adjustments are never saved back to
models/VAIC_Shell.blend.
"""
from __future__ import annotations

import os
import time
from contextlib import contextmanager

import bpy
from mathutils import Vector

import cameras
import lighting
import vaic_utils as vu

POCHE_ROLES = ("wall_exterior", "wall_interior", "door_header")


def shell_objects():
    return [o for o in bpy.data.objects if "vaic_id" in o]


def set_door_state(state: str):
    for obj in shell_objects():
        if obj.get("vaic_role") == "door_panel":
            key = "vaic_open_location" if state == "open" else "vaic_closed_location"
            obj.location = Vector(obj[key])
            obj["vaic_state"] = state
    bpy.context.view_layer.update()


def available_engines(scene):
    return [e.identifier for e in scene.render.bl_rna.properties["engine"].enum_items]


def _set(target, name, value):
    if hasattr(target, name):
        try:
            setattr(target, name, value)
        except (TypeError, AttributeError):
            pass


def configure_engine(scene, cfg, engine_key):
    engines = available_engines(scene)
    if engine_key == "EEVEE":
        engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
        scene.render.engine = engine
        ee = scene.eevee
        _set(ee, "taa_render_samples", cfg["eevee_samples"])
        _set(ee, "use_shadows", True)
        _set(ee, "shadow_resolution_scale", 1.0)
        _set(ee, "use_raytracing", True)
        _set(ee, "ray_tracing_method", "SCREEN")
        _set(ee, "use_gtao", True)
        _set(ee, "fast_gi_method", "GLOBAL_ILLUMINATION")
        _set(ee, "use_fast_gi", True)
        _set(ee, "use_volumetric_shadows", False)
        return engine, cfg["eevee_samples"]
    scene.render.engine = "CYCLES"
    cy = scene.cycles
    cy.device = cfg["cycles_device"]
    cy.samples = cfg["cycles_samples"]
    cy.use_denoising = True
    _set(cy, "denoiser", "OPENIMAGEDENOISE")
    cy.max_bounces = 6
    return "CYCLES", cfg["cycles_samples"]


@contextmanager
def plan_poche(cfg_materials):
    """Shade back faces of cut walls charcoal so the plan section reads as poché."""
    poche_name = cfg_materials["plan_poche_material"]
    poche_color = bpy.data.materials[poche_name].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:]
    targets = set()
    for obj in shell_objects():
        if obj.get("vaic_role") in POCHE_ROLES:
            targets.update(m for m in obj.data.materials if m)
    patched = []
    for mat in targets:
        nt = mat.node_tree
        out = nt.nodes.get("Material Output")
        bsdf = nt.nodes.get("Principled BSDF")
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        dark = nt.nodes.new("ShaderNodeBsdfPrincipled")
        dark.inputs["Base Color"].default_value = poche_color
        dark.inputs["Roughness"].default_value = 0.9
        mix = nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
        nt.links.new(dark.outputs["BSDF"], mix.inputs[2])
        nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
        patched.append((mat, bsdf, out, (geo, dark, mix)))
    try:
        yield
    finally:
        for mat, bsdf, out, nodes in patched:
            nt = mat.node_tree
            for n in nodes:
                nt.nodes.remove(n)
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


@contextmanager
def plan_annotations(view, mat_cfg):
    """Temporary plan labels and north arrow (render-only, never saved)."""
    created = []
    if not view.get("annotations"):
        yield
        return
    ink_name = mat_cfg["plan_poche_material"]
    ink = bpy.data.materials[ink_name]
    z = view.get("annotation_z", 0.02)
    for i, note in enumerate(view["annotations"]):
        curve = bpy.data.curves.new(f"_annot_{i}", "FONT")
        curve.body = note["text"]
        curve.size = note["size"]
        curve.align_x = "CENTER"
        curve.align_y = "CENTER"
        curve.materials.append(ink)
        obj = bpy.data.objects.new(f"_annot_{i}", curve)
        obj.location = (note["xy"][0], note["xy"][1], z)
        bpy.context.scene.collection.objects.link(obj)
        created.append((obj, curve))
    arrow = view.get("north_arrow")
    if arrow:
        x, y = arrow["xy"]
        h, w = arrow["length"], arrow["width"]
        verts = [(x, y + h / 2, z), (x - w / 2, y - h / 2, z), (x, y - h / 4, z), (x + w / 2, y - h / 2, z)]
        obj = vu.mesh_object("_annot_north", verts, [(0, 1, 2), (0, 2, 3)], bpy.context.scene.collection,
                             recalc_normals=False)
        obj.data.materials.append(ink)
        created.append((obj, obj.data))
    try:
        yield
    finally:
        for obj, data in created:
            bpy.data.objects.remove(obj)
            if isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
            else:
                bpy.data.meshes.remove(data)


def _hide_collections(collections, keys, hidden):
    for key in keys:
        coll = bpy.data.collections.get(collections[key])
        if coll is not None:
            coll.hide_render = hidden


def render_all(env: dict, only=None, views=None, renders_rel=None, collections=None) -> dict:
    """Render ``views`` (default: Phase 1 cameras) into ``renders_rel`` (default: Phase 1 renders dir)."""
    scene = bpy.context.scene
    rcfg = env["render"]
    mat_cfg = vu.load_json(env["paths"]["materials"])
    views = env["cameras"] if views is None else views
    renders_rel = renders_rel or env["paths"]["renders_dir"]
    collections = collections or env["collections"]
    renders_dir = vu.project_path(renders_rel)
    renders_dir.mkdir(parents=True, exist_ok=True)

    engine, samples = configure_engine(scene, rcfg, rcfg["engine"])
    scene.render.image_settings.file_format = rcfg["file_format"]
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = rcfg["color_depth"]
    scene.render.film_transparent = False
    scene.render.resolution_percentage = int(os.environ.get("VAIC_RENDER_PERCENT", "100"))
    scene.render.use_persistent_data = True

    sun = bpy.data.objects[lighting.SUN_NAME]
    manifest = {"engine": engine, "samples": samples, "blender": bpy.app.version_string, "views": []}

    base_exposure = scene.view_settings.exposure
    for view_json in views:
        if only and view_json["output"] not in only:
            continue
        cam = cameras.ensure_camera(env, view_json)
        scene.camera = cam
        res = view_json.get("resolution", rcfg["perspective_resolution"])
        scene.render.resolution_x, scene.render.resolution_y = res
        lighting.set_sun_rotation(sun, view_json.get("sun_rotation_deg", env["lighting"]["sun_rotation_deg"]))
        scene.view_settings.exposure = view_json.get("exposure", base_exposure)
        _hide_collections(collections, view_json["hide_collections"], True)
        set_door_state(view_json["doors"])

        cut = view_json.get("section_cut_height")
        original_clip = cam.data.clip_start
        if cut is not None:
            cam.data.clip_start = cam.location.z - cut

        out_path = renders_dir / view_json["output"]
        scene.render.filepath = str(out_path)
        t0 = time.time()
        if cut is not None:
            with plan_poche(mat_cfg), plan_annotations(view_json, mat_cfg):
                bpy.ops.render.render(write_still=True)
        else:
            with plan_annotations(view_json, mat_cfg):
                bpy.ops.render.render(write_still=True)
        elapsed = time.time() - t0
        print(f"[VAIC] rendered {out_path.name} in {elapsed:.1f}s")

        cam.data.clip_start = original_clip
        scene.view_settings.exposure = base_exposure
        _hide_collections(collections, view_json["hide_collections"], False)
        set_door_state("closed")

        manifest["views"].append({
            "file": f"{renders_rel}/{view_json['output']}",
            "title": view_json["title"],
            "camera": view_json["name"],
            "projection": view_json["type"],
            "resolution": [int(r * scene.render.resolution_percentage / 100) for r in res],
            "hidden_collections": [collections[k] for k in view_json["hide_collections"]],
            "doors": view_json["doors"],
            "section_cut_height": cut,
            "seconds": round(elapsed, 1),
        })
    return manifest
