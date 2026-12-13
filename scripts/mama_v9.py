# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# v9 (Nov 22): v8 with the bold grip/separation line under the back babies' paws on mama's back removed
# (nothing drawn in its place); everything else identical to v8.
# Possum family v8 = v7 cleanup + paw/toe/finger detail restored (user, Nov 22: "the kids' paws look like blobs").
# v7 lost the paws in 3 places: (1) the back babies' paw outlines were deleted as "small white fragments",
# (2) blur/open + the 9 px dark outline band swallowed toe lines near the silhouette, (3) the traced outline
# ring (1.1 mm etch / 0.22 mm silk) covered the toes that sit at the figure edge.
# v8 builds the ETCH/SILK mask directly in pixels (1 = etched/printed) instead of going through inv():
#   E = F & (white | dist_to_edge < Rmap)
# with Rmap = full outline width everywhere except in the PAW / SNOUT zones, where it shrinks (smoothly) to
# just the drawn outer line, so toes, finger outlines and toe notches stay as drawn. Paw zones also skip the
# heavy blur / speck filter; only clearly isolated specks are removed there.
import cv2, numpy as np, os, sys
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
S=2
src=cv2.imread(D+'v6/mama_v6b_gen.jpg',cv2.IMREAD_GRAYSCALE)
up=cv2.resize(src,None,fx=S,fy=S,interpolation=cv2.INTER_LANCZOS4)
white_s=(cv2.GaussianBlur(up,(0,0),2.2)>=128).astype(np.uint8)     # v7 smoothing (body, faces)
white_p=(cv2.GaussianBlur(up,(0,0),1.0)>=140).astype(np.uint8)     # light smoothing for paws (thin white toe lines kept)
H,W=up.shape
def comps(mask):
    n,lab,st,_=cv2.connectedComponentsWithStats(mask,connectivity=8); return n,lab,st
def box(x0,y0,x1,y1):
    m=np.zeros((H,W),np.uint8); m[y0*S:y1*S,x0*S:x1*S]=1; return m
def ell(r): return cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1))
# paw zones (1x px of art/v6/mama_v6b_gen.jpg), read off zoomed crops
PAWS=[(232,540,318,580),(190,596,300,636),          # ground baby 1: hands, feet
      (335,560,490,636),                             # ground baby 2: hands + feet
      (942,578,1085,638),                            # ground baby 3: feet (starts right of mama's tail tip)
      (636,200,720,264),(720,246,820,330),(820,305,880,392),   # back babies 1-3: hands / claws
      (405,335,465,415),(505,355,585,425),           # mama: hands on the biscuit
      (495,548,805,640)]                             # mama: feet
PAW=np.zeros((H,W),np.uint8)
for b in PAWS: PAW|=box(*b)
MOUTH=box(330,190,500,330); SNOUT=box(320,180,500,330)
KEEP=(PAW|MOUTH)
white=np.where(PAW>0,white_p,white_s).astype(np.uint8)
def kill_white(region,amax):
    n,lab,st=comps(white)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<amax*S*S and region[y:y+h,x:x+w][lab[y:y+h,x:x+w]==i].all(): white[lab==i]=0
def kill_black(region,amax):
    blk=(1-white).astype(np.uint8); n,lab,st=comps(blk)
    for i in range(1,n):
        x,y,w,h,a=st[i]
        if a<amax*S*S and region[y:y+h,x:x+w][lab[y:y+h,x:x+w]==i].all(): white[lab==i]=1
NK=(1-KEEP).astype(np.uint8)
kill_white(box(596,96,940,430)*NK,900)        # v7: hairline cracks on/between the back babies (paws now exempt)
kill_white(box(380,250,660,470)*NK,160)       # v7: fragments around mama's paws / biscuit
kill_white(NK,45); kill_black(NK,30)          # v7: specks
kill_white(PAW,6); kill_black(PAW,5)          # paws: only clearly isolated specks (< ~0.03 mm2 on the panel)
k=ell(2)
sm=cv2.morphologyEx(cv2.morphologyEx(white,cv2.MORPH_OPEN,k),cv2.MORPH_CLOSE,k)
white=np.where(PAW>0,white,sm).astype(np.uint8)
# paws: bridge 1-2 px breaks in the white toe/finger outlines (the v6 "cracks")
wcl=cv2.morphologyEx(white,cv2.MORPH_CLOSE,ell(1))
white=np.where(PAW>0,wcl,white).astype(np.uint8)
# figure silhouette F
n,lab,st=comps(white); bgl=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))-{0}
bg=np.isin(lab,list(bgl)); Fr=(~bg).astype(np.uint8)
Fs=(cv2.GaussianBlur(Fr.astype(np.float32),(0,0),5.0*S/2)>0.5).astype(np.uint8)
Fs=cv2.morphologyEx(Fs,cv2.MORPH_OPEN,ell(3))
Fp=(cv2.GaussianBlur(Fr.astype(np.float32),(0,0),1.2)>0.5).astype(np.uint8)
SEP=[[(642,198),(650,228),(676,250),(704,258),(726,250),(740,222)],
     [(740,242),(752,272),(776,292),(801,298),(822,284),(832,258)],
     [(830,256),(834,296),(838,340),(848,378),(872,394),(898,388)]]
def spline(P):
    P=np.array(P,float); Q=[]; Pp=np.vstack([P[0],P,P[-1]])
    for i in range(len(P)-1):
        p0,p1,p2,p3=Pp[i],Pp[i+1],Pp[i+2],Pp[i+3]
        for s in np.linspace(0,1,12,endpoint=False):
            Q.append(0.5*((2*p1)+(-p0+p2)*s+(2*p0-5*p1+4*p2-p3)*s*s+(-p0+3*p1-3*p2+p3)*s**3))
    Q.append(P[-1]); return np.array(Q)
GRIP=np.zeros((H,W),np.uint8)
for sp in SEP:
    Q=(spline(sp)*S).astype(np.int32)
    cv2.polylines(GRIP,[Q.reshape(-1,1,2)],False,1,thickness=int(os.environ.get('GRIPW','50')),lineType=cv2.LINE_8)
ZONE=(PAW|GRIP)          # v8: snout handled as in v7 (the v7 etch is reused outside the paw zones)
Zs=cv2.GaussianBlur(cv2.dilate(ZONE,ell(6)).astype(np.float32),(0,0),10.0)   # soft zone weight 0..1
F=np.where(Zs>0.5,Fp,Fs).astype(np.uint8)
nF,lF,sF,_=cv2.connectedComponentsWithStats(F,connectivity=8)
for i in range(1,nF):
    if sF[i,4]<4000*S*S: F[lF==i]=0
# separation lines under the back babies (v7 paths)
SEPW=float(os.environ.get('SEPW','0'))        # v9 (user): grip/separation lines under the back babies REMOVED (was 11 px bold in v7/v8)
for sp in (SEP if SEPW>0 else []):
    Q=(spline(sp)*S).astype(np.int32)
    cv2.polylines(white,[Q.reshape(-1,1,2)],False,1,thickness=int(round(SEPW*S)),lineType=cv2.LINE_AA)
ys,xs=np.nonzero(F); figw=xs.max()-xs.min()+1
# v7 measured its outline from a silhouette closed by cs = 0.8 % of the width (seals the gaps between the
# back babies' heads/ears); do the same outside the paw/snout zones, keep the true (notched) edge inside them
rc=int(round(float(os.environ.get('MAMA_CS','0.008'))*figw))
Fc=cv2.morphologyEx(F,cv2.MORPH_CLOSE,ell(rc))
n2,l2,s2=comps((1-Fc).astype(np.uint8)); bg2=set(np.unique(np.r_[l2[0],l2[-1],l2[:,0],l2[:,-1]]))-{0}
Fc=(~np.isin(l2,list(bg2))).astype(np.uint8)            # fill enclosed holes (as Polygon(exterior) did)
Fe=np.where(Zs>0.5,F,Fc).astype(np.uint8)
dist=cv2.distanceTransform(Fe,cv2.DIST_L2,5)
def mask(width_mm,ol_mm,thin_px,grow_px=0,coarse_mm=0.0):
    ppm=figw/width_mm
    R=ol_mm*ppm*(1-Zs)+thin_px*S*Zs
    w=white.copy()
    if grow_px:                                   # silk: fatten thin white toe lines in the paws so they survive 0.16 mm
        w=np.where(PAW>0,cv2.dilate(w,ell(grow_px)),w)
    E=((Fe>0)&((w>0)|(dist<R))).astype(np.uint8)
    # outside the paw/snout zones keep v7's coarser filter (0.25 mm @100 close+open), which is what removed the
    # stray hairline loops round the back babies' ears; paws/snout keep the fine detail
    if coarse_mm:
        r=max(1,int(round(coarse_mm*ppm/2)))
        Ec=cv2.morphologyEx(cv2.morphologyEx(E,cv2.MORPH_CLOSE,ell(r)),cv2.MORPH_OPEN,ell(r))
        E=np.where(Zs>0.5,E,Ec).astype(np.uint8)
    return E,ppm
def v7_rings(kind):
    # approved v7 art as rings in mm, y down
    if kind=='etch':
        import ezdxf
        polys=[np.array([(p[0],p[1]) for p in e.get_points()]) for e in ezdxf.readfile(D+'v7/possum_box_mama_biscuit.dxf').modelspace() if e.dxftype()=='LWPOLYLINE']
        Hm=np.vstack(polys)[:,1].max(); return [np.c_[p[:,0],Hm-p[:,1]] for p in polys]
    from shapely import wkt
    g=wkt.loads(open(D+'v7/mama_big.wkt').read()); out=[]
    for q in g.geoms: out+= [np.array(q.exterior.coords)]+[np.array(i.coords) for i in q.interiors]
    return out
def v7_raster(Eref,kind='etch'):
    # the approved v7 art, rasterised into this pixel frame and registered on the v8 mask (phase correlation)
    polys=v7_rings(kind); allp=np.vstack(polys)
    ys,xs=np.nonzero(Eref); x0,y0,x1=xs.min(),ys.min(),xs.max()
    k=(x1-x0+1)/(allp[:,0].max()-allp[:,0].min())
    def rast(dx,dy):
        R=np.zeros((H,W),np.uint8)
        for p in polys:        # even-odd: XOR each ring
            q=np.round(np.c_[(p[:,0]-allp[:,0].min())*k+x0+dx,(p[:,1]-allp[:,1].min())*k+y0+dy]*16).astype(np.int32)
            T=np.zeros((H,W),np.uint8); cv2.fillPoly(T,[q],1,lineType=cv2.LINE_8,shift=4); R^=T
        return R
    R0=rast(0,0)
    (sx,sy),_=cv2.phaseCorrelate(R0.astype(np.float32),Eref.astype(np.float32))
    return rast(sx,sy),(sx,sy,k)
def composite(Enew,kind,taper=16.0,Zw=None):
    Zw=Zs if Zw is None else Zw
    # outside the paw zones the art IS the approved v7 art (all v7 cleanup kept); inside, the new detail.
    # seam: inside the zones the v7 strokes are eroded progressively (Zs * taper px) so a thick v7 line tapers
    # into the thin v8 one instead of ending in a hard cap
    E7,reg=v7_raster(Enew,kind)
    d7=cv2.distanceTransform(E7,cv2.DIST_L2,5)
    E7t=(E7>0)&(d7>Zw*taper)
    E=np.where(Zw>0.02,(Enew>0)|E7t,E7>0).astype(np.uint8)
    print(kind,'v7 registration dx %.2f dy %.2f px, scale %.4f px/mm'%reg)
    return E
os.makedirs(D+'v9',exist_ok=True)
E,ppm=mask(100.0,1.1,4.5)                      # etch, drawn at 100 mm wide (panel fit scales it)
E=composite(E,'etch')
# v9: specks left where the removed grip line tapered out (isolated, inside the grip band, < ~0.02 mm2 on the panel)
nE,lE,sE,_=cv2.connectedComponentsWithStats(E,connectivity=8); GB=cv2.dilate(GRIP,ell(10))
for i in range(1,nE):
    x,y,w,h,a_=sE[i]
    if a_<120 and GB[y:y+h,x:x+w][lE[y:y+h,x:x+w]==i].all(): E[lE==i]=0; print('v9 speck removed at px',x,y,a_)
cv2.imwrite(D+'v9/mama_v9_etch_mask.png',((1-E)*255).astype(np.uint8))   # black = etched
Eb,_=mask(27.5,0.22,float(os.environ.get('SILK_THIN','6.5')),int(os.environ.get('SILK_PAWGROW','4')))
# bottom silk: the back babies' hands are ~0.6 mm there, finger lines can't hold 0.16 mm and read as cracks,
# so those three zones keep the v7 silk; ground babies' and mama's feet/hands get toe notches
BACK=np.zeros((H,W),np.uint8)
for b in PAWS[4:7]: BACK|=box(*b)
Zsil=Zs*(1-cv2.GaussianBlur(cv2.dilate(BACK,ell(20)).astype(np.float32),(0,0),10.0))
if os.environ.get('SILK9','1')=='1':
    # v9 silk: the bold grip lines are removed here too (grip band uses the new mask, which has no grip line)
    Gs=cv2.GaussianBlur(cv2.dilate(GRIP,ell(6)).astype(np.float32),(0,0),10.0)
    Zsil=np.maximum(Zsil,Gs)
Eb=composite(Eb,'silkB',taper=10.0,Zw=Zsil)
cv2.imwrite(D+'v9/mama_v9_silkB_mask.png',((1-Eb)*255).astype(np.uint8))
cv2.imwrite(D+'v9/mama_v9_src.png',(white*255).astype(np.uint8))
print('ok',W,H,'fig px',figw,'ppm@100mm %.1f'%ppm)
