# -*- coding: utf-8 -*-
"""
analisis_disparo.py — nivel 1: que observaba la politica cuando activo cada accion.

Lee el npz de estados_disparo.py y responde la pregunta concreta: con que valores
de las variables de observacion se encienden las acciones.

DOS DECISIONES DE METODO QUE CAMBIAN LO QUE SE LEE:

1. El disparo es la TRANSICION 0 -> 1, no "los anios en que la accion esta
   encendida". Tres de las cuatro acciones son infraestructura: una vez
   construida sigue encendida hasta 2059, de modo que promediar todos los anios
   activos describiria el estado del mundo DESPUES de construir, no el que
   motivo construir. Con 33 anios de decision, esa diferencia es casi todo.

2. No basta con el estado al activar: hay que contrastarlo contra el estado
   cuando la accion NO se activo. Una variable puede estar en valores extremos
   en el instante del disparo y estarlo tambien el resto del tiempo, y entonces
   no explica nada. El contraste se resume en el AUC: probabilidad de que un
   instante de disparo tenga un valor mas alto que un instante sin disparo.
   0.50 es no discriminar; 0.75 o 0.25 es una senal clara; cuanto mas lejos de
   0.50, mas informativa la variable.

Las banderas built_* del propio activo valen 0 por construccion en el instante
del disparo y su AUC es degenerado: se marcan y no se interpretan. Las de las
OTRAS acciones si informan, porque describen que infraestructura ya existia.

Uso:
    python weap_dps/analisis_disparo.py
    python weap_dps/analisis_disparo.py --npz results/estados_disparo_iter02.npz
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def auc(a: np.ndarray, b: np.ndarray) -> float:
    """P(x de `a` > y de `b`), por rangos; 0.5 = sin separacion."""
    if len(a) == 0 or len(b) == 0:
        return float("nan")
    todo = np.concatenate([a, b])
    r = np.empty(len(todo), float)
    orden = np.argsort(todo, kind="mergesort")
    t = todo[orden]
    i = 0
    while i < len(t):                      # rangos promedio en los empates
        j = i
        while j + 1 < len(t) and t[j + 1] == t[i]:
            j += 1
        r[orden[i:j + 1]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return (r[:len(a)].sum() - len(a) * (len(a) + 1) / 2.0) / (len(a) * len(b))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--accion", default=None, help="solo una accion")
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, PI, A = z["S"], z["PI"], z["A"]              # (pol, ctx, anio, ...)
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    ctx = [str(x) for x in z["ctx"]]
    anios = z["anios"]
    print(f"{a.npz}: {S.shape[0]} politicas x {S.shape[1]} contextos x "
          f"{S.shape[2]} anios | {int(z['discrepancias'])} discrepancias en "
          f"{int(z['decisiones'])} decisiones")

    # Transicion 0 -> 1. El primer anio cuenta como disparo si nace encendida.
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    trans = (A == 1) & (prev == 0)

    t_grid = np.arange(A.shape[2])[None, None, :]

    for k, nombre in enumerate(acc):
        if a.accion and a.accion not in nombre:
            continue
        T = trans[:, :, :, k]
        pares = T.any(axis=2)                       # (pol, ctx) que alguna vez activan
        # De todas las transiciones se toma la PRIMERA de cada par
        # politica-contexto: es la decision de construir. Las posteriores son
        # reencendidos de algo que ya existe —la regla R1 apaga la desaladora
        # costera mientras la completa esta encendida, y al soltarla vuelve— y
        # mezclarlas describiria dos decisiones distintas como si fueran una.
        primero = np.where(pares, T.argmax(axis=2), A.shape[2])
        D = np.zeros_like(T)
        p_i, c_i = np.where(pares)
        D[p_i, c_i, primero[p_i, c_i]] = True
        reenc = int(T.sum() - D.sum())
        # Grupo de contraste: los anios ANTERIORES al disparo, cuando la accion
        # seguia disponible y no se tomo. Usar todos los anios apagados mezclaria
        # ese estado con el posterior a construir, que es otro regimen.
        OFF = (t_grid < primero[:, :, None]) & (A[:, :, :, k] == 0)
        n_d = int(D.sum())
        print("\n" + "=" * 78)
        print(f"{nombre}")
        print("=" * 78)
        if n_d == 0:
            print("  nunca se activa")
            continue
        t_idx = np.where(D)[2]
        print(f"  primeras activaciones: {n_d} | pares politica-contexto que "
              f"activan: {100*pares.mean():.1f} % | anio mediano "
              f"{anios[int(np.median(t_idx))]}")
        print(f"  reencendidos posteriores (no se analizan aqui): {reenc}")
        print(f"  contraste: {int(OFF.sum())} anios-decision previos al disparo")
        margen = PI[:, :, :, k][D]
        print(f"  salida sigmoide al disparar: mediana {np.median(margen):.3f} "
              f"(p10 {np.percentile(margen,10):.3f}, p90 {np.percentile(margen,90):.3f})")
        print()
        print(f"  {'variable':<32} {'al disparar':>18} {'sin disparo':>18} {'AUC':>7}")
        print(f"  {'':<32} {'mediana [p25-p75]':>18} {'mediana [p25-p75]':>18} {'':>7}")
        propia = "built_" + nombre[4:]
        for v, nv in enumerate(est):
            x = S[:, :, :, v][D]
            y = S[:, :, :, v][OFF]
            x = x[np.isfinite(x)]; y = y[np.isfinite(y)]
            ix = f"{np.median(x):.2f} [{np.percentile(x,25):.2f}-{np.percentile(x,75):.2f}]"
            iy = f"{np.median(y):.2f} [{np.percentile(y,25):.2f}-{np.percentile(y,75):.2f}]"
            marca = "  <- 0 por construccion" if nv == propia else ""
            print(f"  {nv:<32} {ix:>18} {iy:>18} {auc(x,y):>7.2f}{marca}")

        # Cuando se activa en cada contexto: si el anio no cambia entre futuros,
        # la politica no esta reaccionando al clima sino programando una fecha.
        print()
        print("  anio mediano de activacion por contexto (solo donde activa):")
        filas = []
        for c, et in enumerate(ctx):
            tt = np.where(D[:, c])[1]
            if len(tt):
                filas.append((anios[int(np.median(tt))], 100 * D[:, c].any(axis=1).mean(), et))
        filas.sort()
        for y_, p_, et in filas[:4]:
            print(f"    {et:<28} {y_}   ({p_:.0f} % de politicas)")
        if len(filas) > 8:
            print(f"    {'...':<28}")
        for y_, p_, et in filas[-4:]:
            print(f"    {et:<28} {y_}   ({p_:.0f} % de politicas)")
        if filas:
            print(f"    rango entre contextos: {filas[0][0]} a {filas[-1][0]} "
                  f"({filas[-1][0]-filas[0][0]} anios)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
