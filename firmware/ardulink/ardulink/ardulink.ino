// Ardulink: Arduino Uno/Nano programmer firmware for the CH32V003.
// Source: https://gitlab.com/BlueSyncLine/arduino-ch32v003-swio (main() renamed to ardulink_main()).
// SWIO = Arduino pin 8 (via 1k resistor). Pin 9 is the unused target-power output: leave it unconnected.

extern "C" int ardulink_main();

void setup() {
  ardulink_main();   // never returns
}

void loop() {
}
