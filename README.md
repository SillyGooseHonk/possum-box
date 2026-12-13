# POSSUM BOX

**POSSUM BOX** is a carrier board for **six Seeed XIAO ESP32-C5** wardriver modules, with a built-in 1S LiPo charger, a battery gauge, and a temperature-controlled PWM fan. It fits in a black **Hammond 1455N1201BK** aluminium case with laser-etched end panels showing the possum family and "POSSUM BOX".

> **Status: Rev E, not yet tested.** The first Rev E boards arrive on **December 14, 2026** and have not been powered up or tested yet. Rev D, the earlier 6-XIAO carrier without the battery, charger or fan, was built and works well. Treat Rev E as unproven until bring-up results are posted here.

| Board top | Board bottom |
|---|---|
| ![Board top](images/board_top.png) | ![Board bottom](images/board_bottom.png) |

| Front panel (laser etch, Russo One lettering) | Rear panel (6x RP-SMA + exhaust) |
|---|---|
| ![Front panel](images/front_panel_brushed_russo_one.png) | ![Rear panel](images/rear_panel_face.png) |

## Features

- **6x XIAO ESP32-C5** on 1x7 female sockets (8.5 mm height), in a 2 x 3 mirrored grid. The XIAOs are hand-fitted; the fab assembles everything else.
- **Per-module SS34 Schottky diode**, so a module plugged into its own USB-C port can't back-feed the 5 V rail or the other modules.
- **Power input:** plain 5 V / 3 A USB-C (no PD), with a slide switch.
- **Battery:** BQ25895 power-path charger for a 1S LiPo. The battery connector J2 is a right-angle JST-XH 2-pin that takes a pack's stock XHP-2 plug. An optional pack NTC goes on J3 (JST-PH); cut JP1 if you use it. XB8089AF battery protector.
- **5 V rail:** TPS61236P boost (about 5.26 V), with TPS3700 undervoltage lockout. The switch turns off the boost, so USB can still charge the battery while the XIAOs are off.
- **Front LEDs:** red PWR, orange CHG, and a 4-LED green battery bar (25/50/75/100 %).
- **Fan control:** a CH32V003 runs the 25 kHz PWM fans from the board temperature sensor (NTC RT1), reads the fan tach, and drives the battery bar. J4 is FAN1 and J5 is an optional FAN2. A blank chip runs the fans at 100 % (fail-safe).
- **J6:** 3-pin SWIO programming header for the CH32V003 (1 GND, 2 SWIO, 3 +5V).
- **Board:** 4 layers, 1.6 mm, 99.5 x 122.1 mm overall (99.5 mm wide, so it fits the case's PCB slots). It has a fan notch and an 11 x 7 mm slot for the battery lead.
- **Enclosure:** Hammond 1455N1201BK with 1.5 mm black-anodized end panels. The front panel has a 40 mm fan guard, LED windows, and switch and USB-C openings. The rear panel has 6 RP-SMA holes in one row and exhaust slots.

## Repository layout

```
*.kicad_pro / .kicad_sch / .kicad_pcb   KiCad 9 project (open the .kicad_pro)
fp-lib-table, sym-lib-table, lib/       project-local symbols and footprints, so it opens standalone
fabrication/
  jlcpcb/                              Gerber + drill zip, JLCPCB BOM and CPL, DRC/ERC reports
  panels/                              front panel laser-mark DXF + filled preview PDF, panel cut DXFs, STEPs, drawings
  xiao-c5-wardriver-carrier-revE_schematic.pdf
art/                                   critter art sources (board silk WKT, etch v9), keep.md5 checksums
firmware/
  fanctl/                              CH32V003 fan + battery-bar firmware (source, .bin, .hex)
  ardulink/                            Arduino Uno/Nano CH32V003 programmer firmware (MIT No Attribution)
docs/FAN_FLASHING_GUIDE.md/.pdf        how to flash the fan controller
docs/BUILD_AND_ORDERING.md             assembly, ordering and enclosure notes
tools/windows_fan_flash_kit.zip        one-click Windows flash + verify kit (Arduino as programmer)
scripts/                               generator, art, panel and JLCPCB export scripts
images/                                renders and panel previews
licenses/                              third-party licenses (Russo One OFL, Ardulink, ch32fun/minichlink)
```

## Hardware / BOM summary

Full JLCPCB BOM: [`fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_JLCPCB_BOM.csv`](fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_JLCPCB_BOM.csv) (105 placements, 47 unique LCSC parts, all on the top side). The XIAO modules are **not** in the BOM.

| Ref | Part | LCSC |
|---|---|---|
| U1 | BQ25895RTW charger | C80200 |
| U2 | TPS61236P boost | C130295 |
| U3 | XB8089AF battery protector | C2760019 |
| U4 | TPS3700 undervoltage supervisor | C33002 |
| U5 | CH32V003F4P6 fan/LED controller | C5187096 |
| Q1, Q2 | 2N7002 fan PWM drivers | C8545 |
| D1-D6 | SS34 Schottky | C8678 |
| D7 / D8 / D9-D12 | XL-3210 side-view LEDs: red / orange / green | C965874 / C965875 / C965877 |
| J1 | USB-C HRO TYPE-C-31-M-12 | C165948 |
| J2 | JST S2B-XH-A(LF)(SN) right-angle, battery | C157931 |
| J3 | JST B2B-PH-K-S, pack NTC | C131337 |
| J4, J5 | Molex 47053-1000 4-pin fan header | C240840 |
| J6 | 1x3 2.54 mm header, SWIO | C49257 |
| J11-J22 | hanxia HX PM2.54-1x7P ZC-Y 1x7 sockets | C22438157 |
| SW1 | XKB SS-12D11G5R slide switch | C388633 |
| L1, L2 | 1 uH FXL0630-1R0-M | C167216 |
| C9 | 100 uF 25 V electrolytic | C3338 |
| RT1 | 10k NTC, board temperature | C13564 |
| others | 0402/0603/0805 passives | see BOM |

**Parts you add yourself:**
- 6x Seeed XIAO ESP32-C5
- 6x U.FL to RP-SMA female bulkhead pigtails: 100 mm for XIAO 1-3 (rear row) and 150 mm for XIAO 4-6
- 1x 40 x 40 x 10 mm 5 V 4-wire PWM fan (for example a Noctua NF-A4x10 5V PWM)
- 1x flat 1S LiPo, about 5000 mAh, no more than 90 x 104 x 10 mm, with a 2-pin JST-XH plug. The prototype uses an HXJNLDC 955565.
- Hammond 1455N1201BK case

## How to order

See [docs/BUILD_AND_ORDERING.md](docs/BUILD_AND_ORDERING.md) for details.

- **PCB + assembly (JLCPCB):** upload `fabrication/jlcpcb/xiao-c5-wardriver-carrier-revE_gerbers.zip`, the BOM and the CPL.
  - Board settings: 4 layers, 1.6 mm, 99.5 x 122.1 mm.
  - In the layer viewer, map `.g1` to inner layer 2 and `.g2` to inner layer 3.
  - The Gerbers, drill and CPL share one origin at the board's lower-left, with Y up.
  - Check every placement in the preview.
  - 18 parts per board are through-hole. Either have them assembled or solder them yourself.
- **End panels:** use the files in `fabrication/panels/`.
  - Front laser mark: `front_panel_laser_mark_outline_only_with_text_B_russo_one.dxf`, with `front_panel_filled_preview_B_russo_one.pdf` showing the filled result.
  - Panel cuts: `front_panel_cut_mm.dxf` and `rear_panel_cut_mm.dxf`, or the STEP models.
  - Panels are 5052 aluminium, 103.12 x 53.09 x 1.5 mm, black anodized. Anodize first, then laser-mark, so the art comes out bright silver on black.
- **Case:** Hammond **1455N1201BK** (black). Buy the plain case yourself; the panel maker only makes the end panels.

## Flashing the fan controller

The CH32V003 arrives blank, and a blank chip runs the fans at 100 %. Flash it through J6 with an **Arduino Uno or Nano** loaded with Ardulink as the programmer. A WCH-LinkE also works. Follow **[docs/FAN_FLASHING_GUIDE.md](docs/FAN_FLASHING_GUIDE.md)** ([PDF](docs/FAN_FLASHING_GUIDE.pdf)). On Windows, use [`tools/windows_fan_flash_kit.zip`](tools/windows_fan_flash_kit.zip), which flashes and verifies in one double-click.

Wiring: Arduino GND to J6 pin 1 (square pad), and Arduino D8 through a 1 kOhm resistor to J6 pin 2. Leave J6 pin 3 (+5V) open. Power the POSSUM BOX from its own USB-C with the switch on.

## XIAO firmware

This repository has **no firmware for the XIAO ESP32-C5 modules**, and no Biscuit firmware is bundled here. POSSUM BOX is built to run as a node cluster with **Biscuit Node** firmware (see [Biscuit Node and credits](#biscuit-node-and-credits)). The carrier only supplies power, and the XIAO signal pins on the sockets are not connected to anything. The CH32V003 is not connected to the XIAOs either.

## Revision status

- **Rev D** (2-layer, 6x XIAO, no battery): built, working.
- **Rev E** (this repository): adds the battery, charger, boost, fan controller and case. The boards arrive **December 14, 2026** and are **not yet tested**. Checks planned for the first boards: C9 polarity, LED polarity, fan behaviour before and after flashing the CH32V003, and fit in the case.

## Biscuit Node and credits

Hedge's **Biscuit** project inspired this build. POSSUM BOX is built to run as a **node cluster with Biscuit Node firmware**. In that setup, a **Biscuit Pro or Ultra running in Manager mode** coordinates the nodes and sends their results to the **Biscuit Manager app**.

> **You need an official Biscuit device to act as the Manager.** Only a Biscuit Pro or Biscuit Ultra can run Manager mode. The six XIAO ESP32-C5 modules in POSSUM BOX can only be Biscuit Nodes, and none of them can manage the others, so a POSSUM BOX on its own can't run a Biscuit node cluster.

The biscuit that the mama possum is eating in the etched front-panel art is an **original drawing made for POSSUM BOX**, as a nod and thank-you to Hedge and Biscuit. It is not Hedge's logo or artwork.

- Biscuit Node, the Biscuit Manager, and the Biscuit Manager app are by **Hedge (CodeHedge)**: https://github.com/CodeHedge
- Biscuit Node documentation (Biscuit Wiki): https://codehedge.github.io/Biscuit-Wiki/devices/node.html
- Flash Biscuit Node onto each XIAO ESP32-C5 from Hedge's official **Biscuit Web Flasher**: https://flasher.biscuitshop.us
- No Biscuit firmware is included in this repository.

POSSUM BOX is an independent project. It is **not affiliated with or endorsed by** Hedge (CodeHedge).

## Credits

- **POSSUM BOX** was designed by **SillyGooseHonk**, with help from **Grok Bot**, an AI assistant, on the schematic, PCB layout, fan-controller firmware, panel art files, and documentation.
- **Biscuit Node** firmware and the Biscuit ecosystem: Hedge (CodeHedge), https://github.com/CodeHedge (see above).
- Critter art (skunk, panda, raccoon, possum family) and the POSSUM BOX design: original artwork for this project.
- "POSSUM BOX" panel lettering: **Russo One** by Jovanny Lemonad, SIL Open Font License 1.1 (`licenses/OFL-1.1-RussoOne.txt`). The lettering is converted to outlines.
- **Ardulink** Arduino CH32V003 SWIO programmer by Mark Boldyrev (BlueSyncLine), MIT No Attribution (`licenses/MIT-NoAttribution-Ardulink.txt`).
- **ch32fun** and **minichlink** by CNLohr and contributors, MIT (`licenses/MIT-ch32fun.txt`). `minichlink.exe` in the Windows kit is built from ch32fun.
- **Seeed Studio** for the **XIAO ESP32-C5** modules this carrier is built around. They are listed here as the hardware used; POSSUM BOX is not affiliated with or endorsed by Seeed.
- **LCSC / EasyEDA** footprint data, imported with **easyeda2kicad**, for some of the project-local footprints in `lib/`.
- Built with **KiCad 9**.

## License

Copyright (C) 2026 SillyGooseHonk (POSSUM BOX).

POSSUM BOX uses different licenses for different parts. Both of the project's own licenses are **share-alike** (reciprocal): if you share modified versions, you must share them under the same license.

| What | License | License text |
|---|---|---|
| **Hardware**: the KiCad project and libraries (`*.kicad_pro`, `*.kicad_sch`, `*.kicad_pcb`, `lib/`), fabrication outputs (`fabrication/`, including Gerbers, BOM, CPL and panel files), panel designs, art (`art/`), images and renders (`images/`, `docs/*.png`), and the documentation | **CERN-OHL-S-2.0** (CERN Open Hardware Licence Version 2 - Strongly Reciprocal) | [`LICENSE`](LICENSE) |
| **Software**: the CH32V003 fan-controller firmware (`firmware/fanctl/`) and the scripts (`scripts/`) | **GPL-3.0-or-later** (GNU General Public License version 3 or any later version) | [`LICENSE-GPL-3.0`](LICENSE-GPL-3.0) |
| Ardulink (`firmware/ardulink/`), by Mark Boldyrev | MIT No Attribution (MIT-0) | [`licenses/MIT-NoAttribution-Ardulink.txt`](licenses/MIT-NoAttribution-Ardulink.txt) |
| minichlink / ch32fun, by CNLohr and contributors (`minichlink.exe` in the Windows kit) | MIT | [`licenses/MIT-ch32fun.txt`](licenses/MIT-ch32fun.txt) |
| Russo One font lettering (converted to outlines), by Jovanny Lemonad | SIL Open Font License 1.1 | [`licenses/OFL-1.1-RussoOne.txt`](licenses/OFL-1.1-RussoOne.txt) |

Notes:

- The fan-controller firmware is built against the MIT-licensed ch32fun headers, which are compatible with GPL-3.0-or-later.
- Third-party components keep their own licenses and copyright notices. See [`licenses/`](licenses/).
- SPDX identifiers: source files in `firmware/fanctl/` and `scripts/` carry `SPDX-License-Identifier: GPL-3.0-or-later`.
