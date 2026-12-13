# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Clean standalone preview of the possum family silk as printed (white on green), no axes.
import sys, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from shapely import wkt
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
src,out,label=sys.argv[1],sys.argv[2],sys.argv[3]
g=wkt.loads(open(D+src).read()); x0,y0,x1,y1=g.bounds
fig,ax=plt.subplots(figsize=(10,6.2)); bg='#2f4a2f'; fig.patch.set_facecolor(bg); ax.set_facecolor(bg)
for p in g.geoms:
    ax.fill(*p.exterior.xy,color='#f4f4ee',lw=0)
    for i in p.interiors: ax.fill(*i.xy,color=bg,lw=0)
ax.set_xlim(x0-0.6,x1+0.6); ax.set_ylim(y1+0.6,y0-0.6); ax.set_aspect('equal'); ax.axis('off')
ax.text(x0,y1+0.45,f'{label} - {x1-x0:.1f} x {y1-y0:.1f} mm',color='#cfd8cf',fontsize=8,va='top')
fig.savefig(D+out,dpi=200,bbox_inches='tight',facecolor=bg)
