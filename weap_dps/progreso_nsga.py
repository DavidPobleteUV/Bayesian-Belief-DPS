# -*- coding: utf-8 -*-
"""
progreso_nsga.py — cuanto llevan las corridas del frente, sin tocarlas.

Cada corrida escribe un checkpoint cada `--checkpoint_every` evaluaciones y deja en
el log una linea `checkpoint: N/M evaluaciones (T min)`. De ahi salen las dos cosas que
hacen falta —evaluaciones hechas y minutos transcurridos— sin interrumpir nada ni
depender de que el proceso siga vivo.

Leer el .ckpt con pickle tambien da el `nfe`, y se usa como respaldo cuando el log no
esta disponible; es seguro porque el volcado es atomico (se escribe en .tmp y se
renombra), de modo que nunca se lee un archivo a medio escribir.

    python weap_dps/progreso_nsga.py
    python weap_dps/progreso_nsga.py --dir runs_weap/robust --total 4000
"""
from __future__ import annotations

import argparse
import pickle
import re
import time
from datetime import timedelta
from pathlib import Path

RX_CK = re.compile(r"checkpoint:\s*(\d+)/(\d+)\s*evaluaciones\s*\(([\d.]+)\s*min\)")
# MULTILINE: sin el, `^` solo ancla al inicio del ARCHIVO y findall devuelve una
# sola hora, con lo que el tramo de tiempo quedaba indefinido y el avance en cero.
RX_HORA = re.compile(r"^(\d{2}):(\d{2}):(\d{2})\b", re.MULTILINE)
RX_ESC = re.compile(r"Ensamble robusto:\s*(\d+)\s*escenarios")


def _fino(txt: str, total: int) -> tuple[int, int, float] | None:
    """Avance ENTRE checkpoints, contando rollouts en el log.

    El primer checkpoint cae a las `--checkpoint_every` evaluaciones, que en una
    corrida de 4000 son horas. Cada rollout deja un bloque de costos con una linea
    `NPV TOTAL`, y el ensamble tiene N escenarios fijos, de modo que
    rollouts / N = politicas evaluadas. Da avance desde el primer minuto.
    """
    m = RX_ESC.search(txt)
    if not m:
        return None
    n_esc = int(m.group(1))
    n_roll = txt.count("NPV TOTAL")
    if not n_roll or not n_esc:
        return None
    horas = RX_HORA.findall(txt)
    if len(horas) < 2:
        return None

    def seg(h):
        return int(h[0]) * 3600 + int(h[1]) * 60 + int(h[2])

    dt = seg(horas[-1]) - seg(horas[0])
    if dt < 0:                      # el log cruzo la medianoche
        dt += 24 * 3600
    return n_roll // n_esc, total, dt / 60.0


def _del_log(log: Path) -> tuple[int, int, float] | None:
    """(hechas, total, minutos) de la ULTIMA linea de checkpoint del log."""
    if not log.exists():
        return None
    try:
        txt = log.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    ult = None
    for m in RX_CK.finditer(txt):
        ult = m
    if ult is None:
        return _fino(txt, 0)
    hechas, total, mins = int(ult.group(1)), int(ult.group(2)), float(ult.group(3))
    # Entre checkpoints el conteo fino avanza; se toma el mayor de los dos.
    f = _fino(txt, total)
    if f and f[0] > hechas:
        return f[0], total, f[2]
    return hechas, total, mins


def _del_ckpt(ck: Path) -> int | None:
    try:
        with ck.open("rb") as f:
            return int(pickle.load(f)["nfe"])
    except Exception:
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=Path("runs_weap/robust"))
    ap.add_argument("--total", type=int, default=0,
                    help="evaluaciones objetivo; 0 = leerlo del log")
    a = ap.parse_args()

    if not a.dir.exists():
        print(f"no existe {a.dir}")
        return 1

    # Una corrida por cada .log, .ckpt o .dat. El .log aparece de inmediato; el
    # checkpoint recien al primer volcado y el .dat al terminar, de modo que sin el
    # log una corrida nueva seria invisible durante horas.
    nombres = sorted({p.stem for p in a.dir.glob("*.ckpt")}
                     | {p.stem for p in a.dir.glob("*.dat")}
                     | {p.stem for p in a.dir.glob("*.log")})
    if not nombres:
        print(f"ninguna corrida en {a.dir}")
        return 0

    print(f"{'corrida':34s} {'estado':10s} {'hechas':>9s} {'avance':>7s} "
          f"{'transcurrido':>13s} {'falta (est.)':>13s}")
    tot_h = tot_f = 0
    for nm in nombres:
        ck, dat, log = (a.dir / f"{nm}.ckpt", a.dir / f"{nm}.dat",
                        a.dir / f"{nm}.log")
        info = _del_log(log)
        if dat.exists() and not ck.exists():
            n = info[0] if info else 0
            tt = info[1] if info else a.total
            mins = info[2] if info else 0.0
            print(f"{nm[:34]:34s} {'TERMINADA':10s} {n:9d} {'100%':>7s} "
                  f"{str(timedelta(minutes=round(mins))):>13s} {'-':>13s}")
            continue
        n = info[0] if info else (_del_ckpt(ck) or 0)
        tt = (info[1] if info else 0) or a.total
        mins = info[2] if info else 0.0
        frac = n / tt if tt else 0.0
        resta = (mins / frac - mins) if frac > 0 else float("nan")
        # Antiguedad del log: si deja de crecer, la corrida esta detenida. Se mira el
        # log y no el checkpoint, que solo se toca cada `checkpoint_every`.
        ref = log if log.exists() else ck
        edad = ((time.time() - ref.stat().st_mtime) / 60 if ref.exists()
                else float("nan"))
        estado = "corriendo" if edad == edad and edad < 10 else "SIN AVANCE"
        print(f"{nm[:34]:34s} {estado:10s} {n:9d} {100 * frac:6.1f}% "
              f"{str(timedelta(minutes=round(mins))):>13s} "
              f"{str(timedelta(minutes=round(resta))) if resta == resta else '?':>13s}")
        tot_h += n
        tot_f += tt
    if tot_f:
        print(f"\nconjunto: {tot_h}/{tot_f} evaluaciones ({100 * tot_h / tot_f:.1f} %)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
