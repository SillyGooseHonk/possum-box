# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Inverted-style critter art: silkscreen = the animal's LIGHT areas + a thin outline around the figure.
# Dark fur / eyes / masks stay bare board. Every silk feature and gap >= MINF (opening + closing).
import sys,os,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
from shapely.geometry import Polygon,MultiPolygon
from shapely.ops import unary_union
from shapely import affinity
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
def black_polys(src,W):
    im=Image.open(src).convert('L'); im=im.resize((W,int(im.height*W/im.width)),Image.LANCZOS)
    a=(np.array(im)<128).astype(float); a=np.pad(a,2)
    cs=plt.contour(a,levels=[0.5]); plt.close()
    g=Polygon()
    for path in cs.get_paths():
        for poly in path.to_polygons():
            if len(poly)>3:
                p=Polygon(poly).buffer(0)
                if p.area>2: g=g.symmetric_difference(p)
    return g.buffer(0)
def inv(src,size,by='h',OL=0.22,MINF=0.16,W=1000,simp=0.02,cbig=0.0,band=None,rawring=None,cs=0.008,amin=0.0):
    g=black_polys(src,W)
    minx,miny,maxx,maxy=g.bounds; s=size/((maxy-miny) if by=='h' else (maxx-minx))
    g=affinity.scale(affinity.translate(g,-minx,-miny),s,s,origin=(0,0))
    parts=g.geoms if hasattr(g,'geoms') else [g]
    c=cs*(g.bounds[2]-g.bounds[0])                                        # bridge tiny gaps in outlines (whisker breaks)
    gc=g.buffer(c,join_style=1).buffer(-c,join_style=1)
    pc=gc.geoms if hasattr(gc,'geoms') else [gc]
    S=unary_union([Polygon(p.exterior) for p in pc]).buffer(0)               # filled silhouette
    light=S.difference(g)                                                    # white areas inside the figure
    if band:                                                                 # bare (dark) band across the figure, y fractions
        from shapely.geometry import box as _box
        H=S.bounds[3]-S.bounds[1]; light=light.difference(_box(S.bounds[0]-1,S.bounds[1]+band[0]*H,S.bounds[2]+1,S.bounds[1]+band[1]*H))
    So=S
    if cbig:                                                                 # outline follows a more closed silhouette (fills gaps between babies and back)
        k=cbig*(S.bounds[2]-S.bounds[0])
        So=S.buffer(k,join_style=1).buffer(-k,join_style=1)
        So=unary_union([Polygon(p.exterior) for p in (So.geoms if hasattr(So,'geoms') else [So])])
    ring=So.difference(So.buffer(-OL,join_style=1))                          # outline band
    if rawring is not None:                                                  # keep the un-closed outline below y-fraction (ground babies' backs)
        from shapely.geometry import box as _box
        H=S.bounds[3]-S.bounds[1]
        ring=ring.union(S.difference(S.buffer(-OL,join_style=1)).intersection(_box(S.bounds[0]-1,S.bounds[1]+rawring*H,S.bounds[2]+1,S.bounds[3]+1)))
    silk=unary_union([light,ring]).buffer(0)
    r=MINF/2
    silk=silk.buffer(r,join_style=1).buffer(-r,join_style=1)                 # close gaps < MINF
    silk=silk.buffer(-r,join_style=1).buffer(r,join_style=1)                 # drop features < MINF
    silk=silk.simplify(simp).buffer(0)
    gs=[p for p in (silk.geoms if hasattr(silk,'geoms') else [silk]) if p.area>max(MINF*MINF*2,amin)]
    if amin:                                                                 # v7 cleanup: drop specks and pinholes
        gs=[Polygon(p.exterior,[i for i in p.interiors if Polygon(i).area>amin*0.6]) for p in gs]
    m=MultiPolygon(gs); x0,y0,_,_=S.bounds
    return affinity.translate(m,-x0,-y0),So
def preview(g,fn,bg='#3b5a3b'):
    fig,ax=plt.subplots(figsize=(8,5)); ax.set_facecolor(bg)
    for p in g.geoms:
        ax.fill(*p.exterior.xy,color='w')
        for i in p.interiors: ax.fill(*i.xy,color=bg)
    ax.set_aspect('equal'); ax.invert_yaxis(); fig.savefig(fn,dpi=110); plt.close(fig)
MCS=float(os.environ.get('MAMA_CS','0.008'))   # v6 mama: silhouette closing seals the open cheeks so faces read as light areas
JOBS=[('mama','v7/mama_v7_silk',12.0,'h',dict(cs=MCS,W=2000,amin=0.02)),('mama_big','v7/mama_v7',16.0,'h',dict(cs=MCS,W=2000,amin=0.03)),('skunk','skunk2',13.0,'w',{}),
      ('raccoon','raccoon7',14.0,'h',{}),('panda','panda7',14.0,'h',{})]
ONLY=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None
for name,src,h,by,kw in JOBS:
    if ONLY and name not in ONLY: continue
    m,_=inv(D+f'art/{src}_src.'+('png' if os.path.exists(D+f'art/{src}_src.png') else 'jpg'),h,by,**kw)
    open(D+f'art/{name}.wkt','w').write(m.wkt); b=m.bounds
    print(name,'%.1f x %.1f mm'%(b[2]-b[0],b[3]-b[1]),'parts',len(m.geoms)); preview(m,D+f'art/{name}_inv_preview.png')
# laser-etch vector, same style, 100 mm wide (outline 0.8 mm, min feature 0.25 mm)
import ezdxf; os.makedirs(D+'outputs/art',exist_ok=True)
m,S=inv(D+'art/v7/mama_v7_src.png',100.0,'w',OL=1.1,MINF=0.25,W=2560,simp=0.03,cs=MCS,amin=0.08)
W_,H_=S.bounds[2]-S.bounds[0],S.bounds[3]-S.bounds[1]
def ring_d(c): c=list(c); return 'M'+' L'.join('%.3f,%.3f'%(x,y) for x,y in c[:-1])+' Z'
paths=' '.join(ring_d(p.exterior.coords)+' '+' '.join(ring_d(i.coords) for i in p.interiors) for p in m.geoms)
open(D+'outputs/art/possum_box_mama_biscuit.svg','w').write(f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- POSSUM BOX - v7 (cleaned v6): screaming mama possum (long snout) with dotted biscuit, 3 babies on her back + 3 on the ground (mouths closed). Original art, rev E. Units mm.
     Black = ETCH (the animals' light areas + 1.1 mm outline; dark fur stays un-etched). Even-odd fill. -->
<svg xmlns="http://www.w3.org/2000/svg" width="{W_:.2f}mm" height="{H_:.2f}mm" viewBox="0 0 {W_:.3f} {H_:.3f}">
<path fill="#000" fill-rule="evenodd" d="{paths}"/>
</svg>
''')
doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace(); doc.layers.add('ETCH',color=7)
for p in m.geoms:
    for ring in [p.exterior]+list(p.interiors):
        msp.add_lwpolyline([(x,H_-y) for x,y in list(ring.coords)[:-1]],close=True,dxfattribs={'layer':'ETCH'})
doc.saveas(D+'outputs/art/possum_box_mama_biscuit.dxf')
fig,ax=plt.subplots(figsize=(10,6))
for p in m.geoms:
    ax.fill(*p.exterior.xy,color='k')
    for i in p.interiors: ax.fill(*i.xy,color='w')
ax.set_aspect('equal'); ax.invert_yaxis(); ax.set_title('etch = black'); fig.savefig(D+'outputs/art/possum_box_mama_biscuit_preview.png',dpi=110); plt.close(fig)
print('etch %.1f x %.1f mm, %d parts'%(W_,H_,len(m.geoms)))
