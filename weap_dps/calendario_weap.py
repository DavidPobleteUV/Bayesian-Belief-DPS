# -*- coding: utf-8 -*-
"""
calendario_weap.py — los segundos de cada timestep, del indice del modelo.

WEAP usa 52 timesteps por anio hidrologico y NO todos son de 7 dias. Medido sobre
el indice de fechas del zarr (2014-04-02 a 2060-03-26, 2392 pasos):

    semana 39   8 dias en los 46 anios, siempre
    semana 48   8 dias solo en los 12 anios bisiestos, 7 en los otros 34
    resto       7 dias
    total       58 pasos de 8 dias, 2334 de 7

Convertir con 604 800 s fijos deja esos 58 pasos un 14 % holgados. Se nota donde
hay un tope expresado en caudal: los camiones operan contra sus 50 L/s y en un
paso de 8 dias entregan 34 560 m3 en vez de 30 240, lo que leido como caudal da
57.1 L/s y hace pensar que el tope es otro.

El vector NO se deriva de una regla reimplementada aqui: se lee del arreglo
`time` del zarr, que es la fuente, y se cachea en `data_weap/segundos_semana.npy`.
Asi no hay una segunda definicion del calendario que pueda divergir del modelo.

    python weap_dps/calendario_weap.py --zarr <ruta>     # regenera el cache
"""
from __future__ import annotations

import argparse
import logging
import os
from pathlib import Path

import numpy as np

logger = logging.getLogger(__name__)

SEC_7 = 604800.0
SEC_8 = 691200.0
CACHE = Path(__file__).resolve().parents[1] / "data_weap" / "segundos_semana.npy"

_VEC: np.ndarray | None = None


def generar(zarr_path: Path, salida: Path = CACHE) -> np.ndarray:
    """Extrae los segundos por timestep del arreglo `time` del zarr y los cachea."""
    import pandas as pd
    import zarr

    Z = zarr.open_group(str(zarr_path), mode="r")
    if "time" not in Z:
        raise KeyError(f"{zarr_path} no trae el arreglo `time`: sin el no se puede "
                       f"medir el largo de los timesteps.")
    t = pd.to_datetime(np.asarray(Z["time"][:]).astype("datetime64[ns]"))
    d = np.diff(t.values).astype("timedelta64[s]").astype(float)
    # El ultimo paso no tiene sucesor; se le da el largo del anterior del mismo
    # numero de semana, que es como se comporta el resto de la serie.
    sec = np.concatenate([d, [d[-52]]])
    largos = {int(round(x / 86400)): int(c) for x, c in
              zip(*np.unique(sec, return_counts=True))}
    logger.info("largos de timestep en dias: %s", largos)
    if set(largos) - {7, 8}:
        raise ValueError(f"Largos inesperados en {zarr_path}: {largos}. El resto "
                         f"del codigo asume pasos de 7 u 8 dias.")
    salida.parent.mkdir(parents=True, exist_ok=True)
    np.save(salida, sec)
    return sec


def segundos_por_semana(n_semanas: int, desfase: int = 0) -> np.ndarray:
    """(n_semanas,) con los segundos de cada timestep, desde `desfase`.

    Si el cache no existe se levanta FileNotFoundError. La version anterior
    devolvia 604 800 s para todo con un warning, y esa degradacion silenciosa
    costo medio dia de depuracion: dos copias del repo daban J3 y J4 distintos
    en el cuarto decimal, con todos los demas objetivos identicos bit a bit,
    porque a una le faltaba este archivo de 19 KB. El warning se pierde entre
    los cientos de lineas de una busqueda y el resultado sigue pareciendo valido.

    Para reproducir a proposito un resultado viejo, calculado sin el calendario,
    hay que pedirlo de forma explicita con DPS_CALENDARIO_7DIAS=1.
    """
    global _VEC
    if _VEC is None:
        if CACHE.exists():
            _VEC = np.load(CACHE)
        elif os.environ.get("DPS_CALENDARIO_7DIAS") == "1":
            logger.warning("DPS_CALENDARIO_7DIAS=1: se asumen timesteps de 7 dias "
                           "en todo el horizonte. Los topes expresados en caudal "
                           "quedan un 14 % holgados en los 58 pasos de 8 dias.")
            _VEC = np.array([])
        else:
            raise FileNotFoundError(
                f"Falta el calendario de WEAP en {CACHE}. Sin el no se sabe que "
                f"58 de los 2392 timesteps duran 8 dias y no 7, de modo que todo "
                f"tope expresado en caudal queda un 14 % holgado en esos pasos y "
                f"los costos y deficit salen mal sin aviso.\n"
                f"  regeneralo:  python -I -X utf8 weap_dps/calendario_weap.py "
                f"--zarr <ruta al zarr de entrenamiento>\n"
                f"  o copialo de otra copia del repo (son 19 KB y esta versionado).\n"
                f"  para reproducir a proposito un resultado viejo calculado con "
                f"semanas de 7 dias:  DPS_CALENDARIO_7DIAS=1")
    if _VEC.size == 0:
        return np.full(n_semanas, SEC_7)
    fin = desfase + n_semanas
    if fin > _VEC.size:
        raise IndexError(f"El calendario cubre {_VEC.size} pasos y se piden hasta "
                         f"{fin}. Regeneralo desde un zarr con ese horizonte.")
    return _VEC[desfase:fin].copy()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    ap = argparse.ArgumentParser()
    ap.add_argument("--zarr", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=CACHE)
    a = ap.parse_args()
    sec = generar(a.zarr, a.out)
    print(f"{len(sec)} timesteps -> {a.out}")
    print(f"  de 8 dias: {int((sec > SEC_7).sum())}   de 7: {int((sec <= SEC_7).sum())}")
    sem = (np.arange(len(sec)) % 52) + 1
    for s in sorted(set(sem[sec > SEC_7].tolist())):
        n = int(((sem == s) & (sec > SEC_7)).sum())
        print(f"  semana {s:2d} del anio: {n} de {int((sem == s).sum())} anios")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
