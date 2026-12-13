# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Debug preview of the board: pads, courtyards, tracks, vias, edges, zone fills -> PNG (matplotlib)
import pcbnew, sys, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Rectangle
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
import os; b=pcbnew.LoadBoard(os.environ.get('PCB',D+'xiao-c5-wardriver-carrier-revE.kicad_pcb'))
OX=OY=100.0; T=pcbnew.ToMM
out=sys.argv[1] if len(sys.argv)>1 else D+'build/prev.png'
win=[float(v) for v in sys.argv[2].split(',')] if len(sys.argv)>2 else None
fig,ax=plt.subplots(figsize=(14,17) if not win else (14,14))
COL={pcbnew.F_Cu:'#c83232',pcbnew.B_Cu:'#3c64c8',pcbnew.In1_Cu:'#c8b400',pcbnew.In2_Cu:'#32a032'}
def poly(ps,**k): ax.add_patch(Polygon(ps,closed=True,**k))
for z in b.Zones():
    if z.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu):
        fp=z.GetFilledPolysList(z.GetLayer())
        for i in range(fp.OutlineCount()):
            o=fp.Outline(i); poly([(T(o.CPoint(j).x)-OX,T(o.CPoint(j).y)-OY) for j in range(o.PointCount())],fc=COL[z.GetLayer()],alpha=0.12 if z.GetNetname()=='GND' else 0.35,ec='none')
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA':
        p=t.GetPosition(); ax.add_patch(Circle((T(p.x)-OX,T(p.y)-OY),T(t.GetWidth(pcbnew.F_Cu))/2,fc='#888',ec='k',lw=0.2))
    else:
        s=t.GetStart(); e=t.GetEnd()
        ax.plot([T(s.x)-OX,T(e.x)-OX],[T(s.y)-OY,T(e.y)-OY],color=COL.get(t.GetLayer(),'k'),lw=T(t.GetWidth())*72/25.4*(14/ (win[2]-win[0] if win else 105))*25.4/1.0*0.95/ 25.4*25.4/1.0*0.0+max(0.3,T(t.GetWidth())*4*(105/(win[2]-win[0]) if win else 1)),solid_capstyle='round',alpha=0.8)
for f in b.GetFootprints():
    cy=f.GetCourtyard(pcbnew.F_Cu)
    for i in range(cy.OutlineCount()):
        o=cy.Outline(i); poly([(T(o.CPoint(j).x)-OX,T(o.CPoint(j).y)-OY) for j in range(o.PointCount())],fill=False,ec='m',lw=0.4)
    for p in f.Pads():
        sh=p.GetEffectivePolygon(pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
        for i in range(sh.OutlineCount()):
            o=sh.Outline(i); poly([(T(o.CPoint(j).x)-OX,T(o.CPoint(j).y)-OY) for j in range(o.PointCount())],fc='#d4a017' if p.GetAttribute()!=pcbnew.PAD_ATTRIB_SMD else '#e07020',ec='k',lw=0.2)
    pos=f.GetPosition()
    ax.text(T(pos.x)-OX,T(pos.y)-OY,f.GetReference(),fontsize=5 if not win else 8,ha='center',va='center',color='navy',clip_on=True)
for d in b.GetDrawings():
    if d.GetLayer()==pcbnew.Edge_Cuts:
        if d.GetShape()==pcbnew.SHAPE_T_SEGMENT:
            s=d.GetStart(); e=d.GetEnd(); ax.plot([T(s.x)-OX,T(e.x)-OX],[T(s.y)-OY,T(e.y)-OY],'k',lw=1)
        elif d.GetShape()==pcbnew.SHAPE_T_ARC:
            c=d.GetCenter(); ax.add_patch(Circle((T(c.x)-OX,T(c.y)-OY),T(d.GetRadius()),fill=False,ec='k',lw=0.6))
ax.set_aspect('equal'); ax.invert_yaxis()
if win: ax.set_xlim(win[0],win[2]); ax.set_ylim(win[3],win[1])
else: ax.set_xlim(-2,102); ax.set_ylim(123,-4)
ax.grid(True,lw=0.2); ax.set_xticks(range(int(ax.get_xlim()[0]),int(ax.get_xlim()[1])+1,5 if not win else 1))
plt.savefig(out,dpi=110 if not win else 90,bbox_inches=None if win else 'tight'); print('wrote',out)
