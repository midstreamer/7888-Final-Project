"""Negative tests: confirm the validator detects deliberately injected defects.

    blender -b models/VAIC_Shell.blend --factory-startup --python tests/test_validator_negative.py

Defects are applied in memory only; the model file is never saved.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import validate_model as vm  # noqa: E402
import vaic_utils as vu  # noqa: E402


def statuses(res, category, check_prefix):
    return [i["status"] for i in res.items if i["category"] == category and i["check"].startswith(check_prefix)]


def run(name, mutate, restore, check, category, check_prefix):
    env = vu.load_environment()
    objs = {k: o for k, o in vm.shell_objects().items() if o["vaic_role"] != "context"}
    vm.set_doors(objs, {})
    mutate(objs)
    bpy.context.view_layer.update()
    res = vm.Results()
    check(res, env, objs)
    restore(objs)
    bpy.context.view_layer.update()
    got = statuses(res, category, check_prefix)
    ok = vm.FAIL in got
    print(f"[NEGATIVE] {'DETECTED' if ok else 'MISSED  '} {name}: {got}")
    return ok


def shift(obj_name, delta):
    def mutate(objs):
        objs[obj_name].location += Vector(delta)
    def restore(objs):
        objs[obj_name].location -= Vector(delta)
    return mutate, restore


def main():
    tol = vu.load_environment()["validation"]["tolerance"]
    results = []

    m, r = shift("P01", (0, -0.1, 0))
    results.append(run("partition pushed into south wall", m, r,
                       lambda res, env, objs: vm.check_overlaps(res, env, objs, "test"), "Overlaps", "No unintended"))

    def block_d02(objs):
        objs["D02"]["_saved_open"] = list(objs["D02"]["vaic_open_location"])
        objs["D02"]["vaic_open_location"] = list(objs["D02"]["vaic_closed_location"])
    def unblock_d02(objs):
        objs["D02"]["vaic_open_location"] = objs["D02"]["_saved_open"]
        del objs["D02"]["_saved_open"]
    results.append(run("D02 panel does not slide open", block_d02, unblock_d02,
                       lambda res, env, objs: vm.check_door_openings(res, env, objs, tol), "Doors", "D02 opening unobstructed"))
    results.append(run("D02 stuck closed blocks lecture-to-lab route", block_d02, unblock_d02,
                       lambda res, env, objs: vm.check_circulation(res, env, objs), "Circulation", "Lecture-to-laboratory"))

    m, r = shift("W01-LOW", (0, 0, 0.6))
    results.append(run("wall segment intruding into W01 opening", m, r,
                       lambda res, env, objs: vm.check_windows(res, env, objs, tol), "Windows", "W01 genuine"))

    m, r = shift("R01", (0, 0, 0.05))
    results.append(run("roof lifted off the walls", m, r,
                       lambda res, env, objs: vm.check_ceiling_roof(res, env, objs, tol), "Roof", "Roof slab extents"))

    m, r = shift("EAST", (0.3, 0, 0))
    results.append(run("east wall moved outside footprint", m, r,
                       lambda res, env, objs: vm.check_walls(res, env, objs, tol), "Dimensions", "Exterior walls lie inside"))

    print(f"[NEGATIVE] {sum(results)}/{len(results)} injected defects detected")
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
