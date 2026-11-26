#!/usr/bin/env python3
"""Export JLCPCB fabrication + assembly files into production/.

  production/emmc-rock64-gerbers.zip   upload this to jlcpcb.com (Gerber X1 + Excellon)
  production/bom-jlcpcb.csv            Comment, Designator, Footprint, LCSC Part #
  production/cpl-jlcpcb.csv            Designator, Mid X, Mid Y, Layer, Rotation
"""
import csv
import glob
import os
import shutil
import subprocess
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PCB = os.path.join(ROOT, "emmc-rock64.kicad_pcb")
SCH = os.path.join(ROOT, "emmc-rock64.kicad_sch")
OUT = os.path.join(ROOT, "production")
GERB = os.path.join(OUT, "gerbers")

LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu", "F.Paste", "B.Paste",
          "F.Silkscreen", "B.Silkscreen", "F.Mask", "B.Mask", "Edge.Cuts"]


def run(*args):
    subprocess.run(["kicad-cli", *args], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    shutil.rmtree(GERB, ignore_errors=True)
    os.makedirs(GERB)
    run("pcb", "export", "gerbers", "--layers", ",".join(LAYERS), "--no-x2", "--no-netlist",
        "--subtract-soldermask", "--use-drill-file-origin", "-o", GERB + "/", PCB)
    run("pcb", "export", "drill", "--format", "excellon", "--drill-origin", "plot",
        "--excellon-units", "mm", "--excellon-zeros-format", "decimal", "--excellon-oval-format", "alternate",
        "--generate-map", "--map-format", "gerberx2", "-o", GERB + "/", PCB)
    zpath = os.path.join(OUT, "emmc-rock64-gerbers.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(glob.glob(GERB + "/*")):
            z.write(f, os.path.basename(f))

    # BOM grouped by value/footprint, JLC column names
    tmp = os.path.join(OUT, ".bom.csv")
    run("sch", "export", "bom", "--fields", "Value,Reference,Footprint,LCSC,MPN,${QUANTITY}",
        "--labels", "Comment,Designator,Footprint,LCSC Part #,MPN,Qty",
        "--group-by", "Value,Footprint,LCSC", "--exclude-dnp", "-o", tmp, SCH)
    with open(tmp) as f, open(os.path.join(OUT, "bom-jlcpcb.csv"), "w", newline="") as g:
        rows = list(csv.DictReader(f))
        w = csv.writer(g)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #", "MPN", "Qty"])
        for r in rows:
            if r["Designator"].startswith("#"):
                continue
            fp = r["Footprint"].split(":")[-1]
            w.writerow([r["Comment"], r["Designator"], fp, r["LCSC Part #"], r["MPN"], r["Qty"]])
    os.remove(tmp)

    # CPL (placement), origin = lower-left board corner (aux origin)
    tmp = os.path.join(OUT, ".pos.csv")
    run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--use-drill-file-origin", "-o", tmp, PCB)
    with open(tmp) as f, open(os.path.join(OUT, "cpl-jlcpcb.csv"), "w", newline="") as g:
        w = csv.writer(g)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in csv.DictReader(f):
            w.writerow([r["Ref"], f'{float(r["PosX"]):.4f}mm', f'{float(r["PosY"]):.4f}mm',
                        "Top" if r["Side"] == "top" else "Bottom", f'{float(r["Rot"]):.0f}'])
    os.remove(tmp)
    print("written:", zpath)


if __name__ == "__main__":
    main()
