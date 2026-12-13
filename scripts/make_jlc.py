# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# JLCPCB BOM + CPL for rev E (adapted from rev D make_jlc.py, same correction maths).
# Inputs: build/bom_flat.csv (kicad-cli sch export bom, ungrouped), build/pos.csv (kicad-cli pcb export pos, drill origin)
import csv, collections, re, math, json
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/'); O=D+'outputs/jlcpcb/'
rows=[r for r in csv.DictReader(open(D+'build/bom_flat.csv')) if r['LCSC']]
g=collections.OrderedDict()
for r in rows: g.setdefault(r['LCSC'],dict(val=r['Value'],fp=r['Footprint'].split(':')[-1],mpn=r['MPN'],refs=[]))['refs'].append(r['Reference'])
def keyf(x): m=re.match(r'([A-Z]+)(\d+)',x); return (m[1],int(m[2]))
with open(O+'xiao-c5-wardriver-carrier-revE_JLCPCB_BOM.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Comment','Designator','Footprint','LCSC Part #'])
    for k,v in g.items(): w.writerow([f"{v['val']} ({v['mpn']})",','.join(sorted(v['refs'],key=keyf)),v['fp'],k])
# --- placement corrections (per LCSC part), KiCad-footprint-local vector to the EasyEDA origin + extra rotation
CORR={
 'C22438157':dict(center=(0.0,7.62),rot=270),  # same EasyEDA pkg HDR-TH_7P-P2.54-V-F as C5371993 (rev D verified): KiCad origin pin1, pins +Y; EasyEDA origin body centre, pins along X with pin1 at -X -> centre = pin4, rot +270
 'C165948':dict(center=(0.0,-1.40),rot=0),     # J1 USB-C TYPE-C-31-M-12. Rev D value (JLC built it). Audit: pads alone fit best at -1.57, shield legs at -1.40; KiCad fp vs EasyEDA fp differ by 0.17 mm along the pad length, so -1.40 keeps shield legs 0.03 mm and signal pads 0.18 mm (lengthwise) off
 # ---- added by the full audit (scripts/jlc_audit.py + jlc_verify.py): EasyEDA footprint pads rotated/translated onto our Gerber pads, pin to pin ----
 'C131337':dict(center=(1.0,0.0),rot=180),     # J3 NTC 2-pin: EasyEDA origin midway between the 2 pins (KiCad origin = pin 1), footprint is KiCad's rotated 180
 'C49257':dict(center=(0.0,2.54),rot=270),     # J6 SWIO 1x3 header: EasyEDA origin = middle pin, pins along X; KiCad origin = pin 1, pins along +Y
 'C33002':dict(center=(0.0,0.0),rot=270),      # U4 SOT-23-6 comparator: EasyEDA footprint is rotated 90 vs KiCad's
 'C5187096':dict(center=(0.0,0.0),rot=270),    # U5 CH32V003 20-pin: EasyEDA footprint is rotated 90 vs KiCad's
 'C8545':dict(center=(0.0,0.0),rot=180),       # Q1/Q2 SOT-23 MOSFET: EasyEDA fp rotated 180 vs KiCad's (pin1=G,2=S,3=D match our nets)
 'C3338':dict(center=(0.0,0.0),rot=180),       # C9 electrolytic CAP-SMD_BD6.3..-R-RD: EasyEDA pad 1 (+) is at +X, KiCad's at -X -> +180. Rev E JLC 2D preview with this rot: JLC '+' marker on the board '+' silk side, stripe on the '-' side.
                                              # NOTE Rev D C1 (same part/footprint, pad1=+5V) shipped with NO correction (rot 270 = KiCad rot) and is physically correct per the user, although the model says its preview would have shown + opposite the silk. Unresolved: JLC fixed polarity itself, or rotated it in the UI, or has a hidden 180 for this part. If the Rev E preview ever has to be overridden, change rot to 0 here (and nothing else).
 # C965874 D7 red LED: number-match would say 180, but EasyEDA numbers it anode=1 while our symbol is cathode=1. Polarity-match (anode<->anode) = no correction, same as C965875/C965877 (anode on +X side at rot 0 in all three EasyEDA fps)
 'C157931':dict(center=(1.25,0.0),rot=180),    # S2B-XH-A(LF)(SN): EasyEDA fp = KiCad fp rotated 180, origin = midway between pins 1 and 2
 'C240840':dict(center=(3.81,0.0),rot=180),    # Molex 47053-1000 / CONN-TH_47053-1000: KiCad origin pin1, pins +X; EasyEDA origin body centre, pin1 at +X -> centre = midway pin1-pin4 (7.62/2), rot +180 (same pattern as C157931)
}
lcsc_of={r['Reference']:r['LCSC'] for r in rows}
n=0
with open(O+'xiao-c5-wardriver-carrier-revE_JLCPCB_CPL.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['Designator','Mid X','Mid Y','Layer','Rotation'])
    for r in csv.DictReader(open(D+'build/pos.csv')):
        if r['Ref'] not in lcsc_of: continue
        th=float(r['Rot'])%360; x=float(r['PosX']); y=float(r['PosY'])
        c=CORR.get(lcsc_of[r['Ref']])
        if c:
            dx,dy=c['center']; t=math.radians(th)
            vx= dx*math.cos(t)+dy*math.sin(t); vy=-dx*math.sin(t)+dy*math.cos(t)
            x+=vx; y-=vy; th=(th+c['rot'])%360
        w.writerow([r['Ref'],f"{x:.4f}mm",f"{y:.4f}mm",'Top' if r['Side']=='top' else 'Bottom',f'{round(th,3):g}']); n+=1
# --- cost estimate from the stock snapshot (optional; snapshot may be missing after a box refresh)
import os
stock={}
stock_path=D+'build/lcsc_stock.txt'
if os.path.exists(stock_path):
    for line in open(stock_path):
        m=re.match(r'\s+(C\d+) .*\| stock (\d+) \| \$ ([\d.]+) \| (base|expand)( P)?',line)
        if m: stock[m[1]]=dict(stock=int(m[2]),price=float(m[3]),cls='basic' if m[4]=='base' else ('preferred' if m[5] else 'extended'))
tot=0; ext=0; rep=[]
for k,v in g.items():
    s=stock.get(k,{}); q=len(v['refs']); tot+=q*s.get('price',0)
    if s.get('cls')=='extended': ext+=1
    rep.append((k,v['mpn'],q,s.get('cls','?'),s.get('stock','?'),s.get('price','?')))
if stock:
    json.dump(dict(parts_per_board=round(tot,2),extended_unique=ext,lines=rep,placements=n),open(O+'cost_summary.json','w'),indent=1)
    print('placements',n,'unique',len(g),'parts $/board',round(tot,2),'extended unique',ext)
else:
    print('placements',n,'unique',len(g),'(no lcsc_stock.txt; BOM/CPL written, cost_summary skipped)')
