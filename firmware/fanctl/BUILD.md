# fanctl - CH32V003 fan + battery-bar firmware (rev E)

Toolchain used here (Debian): `gcc-riscv64-unknown-elf` + `picolibc-riscv64-unknown-elf` headers, and a checkout
of ch32fun (https://github.com/cnlohr/ch32fun; formerly ch32v003fun).

    git clone --depth 1 https://github.com/cnlohr/ch32fun.git
    CH32FUN=$PWD/ch32fun/ch32fun ./build.sh        # -> fanctl.elf / fanctl.bin / fanctl.hex

Build result here: FLASH 2892 B of 16 KB, RAM 28 B of 2 KB (compiled without warnings).
Instead of build.sh you can drop fanctl.c / funconfig.h / ntc_table.h into `ch32fun/examples/fanctl/` with the
usual 3-line Makefile (`TARGET:=fanctl`, `TARGET_MCU?=CH32V003`, `include ../../ch32fun/ch32fun.mk`) and run `make`.

Flashing: WCH-LinkE (about $5) or any minichlink-supported programmer on J6 (pin1 GND, pin2 SWIO, pin3 +5V).
The board must be switched ON, because the MCU runs from the boost output (+5V).
    minichlink -w fanctl.bin flash -b

Behaviour
- Blank or reset MCU: the gate pull-downs keep both fan PWM lines high, so the fans run at 100 % (fail-safe).
- Boot: both fans run at 100 % for 3 s while the bar LEDs chase. A header with no tach pulses is "not installed",
  so it gets no stall alarm. A fan plugged in later is detected as soon as it produces tach pulses.
- Curve (board NTC RT1, between the XIAO rows):
  - below 30 C the fan is off (28 C hysteresis);
  - 30-50 C ramps from 25 to 80 %;
  - 50-55 C ramps from 80 to 100 %;
  - 55 C and above runs at 100 %.
  - An open or shorted NTC forces 100 %.
- Stall: if an installed fan gives no tach for 3 s while commanded at 30 % or more, every fan goes to 100 % and the bar
  shows the fault pattern (LEDs 1+4 alternate with 2+3).
- Bar: steady on, with no extra PWM dimming (BAR_DIM_DUTY = 32/32). LED current is set by the 2.2k resistors (about 1.1 mA, 50 % of rev D). The constant can be lowered if the green bar looks brighter than the red and orange LEDs.
  - Thresholds: >=3.95 V 4 LEDs, >=3.80 V 3, >=3.65 V 2, >=3.45 V 1, below that LED 1 blinks.
  - While the BQ25895 reports pre-charge or fast-charge (REG0B), the next segment blinks.
  - VBAT comes from the PD4 1M/1M divider, using the internal 1.2 V reference as the VDD reference.
- The BQ25895 is only read, never written, so it stays in host-less default mode.
- IWDG watchdog is about 1 s.
