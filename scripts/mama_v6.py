# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Possum family v6: v1 composition (art/mama_src.jpg) re-generated with a longer screaming mama head
# (art/v6/mama_v6_gen.jpg), then thin white separation lines drawn under each back baby so every
# baby's outline reads against mama's dark back.
import numpy as np
from PIL import Image, ImageDraw
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
g=np.array(Image.open(D+'v6/mama_v6b_gen.jpg').convert('L'))   # v6b: same drawing with every figure outlined
im=Image.fromarray(np.where(g<128,0,255).astype('uint8')); d=ImageDraw.Draw(im)
def smooth(P,n=12):
    P=np.array(P,float); out=[]
    for i in range(len(P)-1):
        for t in np.linspace(0,1,n,endpoint=False): out.append(tuple(P[i]*(1-t)+P[i+1]*t))
    out.append(tuple(P[-1])); Q=np.array(out)
    for _ in range(3): Q[1:-1]=(Q[:-2]+Q[1:-1]+Q[2:])/3
    return [tuple(q) for q in Q]
SEP=[[(642,198),(650,228),(676,250),(704,258),(726,250),(740,222)],
     [(740,242),(752,272),(776,292),(801,298),(822,284),(832,258)],
     [(830,256),(834,296),(838,340),(848,378),(872,394),(898,388)]]
import os
for s in SEP:
    L=smooth(s); d.line(L,fill=255,width=11,joint='curve')
    for p in (L[0],L[-1]): d.ellipse((p[0]-6,p[1]-6,p[0]+6,p[1]+6),fill=255)
im.save(D+'v6/mama_v6_src.png')
