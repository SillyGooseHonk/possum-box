# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Shorten the very long snout of the raccoon5 drawing to a "slightly longer than v3" muzzle with a smooth horizontal warp.
import numpy as np; from PIL import Image
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
im=np.array(Image.open(D+'raccoon5_long.jpg').convert('L')).astype(float); h,w=im.shape
X0=360.0; Y0,Y1=230,470; KMIN=0.33
yy,xx=np.mgrid[0:h,0:w].astype(float)
t=np.clip((yy-Y0)/(Y1-Y0),0,1); k=1-(1-KMIN)*np.sin(np.pi*t)**2          # 1 at band edges, KMIN mid-snout
# output x' = X0-(X0-x)*k  ->  source x = X0-(X0-x')/k for x'<X0
sx=np.where(xx<X0,X0-(X0-xx)/k,xx); sy=yy
sxi=np.clip(np.round(sx).astype(int),0,w-1); out=im[yy.astype(int),sxi]; out[sx<0]=255
Image.fromarray(out.astype('uint8')).save(D+'raccoon7_src.png')
