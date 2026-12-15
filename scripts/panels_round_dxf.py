# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Round the corners (R4.0, Hammond end plate) of the OUTLINE rectangle in fabrication DXFs and add
# non-cutting note text (countersink face, corner radius).  Idempotent.  Everything else in the DXF is untouched.
#   python3 scripts/panels_round_dxf.py fabrication/panels/front_panel_cut_mm.dxf [...]
import sys, math, hashlib, ezdxf
PW, PH, R = 103.12, 53.09, 4.0
NOTE1 = 'COUNTERSINKS (4x 82deg x dia 5.84 at the 4 corner holes) ON THE OUTSIDE (ETCHED) FACE, AS VIEWED FROM OUTSIDE (THIS VIEW). NOT ON THE INSIDE FACE.'
NOTE2 = 'CORNERS: R4.0 mm ON ALL FOUR CORNERS (see OUTLINE). Layer NOTES_NO_CUT is text only: do not cut or engrave it.'

def is_panel_rect(e):
    if e.dxftype() != 'LWPOLYLINE' or e.dxf.layer != 'OUTLINE' or not e.closed: return False
    p = [(round(x, 3), round(y, 3)) for x, y in e.get_points('xy')]
    return len(p) == 4 and set(p) == {(0, 0), (PW, 0), (PW, PH), (0, PH)}

def ent_key(e):
    return (e.dxftype(), e.dxf.layer, repr(sorted((k, repr(v)) for k, v in e.dxf.all_existing_dxf_attribs().items() if k != 'handle' and k not in ('owner',))), repr(list(e.get_points('xyseb')) if e.dxftype() == 'LWPOLYLINE' else ''))

def run(path):
    doc = ezdxf.readfile(path); msp = doc.modelspace()
    rects = [e for e in msp if is_panel_rect(e)]
    done = [e for e in msp if e.dxftype() == 'LWPOLYLINE' and e.dxf.layer == 'OUTLINE' and e.closed and len(e) == 8 and abs(max(x for x, y in e.get_points('xy')) - PW) < 1e-3]
    if not rects and done and any(e.dxftype() == 'TEXT' and e.dxf.layer == 'NOTES_NO_CUT' for e in msp):
        print('already rounded:', path); return
    assert len(rects) == 1, f'{path}: expected exactly 1 panel rectangle, found {len(rects)}'
    before = sorted(ent_key(e) for e in msp if e is not rects[0] and not (e.dxftype() == 'TEXT' and e.dxf.layer == 'NOTES_NO_CUT'))
    b = math.tan(math.radians(90) / 4)
    pts = [(R, 0, 0), (PW - R, 0, b), (PW, R, 0), (PW, PH - R, b), (PW - R, PH, 0), (R, PH, b), (0, PH - R, 0), (0, R, b)]
    msp.delete_entity(rects[0])
    msp.add_lwpolyline(pts, format='xyb', close=True, dxfattribs={'layer': 'OUTLINE'})
    if 'NOTES_NO_CUT' not in doc.layers: doc.layers.add('NOTES_NO_CUT', color=3)
    msp.add_text(NOTE1, height=1.6, dxfattribs={'layer': 'NOTES_NO_CUT'}).set_placement((0, PH + 4))
    msp.add_text(NOTE2, height=1.6, dxfattribs={'layer': 'NOTES_NO_CUT'}).set_placement((0, PH + 7.5))
    doc.saveas(path)
    d2 = ezdxf.readfile(path); m2 = d2.modelspace()
    new_rect = [e for e in m2 if e.dxftype() == 'LWPOLYLINE' and e.dxf.layer == 'OUTLINE' and len(e) == 8]
    after = sorted(ent_key(e) for e in m2 if not (e.dxftype() == 'TEXT' and e.dxf.layer == 'NOTES_NO_CUT') and e not in new_rect)
    assert len(new_rect) == 1 and after == before, f'{path}: other entities changed!'
    print('rounded + noted:', path, f'({len(before)} other entities unchanged)')

for p in sys.argv[1:]: run(p)
