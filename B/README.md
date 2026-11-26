# emmc-rock64 — versione B (4 layer, economica)

Modulo eMMC compatibile ODROID / ROCK64 (KiCad 10), pronto per la produzione su **JLCPCB**.
Ridisegnato da zero ispirandosi a *"ODROID compatible eMMC module"* (OSH Park, autore *dls*,
vedi `../docs/reference-oshpark.png`).

| Top (eMMC BGA153) | Bottom (connettore + passivi) |
|---|---|
| ![top](docs/render-top.png) | ![bottom](docs/render-bottom.png) |

## Caratteristiche

- **Flash**: SanDisk **SDINBDG4-32G** (eMMC 5.1, 32 GB, BGA-153 11.5×13 mm, LCSC C2830394). Va bene qualsiasi eMMC JEDEC 153-ball 11.5×13.
- **Connettore**: LS Mtron **GB042-34S-H10** (B2B 0.4 mm, 34 pin, altezza accoppiata 1.0 mm)
- **PCB**: 13.0 × 11.75 mm, **4 strati**, 0.8 mm, **nessun via-in-pad** (niente via riempiti/tappati)
  - F.Cu: BGA + fan-out · In1: piano GND · In2: segnali + VCC/VCCQ · B.Cu: connettore, passivi, segnali
- Schema: `docs/schematic.pdf`

### Pinout connettore (lato modulo)

| Pin | Segnale | Pin | Segnale |
|---|---|---|---|
| 1,3,5,7,9,11,13,14,16,17 | GND | 18,19,24,26,28,30,32,34 | GND |
| 2 | D5 | 20, 21 | VCCQ 1V8 |
| 4 | D4 | 22, 23 | VCC 3V3 |
| 6 | D0 | 25 | CMD |
| 8 | CLK | 27 | D2 |
| 10 | D3 | 29 | D1 |
| 12 | RST_n | 31 | D7 |
| 15 | DS (data strobe) | 33 | D6 |

Fonti incrociate: schema ROCK64 v2.0 (J7101), documentazione modulo eMMC Radxa,
progetto open-source *USB3-Emmc-Reader*, ball map JEDEC 153-ball.

### Passivi (tutti 0603, codici LCSC "basic")

| Rif. | Valore | Funzione | Necessario? |
|---|---|---|---|
| C1, C4 | 100 nF | disaccoppiamento VCCQ / VCC | opzionale |
| C2, C5 | 220 pF | disaccoppiamento VCCQ / VCC | opzionale |
| C3, C6 | 2.2 µF | disaccoppiamento VCCQ / VCC | opzionale |
| C7 | 1 µF | VDDI (regolatore interno eMMC) | **obbligatorio** |
| R1 | 10 k | pull-up RST_n → VCCQ | opzionale |
| R2 | 15 k | pull-up CMD → VCCQ | opzionale |

## Note di progetto / differenze rispetto all'originale

- **Dimensioni 13.0 × 11.75 mm** (l'originale è 11.5 × 13): la BGA è ruotata di 90° così che le
  colonne di sfere vuote (11-14) stiano sotto il connettore; il bordo è 0.25 mm più lungo per
  rispettare le regole JLCPCB (rame ≥0.2 mm dal bordo, foro via ≥0.2 mm dal rame).
- **Fan-out BGA senza via-in-pad**: dal footprint della BGA sono tolti i 31 pad NC adiacenti
  alle sfere usate; le sfere escono su F.Cu (anche in diagonale tra due pad) verso via standard
  0.3/0.45 mm nei siti vuoti della griglia. Sotto le sfere rimaste senza pad i via sono vietati
  (rule area); restano ~90 pad NC + 33 sfere usate saldati per l'ancoraggio meccanico.
- **Footprint connettore** derivato da quello di libreria KiCad con pad accorciati a 0.9 mm.
- **Orientamento**: il corpo del modulo sta dal lato della fila di pin 1-17 (come sugli host
  ODROID/ROCK64 e sul lettore USB open-source). **Verificare con un modulo originale prima di
  ordinare in quantità.**
- **Pin 15 = DS**: su ROCK64 è a massa lato host; l'eMMC pilota DS solo in HS400 (non usato
  dall'RK3328), quindi è compatibile con entrambi.
- **R1/R2**: l'originale non documenta il collegamento esatto; qui sono pull-up verso VCCQ di
  RST_n e CMD.

## Ordine su JLCPCB

1. Carica `production/emmc-rock64-gerbers.zip`
2. Impostazioni:
   - Layers **4**, spessore **0.8 mm**
   - Surface finish **ENIG** (consigliata per BGA 0.5 mm, pad 0.24 mm)
   - Min via hole/diameter **0.3 / 0.45 mm** (standard, nessun sovrapprezzo)
   - **Via Covering: Tented** (non serve Epoxy Filled & Capped: non ci sono via nei pad)
   - Mark on PCB: **Remove Mark** (non c'è spazio per il numero d'ordine)
3. Assemblaggio (opzionale): `production/bom-jlcpcb.csv` + `production/cpl-jlcpcb.csv`.
   - BGA sul top, connettore e passivi sul bottom → assemblaggio **doppia faccia**.
   - La eMMC SDINBDG4-32G (C2830394) è montabile da JLC (extended part).
   - Il connettore GB042-34S-H10 **non è a magazzino LCSC**: va fornito/saldato a parte
     (AliExpress / ricambi ODROID). Controllare le rotazioni nell'anteprima CPL di JLC.

## Rigenerare il progetto

Richiede KiCad 10 (con Python `pcbnew`) e [Freerouting](https://github.com/freerouting/freerouting).

```sh
make all        # librerie → schema → PCB → autoroute → DRC/ERC → file JLCPCB
```

Script in `scripts/`: `design.py` (netlist/pinout, unica fonte), `gen_lib.py`, `gen_sch.py`,
`gen_pcb.py` (piazzamento, fan-out, piano GND), `route.py` (Freerouting + riempimenti GND),
`export_jlc.py` (Gerber, foratura, BOM, CPL).
