# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Place traced critter art + fun labels as silkscreen graphics (grouped 'critter_art'). Re-runnable: removes the old group first.
import pcbnew,sys,math
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from art_obst import obstacles,bb
from shapely import wkt,affinity
from shapely.geometry import box
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/'); P=sys.argv[1]
b=pcbnew.LoadBoard(P); mm=lambda v: pcbnew.FromMM(float(v)); O=100.0
import os
old=[g for g in b.Groups() if g.GetName()=='critter_art']
if old:   # remove the previous art, save, and restart in a fresh process (pcbnew SWIG proxies go stale after Remove)
    for g in old:
        for it in list(g.GetItems()): b.Remove(it)
        b.Remove(g)
    pcbnew.SaveBoard(P,b); os.execv(sys.executable,[sys.executable]+sys.argv)
grp=pcbnew.PCB_GROUP(b); grp.SetName('critter_art'); b.Add(grp)
# (art, side, scale, target x, target y (top-left), search radius)
JOBS=[('mama','F',1.0,56,32,3),('skunk','F',1.0,83.5,33,4),('panda','F',1.0,56,68,3),('raccoon','F',1.0,72,68,5),('mama_big','B',1.0,64,30,6)]
TXT=[('POSSUM BOX','F',2.2,0.35,17,36.5),('screams in 2.4 / 5 GHz','F',1.0,0.18,17,40.5),('POSSUM BOX','B',3.0,0.45,32,35.5),('screams in 2.4 / 5 GHz','B',1.2,0.2,32,41.0)]
placed=[]
def fits(geom,OB,BD): return BD.contains(geom) and not geom.intersects(OB)
for name,side,sc,tx,ty,R in JOBS:
    OB,BD=obstacles(b,side)
    g=wkt.loads(open(D+'art/'+name+'.wkt').read())
    if sc!=1: g=affinity.scale(g,sc,sc,origin=(0,0))
    if side=='B': g=affinity.scale(g,-1,1,origin=(0,0))
    x0,y0,x1,y1=g.bounds; g=affinity.translate(g,-x0,-y0)
    hull=g.convex_hull.buffer(0.25)
    best=None
    for dy10 in range(-R*4,R*4+1):
        for dx10 in range(-R*4,R*4+1):
            dx,dy=dx10/4,dy10/4; d=math.hypot(dx,dy)
            if d>R or (best and d>=best[0]): continue
            if fits(affinity.translate(hull,tx+dx,ty+dy),OB,BD): best=(d,tx+dx,ty+dy)
    if name=='raccoon':                       # slide right as far as clearances allow (keep row: dy within +-1 mm)
        for dx10 in range(0,30*4):
            for dy10 in range(-4,5):
                dx,dy=dx10/4,dy10/4
                if fits(affinity.translate(hull,tx+dx,ty+dy),OB,BD) and not any(affinity.translate(hull,tx+dx,ty+dy).intersects(__import__('shapely.geometry',fromlist=['box']).box(*pb[2]).buffer(0.5)) for pb in placed if pb[1]==side):
                    if not best or dx>best[1]-tx or (dx==best[1]-tx and abs(dy)<abs(best[2]-ty)): best=(0,tx+dx,ty+dy)
        print('raccoon slide dx=%.2f dy=%.2f'%(best[1]-tx,best[2]-ty))
    if not best: print('NO FIT',name,side); continue
    _,X,Y=best; gg=affinity.translate(g,X,Y)
    layer=pcbnew.F_SilkS if side=='F' else pcbnew.B_SilkS
    from shapely.geometry import LineString as _LS
    from shapely.ops import split as _split
    def holefree(pg,depth=0):
        """split a polygon with holes into hole-free pieces (vertical cuts through hole centroids)"""
        if not pg.interiors or depth>40: return [pg]
        hx=pg.interiors[0].centroid.x; y0,y1=pg.bounds[1]-1,pg.bounds[3]+1
        out=[]
        for q in _split(pg,_LS([(hx,y0),(hx,y1)])).geoms:
            if q.geom_type=='Polygon' and q.area>1e-6: out+=holefree(q,depth+1)
        return out
    for poly in gg.geoms:
        for piece in holefree(poly):
            ps=pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
            for x,y in list(piece.exterior.coords)[:-1]: ps.Append(mm(x+O),mm(y+O))
            s_=pcbnew.PCB_SHAPE(b); s_.SetShape(pcbnew.SHAPE_T_POLY); s_.SetLayer(layer); s_.SetFilled(True); s_.SetWidth(0)
            s_.SetPolyShape(ps); b.Add(s_); grp.AddItem(s_)
    bx=gg.bounds; print('placed',name,side,'at x %.2f..%.2f y %.2f..%.2f'%bx)
    placed.append((name,side,bx))
for txt,side,h,th,cx,cy in TXT:
    OB,BD=obstacles(b,side)
    t=pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetLayer(pcbnew.B_SilkS if side=='B' else pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(h),mm(h))); t.SetTextThickness(mm(th)); t.SetMirrored(side=='B'); t.SetKeepUpright(False)
    ok=None
    for dy in [0,0.5,-0.5,1,-1,1.5,-1.5,2,-2,2.5,-2.5,3,-3]:
        for dx in [0,1,-1,2,-2,3,-3,4,-4,6,-6,8,-8]:
            t.SetPosition(pcbnew.VECTOR2I(mm(cx+dx+O),mm(cy+dy+O)))
            if fits(bb(t.GetBoundingBox()).buffer(0.25),OB,BD): ok=(cx+dx,cy+dy); break
        if ok: break
    if not ok: print('NO FIT text',txt); continue
    b.Add(t); grp.AddItem(t); print('text',repr(txt),side,'at',ok)
pcbnew.SaveBoard(P,b); print('saved')
