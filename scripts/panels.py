# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Front / rear end-panel drawings for the Hammond 1455N1201 (DXF + 1:1 PDF + PNG face sketches).
# Panel coordinates: origin = lower-left corner of the 103.12 x 53.09 end plate, seen from OUTSIDE,
# +x right, +y up (enclosure floor/battery side = bottom).  Units mm.
import ezdxf, json, math, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, FancyBboxPatch, Polygon
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/'); OUT=D+'outputs/panels/'
PW,PH=103.12,53.09
# Corner radius of Hammond's end plate: measured from the vector outline in Hammond's official 1455N1201 drawing
# (https://www.hammfg.com/files/parts/pdf/1455N1201.pdf, END PLATE view, no dimension is printed): 3.97 mm (1455N1201) / 4.01 mm (1455N1201BK) -> R4.0 mm.
CORNER_R=4.0
CSK_NOTE='COUNTERSINKS (4x 82deg x dia 5.84) ON THE OUTSIDE (ETCHED) FACE, AS VIEWED FROM OUTSIDE - THIS VIEW. NOT ON THE INSIDE FACE.'
def rounded_outline_pts(w=None,h=None,r=None):
    # LWPOLYLINE x,y,bulge points (CCW), 90 deg corner arcs: bulge = tan(90/4 deg)
    import math as _m
    w=PW if w is None else w; h=PH if h is None else h; r=CORNER_R if r is None else r; b=_m.tan(_m.radians(90)/4)
    return [(r,0,0),(w-r,0,b),(w,r,0),(w,h-r,b),(w-r,h,0),(r,h,b),(0,h-r,0),(0,r,b)]
CSK=[(4.06,3.81),(99.06,3.81),(4.06,49.28),(99.06,49.28)]   # existing Hammond csk screw holes (dia 4.19, csk 5.84x82)
FLOOR=1.695; PCB_BOT=15.19; PCB_TOP=16.79                   # assumed (slot 9 from top, see notes)
FX=lambda bx: bx+1.81                                       # front: board x -> panel x
RX=lambda bx: 51.56-(bx-49.75)                              # rear (mirrored view from outside)

def obround(cx,cy,w,h):   # returns ('obround',...)
    return ('ob',cx,cy,w,h)
front=[]   # (kind, params..., label)
# 40 mm intake fan (board x 5..45), vertical centre 26.545
fcx,fcy=FX(25.0),26.545
HUB_D,OUT_D,SPOKE_W=19.0,38.0,1.8
SPOKES=(45,135,225,315)
for i in range(4):
    front.append(('sector',fcx,fcy,HUB_D/2,OUT_D/2,SPOKES[i],SPOKES[(i+1)%4]+(360 if i==3 else 0),SPOKE_W,
                  f'fan guard window: annulus dia {HUB_D:.0f}-{OUT_D:.0f}, 4 spokes {SPOKE_W} wide at 45 deg'))
for dx in (-16,16):
    for dy in (-16,16): front.append(('circle',fcx+dx,fcy+dy,3.4,'fan screw dia 3.4 (M3), 32 mm pitch'))
LEDX=[48.85+3.9*i for i in range(6)]; LEDN=['25% G','50% G','75% G','100% G','CHG O','PWR R']
for x,n in zip(LEDX,LEDN): front.append(('circle',FX(x),PCB_TOP+0.7,2.5,f'LED {n} dia 2.5 (side-view LED / light pipe)'))
# 2026-12-16: switch opening enlarged from 7.5 x 3.2 to match the USB-C cutout (11.5 x 6.5 obround); the SS-12D11G5R lever is 6.5 wide + 2.4 travel, ~4.2 tall, and did not pass the 7.5 x 3.2 slot.
front.append(('ob',FX(78.6),PCB_TOP+1.8,11.5,6.5,'ON/OFF slide-switch opening 11.5 x 6.5 obround, same as USB-C (was 7.5 x 3.2 lever slot until 2026-12-16)'))
front.append(('ob',FX(92.1),PCB_TOP+1.6,11.5,6.5,'USB-C cutout 11.5 x 6.5 obround (plug overmold clearance; bezel window edge at X 100.11)'))
rear=[]
SMA=[]; SMA_PITCH=17.5; SMA_Y=FLOOR+33.0   # 2026-12-16: pitch 16.0 -> 17.5 mm (Option A, user choice), still centred at X 51.56
for i in range(6):
    x=51.56+SMA_PITCH*(i-2.5); SMA.append((x,SMA_Y))
    rear.append(('circle',x,SMA_Y,6.5,'RP-SMA bulkhead dia 6.5 (1/4-36 UNS), single row, 17.5 mm pitch'))
VX=[9.81+3.5*k for k in range(24)]
for x in VX: rear.append(('ob',x,45.0,2.5,7.0,'exhaust slot 2.5 x 7 (upper band)'))
for x in VX: rear.append(('ob',x,24.6,2.5,7.0,'exhaust slot 2.5 x 7 (lower band)'))
# battery-level exhaust: below the PCB, on the side diagonally opposite the front fan
# (fan = board x 5..45 = LEFT in the front outside view -> opposite side = board x 47.5..93.5 = LEFT in the rear outside view)
BSLOT_W,BSLOT_H,BSLOT_P,BSLOT_N=2.0,9.0,4.0,12
BSLOT_Y=8.6                                   # panel Y 4.1..13.1  (inner floor 1.695, PCB underside 15.19)
BVX=[9.81+BSLOT_P*k for k in range(BSLOT_N)]
for x in BVX: rear.append(('ob',x,BSLOT_Y,BSLOT_W,BSLOT_H,f'battery exhaust slot {BSLOT_W:.0f} x {BSLOT_H:.0f} R1 ends, {BSLOT_P:.0f} mm pitch (2 mm web)'))

import numpy as np
def sector_pts(f,n=48):
    _,cx,cy,ri,ro,a0,a1,w,_l=f; h=w/2
    di,do=math.degrees(math.asin(h/ri)),math.degrees(math.asin(h/ro))
    pi=[(cx+ri*math.cos(math.radians(a)),cy+ri*math.sin(math.radians(a))) for a in np.linspace(a0+di,a1-di,n)]
    po=[(cx+ro*math.cos(math.radians(a)),cy+ro*math.sin(math.radians(a))) for a in np.linspace(a1-do,a0+do,n)]
    return pi+po, (a0+di,a1-di,a0+do,a1-do)
def write_dxf(feats,name,title):
    doc=ezdxf.new('R2010',setup=True); doc.units=ezdxf.units.MM; msp=doc.modelspace()
    for l,c in [('OUTLINE',7),('CUT',1),('EXISTING_HAMMOND',8),('TEXT',3),('REF',5),('NOTES_NO_CUT',3),('CSK_OUTSIDE_REF_NO_CUT',3)]: doc.layers.add(l,color=c)
    msp.add_lwpolyline(rounded_outline_pts(),format='xyb',close=True,dxfattribs={'layer':'OUTLINE'})   # R4 corners like Hammond's plate
    for x,y in CSK:
        msp.add_circle((x,y),4.19/2,dxfattribs={'layer':'EXISTING_HAMMOND'})
        msp.add_circle((x,y),5.84/2,dxfattribs={'layer':'CSK_OUTSIDE_REF_NO_CUT'})   # reference ring only: countersink opening on the OUTSIDE face
    msp.add_line((0,PCB_TOP),(PW,PCB_TOP),dxfattribs={'layer':'REF','linetype':'DASHED'})
    msp.add_line((0,FLOOR),(PW,FLOOR),dxfattribs={'layer':'REF','linetype':'DASHED'})
    for f in feats:
        if f[0]=='circle': msp.add_circle((f[1],f[2]),f[3]/2,dxfattribs={'layer':'CUT'})
        elif f[0]=='sector':
            _,cx,cy,ri,ro,a0,a1,w,_l=f; pts,(i0,i1,o0,o1)=sector_pts(f)
            A=dict(layer='CUT')
            msp.add_arc((cx,cy),ri,i0%360,i1%360,dxfattribs=A); msp.add_arc((cx,cy),ro,o0%360,o1%360,dxfattribs=A)
            P=lambda r,a:(cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a)))
            msp.add_line(P(ri,i0),P(ro,o0),dxfattribs=A); msp.add_line(P(ri,i1),P(ro,o1),dxfattribs=A)
        else:
            _,cx,cy,w,h,_l=f; r=min(w,h)/2
            if w>=h:
                x0,x1=cx-w/2+r,cx+w/2-r
                msp.add_line((x0,cy-r),(x1,cy-r),dxfattribs={'layer':'CUT'}); msp.add_line((x0,cy+r),(x1,cy+r),dxfattribs={'layer':'CUT'})
                msp.add_arc((x1,cy),r,-90,90,dxfattribs={'layer':'CUT'}); msp.add_arc((x0,cy),r,90,270,dxfattribs={'layer':'CUT'})
            else:
                y0,y1=cy-h/2+r,cy+h/2-r
                msp.add_line((cx-r,y0),(cx-r,y1),dxfattribs={'layer':'CUT'}); msp.add_line((cx+r,y0),(cx+r,y1),dxfattribs={'layer':'CUT'})
                msp.add_arc((cx,y1),r,0,180,dxfattribs={'layer':'CUT'}); msp.add_arc((cx,y0),r,180,360,dxfattribs={'layer':'CUT'})
    msp.add_text(title+' - OUTSIDE FACE VIEW - origin lower-left - mm - DRAFT',height=2.0,dxfattribs={'layer':'TEXT'}).set_placement((0,PH+3))
    msp.add_text(CSK_NOTE,height=1.6,dxfattribs={'layer':'NOTES_NO_CUT'}).set_placement((0,PH+7))
    msp.add_text('CORNERS: R4.0 mm ON ALL FOUR CORNERS (OUTLINE layer). LAYERS NOTES_NO_CUT / CSK_OUTSIDE_REF_NO_CUT / REF / TEXT ARE NOT CUT GEOMETRY.',height=1.6,dxfattribs={'layer':'NOTES_NO_CUT'}).set_placement((0,PH+10))
    doc.saveas(OUT+name+'.dxf')

def draw_panel(ax,feats,title,labels=True,dims=True):
    ax.add_patch(FancyBboxPatch((CORNER_R,CORNER_R),PW-2*CORNER_R,PH-2*CORNER_R,boxstyle=f'round,pad={CORNER_R}',fc='#d9dde2',ec='k',lw=1.2))
    for x,y in CSK:
        ax.add_patch(Circle((x,y),5.84/2,fc='none',ec='#777',lw=0.6,ls='--')); ax.add_patch(Circle((x,y),4.19/2,fc='white',ec='#555',lw=0.8))
    ax.plot([0,PW],[PCB_TOP,PCB_TOP],ls='--',lw=0.6,color='#2a7'); ax.plot([0,PW],[PCB_BOT,PCB_BOT],ls='--',lw=0.6,color='#2a7')
    ax.text(0.8,PCB_BOT-0.4,'PCB (behind panel)',fontsize=5,color='#2a7',va='top')
    ax.plot([0,PW],[FLOOR,FLOOR],ls=':',lw=0.6,color='#a52'); ax.text(PW-0.8,FLOOR+0.4,'inner floor',fontsize=5,color='#a52',ha='right')
    for f in feats:
        if f[0]=='circle': ax.add_patch(Circle((f[1],f[2]),f[3]/2,fc='white',ec='r',lw=0.9))
        elif f[0]=='sector': ax.add_patch(Polygon(sector_pts(f)[0],closed=True,fc='white',ec='r',lw=0.9))
        else:
            _,cx,cy,w,h,_l=f; r=min(w,h)/2
            ax.add_patch(FancyBboxPatch((cx-w/2+r,cy-h/2+r),w-2*r,h-2*r,boxstyle=f'round,pad={r}',fc='white',ec='r',lw=0.9))
    ax.set_xlim(-14,PW+8); ax.set_ylim(-12,PH+8); ax.set_aspect('equal'); ax.axis('off')
    ax.set_title(title,fontsize=9)

def feature_table(feats):
    rows=[]; seen={}
    for f in feats:
        if f[0]=='circle': rows.append((f'dia {f[3]:.2f}',f[1],f[2],f[4]))
        elif f[0]=='sector': rows.append((f'sector {f[5]%360:.0f}-{f[6]%360:.0f} deg',f[1],f[2],f[8]))
        else: rows.append((f'obround {f[3]:.1f} x {f[4]:.1f}',f[1],f[2],f[5]))
    return rows

def pdf(feats,name,title,notes):
    fig=plt.figure(figsize=(11.69,8.27))
    # 1:1 drawing: axes width in mm == data width
    W_MM=PW+22; H_MM=PH+20
    ax=fig.add_axes([12/297,(210-12-H_MM)/210,W_MM/297,H_MM/210])
    draw_panel(ax,feats,'')
    ax.set_xlim(-14,PW+8); ax.set_ylim(-12,PH+8)
    for f in feats:
        ax.plot([f[1]],[f[2]],'+',color='b',ms=4,mew=0.5)
    # dimension baselines
    ax.annotate('',xy=(0,-6),xytext=(PW,-6),arrowprops=dict(arrowstyle='<->',lw=0.6)); ax.text(PW/2,-8.5,f'{PW:.2f}',ha='center',fontsize=6)
    ax.annotate('',xy=(-6,0),xytext=(-6,PH),arrowprops=dict(arrowstyle='<->',lw=0.6)); ax.text(-8,PH/2,f'{PH:.2f}',rotation=90,va='center',fontsize=6)
    ax.text(0,PH+5,'ORIGIN = lower-left corner, viewed from OUTSIDE. TOP = lid side. Scale 1:1 on A4 (check the 50 mm bar).',fontsize=6)
    ax.plot([PW-50,PW],[PH+2.5,PH+2.5],'k',lw=1.5); ax.text(PW-25,PH+3.2,'50 mm',ha='center',fontsize=6)
    fig.text(0.5,0.97,title+'  -  DRAFT rev E',ha='center',fontsize=13,weight='bold')
    rows=feature_table(feats)
    y=0.47; fig.text(0.04,y+0.02,'Feature table (centre coordinates, mm, from panel lower-left, outside view):',fontsize=8,weight='bold')
    for i,(sz,x,yy,lab) in enumerate(rows):
        col=i//34; rr=i%34
        fig.text(0.04+col*0.48,y-0.0122*rr-0.01,f'{i+1:2d}  X {x:6.2f}  Y {yy:6.2f}  {sz:<18s} {lab}'[:118],fontsize=5,family='monospace')
    fig.text(0.56,0.88,'\n'.join(notes),fontsize=7,va='top',family='monospace')
    fig.savefig(OUT+name+'.pdf'); plt.close(fig)

fnotes=['Existing Hammond end-plate: 103.12 x 53.09 x 1.5 Al,','  corners R4.0 (Hammond drawing), 4x dia 4.19 holes (grey).','CSK 82deg x dia 5.84 (dashed) ON THE OUTSIDE FACE = this view.',
 'Red = cut. Blue + = centre mark for hand drilling.','PCB/floor lines are reference only (assumed slot 9 from top).',
 'Verify LED/USB/switch heights against the assembled PCB','  before cutting (tolerance stack ~ +-0.6 mm).',
 'Fan: 40x40x10 mm 5 V 4-wire PWM, blowing IN.','  Fan screws M3 x 16 through panel + guard.']
rnotes=['Existing Hammond end-plate: 103.12 x 53.09 x 1.5 Al, corners R4.0.','CSK 82deg x dia 5.84 (dashed) ON THE OUTSIDE FACE = this view.','6x RP-SMA female bulkhead (1/4-36), 6.5 mm holes,',
 '  ONE row, 17.5 mm pitch, 33 mm above inner floor, so','  antennas can be bent 90 deg upward without clashing.',
 '  8 mm hex nut (9.2 across corners): 8.3 mm gap; use','  an 8 mm nut driver / deep socket (no open wrench).',
 '48x exhaust slots 2.5 x 7 (two bands, 3.5 mm pitch).',
 '12x battery exhaust slots 2.0 x 9.0 (R1 ends), 4 mm pitch,',
 '  X 9.81..53.81, Y 4.1..13.1: below PCB (15.19), above',
 '  floor (1.70); side opposite the front fan.','Mirror note: OUTSIDE view - ANT n = XIAO n.']
write_dxf(front,'front_panel','FRONT PANEL 1455N1201 rev E'); write_dxf(rear,'rear_panel','REAR PANEL 1455N1201 rev E')
pdf(front,'front_panel','FRONT end panel - Hammond 1455N1201',fnotes); pdf(rear,'rear_panel','REAR end panel - Hammond 1455N1201',rnotes)
json.dump({'front':feature_table(front),'rear':feature_table(rear)},open(OUT+'panel_features.json','w'),indent=1)
# ---------------- face sketches (PNG) ----------------
def face_png(feats,name,title,extra):
    fig,ax=plt.subplots(figsize=(11,6.6)); draw_panel(ax,feats,title)
    extra(ax); ax.set_xlim(-16,PW+16); ax.set_ylim(-14,PH+10)
    fig.savefig(D+'outputs/sketches/'+name,dpi=150,bbox_inches='tight'); plt.close(fig)
def dim_h(ax,x0,x1,y,txt,fs=6):
    ax.annotate('',xy=(x0,y),xytext=(x1,y),arrowprops=dict(arrowstyle='<->',lw=0.5,color='#333')); ax.text((x0+x1)/2,y+0.6,txt,ha='center',fontsize=fs)
def dim_v(ax,x,y0,y1,txt,fs=6):
    ax.annotate('',xy=(x,y0),xytext=(x,y1),arrowprops=dict(arrowstyle='<->',lw=0.5,color='#333')); ax.text(x-0.6,(y0+y1)/2,txt,ha='right',va='center',fontsize=fs,rotation=90)
def front_extra(ax):
    ax.add_patch(Rectangle((FX(5),6.545),40,40,fc='none',ec='#36c',lw=0.8,ls='--')); ax.text(fcx,fcy,'hub',ha='center',va='center',fontsize=7,color='#36c'); ax.text(FX(5)+0.5,6.545+40.5,'40 mm FAN (intake) behind panel',fontsize=6,color='#36c')
    for x,n in zip(LEDX,LEDN): ax.text(FX(x),PCB_TOP+3.2,n,ha='center',fontsize=5.5,rotation=90,va='bottom')
    ax.text(FX(78.6),PCB_TOP+4.2,'ON/OFF',ha='center',fontsize=6); ax.text(FX(92.1),PCB_TOP+5.6,'USB-C 5V/3A',ha='center',fontsize=6)
    dim_h(ax,0,fcx,-4,f'{fcx:.2f}'); dim_h(ax,0,FX(LEDX[0]),-8,f'{FX(LEDX[0]):.2f} (LED 1), pitch 3.90'); dim_h(ax,0,FX(78.6),-11.5,f'{FX(78.6):.2f}')
    dim_h(ax,FX(78.6),FX(92.1),-11.5,f'{FX(92.1):.2f}'); dim_v(ax,-3,0,fcy,f'{fcy:.2f}'); dim_v(ax,-8,0,PCB_TOP+0.7,f'{PCB_TOP+0.7:.1f} LEDs')
    dim_v(ax,PW+6,0,PCB_TOP+1.6,f'{PCB_TOP+1.6:.1f} USB'); dim_h(ax,fcx-19,fcx+19,PH+2,'dia 38 guard window'); dim_h(ax,fcx-16,fcx+16,PH+5.5,'32 (fan screws)')
    ax.annotate('solid hub disc dia 19',xy=(fcx+3,fcy+3),xytext=(fcx+24,fcy+14),fontsize=6,arrowprops=dict(arrowstyle='->',lw=0.5))
    ax.annotate('4 spokes 1.8 wide',xy=(fcx+10,fcy+10),xytext=(fcx+24,fcy+20),fontsize=6,arrowprops=dict(arrowstyle='->',lw=0.5))
ANTMAP=[3,6,2,5,1,4]      # left->right in the outside view
def rear_extra(ax):
    for i,(x,y) in enumerate(SMA):
        ax.add_patch(Polygon([(x+4.62*math.cos(math.radians(30+60*k)),y+4.62*math.sin(math.radians(30+60*k))) for k in range(6)],closed=True,fc='none',ec='#999',lw=0.5,ls=':'))
        ax.text(x,y-6.6,f'ANT {ANTMAP[i]}',ha='center',fontsize=6)
    dim_h(ax,0,SMA[0][0],-4,f'{SMA[0][0]:.2f}')
    for i in range(5): dim_h(ax,SMA[i][0],SMA[i+1][0],-8,f'{SMA_PITCH:.2f}')
    dim_v(ax,-3,0,SMA[0][1],f'{SMA[0][1]:.2f}'); dim_v(ax,-8,0,45.0,'45.0 upper vents'); dim_v(ax,PW+6,0,24.6,'24.6 lower vents')
    dim_v(ax,PW+11,0,BSLOT_Y,f'{BSLOT_Y} batt. slots'); dim_v(ax,-12,BSLOT_Y-BSLOT_H/2,BSLOT_Y+BSLOT_H/2,'9.0',fs=5.5)
    dim_h(ax,BVX[0]-1,BVX[-1]+1,-11.5,f'battery exhaust: {BSLOT_N} slots 2.0 x 9.0 @ 4.0 (X {BVX[0]:.2f}..{BVX[-1]:.2f}), span {BVX[-1]-BVX[0]+BSLOT_W:.1f}',fs=6)
    ax.add_patch(Rectangle((0.3,FLOOR+1.0),PW-0.6,10.0,fc='none',ec='#c90',lw=0.7,ls='--'))
    ax.text(PW-1,FLOOR+6,'LiPo behind panel',fontsize=5.5,color='#a70',ha='right',va='center')
    ax.text(BVX[-1]+3,BSLOT_Y,'<- opposite the\n   front fan',fontsize=5.5,va='center',color='#c33')
    ax.text(PW/2,PH+3,'single row 6x RP-SMA dia 6.5 @ 17.5 mm (8 mm hex nuts shown dotted)  |  vents 2.5 x 7 @ 3.5 mm  |  battery vents 2 x 9 @ 4 mm  |  ANT n -> XIAO n',ha='center',fontsize=6.5)
face_png(front,'front_panel_face.png','FRONT panel face (outside view) - Hammond 1455N1201 - rev E DRAFT',front_extra)
face_png(rear,'rear_panel_face.png','REAR panel face (outside view) - 6x RP-SMA + exhaust - rev E DRAFT',rear_extra)
print('panels done')
