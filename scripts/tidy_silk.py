# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Greedy silkscreen tidy: move reference designators / free texts so they clear pads, other silk, other texts and the edge.
import pcbnew,sys,math
from shapely.geometry import box,Point,Polygon
from shapely.strtree import STRtree
T=pcbnew.ToMM; mm=lambda v: pcbnew.FromMM(float(v)); O=100.0
P=sys.argv[1]; b=pcbnew.LoadBoard(P); FPS=[f for f in b.GetFootprints()]
def bb(x,grow=0): r=x.GetBoundingBox(); return box(T(r.GetLeft())-O-grow,T(r.GetTop())-O-grow,T(r.GetRight())-O+grow,T(r.GetBottom())-O+grow)
outl=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outl); o=outl.Outline(0)
hs=[outl.Hole(0,k) for k in range(outl.HoleCount(0))]
BD=Polygon([(T(o.CPoint(j).x)-O,T(o.CPoint(j).y)-O) for j in range(o.PointCount())],[[(T(h.CPoint(j).x)-O,T(h.CPoint(j).y)-O) for j in range(h.PointCount())] for h in hs]).buffer(-0.35)
# 1) LED label heights + J1/SW1 silk near the edge
for d in b.GetDrawings():
    if d.GetClass()=='PCB_TEXT' and d.GetLayer()==pcbnew.F_SilkS and abs(T(d.GetTextHeight())-0.7)<0.01:
        d.SetTextSize(pcbnew.VECTOR2I(mm(0.8),mm(0.8))); d.SetTextThickness(mm(0.15))
def static_obs(layer):
    L=pcbnew.F_Cu if layer==pcbnew.F_SilkS else pcbnew.B_Cu; obs=[]
    for f in FPS:
        for p in f.Pads():
            if p.IsOnLayer(L) or p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
                sh=p.GetEffectivePolygon(L) if p.IsOnLayer(L) else None
                obs.append(bb(p,0.12))
        for g in f.GraphicalItems():
            if g.GetLayer()==layer and g.GetClass()!='PCB_TEXT': obs.append(bb(g,0.1))
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA': obs.append(Point(T(t.GetPosition().x)-O,T(t.GetPosition().y)-O).buffer(T(t.GetWidth(pcbnew.F_Cu))/2+0.08))
    for d in b.GetDrawings():
        if d.GetLayer()==layer and d.GetClass()=='PCB_SHAPE': obs.append(bb(d,0.15))
    return obs
texts=[]   # (item, kind, owner footprint or None)
for f in FPS:
    r=f.Reference()
    if r.IsVisible() and r.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS): texts.append((r,'ref',f))
for d in b.GetDrawings():
    if d.GetClass()=='PCB_TEXT' and d.GetLayer() in (pcbnew.F_SilkS,pcbnew.B_SilkS) and not d.GetParentGroup(): texts.append((d,'txt',None))
moved=[];hidden=[];kept=0
for layer in (pcbnew.F_SilkS,pcbnew.B_SilkS):
    S=static_obs(layer)
    tl=[x for x in texts if x[0].GetLayer()==layer]
    placed=[bb(t,0.12) for t,k,f in tl]
    def bad(g,i):
        if not BD.contains(g): return True
        if any(g.intersects(s) for s in S): return True
        return any(j!=i and g.intersects(p) for j,p in enumerate(placed))
    for i,(t,kind,f) in enumerate(tl):
        g=bb(t)
        if not bad(g,i): kept+=1; continue
        p0=t.GetPosition(); x0,y0=T(p0.x)-O,T(p0.y)-O; a0=t.GetTextAngleDegrees()
        if f is not None:
            c=f.GetCourtyard(pcbnew.F_CrtYd if f.GetLayer()==pcbnew.F_Cu else pcbnew.B_CrtYd)
            cb=c.BBox() if c.OutlineCount() else f.GetBoundingBox(False)
            cx0,cy0,cx1,cy1=T(cb.GetLeft())-O,T(cb.GetTop())-O,T(cb.GetRight())-O,T(cb.GetBottom())-O
        else: cx0=cx1=x0; cy0=cy1=y0
        cx,cy=(cx0+cx1)/2,(cy0+cy1)/2
        cands=[]
        for ang in (0,90):
            w,h=(T(t.GetBoundingBox().GetWidth()),T(t.GetBoundingBox().GetHeight())) if ang==a0%180 else (T(t.GetBoundingBox().GetHeight()),T(t.GetBoundingBox().GetWidth()))
            for gap in (0.25,0.6,1.0,1.6,2.2,3.0):
                base=[(cx,cy0-gap-h/2),(cx,cy1+gap+h/2),(cx0-gap-w/2,cy),(cx1+gap+w/2,cy)]
                for bx,by in base:
                    for s in (0,0.5,-0.5,1.0,-1.0,1.5,-1.5):
                        dx,dy=(s,0) if abs(by-cy)>abs(bx-cx) else (0,s)
                        cands.append((ang,bx+dx,by+dy))
        if f is not None:
            cands+= [(a,cx+dx,cy+dy) for a in (0,90) for dx in (0,-0.5,0.5,-1,1) for dy in (0,-0.5,0.5,-1,1)]   # inside a large body
        if f is None:
            cands=[(a0%180,x0+dx,y0+dy) for r in (0.3,0.6,1.0,1.5,2.0,2.5,3.0,3.5,4.0,5.0,6.0) for dx,dy in ((0,-r),(0,r),(-r,0),(r,0),(r,-r),(-r,-r),(r,r),(-r,r))]
        ok=False
        for ang,x,y in sorted(cands,key=lambda c:math.hypot(c[1]-cx,c[2]-cy)+(0.3 if c[0]!=a0%180 else 0)):
            t.SetTextAngleDegrees(ang if f is None else ang); t.SetPosition(pcbnew.VECTOR2I(mm(x+O),mm(y+O)))
            g=bb(t)
            if not bad(g,i): ok=True; break
        if not ok:
            R=4.0 if f is not None else 5.0; st=0.1
            grid=sorted(((a,cx+dx*st,cy+dy*st) for a in ((0,90) if f is not None else (a0%180,)) for dx in range(-int(R/st),int(R/st)+1) for dy in range(-int(R/st),int(R/st)+1)),key=lambda c:math.hypot(c[1]-cx,c[2]-cy))
            for ang,x,y in grid:
                t.SetTextAngleDegrees(ang); t.SetPosition(pcbnew.VECTOR2I(mm(x+O),mm(y+O)))
                if not bad(bb(t),i): ok=True; break
        if ok: placed[i]=bb(t,0.12); moved.append(t.GetText() if kind=='txt' else f.GetReference())
        else:
            t.SetTextAngleDegrees(a0); t.SetPosition(p0)
            if kind=='ref': t.SetVisible(False); placed[i]=box(-999,-999,-998,-998); hidden.append(f.GetReference())
            else: hidden.append('text:'+t.GetText())
pcbnew.SaveBoard(P,b)
print('kept',kept,'moved',len(moved),moved); print('unplaceable',hidden)
