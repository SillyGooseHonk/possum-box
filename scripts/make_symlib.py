# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Generates lib/revE.kicad_sym: simple box symbols for parts not in the KiCad 9 stock library.
OUT=(str(pathlib.Path(__file__).resolve().parent.parent) + '/') + 'lib/revE.kicad_sym'
F='(effects (font (size 1.27 1.27)))'
def sym(name,ref,desc,ds,w,h,pins,fp=''):
    # pins: list of (num,name,type,side,pos)  side L/R/B/T, pos = offset along side (mm, grid multiple of 2.54)
    hw,hh=w/2,h/2
    pl=[]
    for num,nm,typ,side,pos in pins:
        hide=' hide' if nm.startswith('~hide') else ''
        if side=='L': x,y,a=-hw-2.54,pos,0
        elif side=='R': x,y,a=hw+2.54,pos,180
        elif side=='B': x,y,a=pos,-hh-2.54,90
        else: x,y,a=pos,hh+2.54,270
        pl.append(f'(pin {typ} line (at {x:.2f} {y:.2f} {a}) (length 2.54) (name "{nm}" {F}) (number "{num}" {F}))')
    return f'''(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "{ref}" (at {-hw:.2f} {hh+1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left bottom)))
 (property "Value" "{name}" (at {-hw:.2f} {-hh-1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left top)))
 (property "Footprint" "{fp}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Datasheet" "{ds}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (property "Description" "{desc}" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
 (symbol "{name}_0_1" (rectangle (start {-hw:.2f} {hh:.2f}) (end {hw:.2f} {-hh:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "{name}_1_1" {" ".join(pl)})
 (embedded_fonts no))'''
S=[]
S.append(sym('TPS61236P','U','5.5V 10A-switch sync boost with output disconnect, adjustable, VQFN-9 (RWL)','https://www.ti.com/lit/ds/symlink/tps61236p.pdf',15.24,15.24,[
 ('3','VIN','power_in','L',5.08),('7','EN','input','L',0),('4','CC','passive','L',-5.08),
 ('2','SW','passive','R',5.08),('9','VOUT','power_out','R',2.54),('6','FB','input','R',-2.54),('8','INACT','open_collector','R',-5.08),
 ('1','PGND','power_in','B',-2.54),('5','AGND','passive','B',2.54)],'revE:VQFN-9_L2.5-W2.5-P0.50-TL'))
S.append(sym('XB8089AF','U','1-cell Li-ion protector with integrated 14mOhm FETs, OV 4.30V / UV 2.4V / OC 9A, SOP-8-PP','https://www.lcsc.com/datasheet/C2760019.pdf',12.7,10.16,[
 ('6','VDD','power_in','L',2.54),('5','GND','power_in','L',-2.54),('7','GND','passive','L',-2.54),('8','GND','passive','L',-2.54),('9','EP','passive','L',-2.54),
 ('1','VM','passive','R',0),('2','VM','passive','R',0),('3','VM','passive','R',0),('4','VM','passive','R',0)],'revE:SOP-8-PP_L4.9-W3.9-P1.27-LS6.0-BL-EP'))
S.append(sym('TPS3700','U','Window comparator, 400mV ref, open-drain outputs, SOT-23-6 (DDC)','https://www.ti.com/lit/ds/symlink/tps3700.pdf',12.7,10.16,[
 ('5','VDD','power_in','L',2.54),('3','INA+','input','L',0),('4','INB-','input','L',-2.54),
 ('1','OUTA','open_collector','R',2.54),('6','OUTB','open_collector','R',-2.54),('2','GND','power_in','B',0)],'Package_TO_SOT_SMD:SOT-23-6'))
open(OUT,'w').write('(kicad_symbol_lib (version 20241209) (generator "revE_make_symlib") (generator_version "9.0")\n'+'\n'.join(S)+'\n)\n')
print('wrote',OUT)
