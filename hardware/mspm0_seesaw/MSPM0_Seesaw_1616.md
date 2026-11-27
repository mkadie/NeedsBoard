# MSPM0G3507 Seesaw-Compatible Board — Hardware Description

> **Project:** AAC Open Source Sip-and-Puff Device
> **Board Rev:** 4.0
> **Date:** 2026-04-17
> **Purpose:** Drop-in replacement for the Adafruit ATtiny1616 Seesaw breakout board using a TI MSPM0G3507 ARM Cortex-M0+ MCU. Plugs into the same 2x 1x10 seesaw header footprint. Full seesaw ADC/PWM/GPIO compatibility verified.

---

## MCU: MSPM0G3507SPTR

- **Ref Designator:** U2
- **Part Number:** MSPM0G3507SPTR (48-pin PT LQFP, 7x7mm, 0.5mm pitch)
- **Core:** ARM Cortex-M0+, 80 MHz
- **Flash:** 128 KB
- **SRAM:** 32 KB
- **ADC:** Dual 12-bit ADC (ADC0 + ADC1), up to 4 Msps combined
- **DAC:** 12-bit DAC
- **Timers:** TIMG0, TIMG4, TIMG6, TIMG7, TIMG8, TIMA0, TIMA1 (PWM capable)
- **Comms:** UART x4, I2C x2, SPI x2, CAN-FD
- **Supply:** 3.3V single rail (external AP2112K-3.3 LDO on host board)
- **Programming:** SWD via TC2030 Tag-Connect (J1)
- **Datasheet:** TI SLASEX4

### 48-Pin PT LQFP Physical Pinout

```
Pin  Port    Net/Function         Pin  Port    Net/Function
---  ------  -------------------  ---  ------  -------------------
 1   PA0     (unassigned)         25   PB15    (unassigned)
 2   PA1     (unassigned)         26   PB16    (unassigned)
 3   PA28    (unassigned)         27   PA12    (unassigned)
 4   RST_N   Reset (active-low)   28   PA13    SS_13 (GPIO)
 5   PA31    (unassigned)         29   PA14    SS_14 (ADC0_12)
 6   VDD     3.3V power           30   PA15    SS_15 (ADC1_0)
 7   VSS     Ground               31   PA16    SS_16 (ADC1_1, PWM)
 8   PA2     (unassigned)         32   PA17    SS_5  (ADC1_2)
 9   PA3     (unassigned)         33   PA18    SS_11 (ADC1_3, PWM)
10   PA4     (unassigned)         34   PA19    SWDIO
11   PA5     (unassigned)         35   PA20    SWCLK
12   PA6     (unassigned)         36   PB17    (unassigned)
13   PA7     (unassigned)         37   PB18    (unassigned)
14   PB2     SDA (I2C1)           38   PB19    (unassigned)
15   PB3     SCL (I2C1)           39   PA21    SWO (ADC1_7 avail)
16   PA8     TDX (UART0_TX)       40   PA22    SS_4  (ADC0_7)
17   PA9     RDX (UART0_RX)       41   PB20    (unassigned)
18   PA10    LED_PIN              42   PB24    (unassigned)
19   PA11    SS_12 (GPIO)         43   PA23    (unassigned, VREF+)
20   PB6     (unassigned)         44   PA24    SS_3  (ADC0_3)
21   PB7     (unassigned)         45   PA25    SS_2  (ADC0_2)
22   PB8     (unassigned)         46   PA26    SS_1  (ADC0_1, PWM)
23   PB9     (unassigned)         47   PA27    SS_0  (ADC0_0, PWM)
24   PB14    (unassigned)         48   VCORE   Internal 1.1V reg out
                                  49   VSS_PAD Thermal pad (GND)
```

### Available PB Pins on 48-Pin PT Package

PB2, PB3, PB6, PB7, PB8, PB9, PB14, PB15, PB16, PB17, PB18, PB19, PB20, PB24

**NOT bonded out:** PB0, PB1, PB4, PB5, PB10, PB11, PB12, PB13

---

## Seesaw Pin Mapping

This board remaps seesaw GPIO pins to ADC/PWM-capable MCU pins to maintain full Adafruit ATtinyx16 seesaw compatibility. Seesaw capabilities verified against [Adafruit ATtinyx16 Breakout Pinouts](https://learn.adafruit.com/adafruit-attiny817-seesaw/attinyx16-breakout-pinouts).

### Seesaw Left Header — JP2 (1x10, 2.54mm)

| Header Pin | Seesaw Pin | MCU Pin       | Phys Pin | ADC Channel | PWM Timer   | Function     |
|------------|------------|---------------|----------|-------------|-------------|--------------|
| JP2:1      | 0          | PA27          | 47       | ADC0_0      | TIMG8_C1    | ADC + PWM    |
| JP2:2      | 1          | PA26          | 46       | ADC0_1      | TIMG8_C0    | ADC + PWM    |
| JP2:3      | 2          | PA25          | 45       | ADC0_2      | -           | ADC          |
| JP2:4      | 3          | PA24          | 44       | ADC0_3      | -           | ADC          |
| JP2:5      | 4          | PA22          | 40       | ADC0_7      | -           | ADC          |
| JP2:6      | 5          | PA17          | 32       | ADC1_2      | -           | ADC          |
| JP2:7      | RDX        | PA9           | 17       | -           | -           | UART0_RX     |
| JP2:8      | TDX        | PA8           | 16       | -           | -           | UART0_TX     |
| JP2:9      | SDA        | PB2           | 14       | -           | -           | I2C1_SDA     |
| JP2:10     | SCL        | PB3           | 15       | -           | -           | I2C1_SCL     |

### Seesaw Right Header — JP4 (1x10, 2.54mm)

| Header Pin | Seesaw Pin | MCU Pin       | Phys Pin | ADC Channel | PWM Timer   | Function     |
|------------|------------|---------------|----------|-------------|-------------|--------------|
| JP4:1      | VIN        | VCC_3V3       | -        | -           | -           | 3.3V power   |
| JP4:2      | 3.3V       | VCC_3V3       | -        | -           | -           | 3.3V power   |
| JP4:3      | GND        | GND           | -        | -           | -           | Ground       |
| JP4:4      | 16         | PA16          | 31       | ADC1_1      | TIMG0_C1    | ADC + PWM    |
| JP4:5      | 15         | PA15          | 30       | ADC1_0      | -           | ADC          |
| JP4:6      | 14         | PA14          | 29       | ADC0_12     | -           | ADC          |
| JP4:7      | UPDI       | NC            | -        | -           | -           | Not connected|
| JP4:8      | 13         | PA13          | 28       | -           | -           | GPIO only    |
| JP4:9      | 12         | PA11          | 19       | -           | -           | GPIO only    |
| JP4:10     | 11         | PA18          | 33       | ADC1_3      | TIMA1_CCP1  | ADC + PWM    |

### ADC Summary (9/9 seesaw ADC pins covered)

| Seesaw Pin | MCU Pin | ADC Instance | Channel |
|------------|---------|--------------|---------|
| 0          | PA27    | ADC0         | A0_0    |
| 1          | PA26    | ADC0         | A0_1    |
| 2          | PA25    | ADC0         | A0_2    |
| 3          | PA24    | ADC0         | A0_3    |
| 4          | PA22    | ADC0         | A0_7    |
| 5          | PA17    | ADC1         | A1_2    |
| 14         | PA14    | ADC0         | A0_12   |
| 15         | PA15    | ADC1         | A1_0    |
| 16         | PA16    | ADC1         | A1_1    |

### PWM Summary (4/4 header-exposed seesaw PWM pins covered)

| Seesaw Pin | MCU Pin | Timer       | Channel |
|------------|---------|-------------|---------|
| 0          | PA27    | TIMG8       | C1      |
| 1          | PA26    | TIMG8       | C0      |
| 11         | PA18    | TIMA1       | CCP1    |
| 16         | PA16    | TIMG0       | C1      |

PWM timer mux selection is configured in firmware via IOMUX PFx registers. Verify the mux index in the MSPM0G3507 datasheet pin attributes table (SLASEX4).

---

## Peripherals

### UART — UART0

| Signal | MCU Pin | Phys Pin | Header Pin | Net Name |
|--------|---------|----------|------------|----------|
| TX     | PA8     | 16       | JP2:8      | TDX      |
| RX     | PA9     | 17       | JP2:7      | RDX      |

### I2C — I2C1

| Signal | MCU Pin | Phys Pin | Header Pin | Net Name | Pull-Up |
|--------|---------|----------|------------|----------|---------|
| SDA    | PB2     | 14       | JP2:9      | SDA      | R4, 10K |
| SCL    | PB3     | 15       | JP2:10     | SCL      | R3, 10K |

Pull-ups are 10K (not 4.7K) because this board is used in stacked PCB configurations where multiple sets of pull-ups are present on the I2C bus.

### SWD — Programming Interface (J1, TC2030)

**WARNING: J1 uses PIC ICSP-style pinout, NOT standard ARM SWD TC2030-IDC-NL pinout.** A standard ARM SWD Tag-Connect cable will cross-connect signals. Use a matching adapter or custom cable.

| J1 Pin | Signal | MCU Pin | Phys Pin | Net Name |
|--------|--------|---------|----------|----------|
| 1      | RST_N  | RST_N   | 4        | RST_N    |
| 2      | VDD    | VDD     | 6        | VCC_3V3  |
| 3      | VSS    | VSS     | 7        | GND      |
| 4      | SWDIO  | PA19    | 34       | SWDIO    |
| 5      | SWCLK  | PA20    | 35       | SWCLK    |
| 6      | SWO    | PA21    | 39       | SWO      |

Standard ARM SWD TC2030 pinout for comparison: 1=VTref, 2=SWDIO, 3=nRST, 4=SWCLK, 5=GND, 6=SWO.

### LED — Status Indicator

| Signal   | MCU Pin | Phys Pin | Net Name | Series Resistor |
|----------|---------|----------|----------|-----------------|
| LED_PIN  | PA10    | 18       | LED_PIN  | R1 (330R typ)   |

Active-high drive. PA10 -> R1 -> LED1 (anode) -> GND (cathode).

---

## Power

- **VCC_3V3:** 3.3V supplied externally from host board's AP2112K-3.3 LDO via JP4:1 (VIN) and JP4:2 (3.3V). No on-board regulator.
- **VDD (pin 6):** Single VDD pin on 48-pin PT package. Decoupled with C1 (100nF).
- **VCORE (pin 48):** Internal core regulator output (~1.1V). Requires C5 (minimum 1uF ceramic, low ESR) placed very close to pin 48.
- **Bulk capacitor:** C3 (10uF ceramic, X5R/X7R) on 3.3V rail.
- **Thermal pad (pin 49):** Must be soldered to GND copper with thermal vias.

---

## Passives

| Ref  | Value      | Function                  | Connected Between              |
|------|------------|---------------------------|--------------------------------|
| C1   | 100nF      | VDD decoupling            | U2:6 (VDD) to GND             |
| C3   | 10uF       | VDD bulk                  | VCC_3V3 rail to GND            |
| C4   | TBD        | RST_N bypass              | U2:4 (RST_N) to GND           |
| C5   | >=1uF      | VCORE decoupling (CRITICAL)| U2:48 (VCORE) to GND          |
| R1   | 330R (typ) | LED current limit         | U2:18 (PA10) to LED1 anode    |
| R2   | 100K (typ) | RST_N pull-up             | VCC_3V3 to U2:4 (RST_N)       |
| R3   | 10K        | I2C SCL pull-up           | VCC_3V3 to U2:15 (PB3)        |
| R4   | 10K        | I2C SDA pull-up           | VCC_3V3 to U2:14 (PB2)        |
| LED1 | LED        | Status indicator          | R1 anode to GND cathode        |

---

## Firmware Pin Definitions

Use these definitions in your MSPM0G3507 firmware. Seesaw pin numbers in software must map to the remapped GPIO assignments (NOT the original ATtiny PA0-PA5 mapping).

```c
// === MSPM0G3507 Seesaw-Compatible Board Pin Definitions ===
// Matches KiCad schematic Rev 4.0

// --- Seesaw GPIO pins (directly addressable) ---
#define SS_PIN_0      IOMUX_PINCM59   // PA27, pin 47 — ADC0_0, TIMG8_C1
#define SS_PIN_1      IOMUX_PINCM58   // PA26, pin 46 — ADC0_1, TIMG8_C0
#define SS_PIN_2      IOMUX_PINCM57   // PA25, pin 45 — ADC0_2
#define SS_PIN_3      IOMUX_PINCM56   // PA24, pin 44 — ADC0_3
#define SS_PIN_4      IOMUX_PINCM47   // PA22, pin 40 — ADC0_7
#define SS_PIN_5      IOMUX_PINCM18   // PA17, pin 32 — ADC1_2
#define SS_PIN_11     IOMUX_PINCM20   // PA18, pin 33 — ADC1_3, TIMA1_CCP1
#define SS_PIN_12     IOMUX_PINCM12   // PA11, pin 19 — GPIO only
#define SS_PIN_13     IOMUX_PINCM14   // PA13, pin 28 — GPIO only
#define SS_PIN_14     IOMUX_PINCM15   // PA14, pin 29 — ADC0_12
#define SS_PIN_15     IOMUX_PINCM16   // PA15, pin 30 — ADC1_0
#define SS_PIN_16     IOMUX_PINCM17   // PA16, pin 31 — ADC1_1, TIMG0_C1

// --- UART0 ---
#define UART_TDX_PIN  IOMUX_PINCM9    // PA8,  pin 16 — UART0_TX
#define UART_RDX_PIN  IOMUX_PINCM10   // PA9,  pin 17 — UART0_RX

// --- I2C1 ---
#define I2C_SDA_PIN   IOMUX_PINCM34   // PB2,  pin 14 — I2C1_SDA
#define I2C_SCL_PIN   IOMUX_PINCM35   // PB3,  pin 15 — I2C1_SCL

// --- SWD (active during debug, no firmware config needed) ---
// SWDIO = PA19 (pin 34)
// SWCLK = PA20 (pin 35)
// SWO   = PA21 (pin 39)

// --- LED ---
#define LED_PIN       IOMUX_PINCM11   // PA10, pin 18 — active high

// --- ADC channel mapping (for firmware ADC reads) ---
// ADC0 channels:
//   SS_0  -> ADC0 ch 0  (A0_0,  PA27)
//   SS_1  -> ADC0 ch 1  (A0_1,  PA26)
//   SS_2  -> ADC0 ch 2  (A0_2,  PA25)
//   SS_3  -> ADC0 ch 3  (A0_3,  PA24)
//   SS_4  -> ADC0 ch 7  (A0_7,  PA22)
//   SS_14 -> ADC0 ch 12 (A0_12, PA14)
//
// ADC1 channels:
//   SS_5  -> ADC1 ch 2  (A1_2, PA17)
//   SS_11 -> ADC1 ch 3  (A1_3, PA18)
//   SS_15 -> ADC1 ch 0  (A1_0, PA15)
//   SS_16 -> ADC1 ch 1  (A1_1, PA16)

// --- PWM timer mapping (for firmware PWM config) ---
// SS_0  -> PA27, TIMG8 channel C1
// SS_1  -> PA26, TIMG8 channel C0
// SS_11 -> PA18, TIMA1 channel CCP1
// SS_16 -> PA16, TIMG0 channel C1
// Timer mux selection via IOMUX PFx registers — verify mux index in datasheet.
```

### Seesaw-to-GPIO Lookup Table

For firmware that translates seesaw pin numbers to MCU GPIO:

```c
typedef struct {
    uint8_t  seesaw_pin;
    GPIO_Regs *port;
    uint32_t pin_mask;
    int8_t   adc_instance;  // 0=ADC0, 1=ADC1, -1=none
    int8_t   adc_channel;   // -1 if no ADC
    int8_t   pwm_timer;     // -1 if no PWM
} seesaw_pin_map_t;

static const seesaw_pin_map_t SEESAW_PINS[] = {
    // pin  port   mask          adc_inst  adc_ch  pwm
    {  0,   GPIOA, GPIO_PIN_27,  0,         0,     8  },  // TIMG8_C1
    {  1,   GPIOA, GPIO_PIN_26,  0,         1,     8  },  // TIMG8_C0
    {  2,   GPIOA, GPIO_PIN_25,  0,         2,    -1  },
    {  3,   GPIOA, GPIO_PIN_24,  0,         3,    -1  },
    {  4,   GPIOA, GPIO_PIN_22,  0,         7,    -1  },
    {  5,   GPIOA, GPIO_PIN_17,  1,         2,    -1  },
    { 11,   GPIOA, GPIO_PIN_18,  1,         3,     1  },  // TIMA1_CCP1
    { 12,   GPIOA, GPIO_PIN_11, -1,        -1,    -1  },
    { 13,   GPIOA, GPIO_PIN_13, -1,        -1,    -1  },
    { 14,   GPIOA, GPIO_PIN_14,  0,        12,    -1  },
    { 15,   GPIOA, GPIO_PIN_15,  1,         0,    -1  },
    { 16,   GPIOA, GPIO_PIN_16,  1,         1,     0  },  // TIMG0_C1
};
#define SEESAW_PIN_COUNT  12
```

---

## Unassigned Pins (Available for Expansion)

| MCU Pin | Phys Pin | Notes                        |
|---------|----------|------------------------------|
| PA0     | 1        | GPIO, FCC_IN                 |
| PA1     | 2        | GPIO, COMP0_OUT              |
| PA2     | 8        | GPIO                         |
| PA3     | 9        | GPIO, LFXIN                  |
| PA4     | 10       | GPIO, LFXOUT                 |
| PA5     | 11       | GPIO, HFXIN                  |
| PA6     | 12       | GPIO                         |
| PA7     | 13       | GPIO                         |
| PA12    | 27       | GPIO, SPI0_PICO              |
| PA23    | 43       | GPIO, VREF+                  |
| PA28    | 3        | GPIO                         |
| PA31    | 5        | GPIO, CLK_OUT                |
| PB6     | 20       | GPIO                         |
| PB7     | 21       | GPIO                         |
| PB8     | 22       | GPIO                         |
| PB9     | 23       | GPIO                         |
| PB14    | 24       | GPIO                         |
| PB15    | 25       | GPIO                         |
| PB16    | 26       | GPIO                         |
| PB17    | 36       | GPIO                         |
| PB18    | 37       | GPIO                         |
| PB19    | 38       | GPIO                         |
| PB20    | 41       | GPIO                         |
| PB24    | 42       | GPIO                         |

---

## Design Warnings

1. **TC2030 pinout is PIC ICSP-style, NOT standard ARM SWD.** Do not use a standard ARM SWD TC2030 cable without an adapter. Signals will cross-connect.

2. **C4 (RST_N bypass) and C5 (VCORE) values are TBD in schematic.** Verify C4 is ~100nF and C5 is at minimum 1uF ceramic before manufacturing.

3. **PA0-PA5 have NO ADC capability** on the MSPM0G3507. Seesaw pins 0-5 are remapped to PA27-PA22/PA17 for ADC. Firmware must use the remapped pin assignments.

4. **PA11 is used for SS_12** (not PA12). PA12 (pin 27) is left unassigned.

5. **IOMUX PFx register values** for PWM timer mux must be verified against the MSPM0G3507 datasheet pin attributes table before writing PWM firmware.
