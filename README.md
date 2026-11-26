# emmc-rock64

Modulo eMMC compatibile ODROID / ROCK64 (KiCad 10), pronto per la produzione su **JLCPCB**.
Ridisegnato da zero ispirandosi a *"ODROID compatible eMMC module"* (OSH Park, autore *dls*,
vedi `docs/reference-oshpark.png`).

Due versioni dello stesso modulo (stesso schema, connettore, BGA e passivi), ognuna è un
progetto KiCad completo e indipendente:

| | [A](A/) | [B](B/) — economica |
|---|---|---|
| Strati | 6 | **4** |
| Via | 0.15/0.25 mm **nei pad** della BGA | 0.3/0.45 mm standard, **mai nei pad** |
| Via covering JLC | Epoxy Filled & Capped (POFV) | Tented |
| Alimentazione | piani interi VCC e VCCQ | piste da 0.2 mm su In2 |
| Footprint BGA | tutti i 153 pad | tolti i 31 pad NC adiacenti alle sfere usate |
| Prezzo PCB indicativo (JLC) | ~33 € | ~8 € |

**A** è la versione più conservativa (piani di alimentazione, via-in-pad).
**B** costa circa un quarto: fan-out "dog-bone" su F.Cu verso via nei siti vuoti della griglia
BGA. Entrambe passano DRC/ERC senza errori; nessuna delle due è ancora stata provata su un
host reale.

Per rigenerare una versione: `cd A && make all` (oppure `B`). Dettagli, pinout e impostazioni
d'ordine nel README di ciascuna cartella.
