# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Push schematic values / LCSC / MPN (build/sch_meta.json) into an existing (routed) PCB without touching copper.
import pcbnew,sys,json
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/'); f=sys.argv[1]
meta={c['ref']:c for c in json.load(open(D+'build/sch_meta.json'))['comps']}
b=pcbnew.LoadBoard(f); n=0
for fp in b.GetFootprints():
    c=meta.get(fp.GetReference())
    if not c: continue
    if fp.GetValue()!=c['value']: fp.SetValue(c['value']); n+=1
    for fld in ('LCSC','MPN'):
        if c.get(fld.lower()):
            fp.SetField(fld,c[fld.lower()])
            fl=fp.GetFieldByName(fld)
            if fl: fl.SetVisible(False)
pcbnew.SaveBoard(f,b); print('synced',n)
