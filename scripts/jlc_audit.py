#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
"""Full JLC CPL audit. For every placement, find the CPL (x,y,rot) that lands JLC's EasyEDA footprint pads on our PCB pads
(pad numbers matching, pin 1 -> pin 1), derive the per-LCSC-part make_jlc.py correction (center, rot) and check it is consistent.
Frame: CPL/gerber frame = lower-left origin, Y up: gx = x-OX, gy = OY-y (KiCad file coords)."""
import sys, re, csv, json, math, collections
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from jlc_audit_lib import *
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
OX,OY=100.0,220.3
EE=D+'outputs/jlcpcb_order/audit/easyeda/'
LAND_TOL=0.30   # same-pad-number rigid-fit residual accepted as "same land pattern, slightly different pad pitch"

def norm_ee(pads, ref):
    """expand combined USB-C names; drop shield numbers (checked separately)"""
    out=[]
    for n,x,y,l in pads:
        if not n: continue
        if ref=='J1':
            if re.fullmatch(r'(?:[AB]\d+){2}',n):
                for t in re.findall(r'[AB]\d+',n): out.append((t,x,y))
                continue
            if n in ('1','2','3','4'): continue
        out.append((n,x,y))
    return out
GERBER_FCU='/tmp/revE_origin_fix/gerbers/xiao-c5-wardriver-carrier-revE-F_Cu.gtl'   # ground truth: pad refs/pin numbers/positions from X2 attributes
_G=None
def norm_ours(pads, ref):
    global _G
    if _G is None: _G=gerber_pad_flashes(GERBER_FCU)
    return [(n,x,y) for n,x,y in _G[ref] if n and not (ref=='J1' and n=='S1')]

def main():
    kp=parse_kicad_pads(D+'xiao-c5-wardriver-carrier-revE.kicad_pcb')
    bom=[r for r in csv.DictReader(open(D+'build/bom_flat.csv')) if r['LCSC']]
    pos={r['Ref']:r for r in csv.DictReader(open(D+'build/pos.csv'))}
    ee={c:easyeda_pads(EE+f'{c}.json') for c in {r['LCSC'] for r in bom}}
    per=collections.defaultdict(list); issues=[]
    for r in bom:
        ref,code=r['Reference'],r['LCSC']; k=kp[ref]
        ours=norm_ours(k['pads'],ref); e=norm_ee(ee[code]['pads'],ref)
        sols=solve(e,ours,LAND_TOL); s=sols[0]
        amb=[x['rot'] for x in sols[1:] if x['err']<=LAND_TOL and x['npairs']==s['npairs']]
        th=float(pos[ref]['Rot'])%360
        ox,oy=k['x']-OX,OY-k['y']              # KiCad origin in CPL frame
        Tx,Ty=s['T']; vx=Tx-ox; vy=-(Ty-oy)    # make_jlc: x+=vx, y-=vy
        t=math.radians(th)
        dx=vx*math.cos(t)-vy*math.sin(t); dy=vx*math.sin(t)+vy*math.cos(t)   # inverse of make_jlc's rotation
        rc=(s['rot']-th)%360
        per[code].append(dict(ref=ref,th=th,R=s['rot'],T=s['T'],dx=dx,dy=dy,rc=rc,err=s['err'],npairs=s['npairs'],amb=amb,miss_o=s['miss_o'],miss_e=s['miss_e']))
    res={}
    for code,L in per.items():
        # consistency: same (rc, dx, dy) for all placements of the part
        key=lambda p:(round(p['rc'])%360,round(p['dx'],2)+0.0,round(p['dy'],2)+0.0)
        cnt=collections.Counter(key(p) for p in L); (kc,n)=cnt.most_common(1)[0]
        res[code]=dict(refs=[p['ref'] for p in L],rc=kc[0],dx=kc[1],dy=kc[2],consistent=(len(cnt)==1),n=len(L),
                       maxerr=max(p['err'] for p in L),amb=sorted({a for p in L for a in p['amb']}),
                       miss_o=sorted({m for p in L for m in p['miss_o']}),miss_e=sorted({m for p in L for m in p['miss_e']}),
                       variants=[(k_,c_) for k_,c_ in cnt.items()],ee_title=ee[code]['title'])
    json.dump(res,open(D+'outputs/jlcpcb_order/audit/solved_corrections.json','w'),indent=1)
    return res,per
if __name__=='__main__':
    res,per=main()
    print(f"{'LCSC':10} {'n':>3} {'rotcorr':>7} {'dx':>7} {'dy':>7} {'maxerr':>6}  cons  refs / notes")
    for code,v in sorted(res.items(),key=lambda kv:int(kv[0][1:])):
        note=''
        if v['amb']: note+=f" AMBIGUOUS rot also {v['amb']};"
        if v['miss_o'] or v['miss_e']: note+=f" pads only in EasyEDA {v['miss_o']} / only ours {v['miss_e']};"
        if not v['consistent']: note+=f" INCONSISTENT {v['variants']};"
        print(f"{code:10} {v['n']:>3} {v['rc']:>7} {v['dx']:>7.3f} {v['dy']:>7.3f} {v['maxerr']:>6.3f}  {'yes' if v['consistent'] else 'NO '}  {v['refs'][0]}.. {v['ee_title']}{note}")
