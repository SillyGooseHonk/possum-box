#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Final exports for rev E (board must already be routed). Usage: scripts/finalize.sh
set -e
cd "$(dirname "$0")/.."
B=xiao-c5-wardriver-carrier-revE.kicad_pcb
python3 scripts/sync_fields.py $B 2>&1 | tail -1
python3 scripts/post.py $B 2>&1 | tail -1
python3 scripts/fill.py $B 2>&1 | tail -1
kicad-cli pcb drc -o outputs/drc.rpt --severity-all --schematic-parity $B >/dev/null 2>&1 || true
kicad-cli pcb drc -o outputs/drc_errors.rpt --severity-error --schematic-parity $B >/dev/null 2>&1 || true
for s in top bottom; do kicad-cli pcb render --side $s --width 1800 --height 2200 --quality high --background opaque -o outputs/renders/revE_$s.png $B 2>&1 | tail -1; done
rm -rf build/gerbers && mkdir -p build/gerbers
kicad-cli pcb export gerbers -o build/gerbers/ --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask $B >/dev/null
kicad-cli pcb export drill -o build/gerbers/ --format excellon --excellon-separate-th $B >/dev/null
echo "DRAFT - rev E - NOT REVIEWED - DO NOT ORDER WITHOUT LAYOUT REVIEW" > build/gerbers/README_DRAFT.txt
(cd build/gerbers && rm -f ../../outputs/xiao-c5-wardriver-carrier-revE_gerbers_DRAFT.zip && python3 -m zipfile -c ../../outputs/xiao-c5-wardriver-carrier-revE_gerbers_DRAFT.zip *)
kicad-cli pcb export pos --format csv --units mm --use-drill-file-origin -o build/pos.csv $B >/dev/null
kicad-cli sch export bom --fields 'Reference,Value,Footprint,LCSC,MPN,Manufacturer' --labels 'Reference,Value,Footprint,LCSC,MPN,Manufacturer' --group-by '' -o build/bom_flat.csv xiao-c5-wardriver-carrier-revE.kicad_sch >/dev/null
python3 scripts/make_jlc.py
grep "^\*\*" outputs/drc.rpt
