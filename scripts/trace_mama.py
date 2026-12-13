# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Trace the mama-possum-with-biscuit + 6 babies art: silkscreen WKT (sized in mm) and a clean standalone SVG/DXF for laser etching.
import sys,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from PIL import Image
from shapely.geometry import Polygon,MultiPolygon
from shapely import affinity
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
def trace(src,W,size,by='h',thicken=0.0,minf=0.16,simp=0.02):
    im=Image.open(src).convert('L'); im=im.resize((W,int(im.height*W/im.width)),Image.LANCZOS)
    a=(np.array(im)<128).astype(float); a=np.pad(a,2)
    cs=plt.contour(a,levels=[0.5]); plt.close()
    g=Polygon()
    for path in cs.get_paths():
        for poly in path.to_polygons():
            if len(poly)>3:
                p=Polygon(poly).buffer(0)
                if p.area>2: g=g.symmetric_difference(p)
    g=g.buffer(0); minx,miny,maxx,maxy=g.bounds
    s=size/((maxy-miny) if by=='h' else (maxx-minx))
    g=affinity.scale(affinity.translate(g,-minx,-miny),s,s,origin=(0,0))
    if thicken: g=g.buffer(thicken,join_style=1)
    r=minf/2
    g=g.buffer(-r,join_style=1).buffer(r,join_style=1).buffer(r,join_style=1).buffer(-r,join_style=1)
    g=g.simplify(simp).buffer(0)
    gs=[p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.area>minf*minf]
    g=MultiPolygon(gs); minx,miny,_,_=g.bounds; g=affinity.translate(g,-minx,-miny)
    return g
def preview(g,fn):
    fig,ax=plt.subplots(figsize=(10,6))
    for p in g.geoms:
        ax.fill(*p.exterior.xy,color='k')
        for i in p.interiors: ax.fill(*i.xy,color='w')
    ax.set_aspect('equal'); ax.invert_yaxis(); fig.savefig(fn,dpi=100); plt.close(fig)
src=D+'art/mama_src.jpg'
hs=float(sys.argv[1]) if len(sys.argv)>1 else 13.0
for name,h in (('mama',hs),('mama_big',float(sys.argv[2]) if len(sys.argv)>2 else 16.0)):
    g=trace(src,1000,h,'h',thicken=0.06)
    open(D+'art/'+name+'.wkt','w').write(g.wkt); b=g.bounds
    print(name,'%.1f x %.1f mm'%(b[2],b[3]),'parts',len(g.geoms)); preview(g,D+'art/'+name+'_traced.png')
# standalone etch vector: 100 mm wide, 0.2 mm min feature
import os,ezdxf; os.makedirs(D+'outputs/art',exist_ok=True)
g=trace(src,2000,100.0,'w',thicken=0.0,minf=0.2,simp=0.03)
W_,H_=g.bounds[2],g.bounds[3]
def ring_d(c): c=list(c); return 'M'+' L'.join('%.3f,%.3f'%(x,y) for x,y in c[:-1])+' Z'
paths=' '.join(ring_d(p.exterior.coords)+' '+' '.join(ring_d(i.coords) for i in p.interiors) for p in g.geoms)
open(D+'outputs/art/possum_box_mama_biscuit.svg','w').write(f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- POSSUM BOX - mama possum with biscuit + 6 babies. Original art, rev E. Units: mm. Black = etch (even-odd fill). -->
<svg xmlns="http://www.w3.org/2000/svg" width="{W_:.2f}mm" height="{H_:.2f}mm" viewBox="0 0 {W_:.3f} {H_:.3f}">
<path fill="#000" fill-rule="evenodd" d="{paths}"/>
</svg>
''')
doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace(); doc.layers.add('ETCH',color=7)
for p in g.geoms:
    for ring in [p.exterior]+list(p.interiors):
        msp.add_lwpolyline([(x,H_-y) for x,y in list(ring.coords)[:-1]],close=True,dxfattribs={'layer':'ETCH'})   # DXF is y-up
doc.saveas(D+'outputs/art/possum_box_mama_biscuit.dxf')
preview(g,D+'outputs/art/possum_box_mama_biscuit_preview.png')
print('etch vector %.1f x %.1f mm, %d parts'%(W_,H_,len(g.geoms)))
