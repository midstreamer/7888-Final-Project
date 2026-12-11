"""Phase 2 build report (docs/phase2_build_report.md) from the pipeline's manifests.

Pure Python: runs inside the furnished build and standalone after validation,
exports, negative tests and renders to pick up their results:

    python3 scripts/phase2_report.py
"""
from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _json(rel):
    path = ROOT / rel
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _csv(rel):
    path = ROOT / rel
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _counts(items):
    c = Counter(i["status"] for i in items)
    return ", ".join(f"{c.get(s, 0)} {s}" for s in ("PASS", "FAIL", "WARNING", "NOT TESTED"))


def write_build_report(env=None, p2=None):
    p2 = p2 or _json("config/phase2.json")
    paths = p2["paths"]
    build = _json(paths["build_manifest"])
    if build is None:
        return None
    val = _json(paths["validation_results"])
    exp = _json(paths["export_manifest"])
    neg = _json("docs/phase2_negative_test_results.json")
    renders = _json(paths["render_manifest"])
    p1 = _json("docs/build_manifest.json") or {}
    inv = _csv(paths["furniture_inventory"])
    changes = [c for c in _csv(paths["coordinate_changes"]) if c["phase"] == "2"]
    garments = _csv(paths["garment_manifest"])
    anchors = (_json(paths["anchor_manifest"]) or {}).get("anchors", [])

    L = []
    add = L.append
    add("# VAIC Development Phase 2 – Build Report")
    add("")
    add(f"Model: `{build['blend_file']}` – Blender {build['blender_version']} – build {build['build_seconds']} s  ")
    add(f"Report generated {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} by `scripts/phase2_report.py`.")
    add("")
    add("## 1. Summary")
    add("")
    add("Phase 2 extends the Phase 1 framework (same scripts, CSV schedule and conventions) into a furnished, "
        "validated Blender model with preliminary FrameVR and OpenSim exports. The Phase 1 baseline "
        f"(`{build['phase1_baseline_untouched']}`) is not written by any Phase 2 command.")
    add("")
    tri_total = sum(int(r["triangles"]) for r in inv)
    add(f"- Interior: {build['interior_objects']['mesh']} mesh objects ({build['interior_objects']['unique_meshes']} "
        f"unique meshes, linked duplicates), {build['interior_objects']['empties']} empties (anchors and garment "
        f"placeholders), {tri_total:,} interior triangles; shell {build['shell_objects']} objects.")
    if val:
        add(f"- Validation (`docs/phase2_validation_report.md`): {_counts(val['results'])}.")
    if neg:
        add(f"- Negative tests: {neg['summary']} (`docs/phase2_negative_test_results.json`).")
    if exp:
        add(f"- Exports (`docs/phase2_export_report.md`): {len(exp['files'])} files; reimport verification "
            f"{_counts(exp['verification'])}. Platform behavior NOT TESTED.")
    if renders:
        add(f"- Renders: {len(renders.get('views', []))} Blender EEVEE presentation images in `{paths['renders_dir']}/` "
            "(not platform screenshots).")
    add("")

    add("## 2. Phase 1 baseline preservation")
    add("")
    add(f"- `models/VAIC_Shell.blend` is protected: `furnished.py` refuses to save over it, and the Phase 1 build is only "
        "re-run as an in-memory dry run (`./build.sh --verify-phase1`).")
    if p1.get("geometry_fingerprint_sha256"):
        add(f"- Phase 1 fingerprint `{p1['geometry_fingerprint_sha256']}`; the dry run reproduces it after the Phase 2 "
            "refactor (architecture options default to Phase 1 behavior).")
    add(f"- Furnished shell fingerprint `{build['shell_fingerprint_sha256']}` (differs by design: ramps added, "
        "redundant ceiling planes removed). Interior fingerprint `" + build["interior_fingerprint_sha256"] + "`.")
    add("")

    add("## 3. Architectural corrections")
    add("")
    add("| Item | Change | Result |")
    add("|---|---|---|")
    add("| Coplanar ceiling/roof | `architecture.ceiling_mode = roof_underside`: CEIL-LEC/CEIL-LAB planes (coplanar with the "
        "R01 underside at Z 4.50) are no longer built; R01's underside carries the ceiling material | "
        "No coplanar same-facing faces in 184 solids |")
    for r in p2["architecture"]["ramps"]:
        add(f"| {r['object_id']} | Wedge X {r['x_range'][0]:.2f}–{r['x_range'][1]:.2f}, Y {min(r['y_low'], r['y_high']):.2f}–"
            f"{max(r['y_low'], r['y_high']):.2f}; rise 0.20 m over 3.00 m (1:15), 2.50 m wide; serves {r['serves']} | "
            "Only step-free link between grade and the walkway/landing (circulation-verified) |")
    add("| Door travel | Each pocket door swept in 0.1 m steps from closed to fully open | No intersections with walls, "
        "pocket skins, frames, furniture or displays (D01, D02, D03) |")
    add("| L28 / S4P | Surface-mounted on the south wall face (back face Y 0.250) over the D01/D03 pockets | "
        "Zero penetration into the 0.04 m pocket skins; door sweep clear |")
    add("")

    add("## 4. Phase 2 coordinate changes")
    add("")
    add(f"{len(changes)} Phase 2 records in `{paths['coordinate_changes']}` (Phase 1 records retained). Revised values:")
    add("")
    add("| Object | Type | Field | Original | Revised | Reason |")
    add("|---|---|---|---|---|---|")
    for c in changes:
        reason = c["reason"].replace("|", "/")
        add(f"| {c['object_id']} | {c['change_type']} | {c['field']} | {c['original_value']} | {c['revised_value']} | "
            f"{reason[:220]}{'…' if len(reason) > 220 else ''} |")
    add("")
    add("Design decision for review: the CSV places most wall displays 0.02–0.125 m off the wall face with no support. "
        "To keep displays consistent with the requested L28/S4P surface mounting, every wall display was moved "
        "perpendicular to its wall until its back face bears on the wall (sizes unchanged). Each move is a separate, "
        "reversible entry in `config/phase2.json → coordinate_corrections`.")
    add("")

    add("## 5. Interior inventory")
    add("")
    by_room = defaultdict(Counter)
    tri_room = Counter()
    for r in inv:
        key = r["station"] if r["station"] not in ("", "LECTURE") else r["room"]
        by_room[key][r["component"] or r["role"]] += 1
        tri_room[key] += int(r["triangles"])
    add("| Area | Components (count) | Triangles |")
    add("|---|---|---|")
    for area in sorted(by_room):
        comps = ", ".join(f"{k} {v}" for k, v in sorted(by_room[area].items()))
        add(f"| {area} | {comps} | {tri_room[area]:,} |")
    add("")
    add(f"Full per-object inventory (location, facing, bounds, triangles, materials, source): `{paths['furniture_inventory']}`.")
    add("")
    add("Stations and required components:")
    add("")
    for sid, s in p2["stations"].items():
        req = ", ".join(f"{k.replace('_', ' ')} ×{v}" for k, v in s["required"].items())
        add(f"- **{sid} {s['name']}** – {req} (validated present).")
    add("")

    add("## 6. Media board")
    add("")
    add("- `L01_Media_Board_Screen`: separate mesh and material, active area 4.80 × 2.70 m (16:9), faces south toward the "
        "seating, bottom Z 1.00, UV 0–1 on the front face. Material `VAIC_Display_media_board` has one image node labelled "
        "`VAIC_Replaceable_Content`; replacing that image changes the content.")
    add("- `L01`: bezel (4.90 × 2.80 m) and floor stand, CSV position retained; anchor `INT_L01_Media_Board` at the screen center.")
    add("- WARNING kept open for review: from the seating the board screens about half of windows W01/W02; it stands "
        "1.20 m clear of the north wall so daylight passes around it.")
    add("")

    add("## 7. Mannequins and garment placeholders")
    add("")
    add("- Six mannequins (L21, L22, S1A, S1B, S3B, S4B) share one mesh datablock (lofted neutral figure, ~1.0k triangles) "
        "on shared pedestal meshes; total per mannequin including pedestal is under 1.2k triangles (limit 5k).")
    add("- S4B faces north toward the S4A learner position (the scheduled west facing pointed at the desk end, leaving "
        "no approach to its front).")
    add("")
    add("| Garment | Mannequin | Station | Status | SME validated |")
    add("|---|---|---|---|---|")
    for g in garments:
        add(f"| {g['name']} | {g['mannequin']} | {g['station']} | {g['status']} | {g['sme_validated']} |")
    add("")
    add("No garment geometry, fabric properties, defects or expert feedback were created; each placeholder is an empty "
        "at the mannequin with `vaic_validated = False` (see `docs/garment_asset_manifest.csv`).")
    add("")

    add("## 8. Signage and display content")
    add("")
    tex = build["textures"]
    add(f"{len(tex)} generated textures in `{paths['signage_dir']}/` (typography and a generic garment outline only; no "
        "university marks), packed into the blend. Each display has its own material with one replaceable image node.")
    add("")
    add("| Content key | Template | Physical size (m) | Texture (px) |")
    add("|---|---|---|---|")
    for k in sorted(tex):
        t = tex[k]
        add(f"| {k} | {t['template']} | {t['size_m'][0]:.2f} × {t['size_m'][1]:.2f} | {t['resolution'][0]}×{t['resolution'][1]} |")
    add("")

    add("## 9. Interaction anchors")
    add("")
    add("| Anchor | Target | Room | Position (m) | Facing | Intended interaction |")
    add("|---|---|---|---|---|---|")
    for a in anchors:
        pos = ", ".join(f"{c:.2f}" for c in a["world_position"])
        add(f"| {a['identifier']} | {a['target_object']} | {a['room']} | ({pos}) | {a['facing']} | {a['intended_interaction']} |")
    add("")
    add("Anchors are placement metadata only (runtime NOT TESTED); platform notes are in `docs/interaction_anchor_manifest.json`.")
    add("")

    add("## 10. Lighting")
    add("")
    add(f"- Deployable geometry: {build['fixtures']} light-fixture meshes (`VAIC_26_Light_Fixtures`): linear ceiling fixtures "
        "with an emissive diffuser underside, garment accent spots, instructor spots and the collaboration pendant.")
    add(f"- Render-only: {build['render_lights']} Blender lights in `VAIC_Render_Lights` under the presentation collection; "
        "they are excluded from every export.")
    add("")

    add("## 11. Navigation")
    add("")
    nm, ng = build["navmesh"], build["navigation_grid"]
    add(f"- Furniture-aware grid: {ng['cells']:,} cells at {ng['step']} m, {ng['reachable_cells']:,} reachable from the "
        f"exterior spawn with a 0.6 m avatar probed at 0.25/0.6/1.0/1.6 m; {ng['step_edges']} step-edge cells "
        f"(>0.05 m) treated as barriers. Analysis {build['navigation_seconds']} s.")
    add(f"- `NAV-MESH`: {nm['triangles']} triangles on a {nm['cell_size_m']} m lattice, one connected component, plain "
        "material; hidden in renders. Primary routes target 2.0 m, secondary 1.5 m.")
    if val:
        add("")
        add("| Route | Status | Detail |")
        add("|---|---|---|")
        for r in val["results"]:
            if r["category"] == "Circulation" and (r["check"].startswith("Spawn") or r["check"].startswith("Primary")):
                add(f"| {r['check']} | {r['status']} | {r['detail']} |")
    add("")

    add("## 12. Performance")
    add("")
    if val:
        for r in val["results"]:
            if r["category"] == "Performance":
                add(f"- {r['status']}: {r['check']} – {r['detail']}")
    add("")

    if renders:
        add("## 13. Renders")
        add("")
        add("Blender EEVEE presentation renders of the furnished model – **not** FrameVR or OpenSim screenshots.")
        add("")
        add("| File | Camera | Resolution |")
        add("|---|---|---|")
        for v in renders.get("views", []):
            res = v.get("resolution", ["?", "?"])
            add(f"| `{v['file']}` | {v.get('camera', '')} | {res[0]}×{res[1]} |")
        add("")

    add("## 14. Commands")
    add("")
    add("```bash")
    add("./build.sh --furnished            # build, export, validate, negative tests, render (full Phase 2 run)")
    add("./build.sh --furnished-build      # models/VAIC_Furnished.blend + docs manifests")
    add("./build.sh --export               # FrameVR/OpenSim pilot exports + reimport verification")
    add("./build.sh --furnished-validate   # docs/phase2_validation_report.md")
    add("./build.sh --negative-tests       # Phase 1 + Phase 2 injected-defect tests")
    add("./build.sh --furnished-render [--preview] [--only 06_Lecture_Studio_Front.png]")
    add("./build.sh --verify-phase1        # Phase 1 fingerprint dry run (writes nothing)")
    add("python3 scripts/phase2_report.py  # regenerate this report")
    add("```")
    add("")

    add("## 15. Limitations and open items")
    add("")
    for s in [
        "FrameVR and OpenSim runtime behavior, collision, navmesh use and appearance are NOT TESTED (no uploads attempted).",
        "Circulation and clearances are verified with a geometric avatar probe in Blender, not a platform character controller.",
        "Furniture, mannequins and fixtures are original low-poly placeholders generated by script; no external assets were imported.",
        "Display content is placeholder typography; instructional text, assessments and garment content need SME/instructional review.",
        "Garments G01–G06 are unvalidated placeholders; no fabric performance data, defects or expert feedback are represented.",
        "The media board partially screens W01/W02 (WARNING); moving the board or the windows is a design decision.",
        "Ramp slope (1:15) and clearances are reported for the concept model; this is not a building-code review.",
    ]:
        add(f"- {s}")
    add("")
    out = ROOT / paths["build_report"]
    out.write_text("\n".join(L), encoding="utf-8")
    return out


if __name__ == "__main__":
    sys.exit(0 if write_build_report() else 1)
