# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Grid A* router (F.Cu/B.Cu + vias) for the connections Freerouting left open.
# Usage: python3 handroute.py board.kicad_pcb drc.rpt   (routes every unconnected pair in the report)
import pcbnew,sys,re,heapq,math,os
import numpy as np
from shapely.geometry import Polygon,LineString,Point,box
from shapely.ops import unary_union
from PIL import Image,ImageDraw
P=sys.argv[1]; R=sys.argv[2]
b=pcbnew.LoadBoard(P); T=pcbnew.ToMM; mm=lambda v: pcbnew.FromMM(float(v))
CL=0.2; TW=float(os.environ.get('TW','0.2')); VD=0.6; VH=0.3; TOL=float(os.environ.get('TOL','0.06')); G=0.05; EDGE=0.5
LAY=[pcbnew.F_Cu,pcbnew.B_Cu]
def sps(ps):
    out=[]
    for i in range(ps.OutlineCount()):
        o=ps.Outline(i); pts=[(T(o.CPoint(j).x),T(o.CPoint(j).y)) for j in range(o.PointCount())]
        holes=[]
        for h in range(ps.HoleCount(i)):
            hh=ps.Hole(i,h); holes.append([(T(hh.CPoint(j).x),T(hh.CPoint(j).y)) for j in range(hh.PointCount())])
        if len(pts)>2: out.append(Polygon(pts,holes).buffer(0))
    return unary_union(out) if out else None
def items(layer):
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.IsOnLayer(layer):
                g=sps(p.GetEffectivePolygon(layer))
                if g is not None: yield p.GetNetname(),g
            if p.GetAttribute()==pcbnew.PAD_ATTRIB_NPTH:
                d=p.GetDrillSize(); c=p.GetPosition(); yield '__hole__',Point(T(c.x),T(c.y)).buffer(T(max(d.x,d.y))/2)
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA':
            c=t.GetPosition(); yield t.GetNetname(),Point(T(c.x),T(c.y)).buffer(T(t.GetWidth(pcbnew.F_Cu))/2)
        elif t.GetLayer()==layer:
            s=t.GetStart(); e=t.GetEnd(); yield t.GetNetname(),LineString([(T(s.x),T(s.y)),(T(e.x),T(e.y))]).buffer(T(t.GetWidth())/2)
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.IsOnLayer(layer) or z.GetZoneName().startswith('GND_pour'): continue
        g=sps(z.GetFilledPolysList(layer))
        if g is not None: yield z.GetNetname(),g
outl=pcbnew.SHAPE_POLY_SET(); b.GetBoardPolygonOutlines(outl); BOARD=sps(outl)
def raster(geom,win,nx,ny):
    img=Image.new('1',(nx,ny),0); d=ImageDraw.Draw(img)
    x0,y0=win[0],win[1]
    gs=geom.geoms if hasattr(geom,'geoms') else [geom]
    def tp(c): return [((x-x0)/G,(y-y0)/G) for x,y in c]
    for g in gs:
        if g.is_empty or g.geom_type!='Polygon': continue
        d.polygon(tp(g.exterior.coords),fill=1)
        for h in g.interiors: d.polygon(tp(h.coords),fill=0)
    return np.array(img,dtype=bool)
def find_item(net,x,y,desc):
    if 'pad' in desc.lower() and ' of ' in desc:
        ref=desc.split(' of ')[1].split()[0]; num=re.search(r'[Pp]ad (\S+)',desc).group(1)
        f=b.FindFootprintByReference(ref); p=[q for q in f.Pads() if q.GetNumber()==num][0]
        ls=[i for i,l in enumerate(LAY) if p.IsOnLayer(l)]
        return sps(p.GetEffectivePolygon(LAY[ls[0]])),ls,(T(p.GetPosition().x),T(p.GetPosition().y)),True
    if desc.startswith('Via'):
        return Point(x,y).buffer(0.3),[0,1],(x,y),True
    lay=0 if 'F.Cu' in desc else 1
    best=None
    for t in b.GetTracks():
        if t.GetClass()=='PCB_VIA' or t.GetNetname()!=net or t.GetLayer()!=LAY[lay]: continue
        s=t.GetStart(); e=t.GetEnd()
        for q in (s,e):
            dd=math.hypot(T(q.x)-x,T(q.y)-y)
            if best is None or dd<best[0]: best=(dd,t,(T(s.x),T(s.y)),(T(e.x),T(e.y)))
    _,t,s,e=best
    return LineString([s,e]).buffer(T(t.GetWidth())/2-0.02),[lay],(x,y),False
def route(net,A,B):
    ga,la,pa,_=A; gb,lb,pb,_=B
    bb=unary_union([ga,gb]).bounds; M=float(os.environ.get('MARGIN','8'))
    win=(math.floor((bb[0]-M)/G)*G,math.floor((bb[1]-M)/G)*G,bb[2]+M,bb[3]+M)
    nx=int((win[2]-win[0])/G)+1; ny=int((win[3]-win[1])/G)+1
    wb=box(*win)
    trk=[];via=[]
    inside=raster(BOARD.buffer(-(EDGE+TW/2+TOL)),win,nx,ny)
    insidev=raster(BOARD.buffer(-(EDGE+VD/2+TOL)),win,nx,ny)
    holes=[]
    for li,l in enumerate(LAY):
        oth=[]
        for n,g in items(l):
            if not g.intersects(wb): continue
            if n=='__hole__': holes.append(g); continue
            if not (n==net and n!=''): oth.append(g)
        O=unary_union(oth) if oth else Polygon()
        trk.append(raster(O.buffer(CL+TW/2+TOL),win,nx,ny)|~inside)
        via.append(raster(O.buffer(CL+VD/2+TOL),win,nx,ny)|~insidev)
    if holes:
        H=unary_union(holes); hm=raster(H.buffer(CL+TW/2+TOL),win,nx,ny)
        trk=[t|hm for t in trk]
    dr=[Point(T(t.GetPosition().x),T(t.GetPosition().y)).buffer(T(t.GetDrillValue())/2) for t in b.GetTracks() if t.GetClass()=='PCB_VIA']
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH,pcbnew.PAD_ATTRIB_NPTH):
                d=p.GetDrillSize(); c=p.GetPosition(); dr.append(Point(T(c.x),T(c.y)).buffer(T(max(d.x,d.y))/2))
    dr=[d for d in dr if d.intersects(wb)]
    if dr:
        hm=raster(unary_union(dr).buffer(0.26+VH/2),win,nx,ny); via=[v|hm for v in via]
    sa=raster(ga,win,nx,ny); sb=raster(gb,win,nx,ny)
    def cell(x,y): return (int(round((x-win[0])/G)),int(round((y-win[1])/G)))
    starts=[(l,i,j) for l in la for j,i in zip(*np.nonzero(sa)) if not trk[l][j,i]]
    goal=set((l,i,j) for l in lb for j,i in zip(*np.nonzero(sb)) if not trk[l][j,i])
    if not starts or not goal: print('  no free start/goal',net,len(starts),len(goal)); return None
    gx,gy=cell(*pb)
    def h(i,j): dx=abs(i-gx); dy=abs(j-gy); return (max(dx,dy)+0.414*min(dx,dy))
    VC=40
    dist={}; prev={}; pq=[]
    for s in starts: dist[s]=0; heapq.heappush(pq,(h(s[1],s[2]),0,s))
    D8=[(1,0,1),(-1,0,1),(0,1,1),(0,-1,1),(1,1,1.414),(1,-1,1.414),(-1,1,1.414),(-1,-1,1.414)]
    found=None; n=0
    while pq:
        f_,d,u=heapq.heappop(pq)
        if d>dist.get(u,1e18): continue
        if u in goal: found=u; break
        n+=1
        if n>4000000: break
        l,i,j=u
        pu=prev.get(u)
        for di,dj,c in D8:
            ii=i+di; jj=j+dj
            if ii<0 or jj<0 or ii>=nx or jj>=ny or trk[l][jj,ii]: continue
            if pu is not None and pu[0]==l and (i-pu[1],j-pu[2])!=(di,dj): c+=0.3
            v=(l,ii,jj); nd=d+c+(0.15 if l==1 else 0)
            if nd<dist.get(v,1e18): dist[v]=nd; prev[v]=u; heapq.heappush(pq,(nd+h(ii,jj),nd,v))
        if not via[0][j,i] and not via[1][j,i]:
            v=(1-l,i,j); nd=d+VC
            if nd<dist.get(v,1e18): dist[v]=nd; prev[v]=u; heapq.heappush(pq,(nd+h(i,j),nd,v))
    if not found: print('  FAILED',net,'expanded',n); return None
    path=[found]
    while path[-1] in prev: path.append(prev[path[-1]])
    path.reverse()
    pts=[(l,win[0]+i*G,win[1]+j*G) for l,i,j in path]
    segs=[];vias=[]
    cur=[pts[0]]
    for k in range(1,len(pts)):
        if pts[k][0]!=pts[k-1][0]:
            vias.append(pts[k][1:]); segs.append(cur); cur=[pts[k]]
        else: cur.append(pts[k])
    segs.append(cur)
    netc=b.FindNet(net); added=0
    def addtrack(l,p0,p1):
        if math.hypot(p0[0]-p1[0],p0[1]-p1[1])<1e-6: return
        t=pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(mm(p0[0]),mm(p0[1]))); t.SetEnd(pcbnew.VECTOR2I(mm(p1[0]),mm(p1[1])))
        t.SetWidth(mm(TW)); t.SetLayer(LAY[l]); t.SetNet(netc); b.Add(t)
    for s in segs:
        l=s[0][0]; q=[p[1:] for p in s]
        simp=[q[0]]
        for k in range(1,len(q)-1):
            d1=(round((q[k][0]-simp[-1][0])/G),round((q[k][1]-simp[-1][1])/G)); d2=(round((q[k+1][0]-q[k][0])/G),round((q[k+1][1]-q[k][1])/G))
            g1=math.gcd(*map(abs,d1)) or 1; g2=math.gcd(*map(abs,d2)) or 1
            if (d1[0]//g1,d1[1]//g1)!=(d2[0]//g2,d2[1]//g2): simp.append(q[k])
        if len(q)>1: simp.append(q[-1])
        for p0,p1 in zip(simp,simp[1:]): addtrack(l,p0,p1); added+=1
    for x,y in vias:
        v=pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(mm(x),mm(y))); v.SetWidth(mm(VD)); v.SetDrill(mm(VH)); v.SetNet(netc); b.Add(v)
    for (l,x,y),(geo,ls,anc,tie) in ((pts[0],A),(pts[-1],B)):
        if tie and l in ls and geo.contains(LineString([anc,(x,y)])): addtrack(l,anc,(x,y))
    print('  routed',net,'segs',added,'vias',len(vias),'expanded',n,flush=True)
    return True
txt=open(R).read()
blocks=re.findall(r'\[unconnected_items\][^\n]*\n[^\n]*\n\s*@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]+)\n\s*@\(([\d.]+) mm, ([\d.]+) mm\): ([^\n]+)',txt)
only=os.environ.get('ONLY')
for x1,y1,d1,x2,y2,d2 in blocks:
    net=re.search(r'\[([^\]]+)\]',d1).group(1)
    if only and net not in only.split(','): continue
    print('route',net,'|',d1,'->',d2,flush=True)
    A=find_item(net,float(x1),float(y1),d1); B=find_item(net,float(x2),float(y2),d2)
    route(net,A,B)
pcbnew.SaveBoard(P,b)
print('saved')
