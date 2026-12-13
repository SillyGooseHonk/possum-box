# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Add a curved (crescent) dark belly band to the panda source, following the round hindquarter curve.
import numpy as np; from PIL import Image
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
im=np.array(Image.open(D+'panda5_raw.jpg').convert('L')); h,w=im.shape
yy,xx=np.mgrid[0:h,0:w]
cx,cy=760,290; r0,r1=290,330                      # band = annulus slice, bowed downward like the belly contour
ann=(np.hypot(xx-cx,yy-cy)>r0)&(np.hypot(xx-cx,yy-cy)<r1)
reg=(xx>550)&(xx<990)&(yy>400)&(yy<740)
# seal two small gaps in the head outline so the white face is enclosed (inverted style needs closed regions)
from PIL import ImageDraw as _D
_i=Image.fromarray(im); _d=_D.Draw(_i); _d.line((430,70,475,63),fill=0,width=9); _d.line((266,248,252,292),fill=0,width=9); im=np.array(_i)
white=im>128
from PIL import ImageDraw
bg=Image.fromarray(np.where(white,255,0).astype('uint8')); ImageDraw.floodfill(bg,(2,2),128)   # outside background
white=white&(np.array(bg)!=128)                                                                # only white INSIDE the panda
out=im.copy(); out[ann&reg&white]=0
Image.fromarray(out).save(D+'panda5_src.png')
