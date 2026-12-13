# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
import pcbnew,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from art_obst import obstacles
from shapely import wkt,affinity
from shapely.geometry import box
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
b=pcbnew.LoadBoard(sys.argv[1]); side=sys.argv[2]
OB,BD=obstacles(b,side)
for name in sys.argv[3:]:
    g=wkt.loads(open(D+'art/'+name+'.wkt').read())
    if side=='B': g=affinity.scale(g,-1,1,origin=(0,0))
    x0,y0,x1,y1=g.bounds; g=affinity.translate(g,-x0,-y0); w,h=x1-x0,y1-y0
    hull=g.convex_hull.buffer(0.2)
    fits=[]
    y=0.0
    while y<122:
        x=0.0
        while x<100:
            c=affinity.translate(hull,x,y)
            if BD.contains(c) and not c.intersects(OB): fits.append((round(x,1),round(y,1)))
            x+=1.0
        y+=1.0
    # summarise as clusters by y
    print(name,'%.1fx%.1f'%(w,h),'fits',len(fits))
    rows={}
    for x,y in fits: rows.setdefault(y,[]).append(x)
    for y in sorted(rows): print('  y',y,'x',rows[y][0],'..',rows[y][-1],len(rows[y]))
