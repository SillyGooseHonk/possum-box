# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Rev E PCB generator: placement + hand-drawn power copper; signals are finished by Freerouting (route.sh).
import pcbnew, json, sys, math
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from sexp import parse
PROJ='xiao-c5-wardriver-carrier-revE'
D=str(pathlib.Path(__file__).resolve().parent.parent) + '/'
STAGE=sys.argv[1] if len(sys.argv)>1 else 'place'
meta=json.load(open(D+'build/sch_meta.json'))
n=parse(open(D+'build/net.net').read())[0]
nets=[e for e in n if isinstance(e,list) and e[0]=='nets'][0][1:]
padnet={}; netnames=[]
for net in nets:
    name=[a for a in net if isinstance(a,list) and a[0]=='name'][0][1].strip('"')
    netnames.append(name)
    for x in net:
        if isinstance(x,list) and x[0]=='node':
            padnet[(x[1][1].strip('"'),x[2][1].strip('"'))]=name
OX,OY=100.0,100.0
mm=pcbnew.FromMM
def P(x,y): return pcbnew.VECTOR2I(mm(OX+x),mm(OY+y))
b=pcbnew.BOARD()
ds=b.GetDesignSettings()
ds.SetCopperLayerCount(4)
NET={}
for nm in netnames:
    ni=pcbnew.NETINFO_ITEM(b,nm); b.Add(ni); NET[nm]=ni
def NN(n): return NET[n] if n in NET else NET['/'+n]
FP={}
def addfp(ref,x,y,rot):
    c=[c for c in meta['comps'] if c['ref']==ref][0]
    lib,name=c['fp'].split(':')
    path=D+'lib/revE.pretty' if lib=='revE' else f'/usr/share/kicad/footprints/{lib}.pretty'
    f=pcbnew.FootprintLoad(path,name)
    f.SetFPID(pcbnew.LIB_ID(lib,name))
    f.SetReference(ref); f.SetValue(c['value'])
    f.SetPath(pcbnew.KIID_PATH('/'+c['uuid']))
    try: f.SetSheetname('/'); f.SetSheetfile(PROJ+'.kicad_sch')
    except Exception: pass
    for fld in ('LCSC','MPN'):
        if c.get(fld.lower()):
            try: f.SetField(fld,c[fld.lower()])
            except Exception: pass
    b.Add(f)
    f.SetPosition(P(x,y)); f.SetOrientationDegrees(rot)
    for p in f.Pads():
        nm=padnet.get((ref,p.GetNumber()))
        if nm: p.SetNet(NET[nm])
    FP[ref]=f
    return f
def pad(ref,num,i=0):
    ps=[p for p in FP[ref].Pads() if p.GetNumber()==num]
    if not ps: raise KeyError((ref,num))
    v=ps[i].GetPosition(); return (pcbnew.ToMM(v.x)-OX,pcbnew.ToMM(v.y)-OY)
L={'F':pcbnew.F_Cu,'B':pcbnew.B_Cu,'1':pcbnew.In1_Cu,'2':pcbnew.In2_Cu}
def track(pts,w,net,layer='F'):
    for a,c in zip(pts,pts[1:]):
        t=pcbnew.PCB_TRACK(b); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w)); t.SetLayer(L[layer]); t.SetNet(NN(net)); b.Add(t)
def via(x,y,net,d=0.6,drill=0.3):
    v=pcbnew.PCB_VIA(b); v.SetPosition(P(x,y)); v.SetWidth(mm(d)); v.SetDrill(mm(drill)); v.SetNet(NN(net)); b.Add(v)
def line(a,c,layer,w=0.15):
    s=pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(*a)); s.SetEnd(P(*c)); s.SetLayer(layer); s.SetWidth(mm(w)); b.Add(s)
def text(t,x,y,size=1.5,layer=pcbnew.F_SilkS,thick=0.2,rot=0,mirror=False):
    tx=pcbnew.PCB_TEXT(b); tx.SetText(t); tx.SetPosition(P(x,y)); tx.SetLayer(layer)
    tx.SetTextSize(pcbnew.VECTOR2I(mm(size),mm(size))); tx.SetTextThickness(mm(thick)); tx.SetTextAngleDegrees(rot)
    if mirror: tx.SetMirrored(True)
    b.Add(tx)
ZONES=[]
def zone(net,layer,pts,pri=1,clear=0.25,name=None,thermal=False,minw=0.25):
    z=pcbnew.ZONE(b); z.SetLayer(L[layer]); z.SetNet(NN(net))
    o=z.Outline(); o.NewOutline()
    for (x,y) in pts: o.Append(mm(OX+x),mm(OY+y))
    z.SetLocalClearance(mm(clear)); z.SetMinThickness(mm(minw))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(mm(0.3)); z.SetThermalReliefSpokeWidth(mm(0.5)); z.SetAssignedPriority(pri)
    z.SetZoneName(name or f'{net}_{layer}_{len(ZONES)}')
    b.Add(z); ZONES.append((net,layer,pts)); return z
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
# ======================= board outline (Hammond 1455N1201) =======================
W=99.5; LM=118.5          # main body; slots give 100 +-0.51 -> 99.5 leaves 0.25 per side
TAB_Y=120.3               # front tab reaches 0.55 mm short of the front panel inner face
NX0,NX1,NY=3.5,46.5,109.5 # fan notch (40 mm fan, intake, mounted on the front panel)
TX1=97.8                  # front tab right end (bezel window ends at board x 98.3)
RT=[(14.0,24.0),(75.5,85.5)]; RTY=-1.8   # rear tabs: locate the board against the rear panel
outline=[(0,0),(RT[0][0],0),(RT[0][0],RTY),(RT[0][1],RTY),(RT[0][1],0),(RT[1][0],0),(RT[1][0],RTY),(RT[1][1],RTY),(RT[1][1],0),
 (W,0),(W,LM),(TX1,LM),(TX1,TAB_Y),(NX1,TAB_Y),(NX1,NY),(NX0,NY),(NX0,LM),(0,LM)]
for a_,c_ in zip(outline,outline[1:]+outline[:1]): line(a_,c_,pcbnew.Edge_Cuts,0.1)
# battery-lead pass-through slot (XH pack plug + NTC leads go down to the pack under the board).
# Sized for a JST XHP-2 housing (official 7.3 x 5.7 mm, 7.75 mm along the wire) or a mated
# 2-pin XH pair (header ~7.4 x 5.75 mm) to pass through with ~1.3-3.7 mm of margin.
# 11.0 x 7.0 mm obround, same X as before, grown 3.4 mm toward +Y (away from the XIAO row).
SL=(37.0,68.8,48.0,75.8); r=(SL[3]-SL[1])/2
line((SL[0]+r,SL[1]),(SL[2]-r,SL[1]),pcbnew.Edge_Cuts,0.1); line((SL[0]+r,SL[3]),(SL[2]-r,SL[3]),pcbnew.Edge_Cuts,0.1)
for cx_,st,ang in [((SL[0]+r,(SL[1]+SL[3])/2),(SL[0]+r,SL[3]),180),((SL[2]-r,(SL[1]+SL[3])/2),(SL[2]-r,SL[1]),180)]:
    s_=pcbnew.PCB_SHAPE(b); s_.SetShape(pcbnew.SHAPE_T_ARC); s_.SetLayer(pcbnew.Edge_Cuts); s_.SetWidth(mm(0.1))
    s_.SetCenter(P(*cx_)); s_.SetStart(P(*st)); s_.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang,pcbnew.DEGREES_T),True); b.Add(s_)
# ======================= XIAO grid (rev D module geometry) =======================
MOD_HALF_Y=10.6; MOD_HALF_X=9.3
CX=[19.75,49.75,79.75]; CYT=22.6; CYB=55.8; YC=(CYT+CYB)/2
for (m,pref,sref,cref,dref) in meta['sockets']:
    col=m%3; top=m<3; cx=CX[col]; cy=CYT if top else CYB
    s=1 if top else -1; rot=0 if top else 180
    addfp(pref,cx+s*7.62,cy-s*7.62,rot); addfp(sref,cx-s*7.62,cy-s*7.62,rot)
    addfp(cref,cx+s*10.6,cy-s*6.35,270 if top else 90)
    p1=pad(pref,'1')
    bx=cx+s*12.9; dy=cy-s*0.5
    addfp(dref,bx,dy,270 if top else 90)
    k=pad(dref,'1'); a=pad(dref,'2')
    mn=f'5V_M{m+1}'
    track([p1,(cx+s*10.6,cy-s*7.62),(bx,cy-s*7.62),k],1.5,mn)
    # anode -> +5V plane (In2) through 3 vias
    ay=a[1]+s*2.2
    track([a,(bx,ay)],1.5,'+5V')
    for dx_ in (-0.55,0.55): via(bx+dx_,ay,'+5V')
    via(bx,ay+s*1.0,'+5V')
    text('K',bx-s*2.7,k[1],0.9,thick=0.15)
    FP[dref].Reference().SetPosition(P(bx-s*2.7,dy+s*1.6)); FP[dref].Reference().SetTextAngleDegrees(90)
    FP[dref].Reference().SetTextSize(pcbnew.VECTOR2I(mm(0.8),mm(0.8))); FP[dref].Reference().SetTextThickness(mm(0.12))
    c2=pad(cref,'2'); vy=c2[1]+s*1.4
    track([c2,(c2[0],vy)],0.6,'GND'); via(c2[0],vy,'GND')
    x0,x1,y0,y1=cx-MOD_HALF_X,cx+MOD_HALF_X,cy-MOD_HALF_Y,cy+MOD_HALF_Y
    for a_,c_ in [((x0,y0),(x1,y0)),((x1,y0),(x1,y1)),((x1,y1),(x0,y1)),((x0,y1),(x0,y0))]:
        line(a_,c_,pcbnew.F_SilkS,0.15)
    text(f'XIAO {m+1}',cx,cy-1.5*s,1.5); text('USB-C',cx,cy-8.0*s,1.2); text('U.FL',cx,cy+8.0*s,1.2)
    text('5V',cx+s*11.2,cy-s*9.4,0.8,thick=0.15)
    FP[pref].Reference().SetLayer(pcbnew.F_Fab); FP[sref].Reference().SetLayer(pcbnew.F_Fab)
    text(f'{pref}/{sref}',cx,cy+(1.5 if top else -1.5),0.8,thick=0.12)
for i,(x,y) in enumerate([(4.0,4.0),(95.5,4.0),(4.0,70.5),(95.5,70.5)]):
    addfp(f'H{i+1}',x,y,0); FP[f'H{i+1}'].Reference().SetLayer(pcbnew.F_Fab)
# RT1 board NTC: between the XIAO rows, between columns 1 and 2 (hot spot)
addfp('RT1',34.75,YC,0)
# ======================= front strip: LEDs, SW1, USB-C =======================
LEDX=[48.85+3.9*i for i in range(6)]          # D9..D12 bar (25..100 %), D8 orange CHG, D7 red PWR (bar = green)
LEDS=['D9','D10','D11','D12','D8','D7']
LEDR={'D9':'R35','D10':'R36','D11':'R37','D12':'R38','D8':'R8','D7':'R3'}
LY=TAB_Y-1.65
for ref,x in zip(LEDS,LEDX):
    addfp(ref,x,LY,180)
    addfp(LEDR[ref],x,LY-4.2,90)
SWX,SWY=78.6,TAB_Y-6.7
addfp('SW1',SWX,SWY,180)
JX,JY=92.1,TAB_Y-3.15
addfp('J1',JX,JY,0)
# ======================= charger (U1 BQ25895) =======================
UX,UY=58.0,92.0
addfp('U1',UX,UY,270)              # right side (top->bottom): DSEL PMID REGN BTST SW SW ; bottom: BAT BAT SYS SYS PGND PGND
addfp('L1',66.6,96.0,0)            # pad1 SW (63.6) , pad2 SYS (69.6)
addfp('C12',61.75,89.9,90)          # PMID 22u: pad1 (PMID) bottom next to the PMID pin
addfp('C14',61.2,92.9,270)       # BTST 100n 0402: pad1 BTST / pad2 SW
addfp('C18',63.7,91.75,0)          # REGN 4.7u 0402
addfp('C10',60.4,87.4,0); addfp('C11',60.4,85.4,0)   # VBUS 1u + 10u
addfp('C15',60.4,100.2,0); addfp('C16',73.0,99.6,0)  # SYS 2x22u (in SYS pour)
addfp('C17',53.0,99.0,0)           # BAT 22u (in BAT pour)
addfp('R4',54.2,93.6,270)          # ILIM 120R
addfp('R5',52.4,90.0,90); addfp('R6',54.2,90.0,90)   # TS divider 5.1k / 30k
addfp('R7',52.4,93.6,90); addfp('JP1',52.2,86.6,0)
addfp('J3',51.0,74.0,0)            # NTC lead, vertical PH, next to the cable slot
addfp('R1',91.0,109.0,90); addfp('R2',93.2,109.0,90)  # CC 5.1k
# ======================= battery: J2 JST-XH (S2B-XH-A), U3 XB8089AF =======================
addfp('J2',43.75,99.0,180)         # S2B-XH-A: pin 1 = BATP (+) at (43.75,99), pin 2 = BATN (-) at (41.25,99); opening faces the cable slot
addfp('U3',30.0,96.0,0)
addfp('R9',32.6,89.4,0); addfp('C19',33.3,91.4,0)
# ======================= boost (U2 TPS61236P) =======================
BX,BY=80.0,93.0
addfp('U2',BX,BY,0)
addfp('L2',BX-6.2,89.1,0)         # pad2 (SW) right (x76.8), pad1 (SYS) left (x70.8)
addfp('C21',77.1,95.0,270); addfp('C20',76.9,98.3,90)
for i,c in enumerate(['C22','C23','C24']): addfp(c,BX,BY-2.6-2.0*i,180)
addfp('C9',90.0,88.8,0)
addfp('R13',78.7,97.3,270); addfp('C26',80.6,97.3,270); addfp('R11',82.2,97.3,270); addfp('R12',82.2,100.3,270)
addfp('R10',83.9,97.3,90); addfp('C25',85.5,97.3,90); addfp('R14',87.2,95.6,270)
addfp('R15',SWX+2.4,SWY-8.4,0)
addfp('U4',70.0,104.6,0); addfp('C27',70.0,101.8,0)
addfp('R16',73.8,104.0,90); addfp('R17',75.6,104.0,90); addfp('R18',77.4,104.0,90)
# ======================= MCU + fans =======================
MX,MY=14.0,86.0
addfp('U5',MX,MY,0)
addfp('C28',7.6,88.2,90); addfp('C29',5.8,88.2,90)
addfp('J6',3.5,76.0,0)
addfp('R20',21.0,90.6,90); addfp('R21',22.8,90.6,90); addfp('C30',24.6,90.6,90)
addfp('R22',21.0,84.0,90); addfp('R23',22.8,84.0,90); addfp('R19',24.6,84.0,90)
for n_,(hx) in [(1,4.5),(2,16.0)]:
    base=24+(n_-1)*5
    addfp(f'J{3+n_}',hx,105.4,0)
    addfp(f'Q{n_}',hx+7.6,98.4,0)
    addfp(f'R{base}',hx+4.0,97.2,0); addfp(f'R{base+1}',hx+4.0,99.2,0)
    addfp(f'R{base+2}',hx+7.6,101.3,0); addfp(f'R{base+3}',hx+0.6,99.6,90); addfp(f'R{base+4}',hx+1.4,96.2,90)
FP['J1'].SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
ds.SetAuxOrigin(P(0,0)); ds.SetGridOrigin(P(0,0))
# ---------------- report overlaps of courtyards (quick check) ----------------
def bbox(f):
    bb=f.GetBoundingBox(False); T=pcbnew.ToMM
    return (T(bb.GetLeft())-OX,T(bb.GetTop())-OY,T(bb.GetRight())-OX,T(bb.GetBottom())-OY)
json.dump({r:bbox(f) for r,f in FP.items()},open(D+'build/bbox.json','w'))
json.dump({r:{p.GetNumber()+('' if True else ''):(pcbnew.ToMM(p.GetPosition().x)-OX,pcbnew.ToMM(p.GetPosition().y)-OY) for p in f.Pads()} for r,f in FP.items()},open(D+'build/pads.json','w'))
exec(open(D+'scripts/pcb_copper.py').read()) if STAGE!='place' else None
pcbnew.SaveBoard(D+PROJ+'.kicad_pcb',b)
print('saved',STAGE)
