#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# quick look: F.Cu + silk + fab + courtyard + edges -> PNG
cd "$(dirname "$0")/.."
kicad-cli pcb export pdf --mode-single -l F.Cu,B.Cu,F.Silkscreen,F.Fab,F.Courtyard,Edge.Cuts --include-border-title=false -o build/prev.pdf xiao-c5-wardriver-carrier-revE.kicad_pcb >/dev/null 2>&1 || kicad-cli pcb export pdf -l F.Cu,F.Silkscreen,F.Courtyard,Edge.Cuts -o build/prev.pdf xiao-c5-wardriver-carrier-revE.kicad_pcb
python3 - <<'P'
import pymupdf
d=pymupdf.open('build/prev.pdf'); pg=d[0]
r=pg.rect
pix=pg.get_pixmap(dpi=200); pix.save('build/prev.png'); print(pix.width,pix.height)
P
