# -*- coding: utf-8 -*-
"""
figura_arquitectura.py — esquema CONCEPTUAL de la politica del DPS.

No dibuja los 14 nodos ocultos ni las 214 conexiones: eso no es lo que hay que
comunicar. Dibuja la CADENA DE FUNCIONES, con la forma de cada una a la vista,
para que se lea de un golpe que:

  · la combinacion lineal no acota nada,
  · tanh acota a [-1, 1] y se aplana en los extremos (de ahi la saturacion que
    aparece en los resultados),
  · la sigmoide entrega un numero entre 0 y 1,
  · y el umbral de 0.5 convierte ese numero en la decision de operar o no.

Incluye tambien la realimentacion: tres de las diez entradas son las propias
decisiones pasadas, `built_k = max(built_k, act_k)`, irreversibles. El acuerdo no
tiene bandera y por eso no tiene memoria.

Uso:
    python weap_dps/figura_arquitectura.py
    python weap_dps/figura_arquitectura.py --lang en
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

AZUL, VERDE, NARANJA, MORADO = "#2874a6", "#16a085", "#d68910", "#8e44ad"
GRIS_B, GRIS_L = "#566573", "#eef2f5"

TX = {
    "es": {
        "titulo": "La politica del DPS: del estado observado a la decision de operar",
        "b1": ("Estado observado", "10 variables",
               "3 indices SGI  ·  2 indices SPI\ndeficit APR  ·  fraccion camiones\n"
               "3 banderas de obra construida"),
        "b2": ("Combinacion lineal", "W1 s + b1", "10 -> 14\nsin acotar"),
        "b3": ("tanh", "", "acota a [-1, 1]\ny se aplana en los extremos"),
        "b4": ("Combinacion lineal", "W2 h + b2", "14 -> 4\nuna por accion"),
        "b5": ("sigmoide", "", "entrega un numero\nentre 0 y 1"),
        "b6": ("Decision", "umbral 0,5",
               "> 0,5  ->  operar la accion\n<= 0,5  ->  no operar"),
        "acciones": "4 acciones:  desalacion costera  ·  desalacion completa\n"
                    "pozo a 5 km  ·  acuerdo de transferencia",
        "realim": "realimentacion al anio siguiente:  built_k = max(built_k, act_k),  irreversible\n"
                  "el acuerdo no tiene bandera, y por eso la politica no recuerda si lo activo",
        "pie": "214 parametros ajustables (154 + 60), todos acotados en [-3, +3].\n"
               "No se entrenan con gradiente: los busca el algoritmo evolutivo multiobjetivo.",
        "opera": "operar",
        "noopera": "no operar",
    },
    "en": {
        "titulo": "The DPS policy: from observed state to the decision to operate",
        "b1": ("Observed state", "10 variables",
               "3 SGI indices  ·  2 SPI indices\nunmet demand  ·  truck share\n"
               "3 already-built flags"),
        "b2": ("Linear combination", "W1 s + b1", "10 -> 14\nunbounded"),
        "b3": ("tanh", "", "bounds to [-1, 1]\nand flattens at the extremes"),
        "b4": ("Linear combination", "W2 h + b2", "14 -> 4\none per action"),
        "b5": ("sigmoid", "", "returns a number\nbetween 0 and 1"),
        "b6": ("Decision", "threshold 0.5",
               "> 0.5  ->  operate the action\n<= 0.5  ->  do not operate"),
        "acciones": "4 actions:  coastal desalination  ·  full desalination\n"
                    "well at 5 km  ·  transfer agreement",
        "realim": "feedback to the next year:  built_k = max(built_k, act_k),  irreversible\n"
                  "the agreement has no flag, so the policy does not remember activating it",
        "pie": "214 adjustable parameters (154 + 60), all bounded in [-3, +3].\n"
               "Not gradient-trained: searched by the multiobjective evolutionary algorithm.",
        "opera": "operate",
        "noopera": "do not operate",
    },
}


def caja(ax, x, y, w, h, color, titulo, sub, pie, fs=10):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.012,rounding_size=0.03",
                                fc=GRIS_L, ec=color, lw=1.6, zorder=2))
    ax.text(x, y + h / 2 - .075, titulo, ha="center", va="top", fontsize=fs,
            weight="bold", color=color, zorder=3)
    if sub:
        ax.text(x, y + h / 2 - .175, sub, ha="center", va="top", fontsize=9,
                color="#1a1a1a", family="monospace", zorder=3)
    if pie:
        ax.text(x, y - h / 2 + .055, pie, ha="center", va="bottom", fontsize=7.8,
                color=GRIS_B, linespacing=1.45, zorder=3)


def curva(ax, x, y, w, h, f, color, ylim, umbral=None, T=None):
    """Dibuja la forma de la funcion dentro de una caja, en coordenadas de ejes."""
    t = np.linspace(-5, 5, 200)
    v = f(t)
    xs = x + (t / 5) * (w / 2)
    ys = y + (v - np.mean(ylim)) / (ylim[1] - ylim[0]) * h
    ax.plot(xs, ys, color=color, lw=2.0, zorder=4)
    ax.plot([x - w / 2, x + w / 2], [y, y], color="#aab7c4", lw=.7, zorder=3)
    if umbral is not None:
        yu = y + (umbral - np.mean(ylim)) / (ylim[1] - ylim[0]) * h
        ax.plot([x - w / 2, x + w / 2], [yu, yu], color="#c0392b", lw=1.1,
                ls="--", zorder=5)
        ax.fill_between(xs, yu, ys, where=(ys > yu), color="#c0392b", alpha=.16,
                        zorder=3)
        ax.text(x + w / 2 + .012, yu, "0,5" if T == "es" else "0.5", fontsize=7.5,
                color="#c0392b", va="center", ha="left", zorder=5)
    for val, lab in ((ylim[0], f"{ylim[0]:g}"), (ylim[1], f"{ylim[1]:g}")):
        yy = y + (val - np.mean(ylim)) / (ylim[1] - ylim[0]) * h
        ax.text(x - w / 2 - .012, yy, lab, fontsize=7.5, color=GRIS_B,
                va="center", ha="right", zorder=5)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    T = TX[a.lang]
    if a.out is None:
        a.out = Path("results/figuras/M1_arquitectura_politica"
                     + ("" if a.lang == "es" else "_en") + ".png")

    fig, ax = plt.subplots(figsize=(14.6, 5.6))
    W, H, Y = 0.148, 0.46, 0.55
    xs = np.linspace(0.085, 0.915, 6)
    cols = [AZUL, GRIS_B, VERDE, GRIS_B, NARANJA, "#c0392b"]

    for i, (x, clave) in enumerate(zip(xs, ("b1", "b2", "b3", "b4", "b5", "b6"))):
        tit, sub, pie = T[clave]
        caja(ax, x, Y, W, H, cols[i], tit, sub, pie)
        if i:
            ax.add_patch(FancyArrowPatch((xs[i - 1] + W / 2 + .004, Y),
                                         (x - W / 2 - .004, Y),
                                         arrowstyle="-|>", mutation_scale=15,
                                         color="#7f8c8d", lw=1.5, zorder=2))

    # Las formas de las dos no linealidades, dentro de sus cajas.
    curva(ax, xs[2], Y - .035, W * .62, H * .30, np.tanh, VERDE, (-1, 1))
    curva(ax, xs[4], Y - .035, W * .62, H * .30,
          lambda t: 1 / (1 + np.exp(-t)), NARANJA, (0, 1), umbral=.5, T=a.lang)

    ax.text(xs[5], Y - H / 2 - .085, T["acciones"], ha="center", va="top",
            fontsize=8.2, color="#1a1a1a", linespacing=1.5)

    # Realimentacion de las banderas de obra construida.
    ax.add_patch(FancyArrowPatch((xs[5], Y + H / 2 + .01), (xs[0], Y + H / 2 + .01),
                                 connectionstyle="arc3,rad=0.22", color=MORADO,
                                 lw=1.6, ls="--", arrowstyle="-|>",
                                 mutation_scale=14, zorder=2))
    # El texto va DEBAJO del arco, en la franja vacia entre el arco y las cajas.
    ax.text(.5, Y + H / 2 + .125, T["realim"], ha="center", va="center",
            fontsize=8.4, color=MORADO, linespacing=1.5)

    ax.text(.5, .045, T["pie"], ha="center", va="center", fontsize=9,
            color="#1a1a1a", linespacing=1.5)

    ax.set_xlim(0, 1); ax.set_ylim(0, 1.08)
    ax.axis("off")
    fig.suptitle(T["titulo"], fontsize=13, weight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=175)
    plt.close(fig)
    print(f"figura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
