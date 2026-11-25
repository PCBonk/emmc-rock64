"""Single source of truth for the eMMC module netlist.

Pinout sources (cross-checked):
  * PINE64 ROCK64 schematic v2.0, sheet "Flash-eMMC", socket J7101
  * Radxa eMMC module docs (GB042-34S-H10 pin table)
  * joshua2000/USB3-Emmc-Reader (GB042-34S-H10 symbol)
  * JEDEC JESD84 153-ball eMMC ball map
"""

# --- 34-pin B2B connector (LS Mtron GB042-34S-H10), module side ---------------
# Pin 15: DS (data strobe, HS400 only). ROCK64 grounds it on the host side;
# eMMC drives DS only in HS400 mode, which the RK3328 does not use, so it is safe.
CONN_PINS = {
    1: "GND", 2: "EMMC_D5", 3: "GND", 4: "EMMC_D4", 5: "GND", 6: "EMMC_D0",
    7: "GND", 8: "EMMC_CLK", 9: "GND", 10: "EMMC_D3", 11: "GND",
    12: "EMMC_RST_N", 13: "GND", 14: "GND", 15: "EMMC_DS", 16: "GND", 17: "GND",
    18: "GND", 19: "GND", 20: "VCCQ_1V8", 21: "VCCQ_1V8", 22: "VCC_3V3",
    23: "VCC_3V3", 24: "GND", 25: "EMMC_CMD", 26: "GND", 27: "EMMC_D2",
    28: "GND", 29: "EMMC_D1", 30: "GND", 31: "EMMC_D7", 32: "GND",
    33: "EMMC_D6", 34: "GND",
}

# --- eMMC BGA153 (JEDEC) used balls; all other balls are NC/RFU ---------------
EMMC_SIGNALS = [  # (ball, pin name, net, electrical type)
    ("A3", "DAT0", "EMMC_D0", "bidirectional"),
    ("A4", "DAT1", "EMMC_D1", "bidirectional"),
    ("A5", "DAT2", "EMMC_D2", "bidirectional"),
    ("B2", "DAT3", "EMMC_D3", "bidirectional"),
    ("B3", "DAT4", "EMMC_D4", "bidirectional"),
    ("B4", "DAT5", "EMMC_D5", "bidirectional"),
    ("B5", "DAT6", "EMMC_D6", "bidirectional"),
    ("B6", "DAT7", "EMMC_D7", "bidirectional"),
    ("M5", "CMD", "EMMC_CMD", "bidirectional"),
    ("M6", "CLK", "EMMC_CLK", "input"),
    ("K5", "RST_n", "EMMC_RST_N", "input"),
    ("H5", "DS", "EMMC_DS", "output"),
    ("C2", "VDDI", "VDDI", "passive"),
]
EMMC_POWER = [
    ("VCC", "VCC_3V3", ["E6", "F5", "J10", "K9"]),
    ("VCCQ", "VCCQ_1V8", ["C6", "M4", "N4", "P3", "P5"]),
    ("VSS", "GND", ["A6", "C4", "E7", "G5", "H10", "J5", "K8", "N2", "N5", "P4", "P6"]),
]

# --- Passives (values from the original OSH Park design) ----------------------
# ref, value, net pin1, net pin2, LCSC basic part
PASSIVES = [
    ("C1", "100nF", "VCCQ_1V8", "GND", "C14663"),
    ("C2", "220pF", "VCCQ_1V8", "GND", "C1603"),
    ("C3", "2.2uF", "VCCQ_1V8", "GND", "C23630"),
    ("C4", "100nF", "VCC_3V3", "GND", "C14663"),
    ("C5", "220pF", "VCC_3V3", "GND", "C1603"),
    ("C6", "2.2uF", "VCC_3V3", "GND", "C23630"),
    ("C7", "1uF", "VDDI", "GND", "C15849"),
    ("R1", "10k", "EMMC_RST_N", "VCCQ_1V8", "C25804"),
    ("R2", "15k", "EMMC_CMD", "VCCQ_1V8", "C22809"),
]

FP_EMMC = "emmc-rock64:LFBGA-153_11.5x13mm_P0.5mm_JLC"
FP_CONN = "emmc-rock64:GB042-34S-H10_JLC"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_R = "Resistor_SMD:R_0603_1608Metric"
