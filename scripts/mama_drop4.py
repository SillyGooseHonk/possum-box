# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Remove the 4th riding baby (nearest the tail) from the mama source so there are 3 on her back + 3 on the ground.
# A new smooth back contour runs from baby 3's rump down to mama's flank; the back line now ends at baby 3.
from PIL import Image, ImageDraw
import numpy as np
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
im=Image.open(D+'mama_scream3_src.png').convert('L'); d=ImageDraw.Draw(im)
def bez(p0,p1,p2,n=40): return [tuple((1-t)**2*np.array(p0)+2*(1-t)*t*np.array(p1)+t*t*np.array(p2)) for t in np.linspace(0,1,n)]
curve=bez((856,258),(960,285),(987,445))
d.polygon([(887,90),(887,192),(880,212),(858,226)]+curve+[(992,445),(992,335),(1080,335),(1080,90)],fill=255)   # erase baby 4
d.polygon(curve+[(986,446),(870,446),(870,300)],fill=0)                                                           # mama body under new back
d.polygon([(846,262),(872,246),(884,262),(872,292),(846,292)],fill=0); d.arc((790,180,880,264),-50,100,fill=0,width=7)                                                         # re-close baby 3's cheek
im.save(D+'mama_scream4_src.png')
