# -*- coding: utf-8 -*-
"""
figura_pathways.py — diagrama de pathways de las acciones del frente.

Formato estandar de la literatura de pathways adaptativos (Trindade et al. 2017;
Gold et al. 2019, 2022): el eje horizontal es el tiempo, cada fila es una opcion,
el sombreado detras es la FRECUENCIA con que la opcion esta activada en el
conjunto de estados del mundo, y la marca senala el anio MEDIANO en que se
dispara. Aqui la frecuencia se toma sobre los pares politica-SOW, de modo que el
sombreado describe al frente completo y no a una politica elegida a dedo.

Panel izquierdo: el pathway agregado sobre los 30 SOWs. Responde "que construye
el frente y cuando".

Panel derecho: el mismo anio mediano de disparo desagregado por clima, con los
5 climas ORDENADOS por su SPI-24 medio, de mas seco a mas humedo. Responde la
pregunta que el panel izquierdo esconde: si el disparo se corre en el tiempo
segun el futuro, la politica es adaptativa; si la fila es vertical, esa accion
es un calendario fijo con otro nombre. En iter02 las dos cosas conviven, y el
contraste entre filas es el resultado.

El disparo es la PRIMERA activacion de cada par politica-SOW, no cualquier
transicion: los reencendidos posteriores son la regla R1 soltando la desaladora
costera, no decisiones de construir. Ver analisis_disparo.py.

Uso:
    python weap_dps/figura_pathways.py
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

ETIQUETAS = {
    "act_nuevo_pozo_a_5km": "Pozo nuevo a 5 km",
    "act_desalacion_completa": "Desalacion completa",
    "act_desalacion_costera": "Desalacion costera",
    "act_acuerdo": "Acuerdo de transferencia",
}
COLORES = {
    "act_nuevo_pozo_a_5km": "#2874a6",
    "act_desalacion_completa": "#c0392b",
    "act_desalacion_costera": "#16a085",
    "act_acuerdo": "#d68910",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--out", type=Path,
                    default=Path("results/figuras/C2_pathways_iter02.png"))
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, A = z["S"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    ctx = [str(x) for x in z["ctx"]]
    anios = np.asarray(z["anios"])
    i_spi = est.index("spi_24")

    # Primera activacion por par politica-SOW.
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    trans = (A == 1) & (prev == 0)

    # Orden de las filas: por anio mediano de disparo, el orden en que el frente
    # despliega las opciones. Es la convencion de los pathway diagrams.
    med, prim = {}, {}
    for k, n in enumerate(acc):
        T = trans[:, :, :, k]
        hay = T.any(axis=2)
        p = np.where(hay, T.argmax(axis=2), -1)
        prim[n] = p
        med[n] = np.median(p[hay])
    orden = sorted(acc, key=lambda n: med[n])

    # Climas ordenados por SPI-24 medio: de mas seco a mas humedo.
    grupos = {}
    for c, et in enumerate(ctx):
        m = re.search(r"clim(\d+)", et)
        grupos.setdefault("clim" + m.group(1) if m else "verificacion", []).append(c)
    sequedad = {g: float(np.nanmean(S[:, cs, :, i_spi])) for g, cs in grupos.items()}
    g_orden = sorted(grupos, key=lambda g: sequedad[g])

    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13.4, 4.4),
                                  gridspec_kw={"width_ratios": [1.5, 1]})

    for fila, n in enumerate(orden):
        k = acc.index(n)
        col = COLORES[n]
        cm = LinearSegmentedColormap.from_list(n, ["#ffffff", col])
        frec = A[:, :, :, k].mean(axis=(0, 1))          # fraccion activa por anio
        ax.imshow(frec[None, :], aspect="auto", cmap=cm, vmin=0, vmax=1,
                  extent=[anios[0] - .5, anios[-1] + .5, fila - .38, fila + .38])
        p = prim[n][prim[n] >= 0]
        q1, q2, q3 = np.percentile(anios[p], [25, 50, 75])
        ax.plot([q1, q3], [fila, fila], color="#1a1a1a", lw=1.3, solid_capstyle="butt")
        ax.plot([q2], [fila], "o", color="#1a1a1a", ms=5.5, zorder=3)

    ax.set_yticks(range(len(orden)))
    ax.set_yticklabels([ETIQUETAS[n] for n in orden], fontsize=8.5)
    ax.set_ylim(len(orden) - .5, -.5)
    ax.set_xlim(anios[0] - .5, anios[-1] + .5)
    ax.set_xlabel("anio", fontsize=9)
    ax.set_title("Pathway del frente sobre los 30 SOWs\n"
                 "sombreado: fraccion de pares politica-SOW con la opcion activa; "
                 "punto: anio mediano de disparo", fontsize=9, weight="bold")
    # La costera se aclara con los anios y eso no es un artefacto: la regla R1 la
    # apaga mientras la completa esta encendida. Se anota la fraccion final para
    # que el degradado no se lea como "se desconstruye".
    for fila, n in enumerate(orden):
        k = acc.index(n)
        f0, f1 = A[:, :, 0, k].mean(), A[:, :, -1, k].mean()
        ax.text(anios[-1] - .8, fila - .18, f"{f0:.0%} -> {f1:.0%}", fontsize=7,
                ha="right", va="center",
                color="#1a1a1a" if f1 < .55 else "#ffffff")

    # Panel derecho: una fila por clima, ordenadas de mas seco a mas humedo, con
    # las cuatro opciones encima. Asi la adaptatividad se lee como el
    # DESPLAZAMIENTO de un mismo marcador al bajar por las filas.
    for i, g in enumerate(g_orden):
        for fila, n in enumerate(orden):
            p = prim[n][:, grupos[g]]
            p = p[p >= 0]
            if len(p) == 0:
                continue
            y = i + (fila - (len(orden) - 1) / 2) * 0.16
            q1, q2, q3 = np.percentile(anios[p], [25, 50, 75])
            ax2.plot([q1, q3], [y, y], color=COLORES[n], lw=1.2, alpha=.5)
            ax2.plot([q2], [y], "o", color=COLORES[n], ms=4.6,
                     label=ETIQUETAS[n] if i == 0 else None)

    ax2.set_yticks(range(len(g_orden)))
    ax2.set_yticklabels([f"{g}  (SPI24 {sequedad[g]:+.2f})" for g in g_orden],
                        fontsize=8)
    ax2.set_ylim(len(g_orden) - .5, -.5)
    ax2.set_xlim(anios[0] - .5, anios[0] + 24)
    ax2.set_xlabel("anio mediano de disparo (barra: p25-p75)", fontsize=9)
    ax2.set_title("Por clima, de mas seco (arriba) a mas humedo\n"
                  "columna alineada = calendario fijo; marcador corrido = adaptativa",
                  fontsize=8.5, weight="bold")
    ax2.legend(fontsize=7, frameon=False, loc="lower right", ncol=1)

    for e in (ax, ax2):
        e.tick_params(labelsize=8)
        e.spines[["top", "right"]].set_visible(False)
        e.grid(axis="x", alpha=.25, lw=.6)

    fig.suptitle("Robust DPS iter02 — pathways de activacion de las 307 politicas "
                 "no dominadas", fontsize=11.5, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=170)
    plt.close(fig)
    print(f"figura: {a.out}")

    print("\nSPI-24 medio por clima (orden del panel derecho):")
    for g in g_orden:
        print(f"  {g:<14} {sequedad[g]:+.2f}")
    print("\nanio mediano de disparo por clima (y % de pares que activan):")
    print(f"  {'clima':<14} " + " ".join(f"{ETIQUETAS[n][:11]:>13}" for n in orden))
    for g in g_orden:
        cel = []
        for n in orden:
            p = prim[n][:, grupos[g]]
            cel.append(f"{int(np.median(anios[p[p>=0]]))} ({100*(p>=0).mean():.0f}%)"
                       if (p >= 0).any() else "-")
        print(f"  {g:<14} " + " ".join(f"{c:>13}" for c in cel))

    print("\nanio mediano de disparo y rango entre climas:")
    for n in orden:
        p = prim[n]
        porc = 100 * (p >= 0).mean()
        meds = [np.median(anios[p[:, grupos[g]][p[:, grupos[g]] >= 0]])
                for g in g_orden if (p[:, grupos[g]] >= 0).any()]
        print(f"  {ETIQUETAS[n]:<26} {anios[int(med[n])]}  "
              f"activa en {porc:.0f} % de los pares  "
              f"rango entre climas {int(min(meds))}-{int(max(meds))} "
              f"({int(max(meds)-min(meds))} anios)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
