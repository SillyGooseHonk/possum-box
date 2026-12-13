# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Rev E hand-drawn power copper (exec'd from gen_pcb.py with all helpers in scope).
# Signals are left for Freerouting (scripts/route.sh); planes: In1 = GND, In2 = +5V.
from shapely.geometry import box as sbox
from shapely.ops import unary_union
def uzone(net,layer,rects,pri):
    g=unary_union([sbox(*r) for r in rects]).simplify(0.001)
    zone(net,layer,[(round(x,3),round(y,3)) for x,y in list(g.exterior.coords)[:-1]],pri=pri)
board_poly=[(x,y) for x,y in outline]
# ---------------- planes / pours ----------------
zone('GND','1',board_poly,pri=0,name='GND_plane_In1')
zone('+5V','2',board_poly,pri=0,name='P5V_plane_In2')
zone('GND','F',board_poly,pri=0,name='GND_pour_F',thermal=True)
zone('GND','B',board_poly,pri=0,name='GND_pour_B',thermal=True)
# ---------------- charger U1 ----------------
uzone('SW1N','F',[(59.7,92.55,65.4,97.8)],6)
uzone('SYS','F',[(57.55,94.75,59.3,101.6),(57.55,98.2,79.6,101.6),(66.0,92.75,72.4,98.2),(68.4,87.2,72.4,92.75),(72.4,93.6,76.4,98.2)],6)
uzone('BATP','F',[(56.2,94.75,57.35,97.2),(48.4,97.0,57.35,101.6)],5)
uzone('BATP','B',[(38.0,92.6,51.4,105.6)],6)
for x in (49.2,50.4):
    for y in (97.8,99.0,100.2):
        via(x,y,'BATP',0.8,0.4)
for x in (57.75,58.25): track([(x,93.96),(x,95.2)],0.25,'SYS')
for x in (56.75,57.25): track([(x,93.96),(x,95.2)],0.25,'BATP')
track([(58.75,93.96),(58.75,93.1)],0.2,'GND'); track([(59.25,93.96),(59.25,93.5),(59.05,93.1)],0.2,'GND')
for y in (91.25,91.75): track([(56.04,y),(57.0,y)],0.25,'GND')
for x in (57.4,58.6):
    for y in (91.4,92.6): via(x,y,'GND')
track([(58.75,90.04),(58.25,90.04)],0.2,'BQ_DPDM')                   # D+ = D- (DCP detect)
track([(59.25,90.04),(59.25,88.9)],0.3,'VBUS'); track([(59.25,88.9),(59.62,87.4)],0.5,'VBUS')
track([(59.62,87.4),(59.45,85.4),(59.45,83.6)],0.8,'VBUS')
for x in (59.0,59.9): via(x,83.2,'VBUS',0.8,0.4)
track([(59.0,83.2),(59.9,83.2)],0.8,'VBUS')
track([(59.96,91.25),(60.6,91.25),(61.3,90.95)],0.3,'PMID')
track([(59.96,91.75),(62.95,91.75)],0.25,'REGN')
track([(59.96,92.25),(60.6,92.25),(61.2,92.42)],0.25,'BTST')
for (px,py),(vx,vy) in [((61.75,88.95),(63.0,88.95)),((61.18,87.4),(62.4,87.4)),((61.35,85.4),(62.6,85.4)),((64.18,91.75),(64.75,90.85))]:
    track([(px,py),(vx,vy)],0.5,'GND'); via(vx,vy,'GND')
# VBUS trunk on B.Cu to the USB-C VBUS pads
track([(59.45,83.2),(66.6,83.2),(66.6,106.5),(86.5,106.5),(89.65,109.65),(89.65,110.4)],1.2,'VBUS','B')
via(89.65,110.4,'VBUS',0.8,0.4); via(94.55,110.4,'VBUS',0.8,0.4)
track([(89.65,110.4),(94.55,110.4)],0.8,'VBUS','B')
for x in (89.65,94.55): track([(x,110.4),(x,113.1)],0.6,'VBUS')
track([(90.85,113.1),(90.85,111.6),(91.0,111.2),(91.0,109.82)],0.2,'CC1')
track([(93.85,113.1),(93.85,111.6),(93.2,111.0),(93.2,109.82)],0.2,'CC2')
for x in (91.0,93.2): track([(x,108.18),(x,107.2)],0.4,'GND'); via(x,107.2,'GND')
# SYS / BAT decoupler ground returns
for (px,py),(vx,vy) in [((73.95,99.6),(73.95,100.9)),((61.35,100.2),(62.4,101.1)),((53.95,99.0),(53.95,100.4)),((70.78,101.8),(71.9,102.2))]:
    track([(px,py),(vx,vy)],0.5,'GND'); via(vx,vy,'GND')
# ---------------- battery: XB8089AF in the negative lead ----------------
uzone('BATN','F',[(27.4,92.4,35.0,97.75),(33.5,90.5,35.0,92.4),(35.0,95.0,47.6,101.6)],6)
track([(30.62,93.3),(30.62,92.1),(32.53,91.4)],0.25,'XB_VDD')
track([(33.43,89.4),(32.9,90.2),(32.53,91.4)],0.25,'XB_VDD')
for x in (28.12,29.38,30.65,31.92):
    track([(x,98.7),(x,100.3)],0.6,'GND')
    via(x,100.3,'GND',0.8,0.4); via(x,101.4,'GND',0.8,0.4)
track([(28.12,100.3),(31.92,100.3)],0.6,'GND'); track([(28.12,101.4),(31.92,101.4)],0.6,'GND')
# ---------------- boost U2 TPS61236P ----------------
uzone('GND','F',[(77.2,84.3,79.85,87.2),(78.3,87.2,79.85,92.3)],6)
uzone('+5V','F',[(80.1,84.3,88.7,92.3)],6)
track([(80.0,92.66),(79.7,92.72),(77.9,92.72)],0.3,'SW2N'); track([(77.9,92.72),(77.3,91.4),(77.0,90.2)],0.8,'SW2N')
track([(76.4,94.22),(77.1,94.22)],0.6,'SYS'); track([(77.1,94.22),(78.2,94.22),(78.6,93.6),(78.85,93.29)],0.3,'SYS')
for (x,y) in [(77.8,85.0),(77.8,86.3),(79.05,84.9)]: via(x,y,'GND')
for x in (82.3,83.4,84.5):
    for y in (86.4,88.2,89.3,90.4): via(x,y,'+5V')
via(79.75,95.15,'GND'); track([(79.75,93.96),(79.75,95.15)],0.25,'GND')
track([(79.25,93.96),(79.25,94.5),(78.7,95.05),(78.7,96.48)],0.2,'BOOST_CC'); track([(78.7,96.48),(80.6,96.52)],0.25,'BOOST_CC')
track([(78.7,98.12),(80.6,98.08)],0.3,'GND'); track([(79.65,98.1),(79.65,98.7)],0.3,'GND'); via(79.65,98.7,'GND')
track([(80.25,93.96),(80.25,94.5),(81.25,95.5),(85.5,95.5)],0.2,'BOOST_FB')
for x,y in [(82.2,96.48),(83.9,96.48),(85.5,96.52)]: track([(x,95.5),(x,y)],0.2,'BOOST_FB')
track([(82.2,98.12),(82.2,99.48)],0.25,'R11R12' if False else padnet[('R11','2')].lstrip('/'))
track([(82.2,101.12),(82.2,102.2)],0.3,'GND'); via(82.2,102.2,'GND')
track([(83.9,98.12),(85.5,98.08)],0.3,'+5V'); track([(84.7,98.1),(84.7,99.0)],0.3,'+5V'); via(84.7,99.0,'+5V')
track([(80.75,93.96),(80.75,94.3),(86.6,94.3),(87.2,94.78)],0.2,'BOOST_EN')
track([(87.2,96.42),(87.2,97.4)],0.3,'GND'); via(87.2,97.4,'GND')
# ---------------- silkscreen ----------------
text('DO NOT PLACE XIAO MODULES (hand-fit)',20.5,74.6,1.0,thick=0.15)
text('POSSUM BOX - XIAO C5 WARDRIVER rev E  DRAFT',49.75,4.0,1.2,thick=0.18)
text('BAT-',38.5,103.4,1.0,thick=0.15); text('BAT+',45.5,103.4,1.0,thick=0.15); text('-',40.2,102.0,1.0,thick=0.15); text('+',44.8,102.0,1.0,thick=0.15)
text('NTC',51.0+1.0,76.6,0.9,thick=0.15)
text('FAN1',8.3,108.4,1.0,thick=0.15); text('FAN2 (opt)',19.8,108.4,1.0,thick=0.15)
text('SWIO',3.5,72.6,0.9,thick=0.15,rot=0)
text('ON/OFF',SWX,103.4+1.2,0.9,thick=0.15)
for ref,x in zip(LEDS,LEDX):
    lab={'D9':'25','D10':'50','D11':'75','D12':'100','D8':'CHG','D7':'PWR'}[ref]
    text(lab,x,LY-7.0,0.7,thick=0.12)
text('rev E DRAFT',49.75,60.0,1.5,layer=pcbnew.B_SilkS,thick=0.2,mirror=True)
track([(77.1,95.78),(76.9,97.35)],0.5,'GND'); via(77.0,96.55,'GND')
