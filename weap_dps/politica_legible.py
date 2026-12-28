# -*- coding: utf-8 -*-
"""
politica_legible.py — traduce una politica de red a una regla en palabras.

Con el frente h512 habia que ESTIMAR umbrales equivalentes: la red veia diez
variables y su frontera de decision era un hiperplano en diez dimensiones, de modo
que "el valor de SGI que activa la desaladora" no existia y solo cabia preguntar a
que valor cruza la salida dejando las otras nueve en su mediana.

Aqui no hace falta estimar nada. La red restringida ve DOS entradas —el SPI12 y una
bandera binaria— asi que su funcion de decision es, literalmente, una curva en una
variable para cada uno de los dos estados de la bandera. Se evalua sobre una grilla
fina de SPI y se lee donde cruza 0.5: sale la regla VERDADERA, no una aproximacion.

Eso permite tres cosas que el frente completo no permitia:

  · el umbral exacto de cada accion, traducible a milimetros acumulados;
  · ver si la politica aprendida es un UMBRAL o algo que la regla del decreto no
    puede expresar —una banda, o un comportamiento distinto una vez construida la
    obra—, que es donde estaria la ventaja medida sobre la enumeracion;
  · elegir politica segun que objetivo se priorice, con su regla escrita al lado.

Uso:
    python weap_dps/politica_legible.py --variante acu_completa
"""
from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DPS = Path(__file__).resolve().parents[1]
R = DPS / "runs_weap" / "restringido"
OBJ3 = ["J2_unmet_ap", "J4_supply_cost", "J3_agri_value"]
ETI = {"J2_unmet_ap": ("déficit de agua potable", 1e6, "hm³"),
       "J4_supply_cost": ("costo de abastecimiento", 1e9, "miles de millones CLP"),
       "J3_agri_value": ("producción agrícola", -1e9, "miles de millones CLP")}


def desempaquetar(P, N, M, K):
    W1 = P[:N * M].reshape(N, M)
    b1 = P[N * M:N * M + M]
    W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
    return W1, b1, W2, P[N * M + M + M * K:]


def salida(P, N, M, K, spi, banderas):
    """Salida sigmoide de cada lever sobre la grilla de SPI, con las banderas fijas.

    `banderas` trae un valor por bandera `built_*` del estado: una con dos levers,
    tres con las cuatro acciones. La politica es una curva en el SPI para CADA
    combinacion de obras ya construidas, y por eso se recorre combinacion por
    combinacion en vez de suponer una sola.
    """
    W1, b1, W2, b2 = desempaquetar(P, N, M, K)
    cols = [spi] + [np.full_like(spi, float(v)) for v in banderas]
    S = np.column_stack(cols)
    return 1.0 / (1.0 + np.exp(-(np.tanh(S @ W1 + b1) @ W2 + b2)))


def muestra_spi(cache: Path) -> np.ndarray:
    """El SPI12 tal como se presenta en las decisiones reales, no una grilla.

    Sin esto las reglas se leen mal: un corte en "SPI > -2.31" parece una condicion
    y en la practica es "siempre", porque ese valor se supera el 95% del tiempo. La
    frecuencia hay que calcularla sobre la distribucion EMPIRICA del indice en los
    12 escenarios, que esta corrida hacia lo seco —media -0.35— y no sobre la normal
    estandar.
    """
    if cache.exists():
        return np.load(cache)
    from weap_dps.decreto_sequia import construir, spi_de
    ctx = construir()
    t0, w = ctx["t0"], ctx["w"]
    v = [float(s[max(0, t0 + k * 26 - w):t0 + k * 26].sum())
         for s in ctx["series"] for k in range(66)]
    out = np.array([spi_de(x, ctx["ref_fija"]) for x in v])
    cache.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache, out)
    return out


def describir(spi: np.ndarray, pi: np.ndarray, mm) -> str:
    """La regla en palabras, leyendo donde la salida cruza 0.5."""
    on = pi > 0.5
    if on.all():
        return "siempre activa"
    if not on.any():
        return "nunca activa"
    # Tramos contiguos de activacion
    bordes = np.flatnonzero(np.diff(on.astype(int)) != 0)
    tramos = []
    ini = 0 if on[0] else None
    for b in bordes:
        if on[b] and not on[b + 1]:
            tramos.append((ini if ini is not None else 0, b))
            ini = None
        elif not on[b] and on[b + 1]:
            ini = b + 1
    if ini is not None:
        tramos.append((ini, len(on) - 1))
    partes = []
    for i, j in tramos:
        lo, hi = spi[i], spi[j]
        if i == 0:
            partes.append(f"SPI12 < {hi:+.2f}  ({mm(hi):.0f} mm o menos)")
        elif j == len(on) - 1:
            partes.append(f"SPI12 > {lo:+.2f}  ({mm(lo):.0f} mm o más)")
        else:
            partes.append(f"{lo:+.2f} < SPI12 < {hi:+.2f}  "
                          f"({mm(lo):.0f}-{mm(hi):.0f} mm)")
    return " o ".join(partes) + ("   [BANDA: no es un umbral]"
                                 if len(tramos) > 1 or
                                 (tramos and tramos[0][0] > 0 and
                                  tramos[0][1] < len(on) - 1) else "")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--variante", default="acu_completa")
    ap.add_argument("--spi_cache", type=Path,
                    default=DPS / "results" / "spi_decisiones_sow12.npy",
                    help="muestra del SPI12 en las decisiones; se genera si falta")
    ap.add_argument("--patron", default=None,
                    help="glob de los .dat; por omision <variante>_seed*.dat")
    a = ap.parse_args()

    fs = sorted(R.glob(a.patron or f"{a.variante}_seed*.dat"))
    if not fs:
        raise SystemExit(f"sin archivos para {a.variante} en {R}")
    V, A, meta = [], [], None
    for f in fs:
        d = pickle.load(open(f, "rb"))
        V.append(np.array([r[0] for r in d["result"]], float))
        A.append(np.array(d["all_objectives"], float))
        meta = d
    V, A = np.vstack(V), np.vstack(A)
    nombres = list(meta["objective_names"])
    estado, levers = list(meta["estado"]), list(meta["levers"])
    N, K = len(estado), len(levers)
    M = (V.shape[1] - K) // (N + K + 1)
    i7 = {n: i for i, n in enumerate(nombres)}

    F3 = np.column_stack([A[:, i7[o]] for o in OBJ3])
    nd = np.ones(len(F3), bool)
    for i in range(len(F3)):
        if np.any(np.all(F3 <= F3[i], axis=1) & np.any(F3 < F3[i], axis=1)):
            nd[i] = False
    V, A, F3 = V[nd], A[nd], F3[nd]
    print(f"{a.variante}: {len(V)} políticas no dominadas en 3 objetivos "
          f"| red {N}-{M}-{K} ({V.shape[1]} pesos)")
    print(f"estado: {', '.join(estado)}   levers: {', '.join(levers)}\n")

    ref = json.loads((DPS / "data_weap" / "reference" / "spi_gamma.json")
                     .read_text(encoding="utf-8"))["ventanas"]["spi_12"]
    from scipy import stats
    def mm(s):
        return float(stats.gamma.ppf(np.clip(stats.norm.cdf(s), 1e-9, 1 - 1e-9),
                                     ref["forma"], scale=ref["escala"]))

    spi = np.arange(-4.0, 3.0001, 0.005)
    emp = muestra_spi(a.spi_cache)
    print(f"muestra del SPI12 en las decisiones: {len(emp)} valores | "
          f"media {emp.mean():+.2f}  sd {emp.std():.2f}\n")

    # Percentil de cada politica en cada objetivo (0 = la mejor del frente)
    pct = np.column_stack([[100.0 * (F3[:, j] < F3[i, j]).mean()
                            for i in range(len(F3))] for j in range(3)])
    sel = {f"prioriza {ETI[o][0]}": int(np.argmin(F3[:, j]))
           for j, o in enumerate(OBJ3)}
    sel["equilibrada"] = int(np.argmin(pct.max(1)))

    for titulo, k in sel.items():
        print("=" * 78)
        print(f"{titulo.upper()}")
        for j, o in enumerate(OBJ3):
            nom, esc, uni = ETI[o]
            print(f"   {nom:26s} {F3[k, j]/esc:10.3f} {uni:24s} "
                  f"percentil {pct[k, j]:3.0f}")
        print()
        from itertools import product
        nb = N - 1                                  # cuantas banderas built_*
        # Solo los dos extremos: sin nada construido —donde se leen los gatillos de
        # construccion— y con todo construido —donde se lee la operacion—. Las
        # combinaciones intermedias son 2^nb - 2 y la mayoria no se alcanza, porque
        # el orden de construccion lo decide la propia politica.
        combos = ([(0,) * nb, (1,) * nb] if nb > 1 else [(0,), (1,)]) if nb else [()]
        for bs in combos:
            etq = ", ".join(f"{estado[i+1][6:]}={bs[i]}" for i in range(nb)) or "—"
            cab = ("antes de construir nada" if not any(bs)
                   else "con todas las obras ya construidas")
            print(f"   {cab}  ({etq})")
            pi = salida(V[k], N, M, K, spi, bs)
            pe = salida(V[k], N, M, K, emp, bs)
            for i, lev in enumerate(levers):
                f = 100.0 * (pe[:, i] > 0.5).mean()
                marca = ("  <- degenerada: equivale a 'nunca'" if f < 2 else
                         "  <- degenerada: equivale a 'siempre'" if f > 98 else "")
                print(f"      {lev:26s} activa el {f:5.1f} % de las decisiones"
                      f"{marca}")
                print(f"      {'':26s}   {describir(spi, pi[:, i], mm)}")
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
