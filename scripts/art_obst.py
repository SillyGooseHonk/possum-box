# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Shared: obstacle map for silkscreen art on a side ('F' or 'B'), in board mm (origin offset 100).
import pcbnew
from shapely.geometry import box,Point,Polygon
from shapely.ops import unary_union
T=pcbnew.ToMM; O=100.0
def bb(b): return box(T(b.GetLeft())-O,T(b.GetTop())-O,T(b.GetRight())-O,T(b.GetBottom())-O)
def obstacles(brd,side,skip_names=()):
    L=pcbnew.F_Cu if side=='F' else pcbnew.B_Cu; S=pcbnew.F_SilkS if side=='F' else pcbnew.B_SilkS; C=pcbnew.F_CrtYd if side=='F' else pcbnew.B_CrtYd
    obs=[]
    for f in brd.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(L) or p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH: obs.append(bb(p.GetBoundingBox()).buffer(0.3))
        cy=f.GetCourtyard(C)
        if cy.OutlineCount(): obs.append(bb(cy.BBox()).buffer(0.2))
        for g in f.GraphicalItems():
            if g.GetLayer()==S: obs.append(bb(g.GetBoundingBox()).buffer(0.2))
        for t in (f.Reference(),f.Value()):
            if t.IsVisible() and t.GetLayer()==S: obs.append(bb(t.GetBoundingBox()).buffer(0.25))
    for t in brd.GetTracks():
        if t.GetClass()=='PCB_VIA': obs.append(Point(T(t.GetPosition().x)-O,T(t.GetPosition().y)-O).buffer(T(t.GetWidth(pcbnew.F_Cu))/2+0.3))
    for d in brd.GetDrawings():
        if d.GetLayer()==S:
            obs.append(bb(d.GetBoundingBox()).buffer(0.3))
    outl=pcbnew.SHAPE_POLY_SET(); brd.GetBoardPolygonOutlines(outl)
    o=outl.Outline(0); hs=[outl.Hole(0,k) for k in range(outl.HoleCount(0))]
    bd=Polygon([(T(o.CPoint(j).x)-O,T(o.CPoint(j).y)-O) for j in range(o.PointCount())],[[(T(h.CPoint(j).x)-O,T(h.CPoint(j).y)-O) for j in range(h.PointCount())] for h in hs])
    return unary_union(obs), bd.buffer(-1.2)
