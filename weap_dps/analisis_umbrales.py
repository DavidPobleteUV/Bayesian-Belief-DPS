# -*- coding: utf-8 -*-
"""
analisis_umbrales.py — nivel 2: umbral equivalente por variable de observacion.

El nivel 1 (analisis_disparo.py) describe QUE estado habia cuando cada accion se
encendio. No da un umbral, porque la politica es una red 10 -> 14 -> 4 y la
decision depende de la combinacion de las diez variables. Este nivel construye
el umbral que falta, con un supuesto explicito:

    manteniendo las otras nueve variables en su mediana, a que valor de esta
    variable la salida sigmoide de la accion cruza 0.5.

Ese numero SI es un umbral, pero condicionado: vale para el estado tipico previo
al disparo, no en general. Dos politicas con umbrales distintos pueden decidir
igual si sus demas variables difieren. Por eso se reporta la DISTRIBUCION del
umbral sobre las 307 politicas del frente, no un valor unico, y se informa en
que fraccion de ellas la salida ni siquiera cruza dentro del rango observado
—ahi la variable no manda, por mucho que el nivel 1 la muestre separada—.

Las tres banderas built_* son binarias y no admiten umbral: para ellas se
reporta el salto de la salida al pasar de 0 a 1.

Se analiza la salida CRUDA de la sigmoide, antes de la regla R1 del catalogo
(que apaga la desaladora costera mientras la completa esta encendida). Es lo
correcto aqui: R1 es una restriccion del catalogo de acciones, no parte de la
funcion de decision aprendida, y mezclarlas atribuiria a la politica un
comportamiento que le impone el catalogo.

Los pesos se leen del frente y se VERIFICAN contra las salidas que guardo
estados_disparo.py: si la reconstruccion no reproduce PI, el umbral no
significaria nada.

Uso:
    python weap_dps/analisis_umbrales.py --accion costera acuerdo
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.analyze_pareto import load as load_fronts  # noqa: E402


def desempaquetar(P: np.ndarray, N: int, K: int):
    M = (len(P) - K) // (N + 1 + K)
    W1 = P[:N * M].reshape(N, M)
    b1 = P[N * M:N * M + M]
    W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
    b2 = P[N * M + M + M * K:]
    return W1, b1, W2, b2


def salida(s: np.ndarray, W1, b1, W2, b2) -> np.ndarray:
    """s: (..., N) -> (..., K). Replica policy_fn de pipe_simulation_weap."""
    return 1.0 / (1.0 + np.exp(-(np.tanh(s @ W1 + b1) @ W2 + b2)))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--pareto_dir", type=Path, default=Path("results/iter02_frente"))
    ap.add_argument("--accion", nargs="+", default=["costera", "acuerdo"])
    ap.add_argument("--puntos", type=int, default=801)
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, PI, A = z["S"], z["PI"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    idx = z["idx_front"]
    N, K = len(est), len(acc)

    seeds, F, V, *_ = load_fronts(a.pareto_dir)
    Vall = np.vstack([V[s] for s in seeds])
    P = Vall[idx]
    if len(P) != S.shape[0]:
        print(f"ERROR: {len(P)} juegos de pesos para {S.shape[0]} politicas")
        return 1

    # Verificacion: los pesos deben reproducir las salidas ya guardadas.
    rng = np.random.default_rng(0)
    err = 0.0
    for j in rng.choice(S.shape[0], size=min(40, S.shape[0]), replace=False):
        W = desempaquetar(P[j], N, K)
        err = max(err, np.nanmax(np.abs(salida(S[j], *W)[..., :K] - PI[j])))
    print(f"verificacion de pesos: error maximo {err:.2e} en 40 politicas "
          f"({'OK' if err < 1e-5 else 'REVISAR'})")
    if err >= 1e-5:
        return 1

    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    trans = (A == 1) & (prev == 0)
    t_grid = np.arange(A.shape[2])[None, None, :]

    for nombre in a.accion:
        k = next(i for i, n in enumerate(acc) if nombre in n)
        T = trans[:, :, :, k]
        hay = T.any(axis=2)
        primero = np.where(hay, T.argmax(axis=2), A.shape[2])
        OFF = (t_grid < primero[:, :, None]) & (A[:, :, :, k] == 0)

        print("\n" + "=" * 78)
        print(f"{acc[k]}  -  umbral equivalente, resto de variables en su mediana")
        print("=" * 78)

        # Rango de barrido: el rango OBSERVADO de cada variable, para no
        # extrapolar la red fuera de donde vio datos.
        lo = np.array([np.nanpercentile(S[:, :, :, v], 1) for v in range(N)])
        hi = np.array([np.nanpercentile(S[:, :, :, v], 99) for v in range(N)])

        usable = [j for j in range(S.shape[0]) if OFF[j].sum() >= 5]
        print(f"  politicas con al menos 5 anios previos al disparo: "
              f"{len(usable)} de {S.shape[0]}")
        print()
        print(f"  {'variable':<26} {'cruza en':>9} {'umbral mediano':>22} {'sentido':>10}")
        print(f"  {'':<26} {'% pol.':>9} {'[p25 - p75]':>22} {'':>10}")

        for v, nv in enumerate(est):
            if nv.startswith("built_"):
                continue
            umbrales, sentidos = [], []
            grid = np.linspace(lo[v], hi[v], a.puntos)
            for j in usable:
                base = np.nanmedian(S[j][OFF[j]], axis=0)
                M = np.repeat(base[None, :], a.puntos, axis=0)
                M[:, v] = grid
                y = salida(M, *desempaquetar(P[j], N, K))[:, k] - 0.5
                sg = np.sign(y)
                cambios = np.where(sg[:-1] * sg[1:] < 0)[0]
                if len(cambios) == 0:
                    continue
                i0 = cambios[0]
                # interpolacion lineal entre los dos puntos que encierran el cruce
                x0, x1, y0, y1 = grid[i0], grid[i0 + 1], y[i0], y[i0 + 1]
                umbrales.append(x0 - y0 * (x1 - x0) / (y1 - y0))
                sentidos.append(1 if y1 > y0 else -1)
            if not umbrales:
                print(f"  {nv:<26} {0.0:>8.0f}% {'no cruza en el rango':>22} {'-':>10}")
                continue
            u = np.array(umbrales)
            pct = 100 * len(u) / len(usable)
            sube = 100 * np.mean(np.array(sentidos) > 0)
            sent = ("sube" if sube > 80 else "baja" if sube < 20
                    else f"mixto {sube:.0f}% sube")
            txt = f"{np.median(u):+.2f} [{np.percentile(u,25):+.2f} - {np.percentile(u,75):+.2f}]"
            print(f"  {nv:<26} {pct:>8.0f}% {txt:>22} {sent:>10}")

        print()
        print("  banderas binarias: salto de la salida al pasar de 0 a 1")
        for v, nv in enumerate(est):
            if not nv.startswith("built_"):
                continue
            d = []
            for j in usable:
                base = np.nanmedian(S[j][OFF[j]], axis=0)
                W = desempaquetar(P[j], N, K)
                m0, m1 = base.copy(), base.copy()
                m0[v], m1[v] = 0.0, 1.0
                d.append(salida(m1, *W)[k] - salida(m0, *W)[k])
            d = np.array(d)
            cambia = 100 * np.mean(np.abs(d) > 0.25)
            print(f"  {nv:<26} {np.median(d):+.3f} "
                  f"[{np.percentile(d,25):+.3f} - {np.percentile(d,75):+.3f}]"
                  f"   cambia la decision en {cambia:.0f} % de las politicas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
