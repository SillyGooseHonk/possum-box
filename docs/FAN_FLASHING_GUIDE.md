# POSSUM BOX rev E: flashing the fan controller (CH32V003 via J6)

*Updated Dec 12, 2026 (ET). Applies to the rev E carrier board. Nothing here orders or changes any hardware.*

The fan controller is a CH32V003F4P6 (U5). It comes from JLCPCB blank, and a blank chip leaves both fans running at 100 %. This guide covers loading `firmware/fanctl/fanctl.bin` onto it through the 3-pin header **J6**.

**Primary method: the Elegoo UNO R3 as the programmer ("Ardulink").** A clone Arduino Nano also works and is covered briefly as an alternative. The Arduino runs a small firmware that speaks the CH32V003's single-wire debug protocol, and the PC talks to the Arduino over its USB serial port using **minichlink** from the ch32fun project.

**Alternative: the WCH-LinkE** USB programmer, covered in section 8.

![Wiring from an Arduino to J6](fan_flash_wiring_arduino.png)

---

## 1. Before you start

### 1.1 First power-up checklist (do this before flashing)

1. **C9 (100 µF electrolytic, right side of the board near U2):** the black/silver stripe is the **−** side. It must face the **right board edge**. The silk has a **+** next to C9's left pad, so the stripe goes on the opposite side from the +. (Same check as on rev D.)
2. **LED polarity:** the six side-view LEDs on the front tab are D9–D12 (green battery bar, marked 25 / 50 / 75 / 100), D8 (orange CHG) and D7 (red PWR). Look at them before powering up. With a blank chip they will not be driven, but the red **PWR** LED should light as soon as the board is on, because it is wired straight to the +5V rail. If PWR stays dark while the board is switched on, stop and check.
3. **Fans at 100 % before flashing:** plug a fan into J4 (FAN1) and switch the board on. With the chip still blank the fan should run at full speed. That proves the fan, the header wiring and the 5 V supply. After flashing, the fan behaviour changes (see section 7).
4. **J6 fitted?** J6 is a through-hole pin header. If the three pins are not soldered in, it has to be fitted before you can plug anything in.

### 1.2 What you need

- The **Elegoo UNO R3** (ATmega328P, USB-B socket), plus a USB-A to USB-B cable. A clone **Arduino Nano** (ATmega328P, mini-USB) can be used instead; see section 4.5.
- **One 1 kΩ resistor** (brown-black-red). The Ardulink README says the link works without it but advises 1 kΩ in series with SWIO, because the receive logic deliberately creates a brief bus conflict. A user report also says leaving it out caused instability.
- Jumper wires: Arduino D8 → resistor → J6 pin 2, and Arduino GND → J6 pin 1. The UNO R3 and the Nano have **female** headers, and J6 is a male pin header, so **male-female** Dupont wires fit both ends. The resistor can go in a breadboard, or be twisted or soldered in line.
- The POSSUM BOX board, powered from USB-C (5 V) on the front tab, or from the battery.
- `firmware/fanctl/fanctl.bin`, 2912 bytes.
  - SHA-256 `10013b74b3203578111107520cbb18a9089e03860258d0169ef817f5d17fde84`
  - MD5 `b7e16e3dc1e03b3cadf49ba6f566b25b`
- The Ardulink firmware for the Arduino, saved in the project:
  - `firmware/ardulink/ardulink/`: an Arduino IDE sketch folder (open `ardulink.ino`).
  - `firmware/ardulink/ardulink_uno_nano_m328p.hex`: the same firmware prebuilt with avr-gcc, for uploading with avrdude.
- A Linux computer: the Raspberry Pi 5 or the uConsole (both arm64). Windows is covered in section 9.

### 1.3 Fan plug reminder (J4 / J5)

J4 and J5 are 4-pin PC fan headers. Pin 1 is the square pad, the leftmost pin of each header as seen from the top. Your fans' single Dupont pins push straight onto the header pins.

| Pin | Signal | Typical wire |
|---|---|---|
| 1 (square pad) | GND | black |
| 2 | +5V | red |
| 3 | TACH | yellow (leave empty if the fan has no tach wire) |
| 4 | PWM | blue |

Never put the red wire on pin 1.

---

## 2. J6 pinout and where it is

J6 is on the **top side, at the left edge of the board**, about 3.5 mm in from the left edge and a little below the middle. It sits above and to the left of the CH32V003 (U5), and above the fan headers J4/J5. The silk says **SWIO** just above it and **J6** to its right.

Pin order, **from the top down** (top = the end nearest the "SWIO" label and the corner mounting hole):

| J6 pin | Net | Goes to | Pad shape |
|---|---|---|---|
| **1** (top) | GND | board ground | **square pad**; an L-shaped silk corner marks its top-left |
| **2** (middle) | SWIO | CH32V003 pin 18 (PD1), the single-wire debug pin | round |
| **3** (bottom) | +5V | the +5V rail (TPS61236P boost output, about 5.26 V) | round |

This comes from the rev E schematic (J6 value "SWIO prog (1=GND 2=SWIO 3=+5V)") and the exported netlist. The square pad for pin 1 is also visible on the bottom side.

---

## 3. Wiring the Arduino to J6

| Elegoo UNO R3 pin (Nano: same) | Goes to | Note |
|---|---|---|
| **GND** | **J6 pin 1** (top, square pad) | common ground |
| **D8** | 1 kΩ resistor, then **J6 pin 2** (middle, SWIO) | single-wire debug data |
| D9 | not connected | Ardulink uses D9 as a "target power" output; not used here |
| 5V, 3.3V, VIN, all other pins | not connected | |

- **Power the POSSUM BOX from its own supply:** USB-C on the front tab (or the battery), with **SW1 ON**. The red PWR LED shows the +5V rail is up.
- **Power the Arduino from the PC's USB as usual.** The two boards only share GND and the SWIO signal.
- **Leave J6 pin 3 (+5V) unconnected.** It is tied to the whole +5V rail. Do not connect it to the Arduino's 5V, 3.3V or D9 pin.

**Why this is electrically fine:** the CH32V003 runs from the +5V rail at about 5.26 V, and a classic Uno or Nano runs at 5 V. When the chip drives SWIO high, the line reaches about 5.26 V. That is within the ATmega328P's input limit (VCC + 0.5 V = about 5.5 V), and the 1 kΩ series resistor limits any current through the pin's protection diode. The CH32V003 reads anything above about 2.06 V as high at a 5 V supply, so the Arduino's 5 V signal is read correctly. Users have reported flashing 5 V CH32V003 boards with a 5 V Uno and a 1 kΩ resistor.

---

## 4. Load the Ardulink firmware onto the Elegoo UNO R3

The firmware is **Ardulink** by BlueSyncLine: <https://gitlab.com/BlueSyncLine/arduino-ch32v003-swio>. It is plain AVR C, not an Arduino sketch, and ch32fun links to it as the Arduino programmer. It was written for a stock Arduino Uno R3 with an ATmega328P at 16 MHz, which is what the Elegoo UNO R3 is.

The copy in `firmware/ardulink/ardulink/` is the upstream code with two small changes so the Arduino IDE can build it: `main()` is renamed `ardulink_main()`, and `ardulink.ino` calls it from `setup()`. It was compiled on the box with arduino-cli and the Arduino AVR core 1.8.8 for the Uno, the Nano and the Nano (Old Bootloader). The prebuilt hex was built from the unmodified upstream source with avr-gcc.

### 4.1 The Elegoo UNO R3

- The Elegoo UNO R3 has a socketed ATmega328P and a USB chip next to the USB-B socket. That USB chip is normally an **ATmega16U2**, as on a genuine Uno, so it behaves like an Uno.
- On Linux it normally appears as **`/dev/ttyACM0`**. On Windows it appears as a COM port, and Windows usually installs the driver by itself.
- Unos use the standard bootloader, so there is no "Old Bootloader" choice to make. In the Arduino IDE choose **Tools → Board → Arduino Uno**.
- Find the port by plugging the Uno in and running `ls /dev/ttyACM* /dev/ttyUSB*` or `dmesg | tail`.

### 4.2 Option A: Arduino IDE

1. Copy the folder `firmware/ardulink/ardulink` to the computer (the whole folder, all six files).
2. Open `ardulink/ardulink.ino`.
3. Tools → Board → **Arduino Uno**.
4. Tools → Port → the Uno's port (`/dev/ttyACM0` on Linux, COMx on Windows).
5. Click **Upload** and wait for "Done uploading".

### 4.3 Option B: avrdude with the prebuilt hex

avrdude comes with the Arduino IDE, or install it with `sudo apt install avrdude`.

```bash
# Elegoo UNO R3 (115200 baud):
avrdude -c arduino -P /dev/ttyACM0 -p m328p -b 115200 -D -U flash:w:ardulink_uno_nano_m328p.hex:i
```

Change `/dev/ttyACM0` if your Uno came up on a different port. The upstream `flash.sh` uses `-c arduino -p m328p` as well.

### 4.4 The Uno resets when the serial port opens: no 10 µF capacitor needed

The UNO R3 resets its ATmega328P whenever a program opens its serial port. The USB chip pulses its DTR line, and a small capacitor on the board passes that pulse to the RESET pin. That is how the Arduino IDE starts the bootloader for an upload, and the "L" LED blinks when it happens.

**Ardulink and minichlink do not need a 10 µF capacitor from RESET to GND, and you should not fit one.**

- minichlink uses this reset on purpose. When it opens the port it pulses DTR, which resets the Uno ("Arduino DTR reset" in its source). It then waits 3 seconds for the bootloader to time out and the Ardulink firmware to start. The Ardulink README also describes the DTR reset as the way to re-initialise the programmer.
- A 10 µF capacitor from RESET to GND holds RESET up and stops that auto-reset. If it were fitted **before** uploading, the Arduino IDE or avrdude could not start the bootloader automatically, and the upload would fail.
- So if a capacitor were ever used, it could only go on **after** the Ardulink sketch had been uploaded. For this job it is not needed at any point. Leave the Uno unmodified.
- One detail, from reading minichlink's source rather than testing: after the reset, minichlink accepts either the `!` ready character or the `+` reply to its `?` test. So even a board that did not reset would probably still sync if Ardulink were already running and idle. That is not a reason to add the capacitor.

### 4.5 Alternative: a clone Arduino Nano

The clone Nano with mini-USB uses the same pins: **D8** for SWIO (through the 1 kΩ resistor) and **GND**. The same sketch and hex work on it.

- **USB chip:** it is on the back of the board. If it is a **CH340**, Linux shows it as `/dev/ttyUSB0`. On Windows, install the CH340 driver (WCH, CH341SER) if no COM port appears.
- **Board choice:** Tools → Board → **Arduino Nano**, Processor → **ATmega328P**.
- **Old bootloader:** many CH340 Nano clones have the old bootloader. If uploading fails with timeouts or `not in sync`, choose Processor → **ATmega328P (Old Bootloader)** and try again. With avrdude, use `-b 57600` instead of `-b 115200` for the old bootloader.
- **Port in minichlink:** use the Nano's port, for example `-c /dev/ttyUSB0`.
- The reset note in section 4.4 applies to the Nano too: no 10 µF capacitor.

---

## 5. Build minichlink on Linux (Raspberry Pi 5 / uConsole, arm64)

```bash
sudo apt update
sudo apt install -y git build-essential pkg-config libusb-1.0-0-dev libudev-dev

git clone --depth 1 https://github.com/cnlohr/ch32fun.git
cd ch32fun/minichlink
make
sudo cp minichlink /usr/local/bin/
```

Use a current ch32fun. Ardulink setup was broken for a while in 2025 and fixed in August 2025 (ch32fun issue #660 / commit "Fix ardulink inititalization"), and a Linux serial-read fix followed in September 2025 (#702). The build tested here is from December 2026.

**Serial port permission:** the Arduino's serial port belongs to the `dialout` group. If minichlink reports "Permission denied" when opening the port:

```bash
sudo usermod -aG dialout $USER      # then log out and back in
```

---

## 6. Flash with the Arduino

### 6.1 Hook up

1. Load Ardulink onto the Arduino (section 4), then unplug it.
2. With the POSSUM BOX **off**, wire **Arduino GND → J6 pin 1** and **Arduino D8 → 1 kΩ → J6 pin 2**. Leave J6 pin 3 and Arduino D9 unconnected.
3. Plug the Arduino into the PC's USB.
4. Power the POSSUM BOX (USB-C or battery) and switch **SW1 ON**. The red PWR LED should light.
5. Find the Arduino's serial port (section 4.1). Close the Arduino IDE Serial Monitor or anything else using that port.

### 6.2 How minichlink finds the Arduino

- Give the serial port with `-c`, for example `-c /dev/ttyACM0` for the Elegoo UNO R3. With `-c` and no `-C`, minichlink tries the programmers in turn and reports `Found Ardulink Programmer`.
- Or select it explicitly: `-C ardulink -c /dev/ttyACM0`.
- If no `-c` is given, `-C ardulink` uses the environment variable `MINICHLINK_SERIAL`, or else the default `/dev/ttyACM0` on Linux.
- A successful connection prints `Ardulink: synced.` and `Ardulink: target power 1`. The second line only switches Arduino pin D9, which is left unconnected, so it has no effect here.

### 6.3 Check, flash, verify

The examples use the Elegoo UNO R3's port, usually `/dev/ttyACM0`; for a Nano use its port, usually `/dev/ttyUSB0`. Run these from the folder that holds `fanctl.bin`:

```bash
sha256sum fanctl.bin                                              # 10013b74...de84
minichlink -C ardulink -c /dev/ttyACM0 -i                          # chip info
minichlink -C ardulink -c /dev/ttyACM0 -w fanctl.bin flash -b      # write at 0x08000000, then reboot and run
minichlink -C ardulink -c /dev/ttyACM0 -r readback.bin flash 2912  # read the flash back
cmp readback.bin fanctl.bin && echo "VERIFY OK"                   # compare
```

- `-i` should report a CH32V003, 16 kB flash, and whether read protection is enabled or disabled.
- Use the **.bin** file. minichlink cannot flash .hex or .elf files.
- `flash` means address 0x08000000, the start of the CH32V003 code flash. `-b` reboots the chip out of halt so the new firmware runs.
- 2912 is the size of `fanctl.bin`. `cmp` prints nothing and `VERIFY OK` if the readback matches.
- If the firmware does not seem to start, power-cycle the POSSUM BOX (SW1 off, then on).

### 6.4 If the chip is read-protected

A new chip is normally not protected. If minichlink prints `Your part appears to have flash locked (read protected)`:

```bash
minichlink -C ardulink -c /dev/ttyACM0 -p                         # disable read protection (erases the flash)
minichlink -C ardulink -c /dev/ttyACM0 -w fanctl.bin flash -b
```

**Known limitation:** ch32fun issue #915 (June 2026, still open) reports that Ardulink detected a CH32V003 but could not unlock or erase protected flash (`Flash is not unlocked`, `WRPTRERR`). If that happens, the fallback is a WCH-LinkE (section 8).

### 6.5 Other Ardulink limitations

- **Speed:** Ardulink talks to the PC at 115200 baud and bit-bangs SWIO, so it is slower than a WCH-LinkE. `fanctl.bin` is only 2912 bytes, so this should not matter.
- **Timing:** the firmware's SWIO timing is written for a 16 MHz ATmega328P. Use a 5 V, 16 MHz Uno or Nano, not a 3.3 V / 8 MHz version.
- **Hangs:** minichlink's serial reads have no timeout. If the Arduino does not answer, the command can sit there; press Ctrl+C.
- **Avoid `-u`** ("clear all code flash by power off"). It works by switching target power, which on Ardulink is pin D9, and D9 is not connected here.

---

## 7. What to expect after flashing

From `firmware/fanctl/fanctl.c`:

- **Blank chip (before flashing):** the 100 kΩ pull-downs hold the fan MOSFET gates low, so both fans run at **100 %**. The battery-bar LEDs are off.
- **At power-up after flashing:** both fans run at **100 % for 3 seconds** while the four green bar LEDs chase. During those 3 seconds the firmware checks the tach signals to see which fan headers have a fan.
- **After that, speed follows the board temperature** from the NTC sensor RT1 (between the XIAO rows):

| Board temperature (RT1) | Fan speed |
|---|---|
| below 30 °C (stays off until 30 °C; turns off again below 28 °C) | **off** |
| 30–50 °C | ramps from 25 % to 80 % |
| 50–55 °C | ramps from 80 % to 100 % |
| 55 °C and above | 100 % |
| NTC open or shorted | 100 %, and the bar shows the fault pattern |

- **PWM frequency:** 25 kHz (the Intel 4-wire fan spec), from TIM1 at 48 MHz.
- **No control from the XIAOs.** The CH32V003 has no connection to the XIAO modules. Speed depends only on board temperature and faults. The LEDs are outputs: the green bar shows battery level.
- **Tach:** the tach inputs are PC6 (FAN1) and PC7 (FAN2), counted over 1-second windows (rpm = pulses × 30, assuming 2 pulses per revolution). If a fan that was detected gives no tach pulses for 3 seconds while it is commanded at 30 % or more, all fans go to 100 % and the bar shows the fault pattern (LEDs 1+4 alternating with 2+3).
- **Fans without a tach wire:** a header that gives no tach pulses during the start-up check is treated as "not installed", so it does **not** trigger the stall alarm. Speed control still works.
- **Battery bar:** shows the battery voltage (≥ 3.95 V = 4 LEDs, ≥ 3.80 V = 3, ≥ 3.65 V = 2, ≥ 3.45 V = 1, below that LED 1 blinks). While charging, the next segment blinks.
- **Watchdog:** about 1 s.

**Simplest pass/fail check:** at normal room temperature (below 28–30 °C), a fan that ran at full speed before flashing should **stop a few seconds after power-up**, once the 3-second start-up spin ends. The bar LEDs should chase during those 3 seconds and then show the battery level. If the fan keeps running at full speed, the firmware is not running (see troubleshooting).

---

## 8. Alternative: WCH-LinkE

If a WCH-LinkE is available later, it also works with minichlink. Make sure it is the **E** version; the plain "WCH-Link" does not support the CH32V003.

![Wiring from the WCH-LinkE to J6](fan_flash_wiring.png)

| WCH-LinkE pin (back side label) | J6 pin | Note |
|---|---|---|
| **SWDIO/TMS** | **2** (middle, SWIO) | data |
| **GND** | **1** (top, square pad) | ground |
| 3V3 | not connected | J6 pin 3 is the +5V rail (about 5.26 V); do not connect |
| 5V | not connected | do not connect |

- Power the POSSUM BOX from its own USB-C (or battery), SW1 ON.
- The LinkE must be in **RISC-V mode**: the blue LED is **off** when idle. If the blue LED stays on when idle it is in ARM mode. To switch, unplug it, hold the **ModeS** button, plug it back in, and release. `lsusb` shows `1a86:8010` in RISC-V mode and `1a86:8012` in ARM mode.
- Linux access: `sudo make install_udev_rules` in `ch32fun/minichlink`, and be in the `plugdev`/`dialout` groups.

```bash
minichlink -i
minichlink -w fanctl.bin flash -b
minichlink -r readback.bin flash 2912
cmp readback.bin fanctl.bin && echo "VERIFY OK"
minichlink -p                 # only if read-protected
```

The Rust tool **wlink** also supports the LinkE: `wlink status`, `wlink flash --chip CH32V003 -e fanctl.bin`, `wlink dump 0x08000000 2912 -o readback.bin`, `wlink unprotect`. Install it with rustup's `cargo install wlink` (Debian's own Rust 1.85 is too old for wlink 0.1.3). wlink does not support Ardulink.

---

## 9. Windows

**Arduino (Ardulink):** minichlink supports Ardulink on Windows; its Windows build includes the Ardulink code, and a ch32fun developer reported testing Ardulink uploads on Windows 10.

1. Load Ardulink onto the Elegoo UNO R3 with the Arduino IDE (section 4.2). A CH340 Nano needs the CH340 driver on Windows.
2. Find the Arduino's COM port in Device Manager → Ports (COM & LPT).
3. Use the ready-to-run kit `tools/windows_fan_flash_kit.zip`. Unzip it; it contains a folder `windows_fan_flash_kit` with:
   - `flash_fan.bat`: checks the chip (`-i`), writes `fanctl.bin` (`-w fanctl.bin flash -b`), reads back 2912 bytes and compares with `fc /b`, then prints **PASS** or **FAIL** and waits for a key. Run it again for each board.
   - `unlock_fan.bat`: only if the flash is read-protected (`-p`). Unlocking erases the flash. minichlink asks you to press Enter before it unlocks.
   - `minichlink.exe`: Windows x64 minichlink from ch32fun 13d0217, built with Ardulink support and statically linked, so no extra DLLs are needed.
   - `fanctl.bin`, `README.txt`, `SHA256SUMS.txt`.
4. Wire the board as above, power it from its own USB-C with SW1 ON, and double-click `flash_fan.bat`. It uses **COM5** by default. For another port, open Command Prompt in the kit folder and run `flash_fan.bat COM7`.
5. After PASS, power-cycle the POSSUM BOX. At room temperature a fan that ran at 100 % should stop a few seconds after power-up.

The same steps by hand, from the kit folder in Command Prompt:

```text
minichlink.exe -C ardulink -c COM5 -i
minichlink.exe -C ardulink -c COM5 -w fanctl.bin flash -b
minichlink.exe -C ardulink -c COM5 -r readback.bin flash 2912
fc /b readback.bin fanctl.bin
```

Give the port as `COM5` or `COM12`; minichlink adds the `\\.\` prefix itself, which Windows needs for COM10 and above (see `serial_dev.c`). The Ardulink programmer uses the Uno's normal serial COM port, so no libusb driver or Zadig is needed. If SmartScreen says "Windows protected your PC" for the unsigned `minichlink.exe`, click **More info**, then **Run anyway**.

**WCH-LinkE:** use WCH-LinkUtility from WCH, choose chip CH32V003, open `fanctl.bin`, and download.

---

## 10. Troubleshooting (Arduino / Ardulink)

| Symptom | What to try |
|---|---|
| Upload to the Arduino fails, `not in sync` | Elegoo UNO R3: check Board = Arduino Uno and the port. Nano clone: try **ATmega328P (Old Bootloader)**. Check the port and that the Serial Monitor is closed. Try another USB cable (some are charge-only). |
| No serial port appears | Check the USB cable is a data cable. CH340 Nano on Windows: install the CH340 driver. Linux: `dmesg | tail` after plugging in. |
| `Permission denied` opening the port | Add your user to `dialout`, log out and in. Or run with `sudo`. |
| `Could not initialize ardulink programmer` / `open: No such file` | Wrong port name. Check `ls /dev/ttyACM* /dev/ttyUSB*`. Give it with `-c`. |
| `Ardulink: not the sync character` | The Arduino is not running Ardulink, or something else uses the port. Re-upload Ardulink. Close the Serial Monitor. |
| Command hangs with no output | The Arduino did not answer. Press Ctrl+C, unplug and replug the Arduino, try again. |
| `Ardulink: synced.` but `Could not setup interface` / chip not detected | POSSUM BOX not powered: SW1 ON, PWR LED lit? D8 and GND swapped or on the wrong J6 pins? Pin 1 is the **top**, square pad. Check the 1 kΩ resistor and jumper contacts. Make sure minichlink is a current build. |
| Verify fails (`cmp` reports a difference) | Flash again and verify again. Check the file's SHA-256. |
| Read-protected and `-p` fails | Known Ardulink issue (#915). Use a WCH-LinkE. |
| Fan still at 100 % after flashing, no LED chase at power-up | Firmware not running: verify the flash, then power-cycle. Check that you flashed `fanctl.bin`. |
| Fan stops, but the fault pattern shows (LEDs 1+4 alternating with 2+3) | A fan with a tach wire has stalled, or the NTC is reading open or short. |

When you are done, switch the POSSUM BOX off, unplug the Arduino, and remove the jumper wires.

---

## 11. Quick reference (Arduino)

```text
Arduino firmware:  firmware/ardulink/ardulink (IDE sketch) or ardulink_uno_nano_m328p.hex (avrdude)
Wiring:   Arduino GND -> J6 pin 1 (top, square pad, GND)
          Arduino D8  -> 1 kOhm -> J6 pin 2 (middle, SWIO)
          Arduino D9, J6 pin 3 (+5V) -> not connected
Power:    POSSUM BOX: USB-C (or battery), SW1 ON, red PWR LED lit
          Arduino: PC USB as usual
Board:    Elegoo UNO R3 (primary), usually /dev/ttyACM0; clone Nano usually /dev/ttyUSB0; Windows COMx
Reset:    no 10 uF RESET-to-GND capacitor; minichlink resets the Uno itself

minichlink -C ardulink -c /dev/ttyACM0 -i
minichlink -C ardulink -c /dev/ttyACM0 -w fanctl.bin flash -b
minichlink -C ardulink -c /dev/ttyACM0 -r readback.bin flash 2912
cmp readback.bin fanctl.bin && echo "VERIFY OK"
minichlink -C ardulink -c /dev/ttyACM0 -p        # only if read-protected
```
