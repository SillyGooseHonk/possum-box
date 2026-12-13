# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Move a via (and the track ends on it) away from a nearby track by d mm. usage: nudge_via.py pcb vx vy trackx tracky d
import pcbnew,sys,math
P=sys.argv[1]; vx,vy,tx,ty,d=map(float,sys.argv[2:7]); T=pcbnew.ToMM; mm=lambda v: pcbnew.FromMM(float(v))
b=pcbnew.LoadBoard(P)
via=[t for t in b.GetTracks() if t.GetClass()=='PCB_VIA' and abs(T(t.GetPosition().x)-vx)<0.01 and abs(T(t.GetPosition().y)-vy)<0.01][0]
tr=[t for t in b.GetTracks() if t.GetClass()!='PCB_VIA' and abs(T(t.GetStart().x)-tx)<0.01 and abs(T(t.GetStart().y)-ty)<0.01][0]
s=(T(tr.GetStart().x),T(tr.GetStart().y)); e=(T(tr.GetEnd().x),T(tr.GetEnd().y))
ux,uy=e[0]-s[0],e[1]-s[1]; L=math.hypot(ux,uy); k=max(0,min(1,((vx-s[0])*ux+(vy-s[1])*uy)/L/L))
px,py=s[0]+k*ux,s[1]+k*uy; ax,ay=vx-px,vy-py; n=math.hypot(ax,ay); nx,ny=vx+ax/n*d,vy+ay/n*d
old=via.GetPosition(); new=pcbnew.VECTOR2I(mm(nx),mm(ny))
for t in b.GetTracks():
    if t.GetClass()=='PCB_VIA' or t.GetNetname()!=via.GetNetname(): continue
    if t.GetStart()==old: t.SetStart(new)
    if t.GetEnd()==old: t.SetEnd(new)
via.SetPosition(new); pcbnew.SaveBoard(P,b); print('moved to',round(nx,3),round(ny,3))
