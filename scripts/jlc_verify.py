#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
"""Independent pin-to-pin verification of a JLCPCB CPL.
For every CPL row: take JLC's (EasyEDA) footprint pads, rotate CCW by the CPL rotation, translate to the CPL x,y (Y-up, mm),
and compare with OUR pads read from the F.Cu Gerber (X2 %TO.P ref,pin attributes). Same pad number <-> same pad number.
usage: jlc_verify.py <gerber_F_Cu> <CPL.csv> <JLCPCB_BOM.csv> <easyeda_dir> [--pinmap]"""
import sys, csv, math, re, collections
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from jlc_audit_lib import *
from jlc_audit import norm_ee
# EasyEDA pad number -> our pad number where JLC's library numbers a polarised part opposite to our schematic symbol
# (chosen from the footprint's own +/- silk marks and the manufacturer datasheet, i.e. anode<->anode, cathode<->cathode)
PINMAP={'C965874':{'1':'2','2':'1'}}
def load_bom(p):
    out={}
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        code=r.get('LCSC Part #') or r.get('LCSC')
        for ref in re.split(r'[,\s]+',r.get('Designator') or r.get('Reference') or ''):
            if ref and code: out[ref]=code
    return out
def run(gtl,cpl,bom,eedir,pinmap=True,quiet=False):
    G=gerber_pad_flashes(gtl); B=load_bom(bom); rows=[]
    ee={}
    for r in csv.DictReader(open(cpl)):
        ref=r['Designator']; code=B.get(ref)
        if not code: rows.append((ref,None,'NOBOM')); continue
        if code not in ee: ee[code]=easyeda_pads(f'{eedir}/{code}.json')
        X=float(r['Mid X'].replace('mm','')); Y=float(r['Mid Y'].replace('mm','')); R=float(r['Rotation'])
        e=norm_ee(ee[code]['pads'],ref)
        if pinmap and code in PINMAP: e=[(PINMAP[code].get(n,n),x,y) for n,x,y in e]
        moved=[(n,)+tuple(a+b for a,b in zip(rot_ccw(x,y,R),(X,Y))) for n,x,y in e]
        ours=[(n,x,y) for n,x,y in G.get(ref,[]) if n and not (ref=='J1' and n=='S1')]
        w,pairs,mo,me=match_pads(moved,ours,9)
        p1=[er for n,a,b,er in pairs if n in('1','A1')]
        rows.append((ref,code,w,len(pairs),mo,me,max(p1) if p1 else None,R,X,Y))
    return rows
if __name__=='__main__':
    gtl,cpl,bom,eedir=sys.argv[1:5]
    rows=run(gtl,cpl,bom,eedir,pinmap='--nopinmap' not in sys.argv)
    for r in rows:
        if r[2] in('NOBOM',): print(r); continue
        ref,code,w,n,mo,me,p1,R,X,Y=r
        cls='EXACT' if w<=0.05 else ('LAND' if w<=0.30 else 'FAIL')
        print(f"{ref:5} {code:9} rot {R:5.0f} pads {n:2} max {w:.3f} pin1 {('%.3f'%p1) if p1 is not None else ' n/a'}  {cls} {'missing-in-ee '+str(mo) if mo else ''}{'missing-in-ours '+str(me) if me else ''}")
