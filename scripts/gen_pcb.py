#!/usr/bin/env python3
"""Build emmc-rock64.kicad_pcb: placement, fan-out, planes. Signal routing is then
done by Freerouting (see route.sh), and the result re-imported by finish_pcb.py.

Geometry (board-relative, mm, origin = board centre, +y down):
  board 13.0 x 11.75 (y -6.0..+5.75), 6 layers, 0.8 mm (JLC 6-layer)
  JLC rules used: track/space 0.09 min (0.1/0.15 used), via 0.15/0.25 filled+capped
  (POFV, default on 6L), via hole-to-copper 0.2 -> no vias between 0.5mm BGA balls,
  only via-in-pad.
  F.Cu : eMMC BGA153 (rotated 90 deg: BGA columns 11..14 face the connector)
  In1  : GND plane          In2 : signals (+GND fill)
  In3  : VCCQ 1V8 plane     In4 : VCC 3V3 plane
  B.Cu : GB042-34S-H10 socket + 0603 passives, signals, GND fill
"""
import os
import re
import sys

import pcbnew
from pcbnew import FromMM, VECTOR2I_MM

sys.path.insert(0, os.path.dirname(__file__))
from design import CONN_PINS, EMMC_SIGNALS, EMMC_POWER, PASSIVES  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PCB = os.path.join(ROOT, "emmc-rock64.kicad_pcb")
SCH = os.path.join(ROOT, "emmc-rock64.kicad_sch")
KFP = "/usr/share/kicad/footprints"

CX, CY = 100.0, 100.0          # board centre on the sheet
BX0, BX1 = -6.5, 6.5           # board outline (relative)
BY0, BY1 = -6.0, 5.75
VIA_D, VIA_DRILL = 0.25, 0.15  # JLC 6-layer minimum (via-in-pad, POFV)
CONN_YC = -3.65                # connector centre: inner pads clear of ball H10/J10 vias
BAR_Y = -3.2                   # B.Cu GND bar between the connector rows


def P(x, y):
    return VECTOR2I_MM(CX + x, CY + y)


def sym_uuids():
    """ref -> symbol uuid, read from the schematic so the PCB is linked to it."""
    t = open(SCH).read()
    res = {}
    for m in re.finditer(r'\(symbol \(lib_id "[^"]+"\).*?\(uuid "([^"]+)"\)\s*\(property "Reference" "([^"]+)"', t, re.S):
        res[m.group(2)] = m.group(1)
    return res


class Builder:
    def __init__(self):
        self.b = pcbnew.NewBoard(PCB)
        self.nets = {}
        self.uuids = sym_uuids()

    # ---------------------------------------------------------------- helpers
    def net(self, name):
        name = "/" + name if name and not name.startswith("/") else name
        if name not in self.nets:
            n = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(n)
            self.nets[name] = n
        return self.nets[name]

    def track(self, x1, y1, x2, y2, layer, net, w=0.1):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(P(x1, y1))
        t.SetEnd(P(x2, y2))
        t.SetWidth(FromMM(w))
        t.SetLayer(layer)
        t.SetNet(self.net(net))
        t.SetLocked(True)
        self.b.Add(t)

    def via(self, x, y, net):
        v = pcbnew.PCB_VIA(self.b)
        v.SetPosition(P(x, y))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetDrill(FromMM(VIA_DRILL))
        v.SetWidth(FromMM(VIA_D))
        v.SetNet(self.net(net))
        v.SetLocked(True)
        self.b.Add(v)

    def zone(self, layer, net, prio=0, rect=None, clearance=0.15):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer)
        z.SetNet(self.net(net))
        x0, y0, x1, y1 = rect or (BX0 + 0.25, BY0 + 0.25, BX1 - 0.25, BY1 - 0.25)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(FromMM(CX + x), FromMM(CY + y))
        z.SetAssignedPriority(prio)
        z.SetLocalClearance(FromMM(clearance))
        z.SetMinThickness(FromMM(0.12))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        self.b.Add(z)

    def footprint(self, lib, name, ref, value, x, y, rot, bottom=False, nick=None, lcsc=None, mpn=None):
        fp = pcbnew.FootprintLoad(lib, name)
        fp.SetFPID(pcbnew.LIB_ID(nick, name))
        for k, v in (("LCSC", lcsc), ("MPN", mpn)):
            if v is not None:
                fp.SetField(k, v)
                fp.GetField(k).SetVisible(False)
        fp.SetReference(ref)
        fp.SetValue(value)
        self.b.Add(fp)
        fp.SetPosition(P(x, y))
        if bottom:
            fp.Flip(P(x, y), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        fp.SetOrientationDegrees(rot)
        fp.SetPath(pcbnew.KIID_PATH("/" + self.uuids[ref]))
        fp.SetLocked(True)
        return fp

    @staticmethod
    def rel(pad):
        p = pad.GetPosition()
        return round(pcbnew.ToMM(p.x) - CX, 4), round(pcbnew.ToMM(p.y) - CY, 4)

    # ---------------------------------------------------------------- board
    def setup(self):
        b = self.b
        b.SetCopperLayerCount(6)
        ds = b.GetDesignSettings()
        ds.SetBoardThickness(FromMM(0.8))
        ds.m_TrackMinWidth = FromMM(0.09)
        ds.m_ViasMinSize = FromMM(VIA_D)
        ds.m_MinThroughDrill = FromMM(VIA_DRILL)
        ds.m_ViasMinAnnularWidth = FromMM(0.05)
        ds.m_MinClearance = FromMM(0.09)
        ds.m_HoleClearance = FromMM(0.2)
        ds.m_HoleToHoleMin = FromMM(0.2)
        ds.m_CopperEdgeClearance = FromMM(0.25)
        ds.m_SolderMaskMinWidth = FromMM(0.0)
        nc = ds.m_NetSettings.GetDefaultNetclass()
        nc.SetClearance(FromMM(0.15))   # >= via hole-to-copper 0.2 for 0.25/0.15 vias
        nc.SetTrackWidth(FromMM(0.1))
        nc.SetViaDiameter(FromMM(VIA_D))
        nc.SetViaDrill(FromMM(VIA_DRILL))
        for lay in (pcbnew.In1_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu):
            b.SetLayerType(lay, pcbnew.LT_POWER)
        b.SetLayerName(pcbnew.In1_Cu, "In1.Cu")
        # outline
        x0, y0, x1, y1 = BX0, BY0, BX1, BY1
        for (ax, ay), (bx, by) in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)),
                                   ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            s = pcbnew.PCB_SHAPE(b)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(P(ax, ay))
            s.SetEnd(P(bx, by))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(FromMM(0.05))
            b.Add(s)
        # JLC: drill/place origin at lower-left corner
        ds.SetAuxOrigin(P(x0, y1))
        ds.SetGridOrigin(P(x0, y1))

    def place(self):
        # eMMC on top, rotated so the empty BGA columns (11-14) sit under the connector
        self.u1 = self.footprint(os.path.join(ROOT, "lib", "emmc-rock64.pretty"), "LFBGA-153_11.5x13mm_P0.5mm_JLC",
                                 "U1", "eMMC_BGA153", 0, 0, 90, nick="emmc-rock64", lcsc="",
                                 mpn="any JEDEC eMMC 5.x 153-ball 11.5x13 (e.g. KLMAG1JETD-B041)")
        # connector on the bottom: pins 1-17 on the inner row (module body lies on the
        # pin 1-17 side of the host plug, as on the ODROID/ROCK64 hosts)
        lib = os.path.join(ROOT, "lib", "emmc-rock64.pretty")
        for rot in (0, 90, 180, 270):
            j1 = self.footprint(lib, "GB042-34S-H10_JLC", "J1", "GB042-34S-H10", 0, CONN_YC, rot, bottom=True,
                                nick="emmc-rock64", lcsc="", mpn="LS Mtron GB042-34S-H10-E3000")
            pads = {p.GetNumber(): self.rel(p) for p in j1.Pads()}
            ok = pads["2"][1] - pads["33"][1] > 3
            if ok:
                break
            self.b.Remove(j1)
        else:
            raise RuntimeError("no connector orientation found")
        self.j1 = j1
        # passives (bottom). pin 1 = power/signal side, placed toward the BGA
        spots = {
            "C1": (4.9, -0.2, 0), "C2": (4.9, 1.4, 0), "C3": (4.9, 3.0, 0),       # VCCQ, right
            "C4": (-4.9, -0.2, 180), "C5": (-4.9, 1.4, 180), "C6": (-4.9, 3.0, 180),  # VCC, left
            "C7": (-3.0, 4.6, 180),                                           # VDDI
            "R1": (0.0, 4.6, 180), "R2": (3.0, 4.6, 180),
        }
        self.passives = {}
        for ref, val, n1, n2, lcsc in PASSIVES:
            x, y, r = spots[ref]
            lib = f"{KFP}/Resistor_SMD.pretty" if ref[0] == "R" else f"{KFP}/Capacitor_SMD.pretty"
            name = "R_0603_1608Metric" if ref[0] == "R" else "C_0603_1608Metric"
            fp = self.footprint(lib, name, ref, val, x, y, r, bottom=True,
                                nick=os.path.basename(lib).replace(".pretty", ""), lcsc=lcsc)
            for p in fp.Pads():
                p.SetNet(self.net(n1 if p.GetNumber() == "1" else n2))
            self.passives[ref] = fp

    def assign_nets(self):
        netof = {b: n for b, _, n, _ in EMMC_SIGNALS}
        for _, n, balls in EMMC_POWER:
            for b in balls:
                netof[b] = n
        self.ball = {}
        for p in self.u1.Pads():
            self.ball[p.GetNumber()] = self.rel(p)
            if p.GetNumber() in netof:
                p.SetNet(self.net(netof[p.GetNumber()]))
        self.netof = netof
        self.jpad = {}
        for p in self.j1.Pads():
            p.SetNet(self.net(CONN_PINS[int(p.GetNumber())]))
            self.jpad[int(p.GetNumber())] = self.rel(p)

    def fanout(self):
        # BGA: via-in-pad (filled + capped) for every used ball
        for ball, net in self.netof.items():
            self.via(*self.ball[ball], net)

        # Passives: via in the pad that connects to a plane
        planes = {"GND", "VCC_3V3", "VCCQ_1V8"}
        for ref, fp in self.passives.items():
            for p in fp.Pads():
                n = p.GetNetname().lstrip("/")
                if n in planes:
                    self.via(*self.rel(p), n)

        # Connector GND pins -> B.Cu bar between the rows, stitched to In1 outside the
        # BGA field (no vias may sit between 0.5mm balls)
        xs = [self.jpad[p][0] for p in CONN_PINS]
        self.track(min(xs) - 1.1, BAR_Y, max(xs) + 1.1, BAR_Y, pcbnew.B_Cu, "GND", 0.4)
        for p, n in CONN_PINS.items():
            x, y = self.jpad[p]
            end = y + 0.45 if y < BAR_Y else y - 0.45
            if n == "GND":
                self.track(x, end, x, BAR_Y, pcbnew.B_Cu, "GND", 0.15)
        for x in (min(xs) - 0.9, max(xs) + 0.9):
            self.via(x, BAR_Y, "GND")
        # supply pin pairs on the outer row (20/21 VCCQ, 22/23 VCC): join -> via to plane
        for (a, c), n in (((20, 21), "VCCQ_1V8"), ((22, 23), "VCC_3V3")):
            (xa, ya), (xc, yc) = self.jpad[a], self.jpad[c]
            vx, vy = (xa + xc) / 2, ya + 0.45 + 0.45
            self.track(xa, ya + 0.45, vx, vy, pcbnew.B_Cu, n, 0.15)
            self.track(xc, yc + 0.45, vx, vy, pcbnew.B_Cu, n, 0.15)
            self.via(vx, vy, n)

    def silkscreen(self):
        """Readable references (>=0.8 mm) do not fit this 13x11.75 board: move them to
        the Fab layers (assembly drawing). Pin-1 marks come with the project footprints."""
        for fp in [self.u1, self.j1] + list(self.passives.values()):
            t = fp.Reference()
            t.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
            t.SetTextSize(VECTOR2I_MM(0.5, 0.5))
            t.SetTextThickness(FromMM(0.08))
            t.SetPosition(fp.GetPosition())

    def planes(self):
        self.zone(pcbnew.In1_Cu, "GND")
        self.zone(pcbnew.In3_Cu, "VCCQ_1V8")
        self.zone(pcbnew.In4_Cu, "VCC_3V3")

    def pours(self):
        """Signal-layer GND fills; added after routing."""
        for lay in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu):
            self.zone(lay, "GND", prio=0, clearance=0.12)

    def save(self):
        self.b.Save(PCB)


def main():
    bl = Builder()
    bl.setup()
    bl.place()
    bl.assign_nets()
    bl.fanout()
    bl.silkscreen()
    bl.planes()
    bl.save()
    # report positions for inspection
    print("J1 pads:", {k: bl.jpad[k] for k in (1, 2, 17, 18, 20, 23, 34)})
    print("used balls:", {k: bl.ball[k] for k in sorted(bl.netof)})


if __name__ == "__main__":
    main()
