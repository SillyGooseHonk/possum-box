# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Export DSN (outer GND pours removed so Freerouting can use F/B), run Freerouting, import SES into the full board.
import pcbnew,subprocess,sys,os
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/'); PCB=D+'xiao-c5-wardriver-carrier-revE.kicad_pcb'
passes=sys.argv[1] if len(sys.argv)>1 else '30'
b=pcbnew.LoadBoard(PCB)
T=pcbnew.ToMM
ISL=[]; RM=[]
for z in b.Zones():
    if z.GetZoneName() in ('GND_pour_F','GND_pour_B'): RM.append(z); continue
    if z.GetLayer() in (pcbnew.F_Cu,pcbnew.B_Cu) and not z.GetIsRuleArea():
        o=z.Outline().Outline(0); ISL.append((z.GetLayer(),[(T(o.CPoint(j).x),T(o.CPoint(j).y)) for j in range(o.PointCount())]))
for z in RM: b.Remove(z)
from shapely.geometry import Polygon as SP
T=pcbnew.ToMM; mm=pcbnew.FromMM
def keepout(pts,layers,vias=True,holes=()):
    z=pcbnew.ZONE(b); z.SetIsRuleArea(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowCopperPour(False)
    ls=pcbnew.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls)
    o=z.Outline(); o.NewOutline()
    for x,y in pts: o.Append(mm(x),mm(y))
    for h in holes:
        o.NewHole()
        for x,y in h: o.Append(mm(x),mm(y))
    b.Add(z)
# 1) power copper islands: no foreign tracks/vias on F.Cu
for ly,pts in ISL: keepout(pts,[ly],vias=False)
# 2) inner layers are planes: no signal tracks there
bb=b.GetBoardEdgesBoundingBox()
X0,Y0,X1,Y1=T(bb.GetLeft())-1,T(bb.GetTop())-1,T(bb.GetRight())+1,T(bb.GetBottom())+1
if not os.environ.get('ALLOW_INNER'): keepout([(X0,Y0),(X1,Y0),(X1,Y1),(X0,Y1)],[pcbnew.In1_Cu,pcbnew.In2_Cu],vias=False)
# 3) 0.55 mm copper-to-edge band on all layers (board outline polygon)
outl=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outl)
oo=outl.Outline(0); OP=SP([(T(oo.CPoint(j).x),T(oo.CPoint(j).y)) for j in range(oo.PointCount())])
from shapely.geometry import LineString
rings=[[(T(oo.CPoint(j).x),T(oo.CPoint(j).y)) for j in range(oo.PointCount())]]
for h in range(outl.HoleCount(0)):
    hh=outl.Hole(0,h); rings.append([(T(hh.CPoint(j).x),T(hh.CPoint(j).y)) for j in range(hh.PointCount())])
segs=[]
for rg in rings:
    for p0,p1 in zip(rg,rg[1:]+rg[:1]):
        if (p0[0]-p1[0])**2+(p0[1]-p1[1])**2>1e-6: segs.append(LineString([p0,p1]).buffer(0.55,cap_style=2,join_style=2))
from shapely.ops import unary_union
band=unary_union(segs)
geoms=band.geoms if hasattr(band,'geoms') else [band]
for g in geoms:
    # split rings into simple pieces: use the edge strips individually if band has holes
    if len(g.interiors)==0: keepout(list(g.exterior.coords)[:-1],[pcbnew.F_Cu,pcbnew.B_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu])
    else:
        for sg in segs:
            if sg.intersects(g): keepout(list(sg.exterior.coords)[:-1],[pcbnew.F_Cu,pcbnew.B_Cu,pcbnew.In1_Cu,pcbnew.In2_Cu])
pcbnew.SaveBoard(D+'build/route_tmp.kicad_pcb',b)
assert pcbnew.ExportSpecctraDSN(b,D+'build/board.dsn')
if os.environ.get('NOROUTE'): sys.exit(0)
r=subprocess.run(['java','-jar','' + os.environ.get('FREEROUTING_JAR', 'freerouting.jar') + '','-de',D+'build/board.dsn','-do',D+'build/board.ses','-mp',passes,'-mt','1','--router.max_passes='+passes,'--router.job_timeout='+os.environ.get('JT','00:09:00'),'--router.optimizer.enabled=false','--gui.enabled=false'],capture_output=True,text=True,timeout=int(os.environ.get('PYT','1200')))
open(D+'build/freerouting.log','w').write(r.stdout+r.stderr)
b=pcbnew.LoadBoard(PCB)
assert pcbnew.ImportSpecctraSES(b,D+'build/board.ses')
pcbnew.SaveBoard(PCB,b)
print('routed')
