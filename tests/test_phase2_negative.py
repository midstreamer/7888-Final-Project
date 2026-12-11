"""Phase 2 negative tests: the validator must detect deliberately injected interior defects.

    blender -b models/VAIC_Furnished.blend --factory-startup --python tests/test_phase2_negative.py

Each scenario reopens the clean furnished model, injects one defect in memory,
runs the relevant Phase 2 checks and requires the expected FAIL. A control run
on the unmodified model must show the same checks without FAIL. The model file
is never saved. Results: docs/phase2_negative_test_results.json.
"""
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import validate_model as vm  # noqa: E402
import validate_phase2 as v2  # noqa: E402
import vaic_utils as vu  # noqa: E402

BLEND = ROOT / "models" / "VAIC_Furnished.blend"
RESULTS = "docs/phase2_negative_test_results.json"


def reopen():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND))
    bpy.context.view_layer.update()


def objects_of(csv_id):
    return [o for o in bpy.data.objects if o.get("vaic_csv_id") == csv_id]


def move_group_center(csv_id, x, y):
    objs = objects_of(csv_id)
    lo = [min(v2.wb(o)[0][i] for o in objs) for i in range(2)]
    hi = [max(v2.wb(o)[1][i] for o in objs) for i in range(2)]
    d = Vector((x - (lo[0] + hi[0]) / 2, y - (lo[1] + hi[1]) / 2, 0.0))
    for o in objs:
        o.location += d
    return f"{csv_id} ({len(objs)} object(s)) moved by ({d.x:+.2f}, {d.y:+.2f}) to center ({x:.2f}, {y:.2f})"


# ---------------- defects ----------------

def obstructed_exit():
    return move_group_center("B05", 21.0, 1.0)


def d02_blocked():
    g = vm.door_geometry(bpy.data.objects["D02"])
    cx = g["wc"] if g["thin"] == 0 else (g["u0"] + g["u1"]) / 2
    cy = g["wc"] if g["thin"] == 1 else (g["u0"] + g["u1"]) / 2
    return move_group_center("BC11", cx, cy) + " (D02 threshold)"


def missing_station():
    gone = [o for o in bpy.data.objects if o.get("vaic_station") == "S2"]
    names = sorted(o.name for o in gone)
    for o in gone:
        bpy.data.objects.remove(o, do_unlink=True)
    return f"deleted {len(names)} Station 2 objects ({', '.join(names[:6])}…)"


def wrong_board():
    scr = bpy.data.objects["L01_Media_Board_Screen"]
    scr.scale = (1.1, 1.0, 1.1)
    return "L01_Media_Board_Screen scaled x1.1 in width and height (5.28 x 2.97 m)"


def door_pocket():
    o = objects_of("S4P")[0]
    mn, mx = v2.wb(o)
    d = 0.2 - (mn.y + mx.y) / 2
    for ob in objects_of("S4P"):
        ob.location.y += d
    return f"S4P center moved to Y 0.200 (back face Y {mn.y + d:.3f}, 0.125 m into the D03 pocket wall)"


def inaccessible_mannequin():
    m = bpy.data.objects["S4B"]
    c = m.location
    bm = bmesh.new()
    segs, r0, r1, h = 32, 0.55, 0.75, 1.2
    rings = [[bm.verts.new((c.x + r * math.cos(2 * math.pi * k / segs), c.y + r * math.sin(2 * math.pi * k / segs), z))
              for k in range(segs)] for r, z in ((r1, 0), (r1, h), (r0, h), (r0, 0))]
    for a in range(4):
        b = (a + 1) % 4
        for k in range(segs):
            t = (k + 1) % segs
            bm.faces.new((rings[a][k], rings[a][t], rings[b][t], rings[b][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("TEST_Ring")
    bm.to_mesh(me)
    bm.free()
    ring = bpy.data.objects.new("TEST-RING-S4B", me)
    for k, v in {"vaic_id": "TEST-RING-S4B", "vaic_role": "furniture", "vaic_layer": "interior",
                 "vaic_room": "Lab"}.items():
        ring[k] = v
    bpy.context.scene.collection.objects.link(ring)
    return f"closed ring barrier (r {r0}-{r1} m, {h} m high) placed around S4B"


SCENARIOS = [
    ("Obstructed emergency exit (B05 cabinet in front of D03)", obstructed_exit,
     [v2.check_clearances, v2.check_circulation],
     [("Doorway and emergency clearance", "Emergency exit approach zone")]),
    ("D02 blocked (BC11 chair in the doorway)", d02_blocked,
     [v2.check_clearances, v2.check_collisions],
     [("Doorway and emergency clearance", "D02 threshold clear")]),
    ("Missing station (Station 2 deleted)", missing_station,
     [v2.check_inventory],
     [("Inventory: laboratory stations", "S2 "), ("Inventory: laboratory stations", "Four stations present")]),
    ("Incorrect media board dimensions (screen x1.1)", wrong_board,
     [v2.check_media_board],
     [("Media board", "Screen dimensions")]),
    ("Door-pocket intersection (S4P pushed into the D03 pocket)", door_pocket,
     [v2.check_door_sweep, v2.check_placement],
     [("Door sweep", "D03 full travel"), ("Placement", "S4P surface-mounted")]),
    ("Inaccessible mannequin (ring barrier around S4B)", inaccessible_mannequin,
     [v2.check_circulation],
     [("Circulation", "S4B maneuvering space")]),
]


def run_checks(checks):
    ctx = v2.Ctx()
    res = vm.Results()
    for chk in checks:
        chk(res, ctx)
    return res


def matching(res, expect):
    out = {}
    for cat, prefix in expect:
        hits = [i for i in res.items if i["category"] == cat and i["check"].startswith(prefix)]
        out[f"{cat} :: {prefix.strip()}"] = hits
    return out


def main():
    t0 = time.time()
    records, all_ok = [], True
    for name, mutate, checks, expect in SCENARIOS:
        reopen()
        control = matching(run_checks(checks), expect)
        control_ok = all(h and all(i["status"] != v2.FAIL for i in h) for h in control.values())
        reopen()
        what = mutate()
        bpy.context.view_layer.update()
        res = run_checks(checks)
        got = matching(res, expect)
        detected = all(any(i["status"] == v2.FAIL for i in h) for h in got.values())
        other_fails = [f"{i['category']} :: {i['check']}" for i in res.items if i["status"] == v2.FAIL
                       and not any(i in h for h in got.values())]
        ok = detected and control_ok
        all_ok &= ok
        rec = {"scenario": name, "defect": what, "status": "PASS" if ok else "FAIL",
               "control_clean": control_ok, "detected": detected,
               "expected_fail": {k: [f"{i['status']}: {i['detail']}" for i in h] for k, h in got.items()},
               "additional_fail_checks": other_fails}
        records.append(rec)
        print(f"[NEGATIVE-P2] {'DETECTED' if ok else 'MISSED  '} {name}")
        for k, h in got.items():
            for i in h:
                print(f"    {i['status']:<8} {k} :: {i['detail'][:160]}")
        if other_fails:
            print(f"    also FAIL: {other_fails}")
    vu.write_json(RESULTS, {"blend": str(BLEND.relative_to(ROOT)), "seconds": round(time.time() - t0, 1),
                            "summary": f"{sum(r['status'] == 'PASS' for r in records)}/{len(records)} injected defects detected",
                            "note": "Defects injected in memory after reopening the clean model; the file is never saved.",
                            "scenarios": records})
    print(f"[NEGATIVE-P2] {sum(r['status'] == 'PASS' for r in records)}/{len(records)} injected defects detected "
          f"({time.time() - t0:.0f} s)")
    sys.exit(0 if all_ok else 1)


main()
