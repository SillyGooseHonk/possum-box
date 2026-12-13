# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Trace black-on-white critter bitmaps to silkscreen-safe polygons (mm), saved as WKT. No potrace on the box: matplotlib contour at 0.5.
import sys,json,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
from shapely.geometry import Polygon,MultiPolygon
from shapely.ops import unary_union
from shapely import wkt
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
MINF=0.16   # min feature and min gap (mm)
def trace(name,height_mm,thicken=0.0):
    im=Image.open(D+name+'_src.jpg').convert('L'); W=500; im=im.resize((W,int(im.height*W/im.width)),Image.LANCZOS)
    a=(np.array(im)<128).astype(float); a=np.pad(a,2)
    cs=plt.contour(a,levels=[0.5]); plt.close()
    rings=[]
    for path in cs.get_paths():
        for poly in path.to_polygons():
            if len(poly)>3:
                p=Polygon(poly).buffer(0)
                if p.area>2: rings.append(p)
    g=Polygon()
    for r in rings: g=g.symmetric_difference(r)
    g=g.buffer(0)
    minx,miny,maxx,maxy=g.bounds; s=height_mm/(maxy-miny)
    from shapely import affinity
    g=affinity.translate(g,-minx,-miny); g=affinity.scale(g,s,s,origin=(0,0))   # image coords are already y-down like KiCad
    if thicken: g=g.buffer(thicken,join_style=1)        # fatten thin outlines so they survive the 0.16 mm rule
    r=MINF/2
    g=g.buffer(-r,join_style=1).buffer(r,join_style=1)        # drop black features < 0.16
    g=g.buffer(r,join_style=1).buffer(-r,join_style=1)        # close white gaps < 0.16
    g=g.simplify(0.02).buffer(0)
    g=MultiPolygon([p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.area>0.05])
    open(D+name+'.wkt','w').write(g.wkt)
    b=g.bounds; print(name,'%.1f x %.1f mm'%(b[2]-b[0],b[3]-b[1]),'parts',len(g.geoms),'pts',sum(len(p.exterior.coords)+sum(len(i.coords) for i in p.interiors) for p in g.geoms))
    fig,ax=plt.subplots(figsize=(5,5))
    for p in g.geoms:
        ax.fill(*p.exterior.xy,color='k')
        for i in p.interiors: ax.fill(*i.xy,color='w')
    ax.set_aspect('equal'); ax.invert_yaxis(); fig.savefig(D+name+'_traced.png',dpi=100); plt.close(fig)
for n,h,th in [('opossum',float(sys.argv[1]),0),('skunk',float(sys.argv[2]),0),('raccoon',float(sys.argv[3]),0),('panda',float(sys.argv[4]),0.07)]: trace(n,h,th)
