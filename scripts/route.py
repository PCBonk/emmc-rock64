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
TRIES = 6


def main():
    pcb = gen_pcb.PCB
    work = tempfile.mkdtemp(prefix="emmc-route-")
    dsn, ses = os.path.join(work, "board.dsn"), os.path.join(work, "board.ses")
    # Freerouting is not deterministic: retry until every net is routed.
    for attempt in range(1, TRIES + 1):
        b = pcbnew.LoadBoard(pcb)
        assert pcbnew.ExportSpecctraDSN(b, dsn)
        subprocess.run([FR, "-de", dsn, "-do", ses, "-mp", "200"], cwd=work, check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        assert pcbnew.ImportSpecctraSES(b, ses)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())   # GND plane must be filled to count
        b.BuildConnectivity()
        left = b.GetConnectivity().GetUnconnectedCount(False)
        print(f"attempt {attempt}: {left} unrouted")
        if left == 0:
            break

    # GND fills on signal layers (lowest priority)
    bl = gen_pcb.Builder.__new__(gen_pcb.Builder)
    bl.b = b
    bl.nets = {n: b.FindNet(n) for n in [str(x) for x in b.GetNetsByName().keys()] if n}
    bl.pours()
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(pcb)
    print("routed ->", pcb)
    if left:
        sys.exit(f"routing incomplete: {left} unrouted (see DRC report)")


if __name__ == "__main__":
    main()
