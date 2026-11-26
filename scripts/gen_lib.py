#!/usr/bin/env python3
"""Derive the project footprints from KiCad stock footprints.

* GB042-34S-H10_JLC: stock Connector:GB042-34S-H10 with pads shortened 1.0 -> 0.9 mm
  (span 1.2..2.1 mm from centre) so the outer row keeps >=0.2 mm from the board edge
  and the inner row clears the BGA via-in-pad holes. Silk outline replaced by a pin-1 dot.
* LFBGA-153_11.5x13mm_P0.5mm_JLC: stock Package_BGA footprint, silk outline (which is
  larger than the board) replaced by a pin-1 (A1) dot. NC pads adjacent to a used ball
  (8-neighbourhood) are removed so the used balls can escape on F.Cu to through vias in
  empty grid sites (dog-bone fan-out, no via-in-pad -> no filled/capped vias needed on a
  4-layer board). The remaining NC pads (~90) keep the package mechanically anchored.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from design import EMMC_SIGNALS, EMMC_POWER  # noqa: E402

ROWS = "ABCDEFGHJKLMNP"

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "lib", "emmc-rock64.pretty")
KFP = "/usr/share/kicad/footprints"


def balanced(text, i):
    depth, instr, j = 0, False, i
    while True:
        c = text[j]
        if instr:
            if c == '"':
                instr = False
        elif c == '"':
            instr = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1


def drop_silk(s):
    out, i = [], 0
    for m in re.finditer(r"\n\t\(fp_(line|rect|poly|circle|arc)\n", s):
        if m.start() < i:
            continue
        end = balanced(s, m.start() + 2)
        block = s[m.start():end]
        if '"F.SilkS"' in block:
            out.append(s[i:m.start()])
            i = end
    out.append(s[i:])
    return "".join(out)


def dot(x, y):
    return (f'\n\t(fp_circle (center {x} {y}) (end {x + 0.12:.2f} {y}) '
            f'(stroke (width 0) (type solid)) (fill yes) (layer "F.SilkS"))')


def removed_nc_pads(pads):
    """NC pads within one grid step of a used ball."""
    used = {b for b, *_ in EMMC_SIGNALS} | {b for _, _, bs in EMMC_POWER for b in bs}
    rc = lambda b: (ROWS.index(b[0]), int(b[1:]))  # noqa: E731
    return {p for p in pads - used
            if any(max(abs(rc(p)[0] - rc(u)[0]), abs(rc(p)[1] - rc(u)[1])) <= 1 for u in used)}


def drop_pads(s, names):
    out, i = [], 0
    for m in re.finditer(r'\n\t\(pad "([A-Z]+\d+)"', s):
        if m.group(1) in names:
            out.append(s[i:m.start()])
            i = balanced(s, m.start() + 2)
    out.append(s[i:])
    return "".join(out)


def add_before_last(s, extra):
    k = s.rstrip().rfind(")")
    return s[:k] + extra + "\n" + s[k:]


def main():
    os.makedirs(OUT, exist_ok=True)
    s = open(f"{KFP}/Connector.pretty/GB042-34S-H10.kicad_mod").read()
    s = s.replace('(footprint "GB042-34S-H10"', '(footprint "GB042-34S-H10_JLC"', 1)
    s = re.sub(r"\(at (-?)1\.7 (-?[\d.]+) 270\)", lambda m: f"(at {m.group(1)}1.65 {m.group(2)} 270)", s)
    s = s.replace("(size 0.23 1)", "(size 0.23 0.9)")
    s = s.replace('(descr "', '(descr "Pads shortened to 0.9mm (JLC edge/hole clearance on 13x11.75 eMMC module). ', 1)
    s = add_before_last(drop_silk(s), dot(-1.65, -3.75))
    open(os.path.join(OUT, "GB042-34S-H10_JLC.kicad_mod"), "w").write(s)

    s = open(f"{KFP}/Package_BGA.pretty/LFBGA-153_11.5x13mm_Layout14x14_P0.5mm.kicad_mod").read()
    s = s.replace('(footprint "LFBGA-153_11.5x13mm_Layout14x14_P0.5mm"',
                  '(footprint "LFBGA-153_11.5x13mm_P0.5mm_JLC"', 1)
    rm = removed_nc_pads(set(re.findall(r'\(pad "([A-Z]+\d+)"', s)))
    s = drop_pads(s, rm)
    s = s.replace('(descr "', f'(descr "{len(rm)} NC pads next to used balls removed for dog-bone fan-out. ', 1)
    s = add_before_last(drop_silk(s), dot(-3.85, -3.85))
    open(os.path.join(OUT, "LFBGA-153_11.5x13mm_P0.5mm_JLC.kicad_mod"), "w").write(s)


if __name__ == "__main__":
    main()
