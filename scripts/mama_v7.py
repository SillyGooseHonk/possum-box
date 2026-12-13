# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Possum family v7 = cleanup of v6 (no redesign). Works at 2x from the generated drawing:
#  1. 2x upsample + Gaussian blur + threshold  -> smooth edges instead of JPEG stair-steps
#  2. remove hairline / cracked white fragments on the 3 back babies' bodies and between them and mama
#  3. remove small white fragments around mama's paws / biscuit / arm line (the arm line itself is kept)
#  4. remove specks (tiny black on white, tiny white on black) everywhere, e.g. near the ground babies' feet/tails
#  5. redraw the 3 back-baby separation lines as smooth uniform strokes
# Outputs art/v7/mama_v7_src.png (etch + bottom silk) and art/v7/mama_v7_silk_src.png (12 mm top copy:
# eyes / nose / biscuit dots grown so they stay readable at 12 mm).
import cv2, numpy as np, os
SILK_WGROW=int(os.environ.get('SILK_WGROW','6'))   # px at 2x
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
S=2
g=cv2.imread(D+'v6/mama_v6b_gen.jpg',cv2.IMREAD_GRAYSCALE)
g=cv2.resize(g,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
g=cv2.GaussianBlur(g,(0,0),2.2)
white=(g>=128).astype(np.uint8)
H,W=white.shape
def comps(mask):
    n,lab,st,_=cv2.connectedComponentsWithStats(mask,connectivity=8); return n,lab,st
def box(x0,y0,x1,y1):
    m=np.zeros_like(white); m[y0*S:y1*S,x0*S:x1*S]=1; return m
def kill_white(region,amax):
    """white components fully inside region with area < amax (1x px) -> black"""
    n,lab,st=comps(white)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<amax*S*S and region[y:y+h,x:x+w][lab[y:y+h,x:x+w]==i].all(): white[lab==i]=0
def kill_black(amax,keep=None):
    blk=(1-white).astype(np.uint8); n,lab,st=comps(blk)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<amax*S*S and not (keep is not None and keep[y+h//2,x+w//2]): white[lab==i]=1
MOUTH=box(330,190,500,330)
# 2. back babies: everything white and small on/around their bodies goes (faces are far bigger and stay)
kill_white(box(596,96,940,430)*(1-MOUTH),900)
# 3. mama paws / biscuit / arm: small fragments only (arm line and biscuit are large components)
kill_white(box(380,250,660,470)*(1-MOUTH),160)
# 4. specks everywhere (mouth teeth protected)
kill_white((1-MOUTH).astype(np.uint8),45)
kill_black(30,keep=MOUTH)
# also smooth the white/black boundary once more with a small open+close
k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))
white=cv2.morphologyEx(cv2.morphologyEx(white,cv2.MORPH_OPEN,k),cv2.MORPH_CLOSE,k)
# 4b. one clean outer outline: smooth the figure silhouette and turn the "sticker" outer line + white gap
#     into a solid dark band, so the traced 0.22 mm (silk) / 1.1 mm (etch) outline ring is a single clean line
pre=white.copy()
n,lab,st=comps(white); bgl=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
bg=np.isin(lab,list(bgl)); F=(~bg).astype(np.float32)
F=cv2.GaussianBlur(F,(0,0),5.0*S/2)>0.5
F=cv2.morphologyEx(F.astype(np.uint8),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
nF,lF,sF,_=cv2.connectedComponentsWithStats(F,connectivity=8)
for i in range(1,nF):
    if sF[i,4]<4000*S*S: F[lF==i]=0                    # whisker fragments / specks outside the figures
band=F-cv2.erode(F,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*9*S+1,2*9*S+1)))
SNOUT=box(320,180,500,330)                      # nose, fangs and teeth sit right at the outer edge: keep them as drawn
white[F==0]=1; white[band>0]=0
white[SNOUT>0]=pre[SNOUT>0]
# 5. separation lines under the back babies (same paths as v6, smoothed, uniform width)
SEP=[[(642,198),(650,228),(676,250),(704,258),(726,250),(740,222)],
     [(740,242),(752,272),(776,292),(801,298),(822,284),(832,258)],
     [(830,256),(834,296),(838,340),(848,378),(872,394),(898,388)]]
def spline(P,n=60):
    P=np.array(P,float); t=np.linspace(0,1,len(P)); tt=np.linspace(0,1,n)
    # Catmull-Rom through the points
    Q=[]
    Pp=np.vstack([P[0],P,P[-1]])
    for i in range(len(P)-1):
        p0,p1,p2,p3=Pp[i],Pp[i+1],Pp[i+2],Pp[i+3]
        for s in np.linspace(0,1,12,endpoint=False):
            Q.append(0.5*((2*p1)+(-p0+p2)*s+(2*p0-5*p1+4*p2-p3)*s*s+(-p0+3*p1-3*p2+p3)*s**3))
    Q.append(P[-1]); return np.array(Q)
for sp in SEP:
    Q=(spline(sp)*S).astype(np.int32)
    cv2.polylines(white,[Q.reshape(-1,1,2)],False,1,thickness=11*S,lineType=cv2.LINE_AA)
out=(white*255).astype(np.uint8)
cv2.imwrite(D+'v7/mama_v7_src.png',out)
# silk variant: grow small dark features that sit inside white (eyes, noses, biscuit dots)
blk=(1-white).astype(np.uint8); n,lab,st=comps(blk); grow=np.zeros_like(blk)
for i in range(1,n):
    x,y,w,h,a=st[i]
    if 40*S*S<a<1500*S*S and w<60*S and h<60*S: grow[lab==i]=1
grow=cv2.dilate(grow,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*(SILK_WGROW+2)+1,2*(SILK_WGROW+2)+1)))
# widen the white around small dark features a little (so eyes don't fuse with the dark fur at 12 mm),
# then re-cut the eyes/nose/dots at their grown size; the outline band is left alone
inner=cv2.erode(F,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*12*S+1,2*12*S+1)))
wd=cv2.dilate(white,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*SILK_WGROW+1,2*SILK_WGROW+1)))
ws=white.copy(); ws[(inner>0)&(wd>0)]=1; ws[grow>0]=0
cv2.imwrite(D+'v7/mama_v7_silk_src.png',(ws*255).astype(np.uint8))
print('ok',W,H)
