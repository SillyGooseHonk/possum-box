# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# v8 etch + bottom-silk vector from the pixel masks made by scripts/mama_v8.py (black = etched / printed).
# Etch: laser marked (fiber/UV ~0.05-0.1 mm spot), so it is NOT held to PCB silk rules: min feature/gap
# 0.08 mm at the final ~47 mm panel size (= 0.17 mm at the 100 mm master).
import sys,os,json,numpy as np,matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.argv=[sys.argv[0]]
from shapely.geometry import Polygon,MultiPolygon
from shapely import affinity
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
import importlib.util
spec=importlib.util.spec_from_file_location('ti',D+'scripts/trace_inv.py')
src=open(D+'scripts/trace_inv.py').read(); src=src[:src.index('MCS=')]     # reuse black_polys only
ns={}; exec(src,ns); black_polys=ns['black_polys']
def trace(png,width_mm,minf,simp,amin,holemin):
    g=black_polys(png,2560)
    x0,y0,x1,y1=g.bounds; s=width_mm/(x1-x0)
    g=affinity.scale(affinity.translate(g,-x0,-y0),s,s,origin=(0,0))
    r=minf/2
    g=g.buffer(r,join_style=1).buffer(-r,join_style=1)       # close gaps < minf
    g=g.buffer(-r,join_style=1).buffer(r,join_style=1)       # drop features < minf
    g=g.simplify(simp).buffer(0)
    ps=[p for p in (g.geoms if hasattr(g,'geoms') else [g]) if p.area>amin]
    ps=[Polygon(p.exterior,[i for i in p.interiors if Polygon(i).area>holemin]) for p in ps]
    m=MultiPolygon(ps); x0,y0,_,_=m.bounds
    return affinity.translate(m,-x0,-y0)
def feature_stats(m,step=0.005):
    # smallest etched width / unetched gap: largest r with p.buffer(-r) non-empty, per part (min over parts)
    def minw(p):
        lo,hi=0,1.0
        for _ in range(14):
            mid=(lo+hi)/2
            if p.buffer(-mid).is_empty: hi=mid
            else: lo=mid
        return 2*lo
    return min(minw(p) for p in m.geoms)
def write(m,base,comment):
    W_,H_=m.bounds[2],m.bounds[3]
    def ring_d(c): c=list(c); return 'M'+' L'.join('%.4f,%.4f'%(x,y) for x,y in c[:-1])+' Z'
    paths=' '.join(ring_d(p.exterior.coords)+' '+' '.join(ring_d(i.coords) for i in p.interiors) for p in m.geoms)
    open(base+'.svg','w').write(f'''<?xml version="1.0" encoding="UTF-8"?>
<!-- {comment} -->
<svg xmlns="http://www.w3.org/2000/svg" width="{W_:.3f}mm" height="{H_:.3f}mm" viewBox="0 0 {W_:.4f} {H_:.4f}">
<path fill="#000" fill-rule="evenodd" d="{paths}"/>
</svg>
''')
    import ezdxf
    doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace(); doc.layers.add('ETCH',color=7)
    for p in m.geoms:
        for ring in [p.exterior]+list(p.interiors):
            msp.add_lwpolyline([(x,H_-y) for x,y in list(ring.coords)[:-1]],close=True,dxfattribs={'layer':'ETCH'})
    doc.saveas(base+'.dxf')
mode=os.environ.get('MODE','master')
VER=os.environ.get('VER','v8')
CM=f"POSSUM BOX - {VER} (v7 cleanup + fine paw/toe lines; v9: fine grip lines under the back babies): screaming mama possum with dotted biscuit, 3 babies on her back + 3 on the ground. Original art, rev E. Units mm. Black = ETCH (light areas + outline; dark fur un-etched). Even-odd fill. Laser marking: min feature/gap 0.08 mm at panel size."
if mode=='master':
    PS=0.47                                                   # expected panel scale (checked after the panel fit)
    m=trace(D+f'art/{VER}/mama_{VER}_etch_mask.png',100.0,0.08/PS,0.004/PS,0.004/PS**2,0.003/PS**2)
    write(m,D+'outputs/art/possum_box_mama_biscuit',CM+' 100 mm master; panel size see possum_box_mama_biscuit_panel_size.svg')
    fig,ax=plt.subplots(figsize=(16,9.6))
    for p in m.geoms:
        ax.fill(*p.exterior.xy,color='k',lw=0)
        for i in p.interiors: ax.fill(*i.xy,color='w',lw=0)
    ax.set_aspect('equal'); ax.invert_yaxis(); ax.set_title(f'{VER} etch = black (100 mm master)')
    fig.savefig(D+'outputs/art/possum_box_mama_biscuit_preview.png',dpi=110,bbox_inches='tight'); plt.close(fig)
    open(D+f'art/{VER}/etch_master.wkt','w').write(m.wkt)
    print('etch %.1f x %.1f mm, %d parts, min width @100 %.3f'%(m.bounds[2],m.bounds[3],len(m.geoms),feature_stats(m)))
elif mode=='panel':                                           # true-size copy at the fitted panel scale
    from shapely import wkt
    info=json.load(open(D+'outputs/sketches/front_panel_with_possum.json'))
    m=affinity.scale(wkt.loads(open(D+f'art/{VER}/etch_master.wkt').read()),info['scale'],info['scale'],origin=(0,0))
    write(m,D+'outputs/art/possum_box_mama_biscuit_panel_size',CM+f" TRUE PANEL SIZE {m.bounds[2]:.2f} x {m.bounds[3]:.2f} mm, place at X {info['x0']} Y {info['y0']} (front panel outside view).")
    # smallest etched feature / un-etched gap: area that an opening (closing) with a disc of diameter d removes (adds)
    for d in (0.06,0.08,0.10,0.12):
        r=d/2; lost=m.area-m.buffer(-r,join_style=1).buffer(r,join_style=1).area
        gain=m.buffer(r,join_style=1).buffer(-r,join_style=1).area-m.area
        print('  d=%.2f mm: features thinner than d cover %.4f mm2, gaps narrower than d cover %.4f mm2'%(d,lost,gain))
    print('panel %.2f x %.2f mm, %d parts'%(m.bounds[2],m.bounds[3],len(m.geoms)))
elif mode=='silkB':
    m=trace(D+f'art/{VER}/mama_{VER}_silkB_mask.png',27.5,0.16,0.01,0.16*0.16*2,0.02)
    open(D+os.environ.get('SILK_OUT','art/mama_big.wkt'),'w').write(m.wkt)
    print('mama_big %.1f x %.1f mm parts %d min width %.3f'%(m.bounds[2],m.bounds[3],len(m.geoms),feature_stats(m)))
