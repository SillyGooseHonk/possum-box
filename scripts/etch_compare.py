# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Side-by-side zoom crops: v7 etch (before) vs v8 etch (after), etch = dark on brushed-aluminium grey.
import sys,ezdxf,numpy as np,matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely.geometry import Polygon,box
from shapely import affinity
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
def load(f):
    polys=[]
    for e in ezdxf.readfile(f).modelspace():
        if e.dxftype()=='LWPOLYLINE':
            pts=[(p[0],p[1]) for p in e.get_points()]
            if len(pts)>=3: polys.append(Polygon(pts).buffer(0))
    g=polys[0]
    for p in polys[1:]: g=g.symmetric_difference(p)
    x0,y0,x1,y1=g.bounds; g=affinity.translate(g,-x0,-y0); H=y1-y0
    return affinity.scale(g,1,-1,origin=(0,H/2))   # back to y-down
A=load(sys.argv[1]); B=load(sys.argv[2]); out=sys.argv[3]; PS=float(sys.argv[4]) if len(sys.argv)>4 else 0.47
REG=[('ground baby 1 - hands + feet',(6,44,24,58.2)),('ground baby 2 - feet',(21,49,40,58.2)),
     ('ground baby 3 - feet',(78,49,97,58.2)),('back babies - hands / claws',(51,17,77,37)),
     ("mama - hands on the biscuit",(30,27,52,41)),("mama - feet",(38,48,62,58.2))]
import os,json
if os.environ.get('REG'): REG=json.loads(os.environ['REG'])
from PIL import Image,ImageDraw,ImageFont
PX=float(sys.argv[5]) if len(sys.argv)>5 else 40.0     # px per master mm
def render(g,b):
    x0,y0,x1,y1=b; w,h=int((x1-x0)*PX),int((y1-y0)*PX)
    fig=plt.figure(figsize=(w/100,h/100),dpi=100); ax=fig.add_axes([0,0,1,1]); ax.set_facecolor('#c9ccd0')
    cl=g.intersection(box(*b))
    for p in (cl.geoms if hasattr(cl,'geoms') else [cl]):
        if p.geom_type!='Polygon' or p.is_empty: continue
        ax.fill(*p.exterior.xy,color='#33363b',lw=0)
        for i in p.interiors: ax.fill(*i.xy,color='#c9ccd0',lw=0)
    ax.set_xlim(x0,x1); ax.set_ylim(y1,y0); ax.axis('off'); fig.patch.set_facecolor('#c9ccd0')
    fig.canvas.draw(); im=Image.frombuffer('RGBA',fig.canvas.get_width_height(),fig.canvas.buffer_rgba()).convert('RGB'); plt.close(fig); return im
try: F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22); FB=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
except Exception: F=FB=ImageFont.load_default()
LA,LB=os.environ.get('LABELS','v7,v8').split(',')
rows=[]
for name,b in REG:
    a=render(A,b); c=render(B,b); w,h=a.size
    row=Image.new('RGB',(2*w+30,h+40),'white'); d=ImageDraw.Draw(row)
    d.text((0,6),f'BEFORE {LA} - {name}',fill='black',font=F); d.text((w+30,6),f'AFTER {LB} - {name}',fill='black',font=F)
    row.paste(a,(0,40)); row.paste(c,(w+30,40)); rows.append(row)
W=max(r.size[0] for r in rows); Ht=sum(r.size[1]+20 for r in rows)+70
out_im=Image.new('RGB',(W,Ht),'white'); d=ImageDraw.Draw(out_im)
d.text((0,10),f'POSSUM BOX front-panel laser etch - {LA} (before) vs {LB} (after).'+' Dark = etched. Crops at %.0f px/mm of panel.'%(PX/PS),fill='black',font=FB)
y=70
for r in rows: out_im.paste(r,(0,y)); y+=r.size[1]+20
out_im.save(out)
