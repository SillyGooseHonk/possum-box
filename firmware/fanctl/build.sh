#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 SillyGooseHonk (POSSUM BOX)
# Builds fanctl.elf/.bin/.hex for the CH32V003 without make.
# Needs: riscv64-unknown-elf-gcc (Debian: gcc-riscv64-unknown-elf) and a ch32fun checkout.
set -e
CH32FUN=${CH32FUN:?set CH32FUN to the ch32fun/ch32fun directory of a ch32fun checkout}
P=riscv64-unknown-elf
$P-gcc -E -P -x c -DTARGET_MCU=CH32V003 -DMCU_PACKAGE=1 -DTARGET_MCU_LD=0 $CH32FUN/ch32fun.ld > generated_ch32v003.ld
$P-gcc -o fanctl.elf $CH32FUN/ch32fun.c fanctl.c \
  -g -Os -flto -ffunction-sections -fdata-sections -fmessage-length=0 -msmall-data-limit=8 -fno-tree-loop-distribute-patterns \
  -march=rv32ec -mabi=ilp32e -DCH32V003=1 -static-libgcc -I${NEWLIB:-/usr/lib/picolibc/riscv64-unknown-elf/include} -I$CH32FUN/../extralibs -I$CH32FUN -nostdlib -I. -Wall \
  -T generated_ch32v003.ld -Wl,--gc-sections -Wl,--print-memory-usage -Wl,-Map=fanctl.map -L$CH32FUN/../misc -lgcc
$P-objcopy -O binary fanctl.elf fanctl.bin
$P-objcopy -O ihex fanctl.elf fanctl.hex
$P-size fanctl.elf
