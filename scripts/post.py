# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Post-process: hide MPN/LCSC/Value fields on silk (keep refs), shrink refs, move the XIAO warning text.
import pcbnew,sys
f=sys.argv[1]; b=pcbnew.LoadBoard(f)
for fp in b.GetFootprints():
    for fld in fp.GetFields():
        if fld.GetName()!='Reference': fld.SetVisible(False)
    fp.Value().SetLayer(pcbnew.F_Fab if fp.GetLayer()==pcbnew.F_Cu else pcbnew.B_Fab)
    r=fp.Reference()
    if r.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS):
        r.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8),pcbnew.FromMM(0.8))); r.SetTextThickness(pcbnew.FromMM(0.12))
for d in b.GetDrawings():
    if isinstance(d,pcbnew.PCB_TEXT) and d.GetText().startswith('DO NOT PLACE XIAO'):
        d.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100+20.5),pcbnew.FromMM(100+74.6)))
pcbnew.SaveBoard(f,b); print('post ok')
