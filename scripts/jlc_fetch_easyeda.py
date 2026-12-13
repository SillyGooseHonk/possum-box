#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
"""Fetch EasyEDA/LCSC component JSON (symbol + footprint + 3D origin) for every LCSC code in a BOM.
Cache: outputs/jlcpcb_order/audit/easyeda/<LCSC>.json. Usage: jlc_fetch_easyeda.py C123 C456 ... | --bom file"""
import sys, json, time, csv, subprocess
from pathlib import Path
CACHE=Path((str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'outputs/jlcpcb_order/audit/easyeda')
UA='Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36'
def fetch(code, retries=3):
    out=CACHE/f'{code}.json'
    if out.exists() and out.stat().st_size>1000: return 'cached'
    for k in range(retries):
        r=subprocess.run(['curl','-sS','-m','30','-A',UA,f'https://lceda.cn/api/products/{code}/components'],capture_output=True)
        try:
            j=json.loads(r.stdout)
            if j.get('success') and j['result'].get('packageDetail'):
                out.write_text(json.dumps(j)); return 'ok'
            err=str(j.get('message') or 'no packageDetail')
        except Exception as e:
            err=f'parse {e}'
        time.sleep(1.5)
    return 'FAIL '+err
if __name__=='__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    codes=sys.argv[1:]
    if codes and codes[0]=='--bom':
        codes=sorted({r['LCSC'] for r in csv.DictReader(open(codes[1])) if r['LCSC']})
    for c in codes:
        print(c, fetch(c), flush=True); time.sleep(0.6)
