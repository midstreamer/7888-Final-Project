"""Digital Apparel Design Lecture Studio (room 01) interior.

Places every Lecture row of the coordinate schedule (desks, chairs, instructor
furniture, mannequins, shelving, plants, displays, posters) and builds the
media board: a dark metal bezel and floor stand (object ``L01``) plus an
independent 16:9 screen mesh ``L01_Media_Board_Screen`` with its own UVs and a
replaceable content material.
"""
from __future__ import annotations

import furniture as fu
from meshkit import Kit

BLACK = "VAIC_Metal_Black"
SCREEN_DEPTH = 0.02


def media_board_frame(sw, sh, z0, depth, stand_depth):
    """Local frame: origin floor center, front (+Y) faces the audience."""
    k = Kit([BLACK, fu.CHAR])
    b = 0.05
    yf = depth / 2
    screen_back = yf - 0.01 - SCREEN_DEPTH
    x0, x1 = -sw / 2, sw / 2
    z1 = z0 + sh
    k.box((x0 - b, -depth / 2, z1), (x1 + b, yf, z1 + b), BLACK)
    k.box((x0 - b, -depth / 2, z0 - b), (x1 + b, yf, z0), BLACK)
    k.box((x0 - b, -depth / 2, z0), (x0, yf, z1), BLACK)
    k.box((x1, -depth / 2, z0), (x1 + b, yf, z1), BLACK)
    k.box((x0, -depth / 2, z0), (x1, screen_back, z1), BLACK)
    for px in (-1.8, 1.8):
        k.box((px - 0.04, -depth / 2 - 0.08, 0.06), (px + 0.04, -depth / 2, z1 - 0.1), fu.CHAR)
        k.box((px - 0.05, -stand_depth / 2, 0.0), (px + 0.05, stand_depth / 2, 0.06), fu.CHAR)
    return k, screen_back


def build_media_board(interior, row):
    p2 = interior.p2
    sw, sh = p2["validation"]["media_board_size"]
    facing = interior.facing(row)
    cx, cy, _ = row.center
    _w, stand_d, total_h = interior.local_dims(row, facing)
    z0 = total_h - 0.05 - sh
    depth = 0.18
    kit, screen_back = media_board_frame(sw, sh, z0, depth, stand_d)
    frame_mesh = interior.mesh("MediaBoard_Frame", lambda: kit)
    frame = interior.place("L01", frame_mesh, "media", (cx, cy, 0.0), facing, "furniture", row.room,
                           "CSV (Phase 2 corrected)", label="Media board bezel and floor stand", csv_id="L01",
                           station="LECTURE", component="media_board", row=row, mount="floor",
                           origin="floor_center")
    disp = interior.display_mat("media_board")
    sk = Kit([BLACK])
    sk.box((-sw / 2, -SCREEN_DEPTH / 2, -sh / 2), (sw / 2, SCREEN_DEPTH / 2, sh / 2), BLACK, front=disp)
    screen_mesh = interior.mesh("MediaBoard_Screen", lambda: sk)
    yc = screen_back + SCREEN_DEPTH / 2
    sign = -1 if facing == "S" else 1
    screen = interior.place("L01_Media_Board_Screen", screen_mesh, "media",
                            (cx, cy + sign * yc, z0 + sh / 2), facing, "media_screen", row.room,
                            "CSV (L01 active screen 4.80 x 2.70 m)", label="Replaceable 16:9 media screen",
                            csv_id="L01", station="LECTURE", component="media_screen", mount="L01",
                            origin="center", screen_size=[sw, sh], screen_aspect=round(sw / sh, 4),
                            display_content="media_board", replaceable_material=disp)
    return frame, screen


def build(interior):
    rows = [r for r in interior.rows.values() if r.room == "Lecture"]
    placed = []
    for row in sorted(rows, key=lambda r: r.line):
        if row.object_type == "media board":
            placed.extend(build_media_board(interior, row))
            continue
        coll = "media" if row.object_type in fu.WALL_MOUNTED else "lecture"
        obj = fu.place_row(interior, row, coll)
        obj["vaic_station"] = obj.get("vaic_station", "LECTURE")
        placed.append(obj)
    return placed
