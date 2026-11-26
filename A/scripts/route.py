#!/usr/bin/env python3
"""Autoroute emmc-rock64.kicad_pcb with Freerouting, then add GND pours and fill zones.

usage: route.py [freerouting_binary]
"""
import os
import subprocess
import sys
import tempfile

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import gen_pcb  # noqa: E402

FR = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
    "~/.local/share/freerouting/freerouting-2.6.0-linux-x64/bin/freerouting")


def main():
    pcb = gen_pcb.PCB
    work = tempfile.mkdtemp(prefix="emmc-route-")
    dsn, ses = os.path.join(work, "board.dsn"), os.path.join(work, "board.ses")
    b = pcbnew.LoadBoard(pcb)
    assert pcbnew.ExportSpecctraDSN(b, dsn)
    subprocess.run([FR, "-de", dsn, "-do", ses, "-mp", "60"], cwd=work, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert pcbnew.ImportSpecctraSES(b, ses)

    # GND fills on signal layers (lowest priority)
    bl = gen_pcb.Builder.__new__(gen_pcb.Builder)
    bl.b = b
    bl.nets = {n: b.FindNet(n) for n in [str(x) for x in b.GetNetsByName().keys()] if n}
    bl.pours()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(pcb)
    print("routed ->", pcb)


if __name__ == "__main__":
    main()
