# -*- coding: utf-8 -*-
"""
figura_arquitectura_mlp.py — esquema del emulador WEAP_HydroMLP_Recursive.

Lo que la figura tiene que comunicar, y que un esquema generico de MLP no diria:

  1. NO es una red: son TRES subredes encadenadas, cada una de dos capas ocultas.
  2. La cascada es ESTRUCTURA IMPUESTA, no capacidad extra: la transmision y el
     suministro se predicen a partir del subterraneo y de los impulsores
     proximos a el (factor de bombeo, salinidad, ET), en vez de tener que
     descubrir esa dependencia desde los forzantes.
  3. Es RECURSIVO: las predicciones de nivel freatico vuelven como rezagos a la
     entrada del paso siguiente. Eso es lo que permite el rollout libre de 44
     anios, y tambien lo que obliga al recorte en la salida de las variables de
     rango acotado.

Anchos y conteos leidos del checkpoint de iter02 (h512).

Uso:
    python weap_dps/figura_arquitectura_mlp.py --lang en
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

AZUL, VERDE, NARANJA, MORADO = "#2874a6", "#16a085", "#d68910", "#8e44ad"
GRIS_B, GRIS_L = "#566573", "#eef2f5"

TX = {
    "es": {
        "tit": "Emulador WEAP_HydroMLP_Recursive: tres subredes encadenadas, "
               "dos capas ocultas cada una",
        "x": ("Entrada", "523 variables",
              "forzantes climaticos, demanda\ny acciones  ·  rezagos del estado"),
        "gw": ("gw_net", "523 -> 512 -> 256 -> 318",
               "estado subterraneo:\nalmacenamiento, nivel freatico,\nrecarga, interfaz salina"),
        "s1": ("stage1_net", "841 -> 512 -> 256 -> 6",
               "impulsores proximos al\nsubterraneo: factor de bombeo,\nsalinidad, evapotranspiracion"),
        "s2": ("stage2_net", "847 -> 512 -> 512 -> 111",
               "asignacion y resultado:\ntransmision, suministro,\ndeficit, produccion agricola"),
        "cat1": "[ X | GW ]", "cat2": "[ X | GW | etapa 1 ]",
        "rec": "recursivo: el nivel freatico predicho vuelve como rezago a la entrada de la semana siguiente",
        "clip": "recorte en la salida para las\nvariables de rango acotado",
        "gw2": "el estado subterraneo entra tambien a la etapa 2",
        "pie": "1.799.844 parametros, entrenados por gradiente sobre 949 corridas de WMS2Ma.\n"
               "Cada capa oculta lleva ReLU y dropout 0,2.  Paso semanal; 104 semanas de calentamiento.",
    },
    "en": {
        "tit": "WEAP_HydroMLP_Recursive emulator: three chained sub-networks, "
               "two hidden layers each",
        "x": ("Input", "523 features",
              "climate forcings, demand\nand actions  ·  state lags"),
        "gw": ("gw_net", "523 -> 512 -> 256 -> 318",
               "groundwater state:\nstorage, depth to water table,\nrecharge, saline interface"),
        "s1": ("stage1_net", "841 -> 512 -> 256 -> 6",
               "drivers proximal to groundwater:\npump factor, salinity,\nevapotranspiration"),
        "s2": ("stage2_net", "847 -> 512 -> 512 -> 111",
               "allocation and outcome:\ntransmission, supply,\nunmet demand, crop production"),
        "cat1": "[ X | GW ]", "cat2": "[ X | GW | stage 1 ]",
        "rec": "recursive: predicted water table returns as a lag in next week's input",
        "clip": "output clipping for\nrange-bounded variables",
        "gw2": "the groundwater state also feeds stage 2",
        "pie": "1,799,844 parameters, gradient-trained on 949 WMS2Ma runs.\n"
               "Every hidden layer carries ReLU and dropout 0.2.  Weekly step; 104-week warm-up.",
    },
}


def caja(ax, x, y, w, h, color, tit, sub, pie, fs=11):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                boxstyle="round,pad=0.010,rounding_size=0.025",
                                fc=GRIS_L, ec=color, lw=1.8, zorder=2))
    ax.text(x, y + h / 2 - .06, tit, ha="center", va="top", fontsize=fs,
            weight="bold", color=color, zorder=3)
    ax.text(x, y + h / 2 - .145, sub, ha="center", va="top", fontsize=8.6,
            color="#1a1a1a", family="monospace", zorder=3)
    ax.text(x, y - h / 2 + .045, pie, ha="center", va="bottom", fontsize=7.9,
            color=GRIS_B, linespacing=1.45, zorder=3)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    T = TX[a.lang]
    if a.out is None:
        a.out = Path("results/figuras/M2_arquitectura_emulador"
                     + ("" if a.lang == "es" else "_en") + ".png")

    fig, ax = plt.subplots(figsize=(14.2, 6.4))
    Y, H = 0.54, 0.40
    xs = [0.085, 0.315, 0.565, 0.825]
    ws = [0.145, 0.190, 0.200, 0.215]
    for x, w, clave, col in zip(xs, ws, ("x", "gw", "s1", "s2"),
                                (AZUL, VERDE, NARANJA, MORADO)):
        caja(ax, x, Y, w, H, col, *T[clave])

    # Flechas y nodos de concatenacion.
    for i in range(3):
        x0 = xs[i] + ws[i] / 2
        x1 = xs[i + 1] - ws[i + 1] / 2
        ax.add_patch(FancyArrowPatch((x0 + .006, Y), (x1 - .006, Y),
                                     arrowstyle="-|>", mutation_scale=16,
                                     color="#7f8c8d", lw=1.6, zorder=2))
        if i:
            ax.text((x0 + x1) / 2, Y + .045, T["cat1" if i == 1 else "cat2"],
                    ha="center", fontsize=8.2, color="#1a1a1a",
                    family="monospace",
                    bbox=dict(boxstyle="round,pad=0.25", fc="white",
                              ec="#c8d4e0", lw=.8))

    # La salida de gw_net alimenta TAMBIEN a stage2_net, no solo a stage1_net.
    ax.add_patch(FancyArrowPatch((xs[1], Y - H / 2 - .012), (xs[3], Y - H / 2 - .012),
                                 connectionstyle="arc3,rad=-0.34", color=VERDE,
                                 lw=1.3, ls=(0, (5, 3)), arrowstyle="-|>",
                                 mutation_scale=13, zorder=2))
    ax.text((xs[1] + xs[3]) / 2, Y - H / 2 - .225, T["gw2"], ha="center",
            fontsize=8.4, color=VERDE)

    # Realimentacion recursiva.
    ax.add_patch(FancyArrowPatch((xs[1], Y + H / 2 + .008), (xs[0], Y + H / 2 + .008),
                                 connectionstyle="arc3,rad=0.42", color="#c0392b",
                                 lw=1.7, ls="--", arrowstyle="-|>",
                                 mutation_scale=14, zorder=2))
    ax.text(.225, Y + H / 2 + .20, T["rec"], ha="center", va="center",
            fontsize=8.6, color="#c0392b")

    ax.text(xs[0], Y - H / 2 - .055, T["clip"], ha="center", va="top",
            fontsize=7.8, color=VERDE, style="italic", linespacing=1.4)
    ax.text(.5, .035, T["pie"], ha="center", va="center", fontsize=9,
            color="#1a1a1a", linespacing=1.55)

    ax.set_xlim(0, 1); ax.set_ylim(0, 1.02)
    ax.axis("off")
    fig.suptitle(T["tit"], fontsize=12.5, weight="bold", y=0.985)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=175)
    plt.close(fig)
    print(f"figura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
