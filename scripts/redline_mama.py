# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Burn the user's red-line back outlines (art/refs/redline_possum.jpg, drawn on the front-panel sketch)
# into the mama source image as white strokes -> they become etched/silk outline lines.
import numpy as np, json, ezdxf
from PIL import Image, ImageDraw, ImageFilter
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/')
a=np.array(Image.open(D+'art/refs/redline_possum.jpg').convert('RGB')).astype(int)
red=(a[:,:,0]-np.maximum(a[:,:,1],a[:,:,2])>45)&(a[:,:,0]>140)
red[:,:800]=False; red[600:,:]=False                      # only the etch area
ys,xs=np.nonzero(red); print('red px',len(xs))
X=(xs-115.5)/1245*103.12; Y=(762.5-ys)/640.5*53.09       # panel mm (sketch panel rect px measured)
info=json.load(open(D+'outputs/sketches/front_panel_with_possum.json'))
pts=[]
for e in ezdxf.readfile(D+'outputs/art/possum_box_mama_biscuit.dxf').modelspace(): pts+= [p[:2] for p in e.get_points()]
pts=np.array(pts); dx0,dy0=pts.min(0); dx1,dy1=pts.max(0); W_,H_=dx1-dx0,dy1-dy0
s=info['scale']; dx=(X-info['x0'])/s; dy=(Y-info['y0'])/s  # local etch coords, y up
src=Image.open(D+'art/mama_scream2_src.jpg').convert('L'); b=np.array(src)<128
by,bx=np.nonzero(b); bx0,bx1,by0,by1=bx.min(),bx.max(),by.min(),by.max()
sx=bx0+dx/W_*(bx1-bx0); sy=by0+(H_-dy)/H_*(by1-by0)
# cluster into strokes (single-link, 12 px), order each along its main axis, smooth, draw as a clean polyline
P=np.c_[sx,sy]; lab=-np.ones(len(P),int); k=0
for i in range(len(P)):
    if lab[i]>=0: continue
    st=[i]; lab[i]=k
    while st:
        j=st.pop(); nb=np.nonzero((lab<0)&(np.hypot(*(P-P[j]).T)<12))[0]; lab[nb]=k; st+=list(nb)
    k+=1
m=Image.new('L',src.size,0); d=ImageDraw.Draw(m)
for c in range(k):
    Q=P[lab==c]
    if len(Q)<15 or Q[:,1].mean()>480: continue   # ground-baby back lines come from the raw outline instead (trace_inv rawring)
    u=Q-Q.mean(0); v=np.linalg.svd(u,full_matrices=False)[2][0]; t=u@v; Q=Q[np.argsort(t)]; t=np.sort(t)
    bins=np.arange(t[0],t[-1]+6,6); L=[]
    for b0 in bins:
        sel=(t>=b0)&(t<b0+6)
        if sel.any(): L.append(tuple(Q[sel].mean(0)))
    L=np.array(L); 
    if len(L)>4: L[1:-1]=(L[:-2]+L[1:-1]+L[2:])/3
    print('stroke',c,len(Q),'pts',len(L)); d.line([tuple(p) for p in L],fill=255,width=13,joint='curve')
    for p_ in (L[0],L[-1]): d.ellipse((p_[0]-6.5,p_[1]-6.5,p_[0]+6.5,p_[1]+6.5),fill=255)
out=np.array(src); out[np.array(m)>128]=255
Image.fromarray(out).save(D+'art/mama_scream3_src.png'); print('saved', bx0,bx1,by0,by1)
