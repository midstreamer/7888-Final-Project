"""Procedural signage and display-surface textures for VAIC Phase 2.

Text is laid out with Blender's built-in font and rendered once with the
Workbench engine (flat lighting, Standard view transform) while the scene is
still empty. Textures are power-of-two images whose pixel aspect is
compensated so they map 1:1 onto their physical surfaces. Each display uses
its own material (``VAIC_Display_<key>``) with a single image node, so final
instructional content can be swapped by replacing one image.
"""
from __future__ import annotations

import math

import bpy

import vaic_utils as vu
from meshkit import Kit

YAW_DEG = {"N": 0.0, "W": 90.0, "S": 180.0, "E": -90.0}
FACING_VEC = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}

# Accessory display surfaces (width, height) used by garment_laboratory.py.
MONITOR_SCREEN = (0.96, 0.46)
INFO_CARD = (0.30, 0.20)
SWATCH = (0.40, 0.30)

LARGE_TEMPLATES = {"exterior", "screen", "whiteboard", "tiles"}
EMISSIVE = {"screen": 1.2, "screen_small": 0.8, "exit": 0.6}


def pow2_nearest(v):
    return 1 << max(0, round(math.log2(max(1.0, v))))


def texture_resolution(template, w, h, ppm=400):
    cap = 2048 if template in LARGE_TEMPLATES else 1024
    rx = min(cap, max(256, pow2_nearest(w * ppm)))
    ry = min(cap, max(256, pow2_nearest(h * ppm)))
    return rx, ry


def _lin(rgb):
    return tuple(vu.srgb_to_linear(c) for c in rgb)


# --------------------------------------------------------------------------
# Texture requests
# --------------------------------------------------------------------------

def collect_requests(p2: dict, rows_by_id: dict) -> dict:
    """{content_key: (width_m, height_m)} for every textured surface in the build."""
    req = {}

    def add(key, w, h):
        if key in req:
            pw, ph = req[key]
            if abs(pw / ph - w / h) > 0.03 * (w / h):
                raise ValueError(f"texture '{key}' requested with different aspect ratios")
            return
        req[key] = (w, h)

    for s in p2["signage"]:
        add(s["content"], *s["size"])
    for oid, key in p2["display_content"].items():
        row = rows_by_id[oid]
        facing = p2["facings"]["by_id"][oid]
        w = row.size[0] if facing in ("N", "S") else row.size[1]
        add(key, w, row.size[2])
    sw, sh = p2["media_board_screen"] if "media_board_screen" in p2 else p2["validation"]["media_board_size"]
    add("media_board", sw, sh)
    add("monitor_s1", *MONITOR_SCREEN)
    add("monitor_s4", *MONITOR_SCREEN)
    for k in "abc":
        add(f"card_{k}", *INFO_CARD)
        add(f"swatch_{k}", *SWATCH)
    return req


# --------------------------------------------------------------------------
# Workbench layout renderer
# --------------------------------------------------------------------------

class _Canvas:
    def __init__(self, scene, w, h, palette):
        self.scene, self.w, self.h, self.pal = scene, w, h, palette
        self.objects, self.z = [], 0.0

    def _next_z(self):
        self.z += 0.001
        return self.z

    def color(self, key_or_rgb):
        rgb = self.pal[key_or_rgb] if isinstance(key_or_rgb, str) else key_or_rgb
        return (*_lin(rgb), 1.0)

    def rect(self, x0, y0, x1, y1, color):
        z = self._next_z()
        verts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        mesh = bpy.data.meshes.new("_sg_rect")
        mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
        obj = bpy.data.objects.new("_sg_rect", mesh)
        obj.color = self.color(color)
        self.scene.collection.objects.link(obj)
        self.objects.append(obj)

    def poly(self, pts, color):
        z = self._next_z()
        mesh = bpy.data.meshes.new("_sg_poly")
        mesh.from_pydata([(x, y, z) for x, y in pts], [], [tuple(range(len(pts)))])
        obj = bpy.data.objects.new("_sg_poly", mesh)
        obj.color = self.color(color)
        self.scene.collection.objects.link(obj)
        self.objects.append(obj)

    def outline(self, x0, y0, x1, y1, t, color):
        self.rect(x0, y0, x1, y0 + t, color)
        self.rect(x0, y1 - t, x1, y1, color)
        self.rect(x0, y0, x0 + t, y1, color)
        self.rect(x1 - t, y0, x1, y1, color)

    def text(self, body, x, y, size, color, align="CENTER", max_w=None, bold=False):
        curve = bpy.data.curves.new("_sg_text", "FONT")
        curve.body = body
        curve.size = size
        curve.align_x = align
        curve.align_y = "CENTER"
        if bold:
            size *= 1.06
            curve.size = size
        obj = bpy.data.objects.new("_sg_text", curve)
        obj.location = (x, y, self._next_z())
        obj.color = self.color(color)
        self.scene.collection.objects.link(obj)
        self.objects.append(obj)
        if max_w:
            bpy.context.view_layer.update()
            width = obj.dimensions.x
            if width > max_w:
                curve.size = size * max_w / width
        return obj

    def clear(self):
        for obj in self.objects:
            data = obj.data
            bpy.data.objects.remove(obj)
            if isinstance(data, bpy.types.Curve):
                bpy.data.curves.remove(data)
            else:
                bpy.data.meshes.remove(data)
        self.objects = []
        self.z = 0.0


def _tshirt(c, cx, cy, s, color):
    pts = [(-0.18, 0.5), (-0.5, 0.32), (-0.38, 0.1), (-0.27, 0.16), (-0.27, -0.5),
           (0.27, -0.5), (0.27, 0.16), (0.38, 0.1), (0.5, 0.32), (0.18, 0.5), (0.0, 0.4)]
    c.poly([(cx + px * s, cy + py * s) for px, py in pts], color)


def _layout(c, spec):
    """Draw one sign template. Canvas origin is the sign center (x right, y up)."""
    W, H = c.w, c.h
    L, B = -W / 2, -H / 2
    t = spec["template"]
    lines = spec["lines"]
    X = lambda f: L + f * W  # noqa: E731
    Y = lambda f: B + f * H  # noqa: E731
    bg = "panel"
    if t == "exterior":
        c.text(lines[0], 0, Y(0.70), 0.40 * H, "gold", max_w=0.9 * W, bold=True)
        c.text(lines[1], 0, Y(0.36), 0.16 * H, "ink", max_w=0.92 * W, bold=True)
        c.rect(-0.12 * W, Y(0.235), 0.12 * W, Y(0.25), "gold")
        c.text(lines[2], 0, Y(0.12), 0.115 * H, "muted", max_w=0.9 * W)
    elif t in ("door", "exit"):
        if t == "exit":
            bg = "exit"
        c.text(lines[0], 0, Y(0.56), 0.42 * H, "ink", max_w=0.88 * W, bold=True)
        c.rect(-0.18 * W, Y(0.17), 0.18 * W, Y(0.22), "gold" if t == "door" else "ink")
    elif t == "room":
        c.rect(X(0.05), Y(0.15), X(0.065), Y(0.85), "gold")
        c.text(lines[0], X(0.11), Y(0.64), 0.17 * H, "muted", align="LEFT", max_w=0.84 * W)
        c.text(lines[1], X(0.11), Y(0.32), 0.24 * H, "ink", align="LEFT", max_w=0.84 * W, bold=True)
    elif t == "station":
        c.text(lines[0], X(0.11), 0, 0.56 * H, "gold", max_w=0.16 * W, bold=True)
        c.rect(X(0.215), Y(0.18), X(0.222), Y(0.82), "gold")
        c.text(lines[1], X(0.26), 0, 0.27 * H, "ink", align="LEFT", max_w=0.70 * W, bold=True)
    elif t == "panel":
        c.text(lines[0], 0, Y(0.80), 0.12 * H, "ink", max_w=0.86 * W, bold=True)
        c.rect(-0.12 * W, Y(0.69), 0.12 * W, Y(0.705), "gold")
        if len(lines) > 1:
            c.text(lines[1], 0, Y(0.50), 0.075 * H, "ink", max_w=0.86 * W)
        if len(lines) > 2:
            c.text(lines[2], 0, Y(0.30), 0.052 * H, "muted", max_w=0.86 * W)
    elif t == "poster":
        c.text(lines[0], 0, Y(0.88), 0.075 * H, "gold", max_w=0.8 * W, bold=True)
        c.outline(X(0.12), Y(0.18), X(0.88), Y(0.80), 0.008 * H, "muted")
        _tshirt(c, 0, Y(0.50), 0.55 * min(W, 0.62 * H), "muted")
        c.text(lines[1], 0, Y(0.10), 0.042 * H, "muted", max_w=0.8 * W)
    elif t == "tiles":
        c.text(lines[0], 0, Y(0.86), 0.10 * H, "ink", max_w=0.9 * W, bold=True)
        tiles = spec["tiles"]
        n = len(tiles)
        m, g = 0.05 * W, 0.025 * W
        tw = (W - 2 * m - (n - 1) * g) / n
        for k, label in enumerate(tiles):
            x0 = L + m + k * (tw + g)
            c.outline(x0, Y(0.2), x0 + tw, Y(0.74), 0.008 * H, "gold")
            c.text(label, x0 + tw / 2, Y(0.64), 0.06 * H, "ink", max_w=0.86 * tw, bold=True)
            c.text("image placeholder", x0 + tw / 2, Y(0.42), 0.042 * H, "muted", max_w=0.86 * tw)
        c.text(spec.get("note", ""), 0, Y(0.09), 0.05 * H, "muted", max_w=0.9 * W)
    elif t == "whiteboard":
        bg = "whiteboard"
        c.text(lines[0], 0, Y(0.91), 0.075 * H, "whiteboard_ink", max_w=0.9 * W, bold=True)
        heads = spec["tiles"]
        n = len(heads)
        m = 0.03 * W
        cw = (W - 2 * m) / n
        c.rect(L + m, Y(0.70), L + W - m, Y(0.706), "gold")
        for k, label in enumerate(heads):
            x0 = L + m + k * cw
            if k:
                c.rect(x0 - 0.002 * W, Y(0.08), x0 + 0.002 * W, Y(0.81), "muted")
            words = label.split(" ", 1)
            c.text(words[0], x0 + cw / 2, Y(0.79) if len(words) > 1 else Y(0.76), 0.045 * H, "whiteboard_ink",
                   max_w=0.88 * cw, bold=True)
            if len(words) > 1:
                c.text(words[1], x0 + cw / 2, Y(0.735), 0.045 * H, "whiteboard_ink", max_w=0.88 * cw, bold=True)
    elif t == "screen":
        bg = "screen"
        c.text(lines[0], 0, Y(0.64), 0.20 * H, "gold", max_w=0.6 * W, bold=True)
        c.rect(-0.14 * W, Y(0.505), 0.14 * W, Y(0.512), "gold")
        c.text(lines[1], 0, Y(0.42), 0.08 * H, "ink", max_w=0.85 * W)
        c.text(lines[2], 0, Y(0.28), 0.052 * H, "muted", max_w=0.85 * W)
    elif t == "screen_small":
        bg = "screen"
        c.text(lines[0], 0, Y(0.68), 0.13 * H, "ink", max_w=0.86 * W, bold=True)
        c.text(lines[1], 0, Y(0.45), 0.10 * H, "gold", max_w=0.86 * W)
        c.text(lines[2], 0, Y(0.25), 0.075 * H, "muted", max_w=0.86 * W)
    elif t == "card":
        bg = "ink"
        c.rect(L, Y(0.9), L + W, Y(1.0), "gold")
        c.text(lines[0], 0, Y(0.68), 0.16 * H, "panel", max_w=0.86 * W, bold=True)
        c.text(lines[1], 0, Y(0.42), 0.10 * H, "panel", max_w=0.86 * W)
        c.text(lines[2], 0, Y(0.24), 0.10 * H, "panel", max_w=0.86 * W)
    elif t == "swatch":
        bg = "swatch"
        c.outline(X(0.05), Y(0.07), X(0.95), Y(0.93), 0.012 * H, "panel")
        c.text(lines[0], 0, Y(0.6), 0.15 * H, "panel", max_w=0.8 * W, bold=True)
        c.text(lines[1], 0, Y(0.36), 0.10 * H, "panel", max_w=0.8 * W)
    else:
        raise ValueError(f"unknown sign template {t}")
    return bg


def generate_textures(p2: dict, requests: dict, out_dir_rel: str) -> dict:
    """Render every requested texture; returns {key: {"image", "path", "size_m", "resolution"}}."""
    scene = bpy.context.scene
    out_dir = vu.project_path(out_dir_rel)
    out_dir.mkdir(parents=True, exist_ok=True)
    pal = p2["sign_palette"]
    saved = (scene.render.engine, scene.camera)
    scene.render.engine = "BLENDER_WORKBENCH"
    shading = scene.display.shading
    shading.light = "FLAT"
    shading.color_type = "OBJECT"
    shading.show_shadows = False
    shading.show_cavity = False
    shading.show_object_outline = False
    scene.display.render_aa = "16"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("_sg_world")
    scene.world = world
    cam_data = bpy.data.cameras.new("_sg_cam")
    cam_data.type = "ORTHO"
    cam_data.sensor_fit = "HORIZONTAL"
    cam = bpy.data.objects.new("_sg_cam", cam_data)
    cam.location = (0, 0, 10)
    scene.collection.objects.link(cam)
    scene.camera = cam
    results = {}
    for key in sorted(requests):
        w, h = requests[key]
        spec = p2["sign_content"][key]
        rx, ry = texture_resolution(spec["template"], w, h)
        ratio = (h * rx) / (w * ry)
        if ratio >= 1:
            scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = 1.0, ratio
        else:
            scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = 1.0 / ratio, 1.0
        scene.render.resolution_x, scene.render.resolution_y = rx, ry
        scene.render.resolution_percentage = 100
        cam_data.ortho_scale = w
        canvas = _Canvas(scene, w, h, pal)
        bg = _layout(canvas, spec)
        world.color = _lin(pal[bg])
        path = out_dir / f"VAIC_{key}.png"
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        canvas.clear()
        img = bpy.data.images.load(str(path), check_existing=False)
        img.name = f"VAIC_TEX_{key}"
        img.pack()
        results[key] = {"image": img, "path": f"{out_dir_rel}/VAIC_{key}.png", "size_m": [w, h],
                        "resolution": [rx, ry], "template": spec["template"], "lines": spec["lines"]}
    bpy.data.objects.remove(cam)
    bpy.data.cameras.remove(cam_data)
    bpy.data.worlds.remove(world)
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1.0
    scene.render.engine, scene.camera = saved[0], None
    return results


# --------------------------------------------------------------------------
# Display materials and sign objects
# --------------------------------------------------------------------------

def display_material(key: str, textures: dict):
    name = f"VAIC_Display_{key}"
    mat = bpy.data.materials.get(name)
    if mat is not None:
        return mat
    tex = textures[key]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    img = nt.nodes.new("ShaderNodeTexImage")
    img.name = img.label = "VAIC_Replaceable_Content"
    img.image = tex["image"]
    img.interpolation = "Linear"
    img.extension = "CLIP"
    nt.links.new(img.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.35 if tex["template"].startswith("screen") else 0.6
    strength = EMISSIVE.get(tex["template"], 0.0)
    if strength:
        nt.links.new(img.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = strength
    mat.diffuse_color = (0.5, 0.5, 0.5, 1.0)
    mat["vaic_material"] = True
    mat["vaic_display_content"] = key
    mat["vaic_replaceable"] = True
    return mat


def place_signs(interior, base_mat="VAIC_Metal_Charcoal"):
    """Flat wall signs: origin on the mounting surface, face toward the configured facing."""
    placed = []
    for s in interior.p2["signage"]:
        w, h = s["size"]
        depth = s.get("depth", 0.03)
        disp = interior.display_mat(s["content"])
        kit = Kit([base_mat])
        kit.box((-w / 2, 0.0, -h / 2), (w / 2, depth, h / 2), base_mat, front=disp)
        mesh = interior.mesh(f"Sign_{s['object_id']}", lambda k=kit: k)
        lines = interior.p2["sign_content"][s["content"]]["lines"]
        placed.append(interior.place(
            s["object_id"], mesh, "signage", tuple(s["center"]), s["facing"], "sign", s["room"],
            "Phase 2 signage schedule (config/phase2.json)", label=" / ".join(lines),
            station=s.get("station"), component=s.get("component", "sign"), mount="wall",
            origin="mounting_surface_center", display_content=s["content"], sign_size=[w, h], sign_depth=depth))
    return placed
