# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Targeted moves for the few labels the greedy pass could not place.
import pcbnew,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
exec(open((str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'scripts/tidy_silk.py').read().split('texts=[]')[0].replace("P=sys.argv[1]","P=sys.argv[1]"))
def allbox(layer,skip):
    out=[]
    for f in FPS:
        r=f.Reference()
        if r.IsVisible() and r.GetLayer()==layer and r is not skip: out.append(bb(r,0.12))
    for d in b.GetDrawings():
        if d.GetClass()=='PCB_TEXT' and d.GetLayer()==layer and d is not skip: out.append(bb(d,0.12))
    return out
def try_place(t,layer,cands):
    S=static_obs(layer)
    t.SetLayer(layer); t.SetMirrored(layer==pcbnew.B_SilkS)
    for ang,x,y in cands:
        t.SetTextAngleDegrees(ang); t.SetPosition(pcbnew.VECTOR2I(mm(x+O),mm(y+O)))
        g=bb(t)
        others=[o for o in allbox(layer,None) if not o.equals(bb(t,0.12))]
        if BD.contains(g) and not any(g.intersects(s) for s in S) and not any(g.intersects(o) for o in others): return (ang,x,y)
    return None
txt={d.GetText():d for d in b.GetDrawings() if d.GetClass()=='PCB_TEXT'}
import itertools
def grid(cx,cy,R,angs=(0,)):
    pts=[(a,cx+dx/10,cy+dy/10) for a in angs for dx in range(-int(R*10),int(R*10)+1) for dy in range(-int(R*10),int(R*10)+1)]
    return sorted(pts,key=lambda p:(p[1]-cx)**2+(p[2]-cy)**2)
print('ON/OFF',try_place(txt['ON/OFF'],pcbnew.F_SilkS,grid(78.6,111.4,2.5)))
for name,cx in (('FAN1',8.3),('FAN2 (opt)',19.8)):
    r=try_place(txt[name],pcbnew.F_SilkS,grid(cx,103.6,1.5))
    if not r: r=('B',try_place(txt[name],pcbnew.B_SilkS,grid(cx,108.0,2.0)))
    print(name,r)
c26=[f for f in FPS if f.GetReference()=='C26'][0]
r=c26.Reference(); r.SetVisible(True)
p=c26.GetPosition(); res=try_place(r,pcbnew.F_SilkS,grid(pcbnew.ToMM(p.x)-O,pcbnew.ToMM(p.y)-O,4,(0,90)))
if not res: r.SetVisible(False)
print('C26',res)
pcbnew.SaveBoard(P,b)
