# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
import pathlib
# Rev E schematic generator (same approach as rev D: s-expression text, labels on pin stubs).
import uuid, json, os
from sexp import *
PROJ='xiao-c5-wardriver-carrier-revE'
D=str(pathlib.Path(__file__).resolve().parent.parent) + '/'
OUT=D+PROJ+'.kicad_sch'
GEN=D+'build/'; os.makedirs(GEN,exist_ok=True)
U=lambda: str(uuid.uuid4())
ROOT=U()
libcache={}
def libsym(lib,name):
    if lib not in libcache:
        path=D+'lib/revE.kicad_sym' if lib=='revE' else f'/usr/share/kicad/symbols/{lib}.kicad_sym'
        libcache[lib]=parse(open(path).read())
    s=find_symbol(libcache[lib],name)
    if s is None: raise KeyError((lib,name))
    return s
used={}
def pins_of(lib,name):
    s=libsym(lib,name); out=[]
    def walk(x):
        for e in x:
            if isinstance(e,list):
                if e[0]=='pin':
                    at=[a for a in e if isinstance(a,list) and a[0]=='at'][0]
                    num=[a for a in e if isinstance(a,list) and a[0]=='number'][0][1].strip('"')
                    out.append((num,float(at[1]),float(at[2]),int(float(at[3]))))
                else: walk(e)
    walk(s); return out
items=[]; comps=[]
def q(s): return '"'+s.replace('"','\\"').replace('\n','\\n')+'"'
F='(effects (font (size 1.27 1.27)))'
FH='(effects (font (size 1.27 1.27)) (hide yes))'
def wire(a,b):
    items.append(f'(wire (pts (xy {a[0]:.2f} {a[1]:.2f}) (xy {b[0]:.2f} {b[1]:.2f})) (stroke (width 0) (type default)) (uuid "{U()}"))')
pwrn=[0]
def power(kind,x,y,rot):
    pwrn[0]+=1; ref=f'#PWR{pwrn[0]:03d}' if kind!='PWR_FLAG' else f'#FLG{pwrn[0]:03d}'
    used[('power',kind)]=1
    items.append(f'''(symbol (lib_id "power:{kind}") (at {x:.2f} {y:.2f} {rot}) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{U()}")
 (property "Reference" "{ref}" (at {x:.2f} {y+3:.2f} 0) {FH}) (property "Value" "{kind}" (at {x:.2f} {y-3.5 if kind!='GND' else y+3.8:.2f} 0) {F})
 (property "Footprint" "" (at {x:.2f} {y:.2f} 0) {FH}) (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {FH})
 (pin "1" (uuid "{U()}")) (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))''')
def label(name,x,y,dirn):
    ang={'R':0,'U':90,'L':180,'D':270}[dirn]
    just={'R':'left','U':'left','L':'right','D':'right'}[dirn]
    items.append(f'(label {q(name)} (at {x:.2f} {y:.2f} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid "{U()}"))')
def text(t,x,y,size=1.5):
    items.append(f'(text {q(t)} (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) (effects (font (size {size} {size})) (justify left top)) (uuid "{U()}"))')
def flag(net,x,y):
    x=G(x); y=G(y)
    """PWR_FLAG on a labelled net"""
    power('PWR_FLAG',x,y,0); wire((x,y),(x,y+2.54)); label(net,x,y+2.54,'D') if net not in ('+5V','GND') else power(net,x,y+2.54,0 if net=='+5V' else 0)
G=lambda v: round(v/2.54)*2.54
DIRV={0:(1,0,'R'),90:(0,-1,'U'),180:(-1,0,'L'),270:(0,1,'D')}
def place(lib,name,ref,value,fp,x,y,conns,in_bom=True,extra={},stub=2.54):
    x=G(x); y=G(y)
    used[(lib,name)]=1
    uid=U(); pins=pins_of(lib,name)
    ys=[y-p[2] for p in pins] or [y]; xs=[x+p[1] for p in pins] or [x]
    rp=(max(xs)+1.5 if len(pins)<=3 else x-5, min(ys)-4.5 if len(pins)>3 else y-1.27)
    vp=(rp[0], max(ys)+3.5 if len(pins)>3 else y+1.27)
    if len(pins)<=3: rp=(x+2.54,y-1.27); vp=(x+2.54,y+1.27)
    props=[f'(property "Reference" {q(ref)} (at {rp[0]:.2f} {rp[1]:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
           f'(property "Value" {q(value)} (at {vp[0]:.2f} {vp[1]:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
           f'(property "Footprint" {q(fp)} (at {x:.2f} {y:.2f} 0) {FH})',
           f'(property "Datasheet" {q(extra.get("Datasheet","~"))} (at {x:.2f} {y:.2f} 0) {FH})']
    for k,v in extra.items():
        if k=='Datasheet': continue
        props.append(f'(property {q(k)} {q(v)} (at {x:.2f} {y:.2f} 0) {FH})')
    pinl=' '.join(f'(pin "{p[0]}" (uuid "{U()}"))' for p in pins)
    items.append(f'''(symbol (lib_id "{lib}:{name}") (at {x:.2f} {y:.2f} 0) (unit 1) (exclude_from_sim no) (in_bom {"yes" if in_bom else "no"}) (on_board yes) (dnp no) (uuid "{uid}")
 {' '.join(props)} {pinl}
 (instances (project "{PROJ}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))''')
    comps.append(dict(ref=ref,uuid=uid,value=value,fp=fp,lcsc=extra.get('LCSC',''),mpn=extra.get('MPN','')))
    done=set()
    for num,px,py,a in pins:
        ex,ey=x+px,y-py
        key=(round(ex,2),round(ey,2))
        if key in done: continue
        done.add(key)
        c=conns.get(num)
        if c is None: raise Exception(f'{ref} pin {num} unassigned')
        dx,dy,d=DIRV[(a+180)%360]
        if c=='NC':
            items.append(f'(no_connect (at {ex:.2f} {ey:.2f}) (uuid "{U()}"))'); continue
        sx,sy=ex+dx*stub,ey+dy*stub
        wire((ex,ey),(sx,sy))
        if c in ('+5V','GND'):
            rot = {'+5V':{'U':0,'L':90,'D':180,'R':270},'GND':{'D':0,'R':90,'U':180,'L':270}}[c][d]
            power(c,sx,sy,rot)
        else:
            label(c,sx,sy,d)
    return uid
def M(mfr,mpn,lcsc,extra=None):
    d={'Manufacturer':mfr,'MPN':mpn,'LCSC':lcsc}
    if extra: d.update(extra)
    return d
# ---- part catalogue (LCSC codes checked against jlcpcb.com parts API 2026-11-15) ----
R0603={'100':('0603WAF1000T5E','C22775'),'1k':('0603WAF1001T5E','C21190'),'2.2k':('0603WAF2201T5E','C4190'),'3.3k':('0603WAF3301T5E','C22978'),'680':('0603WAF6800T5E','C23228'),'2.7k':('0603WAF2701T5E','C13167'),'4.7k':('0603WAF4701T5E','C23162'),
 '5.1k':('0603WAF5101T5E','C23186'),'10k':('0603WAF1002T5E','C25804'),'30k':('0603WAF3002T5E','C22984'),'33k':('0603WAF3302T5E','C4216'),
 '100k':('0603WAF1003T5E','C25803'),'130k':('0603WAF1303T5E','C22795'),'300k':('0603WAF3003T5E','C23024'),'1M':('0603WAF1004T5E','C22935'),'10M':('0603WAF1005T5E','C7250')}
CAPS={'100nF':('Capacitor_SMD:C_0603_1608Metric','YAGEO','CC0603KRX7R9BB104','C14663','100nF 50V X7R 0603'),
 '1uF':('Capacitor_SMD:C_0603_1608Metric','Samsung Electro-Mechanics','CL10A105KB8NNNC','C15849','1uF 50V X5R 0603'),
 '4.7uF':('Capacitor_SMD:C_0603_1608Metric','Samsung Electro-Mechanics','CL10A475KO8NNNC','C19666','4.7uF 16V X5R 0603'),
 '47nF':('Capacitor_SMD:C_0603_1608Metric','Samsung Electro-Mechanics','CL10B473KB8NNNC','C1622','47nF 50V X7R 0603'),
 '10nF':('Capacitor_SMD:C_0603_1608Metric','FH','0603B103K500NT','C57112','10nF 50V X7R 0603'),
 '10pF':('Capacitor_SMD:C_0603_1608Metric','Samsung Electro-Mechanics','CL10C100JB8NNNC','C1634','10pF 50V C0G 0603'),
 '10uF':('Capacitor_SMD:C_0805_2012Metric','Samsung Electro-Mechanics','CL21A106KAYNNNE','C15850','10uF 25V X5R 0805'),
 '22uF':('Capacitor_SMD:C_0805_2012Metric','Samsung Electro-Mechanics','CL21A226MAQNNNE','C45783','22uF 25V X5R 0805'),
 '100nF0402':('Capacitor_SMD:C_0402_1005Metric','Samsung Electro-Mechanics','CL05B104KO5NNNC','C1525','100nF 16V X7R 0402'),
 '4.7uF0402':('Capacitor_SMD:C_0402_1005Metric','Samsung Electro-Mechanics','CL05A475MP5NRNC','C23733','4.7uF 10V X5R 0402'),
 '100nF0805':('Capacitor_SMD:C_0805_2012Metric','YAGEO','CC0805KRX7R9BB104','C49678','100nF 50V X7R 0805')}
def R(ref,val,x,y,a,b,fp='Resistor_SMD:R_0603_1608Metric',mpn=None):
    m,l=mpn or R0603[val]
    place('Device','R',ref,val,fp,x,y,{'1':a,'2':b},extra=M('UNI-ROYAL',m,l))
def C(ref,val,x,y,a,b):
    fp,mf,mpn,l,desc=CAPS[val]
    place('Device','C',ref,desc,fp,x,y,{'1':a,'2':b},extra=M(mf,mpn,l))
LEDFP='revE:LED_SideView_XINGLIGHT_XL-3210UGC'
# ============ 1. USB-C input + BQ25895 power-path charger ============
X0,Y0=30,40
text('1. USB-C 5V/3A INPUT + BQ25895 POWER-PATH CHARGER (host-less default mode)\nCC1/CC2 5.1k Rd = plain 5V sink (no PD). Connector D+/D- not used.\nBQ D+ shorted to D- on the board -> BC1.2 sees DCP -> IINLIM 3.25A; ILIM 120R -> ~2.96A (KILIM 355, 2.67-3.25A).\nTS: RT1 5.1k (REGN-TS), RT2 30k (TS-GND) ~ datasheet 5.21k/29.87k for 103AT. JP1+R7 = 10k stand-in NTC (cut JP1 when pack NTC on J3).',X0,Y0-22,1.5)
usb={'A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS','A1':'GND','A12':'GND','B1':'GND','B12':'GND','S1':'GND',
     'A5':'CC1','B5':'CC2','A6':'NC','B6':'NC','A7':'NC','B7':'NC','A8':'NC','B8':'NC'}
place('Connector','USB_C_Receptacle_USB2.0_16P','J1','USB-C 16P (HRO TYPE-C-31-M-12)','Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12',X0+10,Y0+30,usb,extra=M('Korean Hroparts Elec','TYPE-C-31-M-12','C165948'))
R('R1','5.1k',X0+45,Y0+30,'CC1','GND',fp='Resistor_SMD:R_0805_2012Metric',mpn=('0805W8F5101T5E','C27834'))
R('R2','5.1k',X0+55,Y0+30,'CC2','GND',fp='Resistor_SMD:R_0805_2012Metric',mpn=('0805W8F5101T5E','C27834'))
bq={'1':'VBUS','2':'BQ_DPDM','3':'BQ_DPDM','10':'ILIM','4':'CHG_STAT','6':'SDA','5':'SCL','7':'NC','8':'GND','9':'GND','12':'NC',
    '17':'GND','18':'GND','25':'GND','23':'PMID','19':'SW1N','20':'SW1N','21':'BTST','15':'SYS','16':'SYS','13':'BATP','14':'BATP','24':'NC','22':'REGN','11':'TS'}
place('Battery_Management','BQ25895RTW','U1','BQ25895RTWR','Package_DFN_QFN:Texas_RTW_WQFN-24-1EP_4x4mm_P0.5mm_EP2.7x2.7mm',X0+100,Y0+40,bq,extra=M('Texas Instruments','BQ25895RTWR','C80200',{'Datasheet':'https://www.ti.com/lit/ds/symlink/bq25895.pdf'}))
text('D+ (2) and D- (3) tied together = DCP',X0+75,Y0+75,1.27)
C('C10','1uF',X0+130,Y0+20,'VBUS','GND'); C('C11','10uF',X0+140,Y0+20,'VBUS','GND')
C('C12','22uF',X0+150,Y0+20,'PMID','GND')
C('C14','100nF0402',X0+170,Y0+20,'BTST','SW1N')
place('Device','L','L1','1uH 15A Isat (FXL0630-1R0-M)','revE:IND-SMD_L7.0-W6.6',X0+180,Y0+20,{'1':'SW1N','2':'SYS'},extra=M('Fenghua','FXL0630-1R0-M','C167216'))
C('C15','22uF',X0+130,Y0+45,'SYS','GND'); C('C16','22uF',X0+140,Y0+45,'SYS','GND')
C('C17','22uF',X0+150,Y0+45,'BATP','GND'); C('C18','4.7uF0402',X0+160,Y0+45,'REGN','GND')
R('R4','120',X0+170,Y0+45,'ILIM','GND',fp='Resistor_SMD:R_0805_2012Metric',mpn=('0805W8F1200T5E','C17437'))
R('R5','5.1k',X0+130,Y0+70,'REGN','TS'); R('R6','30k',X0+140,Y0+70,'TS','GND')
R('R7','10k',X0+150,Y0+70,'TS','TS_JP')
place('Jumper','SolderJumper_2_Bridged','JP1','10k NTC stand-in (cut when NTC fitted)','Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm',X0+165,Y0+70,{'1':'TS_JP','2':'GND'},in_bom=False)
place('Connector_Generic','Conn_01x02','J3','Pack NTC 10k (JST-PH 2P vertical)','Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical',X0+180,Y0+70,{'1':'TS','2':'GND'},extra=M('JST','B2B-PH-K-S(LF)(SN)','C131337'))
R('R8','2.7k',X0+190,Y0+45,'VBUS','LED_CHG_A')
place('Device','LED','D8','Orange side-view (CHARGE)',LEDFP,X0+190,Y0+65,{'2':'LED_CHG_A','1':'CHG_STAT'},extra=M('XINGLIGHT','XL-3210UOC','C965875'))
# ============ 2. Battery + XB8089AF ============
X0,Y0=30,150
text('2. 1S LiPo (~5000mAh, 2P JST-XH backup) on S2B-XH-A + XB8089AF 2nd-level protector in the negative lead\nOV 4.30V / OD 2.4V (release 3.0V) / OC 9A / short 40A. BATN = cell negative; board GND = protector VM side. Pin 1 = BAT+ (red), Pin 2 = BAT- (black).',X0,Y0-14,1.5)
place('Connector_Generic','Conn_01x02','J2','Battery JST-XH 2P RA (1=+, 2=- per XHP-2)','Connector_JST:JST_XH_S2B-XH-A_1x02_P2.50mm_Horizontal',X0+10,Y0+15,{'1':'BATP','2':'BATN'},extra=M('JST','S2B-XH-A(LF)(SN)','C157931'))
place('revE','XB8089AF','U3','XB8089AF','revE:SOP-8-PP_L4.9-W3.9-P1.27-LS6.0-BL-EP',X0+60,Y0+15,{'6':'XB_VDD','5':'BATN','7':'BATN','8':'BATN','9':'BATN','1':'GND','2':'GND','3':'GND','4':'GND'},extra=M('XySemi','XB8089AF','C2760019',{'Datasheet':'https://www.lcsc.com/datasheet/C2760019.pdf'}))
R('R9','1k',X0+30,Y0+30,'BATP','XB_VDD')
C('C19','100nF',X0+40,Y0+30,'XB_VDD','BATN')
# ============ 3. Boost + switch + UVLO ============
X0,Y0=270,40
text('3. TPS61236P BOOST SYS -> +5V (5.26V) with true output disconnect; SW1 drives EN only\nVOUT = 1.244*(1+1M/310k) = 5.26V. CC limit 1.244/33k*1e5 = 3.77A (fault limit only).\nU4 TPS3700 soft UVLO on SYS: OUTA pulls EN low below ~3.18V, releases above ~3.52V (R18 hysteresis).',X0,Y0-22,1.5)
place('revE','TPS61236P','U2','TPS61236PRWLR','revE:VQFN-9_L2.5-W2.5-P0.50-TL',X0+40,Y0+40,{'3':'SYS','7':'BOOST_EN','4':'BOOST_CC','2':'SW2N','9':'+5V','6':'BOOST_FB','8':'NC','1':'GND','5':'GND'},extra=M('Texas Instruments','TPS61236PRWLR','C130295',{'Datasheet':'https://www.ti.com/lit/ds/symlink/tps61236p.pdf'}))
place('Device','L','L2','1uH 15A Isat (FXL0630-1R0-M)','revE:IND-SMD_L7.0-W6.6',X0+80,Y0+20,{'1':'SYS','2':'SW2N'},extra=M('Fenghua','FXL0630-1R0-M','C167216'))
C('C20','10uF',X0+10,Y0+15,'SYS','GND'); C('C21','1uF',X0+20,Y0+15,'SYS','GND')
C('C22','22uF',X0+95,Y0+20,'+5V','GND'); C('C23','22uF',X0+105,Y0+20,'+5V','GND'); C('C24','22uF',X0+115,Y0+20,'+5V','GND')
place('Device','C_Polarized','C9','100uF 25V','Capacitor_SMD:CP_Elec_6.3x7.7',X0+125,Y0+20,{'1':'+5V','2':'GND'},extra=M('Honor','RVT1E101M0607','C3338'))
R('R10','1M',X0+80,Y0+50,'+5V','BOOST_FB'); C('C25','10pF',X0+90,Y0+50,'+5V','BOOST_FB')
R('R11','300k',X0+100,Y0+50,'BOOST_FB','FB_LO'); R('R12','10k',X0+110,Y0+50,'FB_LO','GND')
R('R13','33k',X0+10,Y0+65,'BOOST_CC','GND'); C('C26','10nF',X0+20,Y0+65,'BOOST_CC','GND')
place('Switch','SW_SPDT','SW1','SS-12D11G5R slide (ON = 1-2)','revE:SW_Slide_SPDT_RA_XKB_SS-12D11G5R',X0+10,Y0+95,{'2':'EN_SW','1':'SYS','3':'NC'},extra=M('XKB Connection','SS-12D11G5R','C388633',{'Datasheet':'https://www.lcsc.com/datasheet/C388633.pdf'}))
R('R15','100k',X0+30,Y0+95,'EN_SW','BOOST_EN'); R('R14','1M',X0+40,Y0+95,'BOOST_EN','GND')
place('revE','TPS3700','U4','TPS3700DDCR','Package_TO_SOT_SMD:SOT-23-6',X0+80,Y0+95,{'5':'SYS','3':'UV_SENSE','4':'GND','1':'BOOST_EN','6':'NC','2':'GND'},extra=M('Texas Instruments','TPS3700DDCR','C33002',{'Datasheet':'https://www.ti.com/lit/ds/symlink/tps3700.pdf'}))
C('C27','100nF',X0+60,Y0+95,'SYS','GND')
R('R16','1M',X0+105,Y0+90,'SYS','UV_SENSE'); R('R17','130k',X0+115,Y0+90,'UV_SENSE','GND'); R('R18','10M',X0+125,Y0+90,'UV_SENSE','BOOST_EN')
# ============ 4. Fan controller ============
X0,Y0=270,175
text('4. CH32V003 FAN + BATTERY-BAR CONTROLLER (runs from +5V rail, i.e. only when SW1 is ON)\nPWM: MCU -> 2N7002 gate (100k pull-down) -> fan pin 4 with 10k pull-up to +5V.\nBlank/hung MCU => gate low => FET off => PWM high => fans 100%. Duty is inverted in firmware.\nTach: open-collector, 10k pull-up, 1k series. VBAT: 1M/1M divider. RT1 board NTC 10k B3380 between XIAO rows.',X0,Y0-22,1.5)
mcu={'10':'LED_BAR1','11':'SDA','12':'SCL','13':'LED_BAR2','14':'NC','15':'LED_BAR4','16':'TACH1_IN','17':'TACH2_IN','9':'+5V','7':'GND',
     '8':'LED_BAR3','18':'SWIO','19':'FAN1_G_MCU','20':'NTC_ADC','1':'VBAT_ADC','2':'NC','3':'NC','4':'NC','5':'FAN2_G_MCU','6':'NC'}
place('MCU_WCH_CH32V0','CH32V003FxPx','U5','CH32V003F4P6','Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm',X0+30,Y0+30,mcu,extra=M('WCH','CH32V003F4P6','C5187096'))
C('C28','100nF',X0+5,Y0+60,'+5V','GND'); C('C29','4.7uF',X0+15,Y0+60,'+5V','GND')
R('R19','10k',X0+60,Y0+10,'+5V','NTC_ADC')
place('Device','Thermistor_NTC','RT1','10k B3380 (board temp)','Resistor_SMD:R_0603_1608Metric',X0+70,Y0+10,{'1':'NTC_ADC','2':'GND'},extra=M('Murata','NCP18XH103F03RB','C13564'))
R('R20','1M',X0+80,Y0+10,'BATP','VBAT_ADC'); R('R21','1M',X0+90,Y0+10,'VBAT_ADC','GND'); C('C30','100nF',X0+100,Y0+10,'VBAT_ADC','GND')
R('R22','4.7k',X0+110,Y0+10,'+5V','SDA'); R('R23','4.7k',X0+120,Y0+10,'+5V','SCL')
place('Connector_Generic','Conn_01x03','J6','SWIO prog (1=GND 2=SWIO 3=+5V)','Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical',X0+130,Y0+10,{'1':'GND','2':'SWIO','3':'+5V'},extra=M('BOOMELE(Boom Precision Elec)','2.54-1*3P','C49257'))
for i,(yy) in enumerate([Y0+45,Y0+80]):
    n=i+1; base=24+i*5
    place('Transistor_FET','BSS138',f'Q{n}','2N7002','Package_TO_SOT_SMD:SOT-23',X0+80,yy,{'1':f'FAN{n}_G','2':'GND','3':f'FAN{n}_PWM'},extra=M('Jiangsu Changjing Electronics Technology Co., Ltd.','2N7002','C8545'))
    R(f'R{base}','100',X0+65,yy-8,f'FAN{n}_G_MCU',f'FAN{n}_G')
    R(f'R{base+1}','100k',X0+65,yy+8,f'FAN{n}_G','GND')
    R(f'R{base+2}','10k',X0+100,yy-8,'+5V',f'FAN{n}_PWM')
    R(f'R{base+3}','10k',X0+110,yy-8,'+5V',f'FAN{n}_TACH')
    R(f'R{base+4}','1k',X0+120,yy-8,f'FAN{n}_TACH',f'TACH{n}_IN')
    place('Connector_Generic','Conn_01x04',f'J{3+n}',f'FAN{n} 4-pin PWM (1 GND 2 +5V 3 TACH 4 PWM)'+(' - optional 2nd fan' if n==2 else ''),'Connector:FanPinHeader_1x04_P2.54mm_Vertical',X0+135,yy+5,{'1':'GND','2':'+5V','3':f'FAN{n}_TACH','4':f'FAN{n}_PWM'},extra=M('MOLEX','470531000','C240840'))
# ============ 5. LEDs ============
X0,Y0=470,40
text('5. FRONT-PANEL LEDS (all side-view at the front PCB edge)\nLED current = 50% of rev D (rev D: 5.0V, 1k, green Vf~2.75V -> 2.2mA; target ~1.1mA).\nD7 RED XL-3210SURC 3.3k from +5V(5.26V), Vf~1.8V -> 1.05mA. D8 ORANGE XL-3210UOC 2.7k from VBUS via STAT, Vf~1.8V -> 1.15mA.\nD9-D12 GREEN XL-3210UGC 2.2k from U5 GPIO (~5.15V), Vf~2.65V -> 1.14mA = battery bar, driven by U5 (steady on, no PWM dimming).',X0,Y0-22,1.5)
R('R3','3.3k',X0+5,Y0+10,'+5V','LED_PWR_A')
place('Device','LED','D7','Red side-view (POWER)',LEDFP,X0+5,Y0+30,{'2':'LED_PWR_A','1':'GND'},extra=M('XINGLIGHT','XL-3210SURC','C965874',{'Datasheet':'https://www.lcsc.com/datasheet/C965874.pdf'}))
for i in range(4):
    R(f'R{35+i}','2.2k',X0+25+i*16,Y0+10,f'LED_BAR{i+1}',f'LED_BAR{i+1}_A')
    place('Device','LED',f'D{9+i}',f'Green side-view (BAT {25*(i+1)}%)',LEDFP,X0+25+i*16,Y0+30,{'2':f'LED_BAR{i+1}_A','1':'GND'},extra=M('XINGLIGHT','XL-3210UGC','C965877'))
# ============ 6. flags / holes ============
X0,Y0=470,100
text('6. POWER FLAGS / MOUNTING',X0,Y0-8,1.5)
for i,n in enumerate(['VBUS','SYS','BATN','XB_VDD','GND']):
    flag(n,X0+i*10,Y0)
for i in range(4):
    place('Mechanical','MountingHole',f'H{i+1}','M3 (bench standoff; box uses PCB slots)','MountingHole:MountingHole_3.2mm_M3',X0+i*10,Y0+25,{},in_bom=False)
# ============ 7. XIAO modules ============
text('7. XIAO ESP32-C5 SOCKETS (6x female 1x7 2.54mm, 8.5mm; modules NOT assembled by fab)\nPWR header pin1 = XIAO 5V, pin2 = GND, pin3 = 3V3 (open). Signals unused (ESP-NOW to the external Biscuit Ultra).\nEach module 5V fed from +5V through an SS34 (A = rail, K = module) so a module on its own USB cannot back-feed. Module sees ~4.8-4.9V.',30,262,1.5)
sockets=[]; jn=11; cn=1; dn=1
HDR=M('hanxia','HX PM2.54-1x7P ZC-Y','C22438157')
for m in range(6):
    col=m%3; row=m//3
    bx=40+col*130; by=300+row*55
    text(f'XIAO #{m+1} ({"rear row, USB-C to rear" if row==0 else "front row, USB-C to front"})',bx-10,by-18,1.27)
    pref=f'J{jn}'; sref=f'J{jn+1}'; mn=f'5V_M{m+1}'
    place('Connector','Conn_01x07_Socket',pref,f'XIAO{m+1}_PWR (5V,GND,3V3,D10,D9,D8,D7)','Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical',bx,by,{'1':mn,'2':'GND','3':'NC','4':'NC','5':'NC','6':'NC','7':'NC'},extra=HDR)
    place('Connector','Conn_01x07_Socket',sref,f'XIAO{m+1}_SIG (D0-D6)','Connector_PinSocket_2.54mm:PinSocket_1x07_P2.54mm_Vertical',bx+45,by,{str(i):'NC' for i in range(1,8)},extra=HDR)
    C(f'C{cn}','100nF0805',bx+15,by,mn,'GND')
    place('Device','D_Schottky',f'D{dn}','SS34','Diode_SMD:D_SMA',bx+28,by,{'1':mn,'2':'+5V'},extra=M('MDD(Microdiode Electronics)','SS34','C8678'))
    sockets.append((m,pref,sref,f'C{cn}',f'D{dn}'))
    jn+=2; cn+=1; dn+=1
# ---------------- lib symbols ----------------
libtxt=[]
for (lib,name) in used:
    s=list(libsym(lib,name)); s[1]=q(f'{lib}:{name}')
    libtxt.append(dump(s))
doc=f'''(kicad_sch (version 20250114) (generator "eeschema") (generator_version "9.0") (uuid "{ROOT}") (paper "A1")
(title_block (title "XIAO ESP32-C5 Wardriver Node Cluster - rev E (battery, charger, boost, PWM fans)") (date "2026-11-15") (rev "E") (comment 1 "6x XIAO ESP32-C5 (Biscuit Node) + 1S LiPo + BQ25895 power path + TPS61236P 5.26V boost + CH32V003 fan/bar controller") (comment 2 "Enclosure: Hammond 1455N1201 (120x103x53 extruded Al), PCB 99.5mm wide in slot 9-from-top") (comment 3 "All fab-placed parts carry Manufacturer / MPN / LCSC fields for JLCPCB assembly") (comment 4 "DRAFT - not yet built or tested"))
(lib_symbols {' '.join(libtxt)})
{chr(10).join(items)}
(sheet_instances (path "/" (page "1")))
(embedded_fonts no)
)
'''
open(OUT,'w').write(doc)
json.dump(dict(root=ROOT,comps=comps,sockets=sockets),open(GEN+'sch_meta.json','w'),indent=1)
print('ok',len(comps))
