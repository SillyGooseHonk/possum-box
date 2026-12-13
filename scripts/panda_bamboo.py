# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Panda v7 source: threshold the generated drawing, then redraw the bamboo shoot with bold outlines so the stalk and
# leaves survive at ~15 mm (outlines ~0.2 mm, gaps >= 0.16 mm).
import sys, numpy as np, math
from PIL import Image, ImageDraw
D=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'art/'
g=np.array(Image.open(sys.argv[1]).convert('L')); im=Image.fromarray(np.where(g<128,0,255).astype('uint8')); d=ImageDraw.Draw(im)
d.polygon([(540,500),(662,440),(688,560),(690,612),(592,632),(545,552)],fill=0)   # remove the generated leaves (over black shoulder)
a,b=np.array((140.,498.)),np.array((538.,527.)); u=(b-a)/np.linalg.norm(b-a); n=np.array((-u[1],u[0])); hw=21
stalk=[tuple(a+n*hw),tuple(b+n*hw),tuple(b-n*hw),tuple(a-n*hw)]
leaf1=[(536,508),(580,462),(665,430),(625,492),(552,524)]
leaf2=[(538,530),(615,540),(705,598),(612,602),(546,546)]
for poly,w in ((leaf2,9),(leaf1,9),(stalk,12)):
    d.polygon(poly,fill=255); d.line(poly+[poly[0]],fill=0,width=w,joint='curve')
m=a+(b-a)*0.68; d.line([tuple(m+n*hw),tuple(m-n*hw)],fill=0,width=11)          # one node band
im.save(D+'panda7_src.png')
