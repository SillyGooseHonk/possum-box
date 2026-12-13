# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# To-scale FRONT panel sketch with the possum laser-etch placed at the largest size that keeps
# >= 2 mm from every cutout / csk hole / panel edge.  Coordinates as panel_features.json:
# origin lower-left, viewed from outside, +y up, mm.
import json, math, numpy as np, ezdxf, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from shapely.geometry import Polygon, Point, box, LineString
from shapely.ops import unary_union
from shapely import affinity
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
PW,PH=103.12,53.09; M=2.0
CSK=[(4.06,3.81),(99.06,3.81),(4.06,49.28),(99.06,49.28)]
F=json.load(open(D+'outputs/panels/panel_features.json'))['front']
cuts=[]; fan=None
for f in F:
    k=f[0]
    if k.startswith('sector'): fan=(f[1],f[2])
    elif k.startswith('dia'): cuts.append(('hole',Point(f[1],f[2]).buffer(float(k.split()[1])/2,128),f[3]))
    elif k.startswith('obround'):
        w,h=[float(v) for v in k.split()[1::2]]; r=h/2
        cuts.append(('ob',LineString([(f[1]-w/2+r,f[2]),(f[1]+w/2-r,f[2])]).buffer(r,128),f[3]))
cx,cy=fan
ann=Point(cx,cy).buffer(19.0,256).difference(Point(cx,cy).buffer(9.5,256))
sp=unary_union([affinity.rotate(box(cx-20,cy-0.9,cx+20,cy+0.9),a,origin=(cx,cy)) for a in (45,135)])
window=ann.difference(sp)
csk=[Point(x,y).buffer(5.84/2,128) for x,y in CSK]
obst=unary_union([window]+[c[1] for c in cuts]+csk)
free=box(M,M,PW-M,PH-M).difference(obst.buffer(M,64))

# etch geometry from the DXF (closed polylines, even-odd)
polys=[]
for e in ezdxf.readfile(D+'outputs/art/possum_box_mama_biscuit.dxf').modelspace():
    if e.dxftype()=='LWPOLYLINE': pts=[(p[0],p[1]) for p in e.get_points()]
    elif e.dxftype()=='POLYLINE': pts=[(v.dxf.location.x,v.dxf.location.y) for v in e.vertices]
    else: continue
    if len(pts)>=3: polys.append(Polygon(pts).buffer(0))
etch=polys[0]
for p in polys[1:]: etch=etch.symmetric_difference(p)
x0,y0,x1,y1=etch.bounds; etch=affinity.translate(etch,-x0,-y0); EW,EH=x1-x0,y1-y0
hull=unary_union([Polygon(p.exterior) for p in polys])  # filled silhouette for clearance
hull=affinity.translate(hull,-x0,-y0).simplify(0.2)
best=None
for s in np.arange(0.60,0.15,-0.005):
    h=affinity.scale(hull,s,s,origin=(0,0)); w_,h_=EW*s,EH*s
    fx0,fy0,fx1,fy1=free.bounds
    for yy in np.arange(fy1-h_,fy0-1e-6,-0.25):
        for xx in np.arange(fx0,fx1-w_+1e-6,0.25):
            if free.contains(affinity.translate(h,xx,yy)): best=(s,xx,yy); break
        if best: break
    if best: break
s,ex,ey=best
E=affinity.translate(affinity.scale(etch,s,s,origin=(0,0)),ex,ey)
H=affinity.translate(affinity.scale(hull,s,s,origin=(0,0)),ex,ey)
mind=min(H.distance(g) for g in [window]+[c[1] for c in cuts]+csk)
edge=min(ex,ey,PW-(ex+EW*s),PH-(ey+EH*s))
s=float(s); ex=float(ex); ey=float(ey); mind=float(mind); edge=float(edge)
info=dict(scale=round(s,4),w=round(EW*s,2),h=round(EH*s,2),x0=round(ex,2),y0=round(ey,2),x1=round(ex+EW*s,2),y1=round(ey+EH*s,2),
          min_clear_to_cutouts=round(mind,2),min_clear_to_edge=round(edge,2))
print(info)
json.dump(info,open(D+'outputs/sketches/front_panel_with_possum.json','w'),indent=1)

def patch(g,**kw):
    vs=[];cs=[]
    for p in (g.geoms if hasattr(g,'geoms') else [g]):
        for ring in [p.exterior]+list(p.interiors):
            c=list(ring.coords); vs+=c; cs+=[Path.MOVETO]+[Path.LINETO]*(len(c)-2)+[Path.CLOSEPOLY]
    return PathPatch(Path(vs,cs),**kw)

fig,ax=plt.subplots(figsize=(13,7.6),dpi=150)
# brushed aluminium: horizontal streak noise
rng=np.random.default_rng(3); n=rng.normal(0,1,(530,1)).repeat(1031,1)
n=n*0.5+np.cumsum(rng.normal(0,0.25,(530,1031)),1)*0.02+rng.normal(0,0.35,(530,1031))
c_=np.cumsum(np.pad(n,((0,0),(30,30)),mode='edge'),1); n=(c_[:,60:]-c_[:,:-60])[:,:1031]/60; n=(n-n.min())/(n.max()-n.min())
img=0.70+0.16*n; rgb=np.dstack([img*0.97,img*0.98,img*1.0])
grad=np.linspace(1.04,0.93,530)[:,None,None]; rgb=np.clip(rgb*grad,0,1)
plate=patch(box(0,0,PW,PH).buffer(0),fc='none',ec='none'); ax.add_patch(plate)
im=ax.imshow(rgb,extent=(0,PW,0,PH),origin='lower',zorder=1); im.set_clip_path(plate)
ax.add_patch(Rectangle((0,0),PW,PH,fc='none',ec='#555',lw=1.4,zorder=5))
# etch: frosted / darker
ax.add_patch(patch(E,fc='#5d6168',ec='#4a4e55',lw=0.15,alpha=0.82,zorder=3))
hole=dict(fc='#1c1d20',ec='#0d0d0d',lw=0.8,zorder=4)
ax.add_patch(patch(window,**hole))
for k,g,lab in cuts: ax.add_patch(patch(g,**hole))
for (x,y),c in zip(CSK,csk):
    ax.add_patch(patch(c,fc='#a9adb3',ec='#666',lw=0.6,zorder=4)); ax.add_patch(patch(Point(x,y).buffer(4.19/2,64),**hole))
# LED colours peeking through
for col,(k,g,lab) in zip(['#3c3','#3c3','#3c3','#3c3','#f90','#e22'],[c for c in cuts if c[2].startswith('LED')]):
    ax.add_patch(patch(g.buffer(-0.5),fc=col,ec='none',alpha=0.6,zorder=4))
# dimensions
C='#2b5d9b'; fs=7
def dh(x0,x1,y,t,above=True):
    ax.annotate('',xy=(x0,y),xytext=(x1,y),arrowprops=dict(arrowstyle='<->',lw=0.6,color=C),zorder=6)
    ax.text((x0+x1)/2,y+(0.6 if above else -1.8),t,ha='center',fontsize=fs,color=C,zorder=6)
def dv(x,y0,y1,t):
    ax.annotate('',xy=(x,y0),xytext=(x,y1),arrowprops=dict(arrowstyle='<->',lw=0.6,color=C),zorder=6)
    ax.text(x+0.7,(y0+y1)/2,t,va='center',rotation=90,fontsize=fs,color=C,zorder=6)
def ext(x0,y0,x1,y1): ax.plot([x0,x1],[y0,y1],lw=0.35,color=C,ls=':',zorder=6)
dh(0,PW,-5,f'{PW:.2f}',False); dv(PW+4,0,PH,f'{PH:.2f}')
ext(0,0,0,-6); ext(PW,0,PW,-6); ext(PW,0,PW+5,0); ext(PW,PH,PW+5,PH)
i=info
dh(i['x0'],i['x1'],PH+2.2,f"etch {i['w']:.1f} wide"); ext(i['x0'],i['y1'],i['x0'],PH+3); ext(i['x1'],i['y1'],i['x1'],PH+3)
dv(i['x1']+1.5,i['y0'],i['y1'],f"{i['h']:.1f}"); ext(i['x1'],i['y0'],i['x1']+2.5,i['y0'])
ax.text(i['x0'],i['y0']-1.6,f"etch origin X {i['x0']:.1f}, Y {i['y0']:.1f}",fontsize=6.5,color=C,zorder=6)
dh(0,cx,-2.4,f'fan CL {cx:.2f}',False); ext(cx,0,cx,cy)
ax.text(cx,cy,'hub\nØ19',ha='center',va='center',fontsize=6.5,color='#333',zorder=6)
ax.annotate('guard window Ø38, 4 spokes 1.8',xy=(cx+13.4,cy-13.4),xytext=(cx+8,-2.0),fontsize=6.5,color=C,arrowprops=dict(arrowstyle='->',lw=0.5,color=C),zorder=6)
ax.annotate('4× M3 Ø3.4, 32 pitch',xy=(42.81,42.545),xytext=(30,PH+2.2),fontsize=6.5,color=C,arrowprops=dict(arrowstyle='->',lw=0.5,color=C),zorder=6)
for n_,(k,g,lab) in zip(['25','50','75','100','CHG','PWR'],[c for c in cuts if c[2].startswith('LED')]):
    ax.text(g.centroid.x,g.centroid.y-2.9,n_,ha='center',fontsize=5.5,color='#333',zorder=6)
ax.text(50.66,12.2,'6× LED Ø2.5, 3.9 pitch',fontsize=6.5,color=C,zorder=6)
ax.text(80.41,15.6,'ON/OFF\n7.5×3.2',ha='center',va='top',fontsize=6,color='#333',zorder=6)
ax.text(93.91,14.0,'USB-C\n11.5×6.5',ha='center',va='top',fontsize=6,color='#333',zorder=6)
ax.annotate('4× Hammond csk Ø4.19 (existing)',xy=(99.06,3.81),xytext=(72,4.6),fontsize=6,color=C,arrowprops=dict(arrowstyle='->',lw=0.5,color=C),zorder=6)
ax.set_xlim(-6,PW+8); ax.set_ylim(-8,PH+7); ax.set_aspect('equal'); ax.axis('off')
ax.set_title(f"POSSUM BOX - FRONT end panel (outside view, to scale, mm) - laser etch {i['w']:.1f} × {i['h']:.1f} mm, ≥{min(i['min_clear_to_cutouts'],i['min_clear_to_edge']):.1f} mm from all features - DRAFT",fontsize=9)
ax.plot([PW-20,PW],[PH+5.2,PH+5.2],'k',lw=1.4); ax.text(PW-10,PH+5.7,'20 mm',ha='center',fontsize=6)
fig.tight_layout(); fig.savefig(D+'outputs/sketches/front_panel_with_possum.png',dpi=150); print('saved')
