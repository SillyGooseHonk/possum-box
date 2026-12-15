# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Build clean (no art) STEP models of the front/rear end plates from the panel DXFs.
# CadQuery solids, 1.5 mm 5052 aluminium, R4 corners, 82° countersinks on the OUTSIDE face.
#
# Coordinate system (right-handed; the default CAD TOP view (looking down -Z) IS the outside face view, same as the DXF):
#   origin = lower-left corner, +X right, +Y up, +Z points OUT of the enclosure (toward the viewer)
#   Z = 1.5 is the OUTSIDE (etched, countersunk) face = the face you see from the top;  Z = 0 is the INSIDE face
#   (Rev E and earlier had this flipped: outside = Z0, which mirrored the part and left the countersinks
#    on the face hidden from the DXF-style top view; JLCCNC cut them on the wrong side.)
#
# Requires CadQuery (build/cq-venv):
#   build/cq-venv/bin/python scripts/panels_step.py
from __future__ import annotations

import math
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
VENV_PY = os.path.abspath(os.path.join(ROOT, "..", "build", "cq-venv", "bin", "python"))
if os.path.exists(VENV_PY) and os.path.abspath(sys.executable) != VENV_PY:
    try:
        import cadquery  # noqa: F401
    except ImportError:
        os.execv(VENV_PY, [VENV_PY] + sys.argv)

import cadquery as cq
from cadquery import importers, exporters
import ezdxf
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle

OUT = os.path.abspath(os.path.join(ROOT, "..", "outputs", "panels_step"))
SRC = os.path.abspath(os.path.join(ROOT, "..", "outputs", "panels"))

# Hammond 1455N1201 end plate
PW, PH, THICK = 103.12, 53.09, 1.5
CORNER_R = 4.0           # mm, Hammond end-plate corner radius (measured from Hammond's drawing, see docs/BUILD_AND_ORDERING.md)
CSK_THRU = 4.19          # through-hole diameter, mm
CSK_HEAD = 5.84          # countersink diameter at the outside face, mm
CSK_ANGLE = 82.0         # included angle, degrees
# Official Hammond corner-hole centres (outside-view, origin lower-left)
CSK_EXPECTED = ((4.06, 3.81), (99.06, 3.81), (4.06, 49.28), (99.06, 49.28))
LAYER_KEEP = ("OUTLINE", "CUT", "EXISTING_HAMMOND")

HALF = math.radians(CSK_ANGLE / 2.0)
CONE_DEPTH = ((CSK_HEAD - CSK_THRU) / 2.0) / math.tan(HALF)   # ~0.949 mm
APEX_Z = (CSK_HEAD / 2.0) / math.tan(HALF)                    # ~3.360 mm
FRUSTUM_EXTRA = (math.pi * CONE_DEPTH / 3.0) * (
    (CSK_HEAD / 2.0) ** 2
    + (CSK_HEAD / 2.0) * (CSK_THRU / 2.0)
    + (CSK_THRU / 2.0) ** 2
) - math.pi * (CSK_THRU / 2.0) ** 2 * CONE_DEPTH

# Expected through-cut counts (outline excluded), must match the DXF
EXPECTED_CUTOUTS = {"front": 20, "rear": 70}


def _bbox_area(wire):
    bb = wire.BoundingBox()
    return (bb.xmax - bb.xmin) * (bb.ymax - bb.ymin)


def _centre(wire):
    bb = wire.BoundingBox()
    return ((bb.xmin + bb.xmax) / 2.0, (bb.ymin + bb.ymax) / 2.0)


def csk_centres_from_dxf(path):
    """Read the four EXISTING_HAMMOND Ø4.19 circles from the panel DXF."""
    doc = ezdxf.readfile(path)
    pts = []
    for e in doc.modelspace():
        if e.dxftype() == "CIRCLE" and e.dxf.layer == "EXISTING_HAMMOND":
            if abs(e.dxf.radius - CSK_THRU / 2.0) > 0.02:
                raise SystemExit(
                    f"{path}: unexpected Hammond hole radius {e.dxf.radius}"
                )
            pts.append((round(e.dxf.center.x, 4), round(e.dxf.center.y, 4)))
    if len(pts) != 4:
        raise SystemExit(f"{path}: expected 4 Hammond holes, got {len(pts)}")
    # Match the official centres (order-independent)
    leftover = list(CSK_EXPECTED)
    for x, y in pts:
        hit = None
        for i, (ex, ey) in enumerate(leftover):
            if math.hypot(x - ex, y - ey) <= 0.02:
                hit = i
                break
        if hit is None:
            raise SystemExit(f"{path}: unexpected Hammond hole at ({x}, {y})")
        leftover.pop(hit)
    return pts


def load_wires(dxf_path):
    wp = importers.importDXF(dxf_path, include=list(LAYER_KEEP))
    wires = wp.wires().vals()
    if not wires:
        raise SystemExit(f"no wires imported from {dxf_path}")
    wires = sorted(wires, key=_bbox_area, reverse=True)
    outline, cutouts = wires[0], wires[1:]
    bb = outline.BoundingBox()
    if abs(bb.xmin) > 1e-6 or abs(bb.ymin) > 1e-6:
        raise SystemExit(f"outline origin is ({bb.xmin}, {bb.ymin}), expected (0, 0)")
    if abs(bb.xmax - PW) > 1e-6 or abs(bb.ymax - PH) > 1e-6:
        raise SystemExit(
            f"outline size {bb.xmax - bb.xmin:.4f} x {bb.ymax - bb.ymin:.4f}, "
            f"expected {PW} x {PH}"
        )
    n_arc = sum(1 for e in outline.Edges() if e.geomType() == 'CIRCLE')
    if n_arc != 4:
        raise SystemExit(f'{dxf_path}: outline has {n_arc} arc edges, expected 4 R{CORNER_R} corners')
    for e in outline.Edges():
        if e.geomType() == 'CIRCLE' and abs(e.radius() - CORNER_R) > 1e-3:
            raise SystemExit(f'{dxf_path}: corner radius {e.radius():.4f} != {CORNER_R}')
    return outline, cutouts


def build_panel(outline, cutouts, csk_xy):
    """Extrude the DXF outline, punch every through-cutout, then add 82° csks."""
    face = cq.Face.makeFromWires(outline)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(0, 0, THICK))
    for w in cutouts:
        cutter = cq.Solid.extrudeLinear(
            cq.Face.makeFromWires(w), cq.Vector(0, 0, THICK + 2.0)
        ).translate((0, 0, -1.0))
        solid = solid.cut(cutter)
    vol_before_csk = solid.Volume()
    for x, y in csk_xy:
        # Cone opens at Z=THICK (OUTSIDE face) and tapers toward -Z (inside).
        # A short cap above Z=THICK keeps the outside face cut cleanly.
        cone = cq.Solid.makeCone(
            CSK_HEAD / 2.0, 0.0, APEX_Z, cq.Vector(x, y, THICK), cq.Vector(0, 0, -1)
        )
        cap = cq.Solid.makeCylinder(
            CSK_HEAD / 2.0, 1.0, cq.Vector(x, y, THICK), cq.Vector(0, 0, 1)
        )
        solid = solid.cut(cone).cut(cap)
    return solid, vol_before_csk


def _planar_face(solid, z, n_z):
    hits = []
    for f in solid.Faces():
        n = f.normalAt()
        c = f.Center()
        if abs(n.z - n_z) < 1e-6 and abs(c.z - z) < 1e-4:
            hits.append(f)
    if not hits:
        return None
    return max(hits, key=lambda f: f.Area())


def verify(side, solid, cutouts, csk_xy, vol_before_csk):
    """Bounding box, hole counts, volume and countersink point samples."""
    errors = []
    bb = solid.BoundingBox()
    for name, got, exp in (
        ("xmin", bb.xmin, 0.0),
        ("ymin", bb.ymin, 0.0),
        ("zmin", bb.zmin, 0.0),
        ("xmax", bb.xmax, PW),
        ("ymax", bb.ymax, PH),
        ("zmax", bb.zmax, THICK),
    ):
        if abs(got - exp) > 1e-4:
            errors.append(f"bbox {name}={got:.6f}, expected {exp}")

    n_cut = len(cutouts)
    n_exp = EXPECTED_CUTOUTS[side]
    if n_cut != n_exp:
        errors.append(f"DXF cutouts {n_cut}, expected {n_exp}")

    face_out = _planar_face(solid, THICK, 1.0)
    face_in = _planar_face(solid, 0.0, -1.0)
    if face_out is None or face_in is None:
        errors.append("could not find planar outside/inside faces")
        n_out = n_in = None
    else:
        n_out = len(face_out.Wires())
        n_in = len(face_in.Wires())
        # 1 outer wire + every through cutout
        if n_out != n_cut + 1:
            errors.append(f"outside-face wires {n_out}, expected {n_cut + 1}")
        if n_in != n_cut + 1:
            errors.append(f"inside-face wires {n_in}, expected {n_cut + 1}")
        # Outside openings at the 4 corners are Ø5.84, inside stay Ø4.19,
        # so the outside face area is smaller by 4 * pi * (R^2 - r^2).
        dA = 4.0 * math.pi * ((CSK_HEAD / 2.0) ** 2 - (CSK_THRU / 2.0) ** 2)
        if abs((face_in.Area() - face_out.Area()) - dA) > 0.05:
            errors.append(
                f"face area delta {face_in.Area() - face_out.Area():.3f}, expected {dA:.3f}"
            )

    dV = vol_before_csk - solid.Volume()
    if abs(dV - 4.0 * FRUSTUM_EXTRA) > 1e-4:
        errors.append(
            f"csk volume removed {dV:.6f}, expected {4.0 * FRUSTUM_EXTRA:.6f}"
        )

    def inside(p):
        return bool(solid.isInside(cq.Vector(*p)))

    # Metal check away from cutouts: 2 mm in from the left edge, mid-height
    # (the geometric centre of the rear plate falls inside an exhaust slot).
    if not inside((2.0, PH / 2.0, THICK / 2.0)):
        errors.append("left-margin mid-height point is not solid")
    r_open = CSK_HEAD / 2.0 - 0.08   # clearly inside the Ø5.84 opening
    r_seat = CSK_HEAD / 2.0 + 0.08   # clearly in metal on the outside face
    r_thru_in = CSK_THRU / 2.0 - 0.10
    r_thru_out = CSK_THRU / 2.0 + 0.10
    z_face = THICK - 0.05          # just below the OUTSIDE face (Z = THICK)
    z_thru = 0.25                  # near the INSIDE face (Z = 0)
    # Radius of the cone 0.05 mm below the outside face: R - 0.05 * tan(41°)
    r_cone_at_face = CSK_HEAD / 2.0 - 0.05 * math.tan(HALF)
    for (x, y) in csk_xy:
        samples = [
            (f"air above outside ({x},{y})", (x, y, THICK + 0.2), False),
            (f"csk axis z={z_face}", (x, y, z_face), False),
            (f"inside cone r={r_open:.2f} z={z_face}", (x + r_open, y, z_face), False),
            (f"metal outside cone r={r_seat:.2f} z={z_face}", (x + r_seat, y, z_face), True),
            (f"thru hole r={r_thru_in:.2f} z={z_thru}", (x + r_thru_in, y, z_thru), False),
            (f"metal beside thru r={r_thru_out:.2f} z={z_thru}", (x + r_thru_out, y, z_thru), True),
            (f"inside-face hole r=0 z=0.05", (x, y, 0.05), False),
            (f"inside-face metal r={r_thru_out:.2f}", (x + r_thru_out, y, 0.05), True),
            (f"INSIDE face has NO countersink: metal at r={CSK_THRU/2+0.30:.2f} z=0.05", (x + CSK_THRU / 2.0 + 0.30, y, 0.05), True),
            (
                f"cone end r={CSK_THRU/2-0.10:.2f} z={CONE_DEPTH:.3f}",
                (x + CSK_THRU / 2.0 - 0.10, y, THICK - CONE_DEPTH),
                False,
            ),
            (
                f"cone end r={CSK_THRU/2+0.10:.2f} z={CONE_DEPTH:.3f}",
                (x + CSK_THRU / 2.0 + 0.10, y, THICK - CONE_DEPTH),
                True,
            ),
        ]
        # Sanity: the "inside cone" sample radius really is inside the cone at z_face
        if r_open >= r_cone_at_face:
            errors.append("internal: r_open not inside the cone at z_face")
        for name, p, exp in samples:
            got = inside(p)
            if got != exp:
                errors.append(f"{name}: isInside={got}, expected {exp}")

    report = {
        "bbox": (bb.xmin, bb.ymin, bb.zmin, bb.xmax, bb.ymax, bb.zmax),
        "cutouts": n_cut,
        "outside_wires": n_out,
        "inside_wires": n_in,
        "volume": solid.Volume(),
        "csk_volume_removed": dV,
        "cone_depth": CONE_DEPTH,
        "errors": errors,
    }
    return report


def _wire_xy(wire, n=160):
    pts, _params = wire.sample(n)
    return [(p.x, p.y) for p in pts]


def render(side, solid, outline, cutouts, csk_xy, png_path):
    """Outside-face drawing, 3D view (outside up) and a countersink section."""
    fig = plt.figure(figsize=(12.4, 8.4), facecolor="white")
    fig.suptitle(
        f"{side.upper()} end plate  —  Hammond 1455N1201  —  5052 Al  {PW:.2f} × {PH:.2f} × {THICK} mm\n"
        f"R{CORNER_R:g} corners   ·   82° × Ø{CSK_HEAD} countersinks on the OUTSIDE (etched) face, as viewed from outside (4×), through-hole Ø{CSK_THRU}",
        fontsize=11,
        fontweight="bold",
        y=0.98,
    )

    # --- 2D outside face ---
    ax = fig.add_axes([0.06, 0.36, 0.88, 0.56])
    ax.add_patch(Polygon(_wire_xy(outline, 400), closed=True, fc="#c5ccd3", ec="#222", lw=0.8, zorder=1))
    for w in cutouts:
        ax.add_patch(Polygon(_wire_xy(w, 180), closed=True, fc="white", ec="#333", lw=0.35, zorder=2))
    for x, y in csk_xy:
        ax.add_patch(Circle((x, y), CSK_HEAD / 2.0, fc="none", ec="#8a3", lw=0.9, zorder=3))
        ax.add_patch(Circle((x, y), CSK_THRU / 2.0, fc="white", ec="#555", lw=0.4, zorder=4))
    ax.set_aspect("equal")
    ax.set_xlim(-6, PW + 6)
    ax.set_ylim(-6, PH + 5)
    ax.axis("off")
    ax.set_title("OUTSIDE face as seen from outside (CAD top view, +Z = out)  ·  green rings = Ø5.84 × 82° countersink ON THIS FACE", fontsize=9, pad=2)
    ax.text(PW / 2, -3.6, f"{PW:.2f} mm", ha="center", fontsize=8)
    ax.text(-4.2, PH / 2, f"{PH:.2f} mm", va="center", rotation=90, fontsize=8)

    # --- section through the lower-left countersink, XZ plane ---
    ax2 = fig.add_axes([0.08, 0.06, 0.84, 0.26])
    x0, y0 = min(csk_xy, key=lambda p: p[0] + p[1])  # lower-left hole
    R, r = CSK_HEAD / 2.0, CSK_THRU / 2.0
    left = [
        (x0 - 8, 0), (x0 - R, 0), (x0 - r, CONE_DEPTH), (x0 - r, THICK),
        (x0 - 8, THICK),
    ]
    right = [
        (x0 + 8, 0), (x0 + R, 0), (x0 + r, CONE_DEPTH), (x0 + r, THICK),
        (x0 + 8, THICK),
    ]
    ax2.add_patch(Polygon(left, closed=True, fc="#c5ccd3", ec="#222", lw=0.8))
    ax2.add_patch(Polygon(right, closed=True, fc="#c5ccd3", ec="#222", lw=0.8))
    # dimension: head dia
    ax2.annotate(
        "",
        xy=(x0 - R, -0.35),
        xytext=(x0 + R, -0.35),
        arrowprops=dict(arrowstyle="<->", lw=0.7, color="#1a1"),
    )
    ax2.text(x0, -0.55, f"Ø{CSK_HEAD}  (outside face)", ha="center", va="top", fontsize=8, color="#161")
    # through dia
    ax2.annotate(
        "",
        xy=(x0 - r, THICK + 0.25),
        xytext=(x0 + r, THICK + 0.25),
        arrowprops=dict(arrowstyle="<->", lw=0.7, color="#333"),
    )
    ax2.text(x0, THICK + 0.32, f"Ø{CSK_THRU} through", ha="center", va="bottom", fontsize=8)
    # thickness
    ax2.annotate(
        "",
        xy=(x0 + 6.6, 0),
        xytext=(x0 + 6.6, THICK),
        arrowprops=dict(arrowstyle="<->", lw=0.7, color="#333"),
    )
    ax2.text(x0 + 6.8, THICK / 2, f"{THICK} mm stock", va="center", fontsize=8)
    # cone depth
    ax2.annotate(
        "",
        xy=(x0 - 5.2, 0),
        xytext=(x0 - 5.2, CONE_DEPTH),
        arrowprops=dict(arrowstyle="<->", lw=0.7, color="#a40"),
    )
    ax2.text(
        x0 - 5.4,
        CONE_DEPTH / 2,
        f"{CONE_DEPTH:.2f} mm cone",
        va="center",
        ha="right",
        fontsize=8,
        color="#a40",
    )
    # 82° mark: two slant lines already in the profile; add an angle arc
    ax2.text(
        x0,
        CONE_DEPTH * 0.45,
        f"{CSK_ANGLE:.0f}°",
        ha="center",
        va="center",
        fontsize=9,
        color="#a40",
        fontweight="bold",
    )
    ax2.plot([x0 - 8, x0 + 8], [0, 0], color="#1a1", lw=1.0, ls="--", zorder=0)
    ax2.text(x0 - 7.8, -0.08, "OUTSIDE face  (Z = 1.5, countersunk side)", fontsize=7, color="#161", va="top")
    ax2.text(x0 - 7.8, THICK + 0.08, "INSIDE face  (Z = 0, plain Ø4.19 hole)", fontsize=7, va="bottom")
    ax2.set_xlim(x0 - 8.5, x0 + 8.5)
    ax2.set_ylim(-1.15, THICK + 0.9)
    ax2.set_aspect("equal")
    ax2.axis("off")
    ax2.set_title(
        f"Section through lower-left Hammond hole  (X through {x0:.2f}, Y = {y0:.2f}; drawn with the OUTSIDE face at the bottom)  ·  "
        f"cone fits in {THICK} mm stock  ({THICK - CONE_DEPTH:.2f} mm of straight hole remains)",
        fontsize=8,
        pad=1,
    )

    os.makedirs(os.path.dirname(png_path), exist_ok=True)
    fig.savefig(png_path, dpi=140)
    plt.close(fig)


def build_one(side):
    dxf = os.path.join(SRC, f"{side}_panel.dxf")
    print(f"== {side} ==")
    csk_xy = csk_centres_from_dxf(dxf)
    outline, cutouts = load_wires(dxf)
    print(f"  DXF wires: 1 outline + {len(cutouts)} cutouts, 4 Hammond holes {csk_xy}")
    solid, vol0 = build_panel(outline, cutouts, csk_xy)
    report = verify(side, solid, cutouts, csk_xy, vol0)
    step_path = os.path.join(OUT, f"{side}_panel.step")
    png_path = os.path.join(OUT, f"{side}_panel.png")
    os.makedirs(OUT, exist_ok=True)
    exporters.export(solid, step_path)
    render(side, solid, outline, cutouts, csk_xy, png_path)
    bb = report["bbox"]
    print(
        f"  bbox ({bb[0]:.3f},{bb[1]:.3f},{bb[2]:.3f})–({bb[3]:.3f},{bb[4]:.3f},{bb[5]:.3f}) mm"
    )
    print(
        f"  cutouts {report['cutouts']}  |  outside wires {report['outside_wires']}  |  "
        f"inside wires {report['inside_wires']}"
    )
    print(
        f"  volume {report['volume']:.3f} mm³  |  csk removed {report['csk_volume_removed']:.3f} mm³ "
        f"(expected {4 * FRUSTUM_EXTRA:.3f})  |  cone depth {report['cone_depth']:.3f} mm"
    )
    print(f"  wrote {step_path}")
    print(f"  wrote {png_path}")
    if report["errors"]:
        print("  VERIFY FAILED:")
        for e in report["errors"]:
            print("   -", e)
        return False
    print("  VERIFY OK")
    return True


def main():
    print(f"Corner radius R{CORNER_R:g}")
    print(
        f"Countersink: Ø{CSK_HEAD} × {CSK_ANGLE:.0f}° on outside face, "
        f"Ø{CSK_THRU} through, cone depth {CONE_DEPTH:.3f} mm on {THICK} mm stock"
    )
    ok = True
    for side in ("front", "rear"):
        ok = build_one(side) and ok
    if not ok:
        raise SystemExit("panel STEP verification failed")


if __name__ == "__main__":
    main()
