# POSSUM BOX Rev E: build and ordering notes

These notes summarize the build and ordering information for Rev E. **Rev E boards arrive December 14, 2026 and have not been tested yet.**

## 1. Board

- 4 layers, 1.6 mm. Overall 99.5 x 122.1 mm: the main body is 99.5 x 118.5 mm, plus a 1.8 mm front tab (LEDs, switch, USB-C) and two 1.8 mm rear locating tabs.
- Stack-up: L1 (F.Cu) signals, power islands and GND pour; L2 (In1) GND plane; L3 (In2) +5V plane; L4 (B.Cu) signals and GND pour.
- Minimum track and space 0.2 mm. Minimum drill 0.3 mm (vias).
- ERC: 0 errors, 0 warnings. DRC: 0 errors, 0 unconnected. There are 4 known `silk_edge_clearance` warnings where the stock J1 (USB-C) and SW1 footprints draw silk past the front-tab edge. The fab clips that silk.

## 2. JLCPCB PCBA

Upload these files:

| What | File |
|---|---|
| Gerbers + drill | `fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_gerbers.zip` |
| BOM | `fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_JLCPCB_BOM.csv` |
| CPL | `fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_JLCPCB_CPL.csv` |

The zip holds 14 files: 4 copper layers, mask, paste, silk, Edge.Cuts, separate PTH and NPTH Excellon drills, and a job file.

**Origin:** Gerbers, drill and CPL share the drill/aux origin at the board outline's lower-left, with Y up, in mm. The outline spans X 0-99.5, Y 0-122.1, and all CPL coordinates are positive.

**Layers:** in the JLC viewer, map `.gtl` to L1, `.g1` (In1) to L2, `.g2` (In2) to L3 and `.gbl` to L4. The KiCad job file labels In1 as "L5" and In2 as "L7" because those are KiCad's internal layer numbers. Ignore those labels.

**Finish:** the board file doesn't specify a finish or mask color. Lead-free HASL or ENIG, with green mask and white silk, are typical choices.

**BOM/CPL contents:** 105 placements, 47 unique LCSC parts, all on Top. The six XIAO modules are excluded, and so are H1-H4 (M3 bench holes) and JP1 (bridged solder jumper).

**CPL corrections** (KiCad origin to EasyEDA/JLC origin), applied by `scripts/make_jlc.py`:

| Part | LCSC | Correction |
|---|---|---|
| 1x7 XIAO sockets | C22438157 | center (0, 7.62), rot 270 |
| USB-C | C165948 | center (0, -1.40), rot 0 |
| JST-XH J2 | C157931 | center (1.25, 0), rot 180 |
| Fan headers J4/J5 | C240840 | center (3.81, 0), rot 180 |

A pad-for-pad audit against each part's EasyEDA footprint also set these rotations: J3 to 180, J6 to 270, U4 and U5 to 270, Q1/Q2 to 180, and C9 to 180.

**Through-hole parts (18 per board):**
- J2 JST-XH
- SW1
- J11-J22 (12 sockets)
- J3 JST-PH
- J4, J5 fan headers
- J6

Choose through-hole assembly, or leave these parts off and solder them yourself. If the fab assembles them, ask for leads trimmed to 1.5 mm or less, because the battery sits under the PCB. J1 (USB-C) is a mid-mount SMT part.

**Check in the placement preview:**
1. The 12 sockets are centered on their rows, with pin 1 matching the silk.
2. J2 faces the battery slot. Pin 1 = BAT+, pin 2 = BAT-.
3. J1 overhangs the front tab as designed, and the SW1 actuator faces out.
4. Pin 1 of J3, J4/J5 and J6 matches the silk. J4/J5: 1 GND, 2 +5V, 3 TACH, 4 PWM. J6: 1 GND, 2 SWIO, 3 +5V.
5. The orientations of U1, U2, U3, U4, U5 and Q1/Q2.
6. The side-view LEDs D7-D12 face the front edge.
7. The polarity of D1-D6 (SS34) and C9.
8. The XIAOs, H1-H4 and JP1 are not in the BOM.

## 3. First power-up checks

- **C9** (100 uF electrolytic): the stripe is the negative side and must face the **right board edge**, opposite the `+` silk.
- **LEDs:** check the polarity of D7-D12. The red PWR LED should light as soon as the board is switched on.
- **Battery polarity:** J2 pin 1 = BAT+ and pin 2 = BAT-, for a stock JST XHP-2 plug with the red wire on +. **Check with a meter before plugging the battery in.**
- **JP1** is bridged and stands in for a 10k pack NTC. Cut JP1 if you connect a pack NTC to J3.
- **Fans:** with the CH32V003 still blank, a fan should run at 100 %. Then flash it (see the [fan flashing guide](FAN_FLASHING_GUIDE.md)).

## 4. Enclosure and end panels

- **Case:** Hammond **1455N1201BK**, black extruded aluminium, 120 x 103 x 53 mm, with slots for a 100 mm wide PCB. The PCB is intended for the 9th slot from the top (4th from the bottom). The floor-to-PCB height is assumed to be about 13.5 mm from the drawing and should be checked on a real case.
- **Panels:** 5052 aluminium, 103.12 x 53.09 x 1.5 mm, black anodized. Coordinates are in mm from the lower-left corner, viewed from the outside.
  - **Corners: R4.0 mm on all four corners** (the panel sits in a plastic end bezel and the extrusion has rounded corners, so square corners do not fit and stick out). R4.0 is measured from the vector outline of the end plate in Hammond's official drawing ([1455N1201.pdf](https://www.hammfg.com/files/parts/pdf/1455N1201.pdf), END PLATE view; the drawing prints no radius): 3.97 mm on 1455N1201 and 4.01 mm on 1455N1201BK.
  - Four corner holes: 4.19 mm through (Hammond: 0.165 in thru), with an **82 degree x 5.84 mm countersink (Hammond: 0.230 in x 82 deg) on the OUTSIDE face only**, i.e. the face you see from outside, the same face that carries the laser etch. The inside face gets plain holes. 90 degrees is acceptable. If countersinks aren't possible, use plain holes.
  - Anodize black first, then laser-mark, so the etch comes out bright silver on black. Cut the countersinks before anodizing.
- **Front panel:**
  - Fan guard: 19 mm hub, annular opening out to 38 mm, 4 spokes. Four 3.4 mm fan screw holes.
  - Six 2.5 mm LED holes, a switch slot and a USB-C opening.
  - Laser etch: the possum family (etch v9), 47.00 x 27.36 mm with its lower-left at (47.75, 23.73), plus "POSSUM BOX" in Russo One below the LEDs.
- **Rear panel:** six 6.5 mm RP-SMA holes in one row at 17.5 mm pitch (changed from 16 mm on 2026-12-16), two bands of exhaust slots, and 12 battery-level exhaust slots. Seen from outside, left to right, the antennas are ANT 3, 6, 2, 5, 1, 4.

### 4a. Ordering checklist for the end panels (lessons from the first batch)

The first JLCCNC batch of these panels came back with **square corners** (the files had square corners) and with the **countersinks on the inside face** instead of the outside face. Cause: the early STEP files had the outside face at Z = 0 with +Z pointing into the case. That made the 3D model a mirror image of the outside-view DXFs, so the normal CAD top view showed the inside face, and the DXFs carry no countersink information at all. Both are fixed in the files here, but fabs work from what you tell them, so:

1. **Say it in words** in the order notes / upload comment, and again in any email: "4 corner holes dia 4.19 with 82 deg x dia 5.84 countersink on the OUTSIDE (laser-marked) face only. Inside face: plain holes. All four outline corners R4.0 mm."
2. **Rounded corners:** use the DXF/STEP from this repo (R4.0 already in OUTLINE). Check the fab's drawing shows rounded corners before approving.
3. **Cut-entry face:** ask, if they can, to cut and machine from the OUTSIDE (etched, countersunk) face, so any exit burr or dross ends up on the hidden inside face. (On the first batch the cut entered from the inside, leaving the slightly rougher exit edge on the outside face.) This is a request, not a guarantee.
4. **Design confirmation:** when the fab sends its confirmation drawing or 3D preview, check three things before approving: (a) the corners are rounded, (b) the countersinks are on the same face as the etch, as seen from outside, (c) viewed from outside, the rear panel has the short bottom row of battery slots on the LEFT (ANT 3, 6, 2, 5, 1, 4 left to right). If you cannot tell from their preview, ask them to confirm in writing.
5. **Anodize and etch:** anodize black first, cut the countersinks before anodizing, then laser-mark the etch on the outside face only.
6. **When the parts arrive:** hold a stock Hammond panel next to yours (countersinks on its outside face, rounded corners) and compare.

### 4b. Screws and hardware per build (end panels and fan)

Hammond's drawing for the 1455N1201 (END PLATE view) specifies 4 x dia 0.165 in thru with 0.230 in x 82 deg countersinks, and its note says the case ships with **#6 Taptight (Taptite) screws**. Hammond's spec sheet for the replacement pack describes them as **#6-32 x 0.375 in (9.53 mm) Taptite tri-lobular thread, #1 Phillips flat head, 82 deg, head dia 5.38 mm**: [1455MS100](https://www.hammfg.com/files/parts/pdf/1455MS100.pdf) (clear zinc) and [1455MS100BK](https://www.hammfg.com/files/parts/pdf/1455MS100BK.pdf) (black zinc, 100 per pack). Hammond does not publish the screw-port bore diameter.

| Item | Qty per build | Spec |
|---|---|---|
| Panel corner screws, stock (included with the case) | 8 (4 per panel) | #6-32 x 3/8 in (9.5 mm) Taptite, flat head 82 deg. Black version sold as Hammond 1455MS100BK. |
| **Panel corner screws, black button head (optional look)** | **8 (buy 10)** | **#6-32 x 3/8 in (9.5 mm) black-oxide button head (hex socket), thread-forming (Taptite-type) preferred.** 3/8 in under the head leaves the same 8 mm of thread past the 1.5 mm panel as the stock flat-head screw. |
| Fan screws | 4 (8 with a second fan) | M3 x 16 mm black button head, through the 3.4 mm panel holes and the 10 mm fan (panel 1.5 + fan 10 + about 4.5 mm for a nut). Check against the screws in your fan pack. |
| M3 nuts for the fan screws | 4 (8 with a second fan), if the fan holes are not threaded | M3 hex nut, black. |

Notes on the black button-head corner screws:
- The ports in the extrusion are made for Taptite thread-forming screws. A normal #6-32 machine screw works after a stock Taptite screw (or a #6-32 tap) has formed the thread once; do not force a machine screw into a virgin port.
- Button heads do not sit in the 82 degree countersink the way the stock flat heads do. A #6 button head is roughly 5.7 to 6.6 mm across depending on the maker, versus the 5.84 mm countersink opening, so it rests on the rim. If your screw head is narrower than 5.84 mm, add a small black #6 flat washer. If you only ever use button heads, you can order plain 4.19 mm corner holes instead; the countersinks are only needed for the stock flat-head screws.

Panel files in `fabrication/panels/`:

| File | Use |
|---|---|
| `front_panel_laser_mark_outline_only_with_text_B_russo_one.dxf` | Front laser mark. Closed outlines on layer LASER_MARK (65 critter + 14 text contours), filled even-odd. Layer OUTLINE is reference only and must **not** be engraved. |
| `front_panel_filled_preview_B_russo_one.pdf` | Shows the intended filled laser-mark result. |
| `front_panel_cut_mm.dxf` | Front panel cuts (OUTLINE with R4 corners + CUT layers). Layer NOTES_NO_CUT is text only. |
| `rear_panel_cut_mm.dxf` | Rear panel cuts (OUTLINE with R4 corners + CUT layers). Layer NOTES_NO_CUT is text only. |
| `front_panel.step`, `rear_panel.step` | 3D panel models with R4 corners and outside-face countersinks. **Z = 1.5 mm is the OUTSIDE face and +Z points out of the case, so the standard CAD top view is the outside view and matches the DXFs.** The etch is not included. |
| `front_panel.pdf`, `rear_panel.pdf` | Dimensioned panel drawings with feature tables (outside view, R4 corners, countersink rings on the outside face). |

## 5. Fan controller firmware

`firmware/fanctl/` holds the CH32V003 firmware, built with [ch32fun](https://github.com/cnlohr/ch32fun). See `firmware/fanctl/BUILD.md`.

- A blank or reset chip runs the fans at 100 %.
- At boot, the fans run at 100 % for 3 s while the bar LEDs chase.
- Below 30 °C the fan is off. From 30 to 50 °C it ramps from 25 % to 80 %, and from 50 to 55 °C from 80 % to 100 %. At 55 °C and above it runs at 100 %.
- If a fan stalls, or the NTC is open or shorted, the fans go to 100 % and the bar shows a fault pattern.

## 6. Scripts

`scripts/` holds the Python scripts used to generate the schematic and board, trace and place the art, draw the panels, and make the JLCPCB BOM/CPL.
- In this copy, the hard-coded project paths were changed to paths relative to the repository.
- Several scripts expect intermediate folders that are not included here, such as `build/`, the earlier `art/v*` folders and the EasyEDA audit cache. They are included for reference.

### 4c. Front-panel switch opening enlarged (2026-12-16, not ordered)

On the first built unit the front panel opening for the ON/OFF slide switch was too small, and it had to be opened up by hand. The switch opening is now the same size and shape as the USB-C opening: an **11.5 x 6.5 mm obround** (it was a 7.5 x 3.2 mm slot), at the same centre. The switch lever is 6.5 mm wide with 2.4 mm of travel and about 4 mm tall, so it now passes through with room to slide. The updated files are `front_panel_cut_mm.dxf`, `front_panel_laser_mark_outline_only_with_text_B_russo_one.dxf` (cut reference only changed; the laser-mark art is untouched), `front_panel.step` and `front_panel.pdf`. Panels made before this date have the smaller switch slot. The R4.0 corners, outside-face countersinks and the checklist in 4a are unchanged.

### Rear-panel RP-SMA holes spread to 17.5 mm pitch (2026-12-16, not ordered)

The six rear-panel RP-SMA holes (dia 6.5 mm, same row height) are now at an even **17.5 mm pitch**, centred on the panel: X 7.81, 25.31, 42.81, 60.31, 77.81 and 95.31 mm (they were at 16 mm pitch, X 11.56 to 91.56). Seen from outside, left to right, the antenna order is unchanged: ANT 3, 6, 2, 5, 1, 4. The outer holes stay clear of the panel edge, the corner screw holes and the vent slots, and neighbouring nuts have about 8.3 mm between them. The updated files are `rear_panel_cut_mm.dxf`, `rear_panel.step` and `rear_panel.pdf`.

The front-panel preview images (`front_panel_filled_preview_B_russo_one.png/.pdf`, `front_panel_preview_brushed_B_russo_one.png`, `images/front_panel_brushed_russo_one.png`) were re-rendered so they show the enlarged switch opening. The laser-mark art in them is unchanged.
