# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Enclosure assembly sketches (top view + side section) for the 1455N1201 rev E build.  Units mm.
import json, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, Circle, FancyBboxPatch
from matplotlib.path import Path
import matplotlib.patches as mpatches
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
# board coordinates: x across (0..99.5), y rear(0) -> front(118.5/120.3)
FRONT_IN=120.85; REAR_IN=-2.35; X_IN0,X_IN1=-0.25,99.75; WALL=1.6; PLATE=1.5
outline=[(0,0),(14,0),(14,-1.8),(24,-1.8),(24,0),(75.5,0),(75.5,-1.8),(85.5,-1.8),(85.5,0),(99.5,0),(99.5,118.5),(97.8,118.5),(97.8,120.3),(46.5,120.3),(46.5,109.5),(3.5,109.5),(3.5,118.5),(0,118.5)]
CX=[19.75,49.75,79.75]; CYT=22.6; CYB=55.8
BAT=(49.75-45,-1.0,90,104.5)
SMA_BX={3:93.50,6:76.00,2:58.50,5:41.00,1:23.50,4:6.00}   # board x of each RP-SMA (single row, 17.5 mm pitch since 2026-12-16; was 16 mm: 89.75..9.75)     # x0,y0,w,l  (90 x 104.5 envelope, behind the fan)
def dimh(ax,x0,x1,y,t,fs=7,c='#222'):
    ax.annotate('',xy=(x0,y),xytext=(x1,y),arrowprops=dict(arrowstyle='<->',lw=0.6,color=c)); ax.text((x0+x1)/2,y+1.0,t,ha='center',fontsize=fs,color=c)
def dimv(ax,x,y0,y1,t,fs=7,c='#222'):
    ax.annotate('',xy=(x,y0),xytext=(x,y1),arrowprops=dict(arrowstyle='<->',lw=0.6,color=c)); ax.text(x-1.0,(y0+y1)/2,t,ha='right',va='center',rotation=90,fontsize=fs,color=c)
fig,(ax,ax2)=plt.subplots(1,2,figsize=(17,11),gridspec_kw={'width_ratios':[1.0,1.15]})
# ================= TOP VIEW (lid removed) =================  plot X = board x, Y = board y (front at bottom)
ax.add_patch(Rectangle((X_IN0-WALL,REAR_IN-PLATE),(X_IN1-X_IN0)+2*WALL,(FRONT_IN-REAR_IN)+2*PLATE,fc='#b8bec6',ec='k',lw=1))
ax.add_patch(Rectangle((X_IN0,REAR_IN),X_IN1-X_IN0,FRONT_IN-REAR_IN,fc='#f4f5f7',ec='#555',lw=0.6))
ax.text(49.75,REAR_IN-PLATE-11.5,'REAR end panel: 6x RP-SMA in one row + exhaust',ha='center',fontsize=8,weight='bold')
ax.text(49.75,FRONT_IN+PLATE+4.5,'FRONT end panel: 40 mm intake fan, LEDs, ON/OFF, USB-C',ha='center',fontsize=8,weight='bold')
ax.add_patch(Rectangle(BAT[:2],BAT[2],BAT[3],fc='#ffe9a8',ec='#c90',lw=1,ls='--',alpha=0.55))
ax.text(BAT[0]+3,BAT[1]+BAT[3]-3,'LiPo 1S ~5000 mAh UNDER the PCB\nmax envelope 90 W x 104 L x 10 T',fontsize=7,color='#a70')
ax.add_patch(Polygon(outline,closed=True,fc='#2e7d4f',ec='k',lw=0.8,alpha=0.85))
ax.add_patch(FancyBboxPatch((37.0+3.5,68.8),11.0-7.0,7.0,boxstyle='round,pad=3.5',fc='#f4f5f7',ec='k',lw=0.6))
for m in range(6):
    col=m%3; top=m<3; cx=CX[col]; cy=CYT if top else CYB; s=1 if top else -1
    ax.add_patch(Rectangle((cx-9.3,cy-10.6),18.6,21.2,fc='#1d2b45',ec='w',lw=0.6))
    ax.text(cx,cy-2,f'XIAO {m+1}\nESP32-C5',ha='center',va='center',fontsize=6.5,color='w')
    ux,uy=cx+3.0,cy+8.0*s
    ax.add_patch(Circle((ux,uy),1.0,fc='gold',ec='k',lw=0.4))
    # pigtail: U.FL -> RP-SMA on the rear panel (column x), shown as a curve
    sx=SMA_BX[m+1]
    verts=[(ux,uy),(ux+(6 if m<3 else -6),uy-6),(sx,6),(sx,REAR_IN)]
    ax.add_patch(mpatches.PathPatch(Path(verts,[Path.MOVETO,Path.CURVE4,Path.CURVE4,Path.CURVE4]),fc='none',ec='#d33',lw=1.3))
for n_,bx in SMA_BX.items():
    ax.add_patch(Rectangle((bx-3.2,REAR_IN-PLATE-6.5),6.4,17.5,fc='#c9a227',ec='k',lw=0.5)); ax.text(bx,REAR_IN-PLATE-8.0,f'ANT{n_}',fontsize=5.5,ha='center')
dimh(ax,SMA_BX[1],SMA_BX[2],12.5,'17.5',fs=6)
BV0,BV1=49.75+(51.56-53.81)-1.0,49.75+(51.56-9.81)+1.0     # board x span of the battery-level rear slots (47.5..93.5)
ax.add_patch(Rectangle((BV0,REAR_IN-PLATE),BV1-BV0,PLATE,fc='none',ec='#c33',lw=1.6,ls='--'))
ax.text((BV0+BV1)/2,REAR_IN-PLATE-2.0,'low battery exhaust slots (below PCB)',fontsize=6,ha='center',color='#c33')
ax.add_patch(mpatches.FancyArrowPatch((25,FRONT_IN-11),((BV0+BV1)/2+5,REAR_IN+1),connectionstyle='arc3,rad=-0.15',arrowstyle='-|>,head_length=6,head_width=3',lw=2.2,color='#36c',ls='--',alpha=0.8))
ax.text(56,40,'air under PCB:\nfan (front-left) -> over LiPo ->\nrear-right low slots (diagonal sweep)',fontsize=7,color='#36c',ha='left',rotation=0,bbox=dict(fc='w',ec='none',alpha=0.7))
ax.text(99,8.5,'U.FL->RP-SMA pigtails: 100 mm (XIAO 1-3),\n150 mm (XIAO 4-6); single row, 17.5 mm pitch',fontsize=6.5,color='#d33',ha='right')
ax.add_patch(Rectangle((5,FRONT_IN-10),40,10,fc='#7aa6e8',ec='k',lw=0.8)); ax.text(25,FRONT_IN-5,'40x40x10 FAN (intake)',ha='center',va='center',fontsize=7)
ax.add_patch(Rectangle((38.8,89.8),7.4,11.5,fc='#f2f2f2',ec='k',lw=0.5,alpha=0.95)); ax.text(42.5,103.8,'JST-XH J2',fontsize=6,ha='center')
ax.add_patch(Rectangle((88.0,113.5),8.2,7.4,fc='#aaa',ec='k',lw=0.5)); ax.text(92.1,111.8,'USB-C',fontsize=6,ha='center',color='w')
ax.add_patch(Rectangle((74.3,114.5),8.6,5.8,fc='#ddd',ec='k',lw=0.5)); ax.text(78.6,112.8,'SW1',fontsize=6,ha='center',color='w')
for i in range(6): ax.add_patch(Rectangle((48.85+3.9*i-1.6,118.0),3.2,1.0,fc=['#2c2','#2c2','#2c2','#2c2','#ff8c00','red'][i],ec='k',lw=0.3))
ax.text(58.6,116.2,'bar (green) + CHG (orange) + PWR (red)',fontsize=6,ha='center',color='w')
ax.text(30,80,'charger / boost /\nfan MCU zone',fontsize=7,color='w')
ax.annotate('battery plug (JST-XH)\nup through slot',xy=(42.5,72.3),xytext=(52,64),fontsize=6.5,color='w',arrowprops=dict(arrowstyle='->',color='w',lw=0.6))
dimh(ax,X_IN0,X_IN1,-12,'100.0 interior (PCB slots)'); dimh(ax,0,99.5,-8.5,'PCB 99.5')
dimv(ax,-6,REAR_IN,FRONT_IN,f'{FRONT_IN-REAR_IN:.1f} between end-plate inner faces (120 extrusion)')
dimv(ax,-2.5,-1.8,120.3,'PCB 122.1 incl. tabs'); dimv(ax,104,BAT[1],BAT[1]+BAT[3],'battery <= 104 (behind fan)',c='#a70')
dimh(ax,5,45,FRONT_IN+7.5,'fan 40',c='#36c'); dimh(ax,BAT[0],BAT[0]+BAT[2],88,'battery <= 90 W (under PCB)',c='#a70')
ax.set_xlim(-14,110); ax.set_ylim(130,-20); ax.set_aspect('equal'); ax.axis('off')
ax.set_title('TOP VIEW (lid off) - Hammond 1455N1201 - rev E DRAFT',fontsize=11)
# ================= SIDE SECTION (cut at x = 25 through the fan, looking from the left) =================
# plot X = board y (rear left -> front right), Y = height above inner floor
H_IN=49.70; PB,PT=13.49,15.09
ax2.add_patch(Rectangle((REAR_IN-PLATE,-1.65),FRONT_IN-REAR_IN+2*PLATE,H_IN+3.3,fc='#b8bec6',ec='k',lw=1))
ax2.add_patch(Rectangle((REAR_IN,0),FRONT_IN-REAR_IN,H_IN,fc='#f4f5f7',ec='#555',lw=0.6))
ax2.add_patch(Rectangle((-1.8,PB),122.1,1.6,fc='#2e7d4f',ec='k',lw=0.6)); ax2.text(60,PB-1.2,'PCB 1.6 mm in slot 9 (from top)',fontsize=7,ha='center',va='top',color='#2e7d4f')
ax2.add_patch(Rectangle((-1.0,1.0),104.5,10.0,fc='#ffe9a8',ec='#c90',lw=1,ls='--')); ax2.text(50,2.2,'LiPo <= 10 mm thick on 1 mm foam',ha='center',fontsize=7,color='#a70')
for cy in (CYT,CYB):
    ax2.add_patch(Rectangle((cy-10.6,PT),21.2,8.5,fc='#333',ec='k',lw=0.4,alpha=0.7))
    ax2.add_patch(Rectangle((cy-10.6,PT+8.5),21.2,1.0,fc='#1d2b45',ec='k',lw=0.4)); ax2.add_patch(Rectangle((cy-8,PT+9.5),12,2.5,fc='#999',ec='k',lw=0.4))
ax2.text(CYT,PT+14.5,'XIAO on 8.5 mm\nsockets',fontsize=6.5,ha='center')
for z in (33.0,):
    ax2.add_patch(Rectangle((REAR_IN-PLATE-6.5,z-3.2),6.5,6.4,fc='#c9a227',ec='k',lw=0.5))
    ax2.add_patch(Rectangle((REAR_IN,z-3.0),11.0,6.0,fc='#c9a227',ec='k',lw=0.5))
    ax2.add_patch(mpatches.PathPatch(Path([(REAR_IN+11,z),(20,z),(24,PT+14),(CYT+3,PT+10.2)],[Path.MOVETO,Path.CURVE4,Path.CURVE4,Path.CURVE4]),fc='none',ec='#d33',lw=1.3))
ax2.text(REAR_IN-PLATE-7,46,'RP-SMA row\n(antennas bend\n90 deg up)',fontsize=6.5,ha='right')
ax2.plot([REAR_IN-PLATE-6.5,REAR_IN-PLATE-12,REAR_IN-PLATE-12],[33,33,52],color='k',lw=2.5,solid_capstyle='round')
ax2.add_patch(Rectangle((FRONT_IN-10,4.85),10,40,fc='#7aa6e8',ec='k',lw=0.8)); ax2.text(FRONT_IN-5,25,'40 mm FAN',rotation=90,ha='center',va='center',fontsize=7)
ax2.annotate('',xy=(FRONT_IN-12,30),xytext=(FRONT_IN+6,30),arrowprops=dict(arrowstyle='->',lw=2,color='#36c')); ax2.text(FRONT_IN+3,32,'air in',fontsize=7,color='#36c')
ax2.annotate('',xy=(REAR_IN-8,36),xytext=(REAR_IN+8,36),arrowprops=dict(arrowstyle='->',lw=2,color='#c33')); ax2.text(REAR_IN-8,38.5,'exhaust',fontsize=7,color='#c33')
# battery-level rear slots: panel Y 4.1..13.1 = 2.4..11.4 above inner floor (projected; they sit at PCB x 47.5..93.5)
ax2.add_patch(Rectangle((REAR_IN-PLATE,2.4),PLATE,9.0,fc='white',ec='#c33',lw=1.2,ls='--'))
ax2.text(REAR_IN-PLATE-1,6.9,'low slots 2x9\n2.4..11.4 above\nfloor (projected,\nPCB x 47.5..93.5)',fontsize=5.5,ha='right',va='center',color='#c33')
ax2.add_patch(mpatches.FancyArrowPatch((FRONT_IN-10.5,6.5),(REAR_IN-7,6.0),connectionstyle='arc3,rad=0.0',arrowstyle='-|>,head_length=6,head_width=3',lw=2.2,color='#36c',ls='--'))
ax2.text(62,8.4,'airflow: fan lower half -> over/along LiPo -> low rear slots',fontsize=6.5,ha='center',color='#36c')
dimv(ax2,REAR_IN+3,0,2.4,'2.4',fs=5.5,c='#c33'); dimv(ax2,REAR_IN+3,11.4,PB,'2.1',fs=5.5,c='#c33')
ax2.add_patch(Rectangle((89.8,PT),11.5,6.1,fc='#f2f2f2',ec='k',lw=0.4,alpha=0.9)); ax2.text(95.5,PT+7.5,'JST-XH (x=39..46)',fontsize=6,ha='center')
ax2.plot([70.6,70.6],[PT,6],color='k',lw=1.2,ls='-'); ax2.text(71.5,8.5,'leads via\nslot',fontsize=6)
dimv(ax2,REAR_IN-11,0,H_IN,'49.7 interior'); dimv(ax2,30,0,PB,f'{PB:.1f}'); dimv(ax2,-4,0,11.0,'11',c='#a70')
dimv(ax2,FRONT_IN+12,4.85,44.85,'fan 4.9..44.9 above floor',c='#36c'); dimv(ax2,8,0,33.0,'33 (RP-SMA row)')
dimh(ax2,REAR_IN,FRONT_IN,-6,f'{FRONT_IN-REAR_IN:.1f} interior length'); dimh(ax2,-1.0,103.5,-11,'battery <= 104',c='#a70')
ax2.text(60,-17,'Clearance PCB underside -> battery top ~2.5 mm: trim THT leads to <= 1.5 mm, add 0.2 mm fishpaper/Kapton under PCB.',ha='center',fontsize=7)
ax2.set_xlim(-24,140); ax2.set_ylim(-20,56); ax2.set_aspect('equal'); ax2.axis('off')
ax2.set_title('SIDE SECTION (cut through the fan at PCB x=25, seen from the left)',fontsize=11)
fig.tight_layout(); fig.savefig(D+'outputs/sketches/enclosure_assembly.png',dpi=140); plt.close(fig)
print('ok')
