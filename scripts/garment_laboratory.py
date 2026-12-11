"""Garment Evaluation Laboratory (room 02): four stations and the collaboration area.

Scheduled Lab rows are placed from the CSV; station accessories that the CSV
does not schedule (monitors, controls, sample trays, swatch and information
card placeholders, inspection mat) are derived here and sit on the scheduled
workstation tops. Every station object carries ``vaic_station`` and
``vaic_component`` so validation can count the required components. No
material properties, garment defects or assessment answers are represented.
"""
from __future__ import annotations

import furniture as fu
import signage
from meshkit import Kit

BLACK = "VAIC_Metal_Black"
CTRL = "VAIC_Control_Gold"
SWATCH_MAT = "VAIC_Swatch_Neutral"
MAT_MAT = "VAIC_Inspection_Mat"


def monitor_kit(disp, sw, sh):
    k = Kit([fu.CHAR, BLACK])
    k.box((-0.13, -0.1, 0.0), (0.13, 0.1, 0.015), fu.CHAR)
    k.box((-0.025, -0.03, 0.015), (0.025, 0.01, 0.2), fu.CHAR)
    k.box((-sw / 2, 0.01, 0.12), (sw / 2, 0.05, 0.12 + sh), BLACK, front=disp)
    return k


def control_kit():
    k = Kit([fu.CHAR, CTRL])
    k.box((-0.07, -0.05, 0.0), (0.07, 0.05, 0.025), fu.CHAR)
    k.cylinder(0.0, 0.0, 0.025, 0.04, 0.028, CTRL, segments=12)
    return k


def tray_kit(w, d):
    k = Kit([fu.CHAR])
    r, t = 0.015, 0.008
    k.box((-w / 2, -d / 2, 0.0), (w / 2, d / 2, t), fu.CHAR)
    k.box((-w / 2, -d / 2, t), (w / 2, -d / 2 + r, 0.03), fu.CHAR)
    k.box((-w / 2, d / 2 - r, t), (w / 2, d / 2, 0.03), fu.CHAR)
    k.box((-w / 2, -d / 2 + r, t), (-w / 2 + r, d / 2 - r, 0.03), fu.CHAR)
    k.box((w / 2 - r, -d / 2 + r, t), (w / 2, d / 2 - r, 0.03), fu.CHAR)
    return k


def swatch_kit(disp, sw, sh):
    k = Kit([SWATCH_MAT])
    k.box((-sw / 2, -sh / 2, 0.0), (sw / 2, sh / 2, 0.006), SWATCH_MAT, top=disp)
    return k


def card_kit(disp, cw, ch):
    k = Kit([fu.CHAR, fu.WHITE])
    k.box((-cw / 2, -0.03, 0.0), (cw / 2, 0.03, 0.012), fu.CHAR)
    k.box((-cw / 2, -0.004, 0.012), (cw / 2, 0.004, 0.012 + ch), fu.WHITE, front=disp)
    return k


def mat_kit(w, d):
    k = Kit([MAT_MAT])
    k.box((-w / 2, -d / 2, 0.0), (w / 2, d / 2, 0.006), MAT_MAT)
    return k


def _acc(interior, name, mesh, loc, facing, station, component, label, coll="lab", role="accessory", **extra):
    return interior.place(name, mesh, coll, loc, facing, role, "Lab", "Derived (station component)",
                          label=label, station=station, component=component, mount="workstation_top",
                          origin="base_center", **extra)


def build_station_accessories(interior):
    rows = interior.rows
    ctrl = interior.mesh("Station_Control", control_kit)
    sw, sh = signage.MONITOR_SCREEN

    s1 = rows["S1P"]
    top = s1.max[2]
    d1 = interior.display_mat("monitor_s1")
    m1 = interior.mesh("Monitor_S1", lambda: monitor_kit(d1, sw, sh))
    _acc(interior, "S1-MON", m1, (s1.center[0], s1.max[1] - 0.225, top), "S", "S1", "comparison_display",
         "Garment comparison monitor (CLO view placeholder)", display_content="monitor_s1")
    _acc(interior, "S1-CTRL", ctrl, (s1.min[0] + 0.6, s1.min[1] + 0.125, top), "S", "S1", "feedback_control",
         "Feedback control placeholder", role="control")

    s2 = rows["S2A"]
    top = s2.max[2]
    tray = interior.mesh("Sample_Tray", lambda: tray_kit(0.8, 0.5))
    cw, ch = signage.INFO_CARD
    xs = (s2.center[0] - 1.05, s2.center[0], s2.center[0] + 1.05)
    for letter, x in zip("ABC", xs):
        low = letter.lower()
        _acc(interior, f"S2-TRAY-{letter}", tray, (x, s2.min[1] + 0.425, top), "N", "S2", "sample_display_area",
             f"Material sample area {letter}")
        dsw = interior.display_mat(f"swatch_{low}")
        sm = interior.mesh(f"Swatch_{letter}", lambda d=dsw: swatch_kit(d, *signage.SWATCH))
        _acc(interior, f"S2-SWATCH-{letter}", sm, (x, s2.min[1] + 0.425, top + 0.008), "N", "S2",
             "swatch_placeholder", f"Fabric swatch placeholder {letter} (no material data)",
             display_content=f"swatch_{low}", material_data="none - pending SME validation")
        dcard = interior.display_mat(f"card_{low}")
        cm = interior.mesh(f"InfoCard_{letter}", lambda d=dcard: card_kit(d, cw, ch))
        _acc(interior, f"S2-CARD-{letter}", cm, (x, s2.max[1] - 0.295, top), "S", "S2", "info_card",
             f"Material information card {letter} (placeholder)", display_content=f"card_{low}")
        _acc(interior, f"S2-CTRL-{letter}", ctrl, (x, s2.min[1] + 0.095, top), "S", "S2", "selection_control",
             f"Material {letter} selection control placeholder", role="control")

    s3 = rows["S3A"]
    top = s3.max[2]
    mat = interior.mesh("Inspection_Mat", lambda: mat_kit(1.2, 0.6))
    _acc(interior, "S3-INSPECT", mat, (s3.center[0] - 0.3, s3.center[1] - 0.05, top), "N", "S3", "inspection_area",
         "Garment inspection area")
    _acc(interior, "S3-CTRL", ctrl, (s3.max[0] - 0.5, s3.max[1] - 0.2, top), "N", "S3", "feedback_control",
         "Feedback control placeholder", role="control")

    s4 = rows["S4A"]
    top = s4.max[2]
    d4 = interior.display_mat("monitor_s4")
    m4 = interior.mesh("Monitor_S4", lambda: monitor_kit(d4, sw, sh))
    _acc(interior, "S4-MON", m4, (s4.center[0] - 0.25, s4.min[1] + 0.25, top), "N", "S4", "workstation_monitor",
         "Independent evaluation monitor (workspace placeholder)", display_content="monitor_s4")
    _acc(interior, "S4-CTRL", ctrl, (s4.max[0] - 0.5, s4.max[1] - 0.25, top), "N", "S4", "submission_control",
         "Assessment submission control placeholder", role="control")


def build(interior):
    rows = [r for r in interior.rows.values() if r.room == "Lab"]
    placed = []
    for row in sorted(rows, key=lambda r: r.line):
        station = interior.station_of(row)
        coll = "collaboration" if station == "COLLAB" else "lab"
        placed.append(fu.place_row(interior, row, coll))
    build_station_accessories(interior)
    return placed
