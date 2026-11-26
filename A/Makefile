FREEROUTING ?= $(HOME)/.local/share/freerouting/freerouting-2.6.0-linux-x64/bin/freerouting

all: check production

lib:
	python3 scripts/gen_lib.py
sch: lib
	python3 scripts/gen_sch.py
pcb: sch
	python3 scripts/gen_pcb.py
	python3 scripts/route.py $(FREEROUTING)
check:
	kicad-cli sch erc --exit-code-violations -o erc.rpt emmc-rock64.kicad_sch
	kicad-cli pcb drc --schematic-parity --exit-code-violations -o drc.rpt emmc-rock64.kicad_pcb
production:
	python3 scripts/export_jlc.py
	kicad-cli sch export pdf -o docs/schematic.pdf emmc-rock64.kicad_sch
rebuild: pcb all

.PHONY: all lib sch pcb check production rebuild
