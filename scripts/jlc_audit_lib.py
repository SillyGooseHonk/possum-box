# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
"""Shared helpers for the JLC CPL audit: parse KiCad pads, EasyEDA pads, solve rotation+translation."""
import re, json, math, itertools
from pathlib import Path
U=0.254  # mm per EasyEDA unit (10 mil)

def _block(text, start):
    d=0
    for j,c in enumerate(text[start:]):
        if c=='(': d+=1
        elif c==')':
            d-=1
            if d==0: return text[start:start+j+1]

def parse_kicad_pads(pcb_path):
    """-> {ref: dict(x,y,rot,fp,pads=[(number,type,wx,wy,layers)])} world coords in KiCad file frame (y down)."""
    text=Path(pcb_path).read_text(); out={}; i=0
    while True:
        i=text.find('\n\t(footprint ',i)
        if i<0: break
        i+=1; blk=_block(text,i); i+=len(blk)
        ref=re.search(r'\(property "Reference" "([^"]+)"',blk)
        if not ref: continue
        at=re.search(r'\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)',blk)
        fx,fy,fr=float(at[1]),float(at[2]),float(at[3] or 0)
        fp=re.search(r'\(footprint "([^"]+)"',blk)[1]
        pads=[]; k=0
        while True:
            k=blk.find('(pad ',k)
            if k<0: break
            pb=_block(blk,k); k+=len(pb)
            nm=re.match(r'\(pad "([^"]*)" (\S+) (\S+)',pb)
            pa=re.search(r'\(at ([-\d.]+) ([-\d.]+)',pb)
            lay=re.search(r'\(layers ([^)]*)\)',pb)
            lx,ly=float(pa[1]),float(pa[2]); t=math.radians(fr)
            wx=fx+lx*math.cos(t)+ly*math.sin(t); wy=fy-lx*math.sin(t)+ly*math.cos(t)   # KiCad: +angle = CCW on screen, y down
            pads.append((nm[1],nm[2],wx,wy,lay[1] if lay else ''))
        out[ref[1]]=dict(x=fx,y=fy,rot=fr,fp=fp,pads=pads)
    return out

def easyeda_pads(json_path, flipy=True):
    """-> dict(pads=[(number,x_mm,y_mm,layer)], head=(hx,hy), model=...). Coordinates relative to footprint origin.
    flipy=True: EasyEDA canvas is y-down, so y_mm=-(y-hy)*U to get a y-up frame (same as the CPL/gerber frame)."""
    j=json.loads(Path(json_path).read_text())['result']; pd=j['packageDetail']; ds=pd['dataStr']
    hx,hy=ds['head']['x'],ds['head']['y']; pads=[]; model=None; holes=[]
    for s in ds['shape']:
        p=s.split('~')
        if p[0]=='PAD':
            x=(float(p[2])-hx)*U; y=(float(p[3])-hy)*U
            pads.append((p[8],x,-y if flipy else y,p[6]))
        elif p[0]=='HOLE':
            holes.append(((float(p[1])-hx)*U,(-1 if flipy else 1)*(float(p[2])-hy)*U))
        elif p[0]=='SVGNODE':
            a=json.loads(s.split('~',1)[1]).get('attrs',{}); model=dict(origin=a.get('c_origin'),rot=a.get('c_rotation'),z=a.get('z'))
    return dict(pads=pads,head=(hx,hy),model=model,title=pd.get('title'),holes=holes,lcsc_title=j.get('title'))

def easyeda_symbol_pins(json_path):
    """-> {pin_number_text: pin_name} from the EasyEDA schematic symbol."""
    j=json.loads(Path(json_path).read_text())['result']; ds=j['dataStr']
    if isinstance(ds,str): ds=json.loads(ds)
    out={}
    for s in ds.get('shape',[]):
        if s.startswith('P~'):
            seg=s.split('^^')
            try:
                name=seg[3].split('~')[4]; num=seg[4].split('~')[4]
            except Exception: continue
            out[num]=name
    return out

def rot_ccw(x,y,deg):
    t=math.radians(deg); return x*math.cos(t)-y*math.sin(t), x*math.sin(t)+y*math.cos(t)

def match_pads(ee, ours, tol):
    """ee,ours: lists of (num,x,y). Match same-number pads (min-cost for duplicates).
    returns (max_err, pairs[(num, ee_idx, our_idx, err)], missing_in_ours, missing_in_ee)"""
    from collections import defaultdict
    A=defaultdict(list); B=defaultdict(list)
    for i,(n,x,y) in enumerate(ee): A[n].append((i,x,y))
    for i,(n,x,y) in enumerate(ours): B[n].append((i,x,y))
    pairs=[]; worst=0.0; miss_o=[]; miss_e=[]
    for n in set(A)|set(B):
        if n not in B: miss_o.append(n); continue
        if n not in A: miss_e.append(n); continue
        a,b=A[n],B[n]; m=min(len(a),len(b))
        best=None
        if len(a)<=6 and len(b)<=6:
            for perm in itertools.permutations(range(len(b)),m):
                for sub in (itertools.combinations(range(len(a)),m)):
                    e=[math.hypot(a[s][1]-b[p][1],a[s][2]-b[p][2]) for s,p in zip(sub,perm)]
                    c=max(e)
                    if best is None or c<best[0]: best=(c,sub,perm,e)
        else:
            used=set(); e=[]; sub=[]; perm=[]
            for s,(i,x,y) in enumerate(a):
                d=sorted(((math.hypot(x-bx,y-by),k) for k,(bi,bx,by) in enumerate(b) if k not in used))
                if d: used.add(d[0][1]); sub.append(s); perm.append(d[0][1]); e.append(d[0][0])
            best=(max(e),sub,perm,e)
        for s,p,er in zip(best[1],best[2],best[3]): pairs.append((n,a[s][0],b[p][0],er))
        worst=max(worst,best[0])
        if len(a)!=len(b): (miss_o if len(a)>len(b) else miss_e).append(n+'(count)')
    return worst,pairs,miss_o,miss_e

def solve(ee_pads, our_pads, tol=0.05):
    """ee_pads [(num,x,y)] in EasyEDA-local y-up mm; our_pads [(num,gx,gy)] in CPL frame.
    Try CCW rotations 0/90/180/270 -> for each, translation T from unique-number pairs, then residual.
    returns list of dict(rot,T,err,miss_o,miss_e) sorted by err."""
    sols=[]
    common=({n for n,_,_ in ee_pads}&{n for n,_,_ in our_pads})
    for R in (0,90,180,270):
        rp=[(n,)+rot_ccw(x,y,R) for n,x,y in ee_pads]
        # translation guess: mean offset over unique-number pairs, else over centroids of common pads
        from collections import Counter
        ce=Counter(n for n,_,_ in ee_pads); co=Counter(n for n,_,_ in our_pads)
        uniq=[n for n in common if ce[n]==1 and co[n]==1]
        if uniq:
            d={n:(next(x for m,x,y in our_pads if m==n)-next(x for m,x,y in rp if m==n),
                  next(y for m,x,y in our_pads if m==n)-next(y for m,x,y in rp if m==n)) for n in uniq}
            Tx=sum(v[0] for v in d.values())/len(d); Ty=sum(v[1] for v in d.values())/len(d)
        else:
            sel=[p for p in rp if p[0] in common]; so=[p for p in our_pads if p[0] in common]
            Tx=sum(p[1] for p in so)/len(so)-sum(p[1] for p in sel)/len(sel); Ty=sum(p[2] for p in so)/len(so)-sum(p[2] for p in sel)/len(sel)
        for _ in range(2):  # refine on matched pairs
            moved=[(n,x+Tx,y+Ty) for n,x,y in rp]
            w,pairs,mo,me=match_pads(moved,our_pads,tol)
            if pairs:
                Tx+=sum(our_pads[b][1]-moved[a][1] for _,a,b,_ in pairs)/len(pairs)
                Ty+=sum(our_pads[b][2]-moved[a][2] for _,a,b,_ in pairs)/len(pairs)
        moved=[(n,x+Tx,y+Ty) for n,x,y in rp]
        w,pairs,mo,me=match_pads(moved,our_pads,tol)
        sols.append(dict(rot=R,T=(Tx,Ty),err=w,npairs=len(pairs),miss_o=mo,miss_e=me))
    sols.sort(key=lambda s:(s['err']>tol, -s['npairs'], s['err']))
    return sols

def gerber_pad_flashes(gtl_path):
    """Ground truth from the F.Cu gerber X2 attributes: {ref: [(pin_number, x_mm, y_mm)]} (flashes only; coordinates in gerber frame)."""
    ref=num=None; out={}; x=y=0.0
    for line in Path(gtl_path).read_text().splitlines():
        if line.startswith('%TO.P,'):
            p=line.strip('%*').split(','); ref,num=p[1],p[2]
        elif line.startswith('%TD'):
            ref=num=None
        else:
            m=re.match(r'(?:X(-?\d+))?(?:Y(-?\d+))?D03\*',line)
            if m:
                if m[1] is not None: x=int(m[1])*1e-6
                if m[2] is not None: y=int(m[2])*1e-6
                if ref: out.setdefault(ref,[]).append((num,x,y))
            else:
                m=re.match(r'X(-?\d+)Y(-?\d+)D0[12]\*',line)
                if m: x=int(m[1])*1e-6; y=int(m[2])*1e-6
    return out

def kicad_sch_pin_names(sch_path):
    """-> {ref: {pin_number: pin_name}} from lib_symbols + placed instances in the .kicad_sch"""
    text=Path(sch_path).read_text()
    i=text.find('(lib_symbols'); libblk=_block(text,i); lib={}
    j=0
    while True:
        j=libblk.find('\n\t\t(symbol "',j)
        if j<0: break
        j+=1; sb=_block(libblk,j); j+=len(sb)
        name=re.match(r'\(symbol "([^"]+)"',sb)[1]
        pins={}
        for m in re.finditer(r'\(pin \S+ \S+\s*\(at [^)]*\)\s*\(length [^)]*\)\s*(?:\(hide yes\)\s*)?\(name "([^"]*)"[^)]*\)?[^(]*(?:\([^()]*\)\s*)*?\(number "([^"]*)"',sb,re.S):
            pins[m[2]]=m[1]
        lib[name]=pins
    out={}; rest=text[i+len(libblk):]; k=0
    while True:
        k=rest.find('\n\t(symbol\n',k)
        if k<0: break
        k+=1; sb=_block(rest,k); k+=len(sb)
        lid=re.search(r'\(lib_id "([^"]+)"',sb); ref=re.search(r'\(property "Reference" "([^"]+)"',sb)
        if lid and ref and lid[1] in lib: out[ref[1]]=lib[lid[1]]
    return out
