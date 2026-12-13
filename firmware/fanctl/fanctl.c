/* SPDX-License-Identifier: GPL-3.0-or-later */
/* Copyright (C) 2026 SillyGooseHonk (POSSUM BOX) */
/*
 * XIAO C5 wardriver carrier rev E - fan / battery-bar controller (CH32V003F4P6, ch32fun)
 *
 * Pin map (matches the rev E schematic):
 *   PD2  TIM1_CH1  FAN1 MOSFET gate (Q1)     PA1  TIM1_CH2  FAN2 MOSFET gate (Q2)
 *   PC6  FAN1 tach (10k pull-up, 1k series)   PC7  FAN2 tach
 *   PD3  A4  board NTC RT1 (10k NTC low side, 10k pull-up to VDD)
 *   PD4  A7  VBAT / 2 (1M/1M + 100 nF)
 *   PC1  SDA, PC2 SCL  -> BQ25895 (addr 0x6A), 4.7k pull-ups
 *   PC0, PC3, PD0, PC5  battery bar LEDs 25/50/75/100 % (active high; LED3 moved PC4->PD0 for routing)
 *   PD1  SWIO (programming header J6)
 *
 * Fan drive is INVERTED: the MOSFET pulls the fan PWM line low. Gate low (or a blank / reset MCU,
 * 100k gate pull-down) = fan PWM line pulled up = 100 % speed. So the timer duty = 100 - fan duty.
 *
 * Either fan header may be empty: at boot both channels run at 100 % for 3 s and a header that
 * gives no tach pulses is marked "not installed" (no stall alarm). A fan plugged in later is picked
 * up as soon as it produces tach pulses.
 */
#include "ch32fun.h"
#include <stdint.h>
#include "ntc_table.h"

#define PWM_TOP        1919u            /* 48 MHz / 1920 = 25 kHz (Intel 4-wire spec) */
#define T_ON_C         30               /* fan curve: < 30 C off (28 C hysteresis) */
#define T_RAMP_HI_C    50               /* 30..50 C : 25 % .. 80 % */
#define T_FULL_C       55               /* >= 55 C : 100 % */
#define STALL_MIN_DUTY 30               /* only check for a stall when commanded >= 30 % */
#define BQ_ADDR        0x6A
#define BAR_FULL_DUTY  32              /* soft-PWM steps of 32 (32 = steady on) */
#define BAR_DIM_DUTY   32              /* no extra dimming: LED current is set by the 2.2k resistors (~1.1 mA). Lower (e.g. 8) only if the green bar looks brighter than the red/orange LEDs */

/* ---------------------------------------------------------------- timebase (TIM2 @ 4 kHz) */
static volatile uint32_t g_ticks;       /* 0.25 ms */
static volatile uint8_t  g_led_mask, g_led_level = 32;   /* level 0..32 (soft PWM) */
static volatile uint16_t g_tach_cnt[2];
static volatile uint32_t g_tach_last[2];

static inline uint32_t millis(void) { return g_ticks >> 2; }

void TIM2_IRQHandler(void) __attribute__((interrupt));
void TIM2_IRQHandler(void)
{
	static uint8_t phase;
	TIM2->INTFR = ~TIM_UIF;
	g_ticks++;
	phase = (phase + 1) & 31;
	uint8_t on = (phase < g_led_level) ? g_led_mask : 0;
	/* PC0, PC3, PD0, PC5 */
	uint32_t set = ((on & 1) ? 1u << 0 : 0) | ((on & 2) ? 1u << 3 : 0) | ((on & 8) ? 1u << 5 : 0);
	uint32_t clr = (~set) & ((1u << 0) | (1u << 3) | (1u << 5));
	GPIOC->BSHR = set | (clr << 16);
	GPIOD->BSHR = (on & 4) ? 1u : (1u << 16);
}

void EXTI7_0_IRQHandler(void) __attribute__((interrupt));
void EXTI7_0_IRQHandler(void)
{
	uint32_t f = EXTI->INTFR;
	for (int i = 0; i < 2; i++) {
		uint32_t bit = 1u << (6 + i);
		if (f & bit) {
			/* reject edges closer than 1 ms (>= 15000 rpm equivalent) - tach noise */
			if (g_ticks - g_tach_last[i] >= 4) { g_tach_cnt[i]++; g_tach_last[i] = g_ticks; }
			EXTI->INTFR = bit;
		}
	}
}

static void timebase_init(void)
{
	RCC->APB1PCENR |= RCC_APB1Periph_TIM2;
	TIM2->PSC = 47;                      /* 1 MHz */
	TIM2->ATRLR = 249;                   /* 4 kHz */
	TIM2->DMAINTENR |= TIM_UIE;
	TIM2->CTLR1 |= TIM_CEN;
	NVIC_EnableIRQ(TIM2_IRQn);
}

/* ---------------------------------------------------------------- fan PWM (TIM1 CH1 PD2, CH2 PA1) */
static void pwm_init(void)
{
	RCC->APB2PCENR |= RCC_APB2Periph_TIM1 | RCC_APB2Periph_GPIOA | RCC_APB2Periph_GPIOD | RCC_APB2Periph_AFIO;
	/* start with gates low (fans 100 %) */
	GPIOD->CFGLR = (GPIOD->CFGLR & ~(0xfu << (4 * 2))) | ((GPIO_Speed_10MHz | GPIO_CNF_OUT_PP_AF) << (4 * 2));
	GPIOA->CFGLR = (GPIOA->CFGLR & ~(0xfu << (4 * 1))) | ((GPIO_Speed_10MHz | GPIO_CNF_OUT_PP_AF) << (4 * 1));
	RCC->APB2PRSTR |= RCC_APB2Periph_TIM1;
	RCC->APB2PRSTR &= ~RCC_APB2Periph_TIM1;
	TIM1->PSC = 0;
	TIM1->ATRLR = PWM_TOP;
	TIM1->CHCTLR1 = TIM_OC1M_2 | TIM_OC1M_1 | TIM_OC1PE | TIM_OC2M_2 | TIM_OC2M_1 | TIM_OC2PE;   /* PWM1 */
	TIM1->CH1CVR = 0;
	TIM1->CH2CVR = 0;
	TIM1->CCER = TIM_CC1E | TIM_CC2E;
	TIM1->BDTR |= TIM_MOE;
	TIM1->SWEVGR |= TIM_UG;
	TIM1->CTLR1 |= TIM_ARPE | TIM_CEN;
}

/* fan duty 0..100 % as seen by the fan */
static void fan_set(int ch, int duty)
{
	if (duty < 0) duty = 0;
	if (duty > 100) duty = 100;
	uint32_t gate = ((uint32_t)(100 - duty) * (PWM_TOP + 1)) / 100;
	if (ch == 0) TIM1->CH1CVR = gate; else TIM1->CH2CVR = gate;
}

/* ---------------------------------------------------------------- tach inputs PC6 / PC7 */
static void tach_init(void)
{
	RCC->APB2PCENR |= RCC_APB2Periph_GPIOC | RCC_APB2Periph_AFIO;
	GPIOC->CFGLR = (GPIOC->CFGLR & ~((0xfu << (4 * 6)) | (0xfu << (4 * 7)))) |
	               (GPIO_CNF_IN_FLOATING << (4 * 6)) | (GPIO_CNF_IN_FLOATING << (4 * 7));
	AFIO->EXTICR = (AFIO->EXTICR & ~((3u << (2 * 6)) | (3u << (2 * 7)))) | (2u << (2 * 6)) | (2u << (2 * 7)); /* port C */
	EXTI->FTENR |= (1u << 6) | (1u << 7);
	EXTI->INTENR |= (1u << 6) | (1u << 7);
	NVIC_EnableIRQ(EXTI7_0_IRQn);
}

static uint16_t tach_take(int ch)
{
	__disable_irq();
	uint16_t n = g_tach_cnt[ch];
	g_tach_cnt[ch] = 0;
	__enable_irq();
	return n;
}

/* ---------------------------------------------------------------- LEDs PC0 PC3 PD0 PC5 */
static void led_init(void)
{
	RCC->APB2PCENR |= RCC_APB2Periph_GPIOC | RCC_APB2Periph_GPIOD;
	GPIOD->CFGLR = (GPIOD->CFGLR & ~0xfu) | (GPIO_Speed_10MHz | GPIO_CNF_OUT_PP);
	uint32_t c = GPIOC->CFGLR;
	for (int p = 0; p <= 5; p++) {
		if (p == 1 || p == 2 || p == 4) continue;
		c = (c & ~(0xfu << (4 * p))) | ((GPIO_Speed_10MHz | GPIO_CNF_OUT_PP) << (4 * p));
	}
	GPIOC->CFGLR = c;
}

/* ---------------------------------------------------------------- ADC (A4 NTC, A7 VBAT, A8 Vrefint) */
static void adc_pins_init(void)
{
	RCC->APB2PCENR |= RCC_APB2Periph_GPIOD;
	GPIOD->CFGLR &= ~((0xfu << (4 * 3)) | (0xfu << (4 * 4)));   /* analog input = 0000 */
	funAnalogInit();
}

static uint16_t adc_avg(int ch)
{
	uint32_t s = 0;
	for (int i = 0; i < 16; i++) s += funAnalogRead(ch);
	return (uint16_t)(s >> 4);
}

/* returns temperature in 0.1 C, or -32768 when the NTC reads open / shorted */
static int16_t ntc_temp_dC(uint16_t adc)
{
	if (adc > 1000 || adc < 30) return -32768;
	if (adc >= ntc_tab_adc[0]) return ntc_tab_t[0] * 10;
	for (unsigned i = 1; i < sizeof(ntc_tab_adc) / sizeof(ntc_tab_adc[0]); i++) {
		if (adc >= ntc_tab_adc[i]) {
			int32_t a0 = ntc_tab_adc[i - 1], a1 = ntc_tab_adc[i];
			int32_t t0 = ntc_tab_t[i - 1] * 10, t1 = ntc_tab_t[i] * 10;
			return (int16_t)(t0 + (t1 - t0) * (a0 - (int32_t)adc) / (a0 - a1));
		}
	}
	return 1000;
}

/* VBAT in mV using the internal 1.2 V reference to measure VDD (boost output ~5.26 V) */
static uint16_t vbat_mV(void)
{
	uint16_t vref = adc_avg(ANALOG_8);
	uint16_t a = adc_avg(ANALOG_7);
	if (vref < 100) return 0;
	uint32_t vdd = (1200u * 1023u) / vref;                  /* mV */
	return (uint16_t)((uint32_t)a * vdd * 2u / 1023u);      /* x2 for the 1M/1M divider */
}

/* ---------------------------------------------------------------- bit-banged I2C (PC1 SDA, PC2 SCL) */
#define SDA_H() (GPIOC->BSHR = 1u << 1)
#define SDA_L() (GPIOC->BSHR = 1u << (16 + 1))
#define SCL_H() (GPIOC->BSHR = 1u << 2)
#define SCL_L() (GPIOC->BSHR = 1u << (16 + 2))
#define SDA_R() ((GPIOC->INDR >> 1) & 1)
static void i2c_dly(void) { for (volatile int i = 0; i < 40; i++) ; }   /* ~100 kHz */
static void i2c_init(void)
{
	GPIOC->CFGLR = (GPIOC->CFGLR & ~((0xfu << 4) | (0xfu << 8))) |
	               ((GPIO_Speed_10MHz | GPIO_CNF_OUT_OD) << 4) | ((GPIO_Speed_10MHz | GPIO_CNF_OUT_OD) << 8);
	SDA_H(); SCL_H();
}
static void i2c_start(void) { SDA_H(); SCL_H(); i2c_dly(); SDA_L(); i2c_dly(); SCL_L(); }
static void i2c_stop(void)  { SDA_L(); i2c_dly(); SCL_H(); i2c_dly(); SDA_H(); i2c_dly(); }
static int i2c_wr(uint8_t b)
{
	for (int i = 0; i < 8; i++) { if (b & 0x80) SDA_H(); else SDA_L(); b <<= 1; i2c_dly(); SCL_H(); i2c_dly(); SCL_L(); }
	SDA_H(); i2c_dly(); SCL_H(); i2c_dly(); int nak = SDA_R(); SCL_L();
	return nak;
}
static uint8_t i2c_rd(int ack)
{
	uint8_t b = 0; SDA_H();
	for (int i = 0; i < 8; i++) { i2c_dly(); SCL_H(); i2c_dly(); b = (b << 1) | SDA_R(); SCL_L(); }
	if (ack) SDA_L(); else SDA_H();
	i2c_dly(); SCL_H(); i2c_dly(); SCL_L(); SDA_H();
	return b;
}
/* read-only use: no register writes, so the BQ25895 stays in host-less default mode */
static int bq_read(uint8_t reg, uint8_t *v)
{
	i2c_start();
	if (i2c_wr(BQ_ADDR << 1)) { i2c_stop(); return -1; }
	if (i2c_wr(reg)) { i2c_stop(); return -1; }
	i2c_start();
	if (i2c_wr((BQ_ADDR << 1) | 1)) { i2c_stop(); return -1; }
	*v = i2c_rd(0);
	i2c_stop();
	return 0;
}

/* ---------------------------------------------------------------- watchdog */
static void iwdg_init(void)
{
	IWDG->CTLR = 0x5555; IWDG->PSCR = IWDG_Prescaler_32;     /* LSI 128 kHz / 32 = 4 kHz */
	IWDG->CTLR = 0x5555; IWDG->RLDR = 4000;                  /* ~1 s */
	IWDG->CTLR = 0xCCCC;
}
static inline void iwdg_feed(void) { IWDG->CTLR = 0xAAAA; }

/* ---------------------------------------------------------------- control */
static int curve(int16_t t_dC, int was_on)
{
	int on_thr = (was_on ? (T_ON_C - 2) : T_ON_C) * 10;
	if (t_dC < on_thr) return 0;
	if (t_dC >= T_FULL_C * 10) return 100;
	if (t_dC >= T_RAMP_HI_C * 10) return 80 + (t_dC - T_RAMP_HI_C * 10) * 20 / ((T_FULL_C - T_RAMP_HI_C) * 10);
	if (t_dC < T_ON_C * 10) return 25;
	return 25 + (t_dC - T_ON_C * 10) * 55 / ((T_RAMP_HI_C - T_ON_C) * 10);
}

static uint8_t bar_from_mV(uint16_t mv)
{
	if (mv >= 3950) return 0x0f;
	if (mv >= 3800) return 0x07;
	if (mv >= 3650) return 0x03;
	if (mv >= 3450) return 0x01;
	return 0x00;          /* < 3.45 V: LED1 blinks (handled below) */
}

int main(void)
{
	SystemInit();
	funGpioInitAll();
	pwm_init();          /* gates low -> both fans 100 % */
	led_init();
	tach_init();
	adc_pins_init();
	i2c_init();
	timebase_init();
	iwdg_init();

	struct { uint8_t present, stalled, stall_s; int duty; uint16_t rpm; } fan[2] = {{0}};

	/* ---- 3 s spin-up probe at 100 %: decides which headers are populated ---- */
	fan_set(0, 100); fan_set(1, 100);
	tach_take(0); tach_take(1);
	g_led_level = 32;
	for (int i = 0; i < 30; i++) {           /* LED chase while probing */
		g_led_mask = 1u << ((i / 2) & 3);
		uint32_t t0 = millis(); while (millis() - t0 < 100) ; iwdg_feed();
	}
	for (int ch = 0; ch < 2; ch++) fan[ch].present = (tach_take(ch) >= 6);   /* >= 60 rpm */

	uint32_t t_start = millis(), t_last = millis();
	int was_on = 1;
	uint8_t chg = 0, bq_ok = 0, blink = 0;
	int16_t t_dC = 0;

	while (1) {
		iwdg_feed();
		if (millis() - t_last < 1000) continue;
		t_last += 1000;
		blink ^= 1;

		/* ---- sensors ---- */
		t_dC = ntc_temp_dC(adc_avg(ANALOG_4));
		uint16_t mv = vbat_mV();
		uint8_t r0b;
		bq_ok = (bq_read(0x0B, &r0b) == 0);
		chg = bq_ok ? ((r0b >> 3) & 3) : 0;      /* 0 none, 1 pre, 2 fast, 3 done */

		/* ---- fan target ---- */
		int fault = 0;
		int target;
		if (t_dC == -32768) { target = 100; fault = 1; }            /* NTC open/short: fail safe */
		else { target = curve(t_dC, was_on); was_on = target > 0; }

		for (int ch = 0; ch < 2; ch++) {
			uint16_t p = tach_take(ch);
			fan[ch].rpm = p * 30u;                                  /* 2 pulses / rev, 1 s window */
			if (!fan[ch].present && p >= 4) fan[ch].present = 1;    /* fan plugged in later */
			if (fan[ch].present && fan[ch].duty >= STALL_MIN_DUTY && p == 0) {
				if (fan[ch].stall_s < 255) fan[ch].stall_s++;
			} else if (p > 0) { fan[ch].stall_s = 0; fan[ch].stalled = 0; }
			if (fan[ch].stall_s >= 3) fan[ch].stalled = 1;
		}
		int any_stall = fan[0].stalled || fan[1].stalled;
		for (int ch = 0; ch < 2; ch++) {
			int d = target;
			if (any_stall) d = 100;                                 /* remaining fan to full */
			if (fault) d = 100;
			fan[ch].duty = d;
			fan_set(ch, d);
		}

		/* ---- battery bar: full brightness for 10 s after power-up, then always-on dim ---- */
		g_led_level = (millis() - t_start < 10000) ? BAR_FULL_DUTY : BAR_DIM_DUTY;
		uint8_t m = bar_from_mV(mv);
		if (m == 0) m = blink ? 0x01 : 0x00;                     /* low battery */
		if (chg == 1 || chg == 2) {                                /* charging: next segment blinks */
			uint8_t nxt = (uint8_t)((m << 1) | 1) & 0x0f;
			m = blink ? nxt : m;
		}
		if (any_stall || fault) { m = blink ? 0x09 : 0x06; g_led_level = 32; }   /* fault pattern */
		g_led_mask = m;
	}
}
