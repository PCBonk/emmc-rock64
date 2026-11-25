#!/usr/bin/env python3
"""Generate the project symbol library and the schematic (emmc-rock64.kicad_sch)."""
import os
import re
import uuid
import sys

sys.path.insert(0, os.path.dirname(__file__))
from design import CONN_PINS, EMMC_SIGNALS, EMMC_POWER, PASSIVES, FP_EMMC, FP_CONN, FP_C, FP_R  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PROJECT = "emmc-rock64"
KLIB = "/usr/share/kicad/symbols"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, "emmc-rock64/root"))


def uid(tag):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "emmc-rock64/" + tag))


def _balanced(text, i):
    """Return text[i:end] for the s-expression starting at i, honouring quoted strings."""
    depth = 0
    instr = False
    j = i
    while j < len(text):
        c = text[j]
        if instr:
            if c == "\\":
                j += 1
            elif c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
        j += 1
    raise ValueError("unbalanced")


def extract_symbol(libfile, name):
    """Return the top-level (symbol "name" ...) block from a .kicad_sym file."""
    return extract_symbol_text(open(libfile).read(), name)


def pin_positions(symtext):
    """number -> (x, y) of pin connection points in symbol coordinates."""
    res = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+)[^)]*\).*?\(number "([^"]*)"', symtext, re.S):
        res[m.group(3)] = (float(m.group(1)), float(m.group(2)))
    return res


def eff(hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size 1.27 1.27)){j}{h})"


# ----------------------------------------------------------------------------- symbols
def pin(etype, x, y, ang, name, num, length=2.54, hidden=False):
    h = " (hide yes)" if hidden else ""
    return (f'(pin {etype} line (at {x:.2f} {y:.2f} {ang}) (length {length}){h}\n'
            f'  (name "{name}" {eff()}) (number "{num}" {eff()}))')


def emmc_symbol():
    left = [(b, n, t) for b, n, _, t in EMMC_SIGNALS]
    right = []
    for pname, _, balls in EMMC_POWER:
        for b in balls:
            right.append((b, pname, "power_in"))
    n = max(len(left), len(right))
    top = (n // 2 + 1) * 2.54
    pins = []
    for i, (b, nm, t) in enumerate(left):
        pins.append(pin(t, -15.24, top - 2.54 * (i + 1), 0, nm, b))
    for i, (b, nm, t) in enumerate(right):
        pins.append(pin(t, 15.24, top - 2.54 * (i + 1), 180, nm, b))
    bot = top - 2.54 * (n + 1)
    body = (f'(symbol "eMMC_BGA153_0_1" (rectangle (start -12.7 {top:.2f}) (end 12.7 {bot:.2f})'
            f' (stroke (width 0.254) (type default)) (fill (type background))))')
    return f'''(symbol "eMMC_BGA153" (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "U" (at 0 {top + 1.27:.2f} 0) {eff()})
 (property "Value" "eMMC_BGA153" (at 0 {bot - 1.27:.2f} 0) {eff()})
 (property "Footprint" "{FP_EMMC}" (at 0 0 0) {eff(True)})
 (property "Datasheet" "JESD84-B51" (at 0 0 0) {eff(True)})
 (property "Description" "JEDEC eMMC 5.x, 153-ball FBGA 11.5x13mm, 0.5mm pitch (used balls only)" (at 0 0 0) {eff(True)})
 {body}
 (symbol "eMMC_BGA153_1_1"
  {chr(10).join(pins)}
 )
)'''


def conn_symbol():
    pins = []
    for p in range(1, 18):
        pins.append(pin("passive", -15.24, 22.86 - 2.54 * p, 0, CONN_PINS[p], str(p)))
    for p in range(18, 35):
        pins.append(pin("passive", 15.24, 22.86 - 2.54 * (35 - p), 180, CONN_PINS[p], str(p)))
    return f'''(symbol "GB042-34S-H10" (exclude_from_sim no) (in_bom yes) (on_board yes)
 (property "Reference" "J" (at 0 22.86 0) {eff()})
 (property "Value" "GB042-34S-H10" (at 0 -22.86 0) {eff()})
 (property "Footprint" "{FP_CONN}" (at 0 0 0) {eff(True)})
 (property "Datasheet" "http://www.lsmtron.com/pdf/Connector&Antenna_catalog.PDF" (at 0 0 0) {eff(True)})
 (property "Description" "LS Mtron GB042 0.4mm B2B socket, 34 pin, H=1.0mm, ODROID/ROCK64 eMMC pinout" (at 0 0 0) {eff(True)})
 (symbol "GB042-34S-H10_0_1" (rectangle (start -12.7 21.59) (end 12.7 -21.59)
   (stroke (width 0.254) (type default)) (fill (type background))))
 (symbol "GB042-34S-H10_1_1"
  {chr(10).join(pins)}
 )
)'''


def write_symlib():
    path = os.path.join(ROOT, "lib", f"{PROJECT}.kicad_sym")
    with open(path, "w") as f:
        f.write('(kicad_symbol_lib (version 20231120) (generator "emmc-rock64-gen") (generator_version "10.0")\n')
        f.write(emmc_symbol() + "\n" + conn_symbol() + "\n)\n")
    return path


def prefixed(symtext, lib):
    """Rename the top-level symbol to lib:name for embedding in lib_symbols."""
    return re.sub(r'^\(symbol "([^"]+)"', lambda m: f'(symbol "{lib}:{m.group(1)}"', symtext.strip(), count=1)


# ----------------------------------------------------------------------------- schematic
class Sch:
    def __init__(self):
        self.items = []

    def symbol(self, lib_id, ref, value, x, y, fp, pins, extra=None, rot=0, ref_at=(3, -1), val_at=(3, 1.5)):
        u = uid("sym/" + ref)
        props = [
            f'(property "Reference" "{ref}" (at {x + ref_at[0]:.2f} {y + ref_at[1]:.2f} 0) {eff(justify="left")})',
            f'(property "Value" "{value}" (at {x + val_at[0]:.2f} {y + val_at[1]:.2f} 0) {eff(justify="left")})',
            f'(property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) {eff(True)})',
            f'(property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {eff(True)})',
        ]
        for k, v in (extra or {}).items():
            props.append(f'(property "{k}" "{v}" (at {x:.2f} {y:.2f} 0) {eff(True)})')
        pinl = "\n".join(f'(pin "{p}" (uuid "{uid("pin/" + ref + "/" + p)}"))' for p in pins)
        self.items.append(
            f'''(symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {rot}) (unit 1)
 (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid "{u}")
 {chr(10).join(props)}
 {pinl}
 (instances (project "{PROJECT}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))
)''')
        return u

    def wire(self, x1, y1, x2, y2):
        self.items.append(f'(wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f})) '
                          f'(stroke (width 0) (type default)) (uuid "{uid(f"w/{x1}/{y1}/{x2}/{y2}")}"))')

    def label(self, net, x, y, ang, justify):
        self.items.append(f'(label "{net}" (at {x:.2f} {y:.2f} {ang}) {eff(justify=justify)} '
                          f'(uuid "{uid(f"l/{net}/{x}/{y}")}"))')

    def text(self, s, x, y):
        s = s.replace('"', "'")
        self.items.append(f'(text "{s}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) {eff(justify="left top")} '
                          f'(uuid "{uid("t/" + s[:20])}"))')

    def hlabel_at_pin(self, net, px, py, side):
        """Short wire from a pin end plus a net label. side: -1 = pin points left, +1 = right,
        'u' / 'd' for vertical pins."""
        if side in (-1, 1):
            x2 = px + side * 2.54
            self.wire(px, py, x2, py)
            self.label(net, x2, py, 0 if side > 0 else 180, "left bottom" if side > 0 else "right bottom")
        else:
            dy = -2.54 if side == "u" else 2.54
            self.wire(px, py, px, py + dy)
            self.label(net, px, py + dy, 90 if side == "u" else 270, "left bottom" if side == "u" else "right bottom")


def main():
    write_symlib()
    own = open(os.path.join(ROOT, "lib", f"{PROJECT}.kicad_sym")).read()
    emmc_def = extract_symbol_text(own, "eMMC_BGA153")
    conn_def = extract_symbol_text(own, "GB042-34S-H10")
    r_def = extract_symbol(os.path.join(KLIB, "Device.kicad_sym"), "R")
    c_def = extract_symbol(os.path.join(KLIB, "Device.kicad_sym"), "C")
    flag_def = extract_symbol(os.path.join(KLIB, "power.kicad_sym"), "PWR_FLAG")

    libsyms = [prefixed(emmc_def, PROJECT), prefixed(conn_def, PROJECT),
               prefixed(r_def, "Device"), prefixed(c_def, "Device"), prefixed(flag_def, "power")]

    sch = Sch()
    G = 2.54

    # eMMC U1
    ux, uy = 50 * G / 2, 40 * G / 2
    ux, uy = round(ux / G) * G, round(uy / G) * G
    emmc_pins = pin_positions(emmc_def)
    sch.symbol(f"{PROJECT}:eMMC_BGA153", "U1", "eMMC_BGA153", ux, uy, FP_EMMC, list(emmc_pins),
               {"LCSC": "", "MPN": "any JEDEC eMMC 5.x 153-ball 11.5x13 (e.g. KLMAG1JETD-B041)"},
               ref_at=(-12.7, -31.75), val_at=(-5, -31.75))
    netof = {b: net for b, _, net, _ in EMMC_SIGNALS}
    for _, net, balls in EMMC_POWER:
        for b in balls:
            netof[b] = net
    for num, (px, py) in emmc_pins.items():
        sch.hlabel_at_pin(netof[num], ux + px, uy - py, -1 if px < 0 else 1)

    # Connector J1
    jx, jy = round(160 / G) * G, round(60 / G) * G
    conn_pins = pin_positions(conn_def)
    sch.symbol(f"{PROJECT}:GB042-34S-H10", "J1", "GB042-34S-H10", jx, jy, FP_CONN, list(conn_pins),
               {"LCSC": "", "MPN": "LS Mtron GB042-34S-H10-E3000"},
               ref_at=(-12.7, -24.13), val_at=(-5, -24.13))
    for num, (px, py) in conn_pins.items():
        sch.hlabel_at_pin(CONN_PINS[int(num)], jx + px, jy - py, -1 if px < 0 else 1)

    # Passives in a row below
    rp = pin_positions(r_def)
    cp = pin_positions(c_def)
    for i, (ref, val, n1, n2, lcsc) in enumerate(PASSIVES):
        x = round((40 + 15 * i) / G) * G
        y = round(150 / G) * G
        isr = ref.startswith("R")
        pins = rp if isr else cp
        sch.symbol("Device:R" if isr else "Device:C", ref, val, x, y, FP_R if isr else FP_C, list(pins),
                   {"LCSC": lcsc})
        for num, (px, py) in pins.items():
            net = n1 if num == "1" else n2
            sch.hlabel_at_pin(net, x + px, y - py, "u" if py > 0 else "d")

    # PWR_FLAGs: supplies come in through the connector
    fp_ = pin_positions(flag_def)
    for i, net in enumerate(["VCC_3V3", "VCCQ_1V8", "GND"]):
        x = round((60 + 20 * i) / G) * G
        y = round(185 / G) * G
        sch.symbol("power:PWR_FLAG", f"#FLG0{i + 1}", "PWR_FLAG", x, y, "", list(fp_))
        for num, (px, py) in fp_.items():
            sch.hlabel_at_pin(net, x + px, y - py, "d")

    sch.text("ODROID / ROCK64 compatible eMMC module (BGA153 + LS Mtron GB042-34S-H10).\\n"
             "Pinout: ROCK64 v2.0 J7101, Radxa eMMC module docs, JEDEC 153-ball map.\\n"
             "C1-C3: VCCQ decoupling, C4-C6: VCC decoupling, C7 (required): VDDI.\\n"
             "R1: RST_n pull-up, R2: CMD pull-up (keep lines from floating).", 20, 175)

    out = f'''(kicad_sch (version 20231120) (generator "eeschema") (generator_version "10.0")
 (uuid "{ROOT_UUID}")
 (paper "A3")
 (title_block (title "eMMC module for ROCK64 / ODROID") (rev "1.0"))
 (lib_symbols
{chr(10).join(libsyms)}
 )
{chr(10).join(sch.items)}
 (sheet_instances (path "/" (page "1")))
)
'''
    with open(os.path.join(ROOT, f"{PROJECT}.kicad_sch"), "w") as f:
        f.write(out)


def extract_symbol_text(text, name):
    m = re.search(r'\(symbol "%s"\s' % re.escape(name), text)
    if not m:
        raise KeyError(name)
    return _balanced(text, m.start())


if __name__ == "__main__":
    main()
