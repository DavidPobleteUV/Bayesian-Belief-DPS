# -*- coding: utf-8 -*-
"""
figura_acuerdo_sequia.py — por que el acuerdo se apaga en las sequias severas.

El resumen de reglas mostro el COMPORTAMIENTO: el acuerdo se activa por ENCIMA
de sus umbrales en el 82-93 % de las politicas, es decir fuera del 20-30 % de
anios mas secos. El mecanismo quedaba por verificar, y hay dos candidatos que la
figura separa:

  (a) DISPONIBILIDAD. El acuerdo no produce agua nueva, reasigna agua de riego.
      En sequia severa esa agua tampoco esta, de modo que el volumen cedido
      deberia CAER con la sequia.
  (b) COSTO DE OPORTUNIDAD. En un anio seco cada metro cubico quitado al riego
      cuesta mas produccion perdida, de modo que la perdida POR METRO CUBICO
      deberia SUBIR con la sequia.

Los dos efectos apuntan en la misma direccion —apagar el acuerdo— pero son
distinguibles, y saber cual domina cambia el mensaje de gestion: si domina (a),
el instrumento simplemente se agota; si domina (b), sigue disponible pero se
vuelve caro y es una decision de equidad, no de hidrologia.

Datos: los pares de `balance_acuerdo.py`, que aislan el acuerdo comparando una
corrida con SOLO el acuerdo contra su gemela sin acciones (mismo clima y misma
demanda). Son volumenes y perdidas de WMS2Ma, no del emulador.

Uso:
    python weap_dps/figura_acuerdo_sequia.py --lang en
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import zarr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.config_weap import (ACUERDO_TARIFA_AGRICULTOR,  # noqa: E402
                                  WARMUP_WEEKS)
from weap_dps.scenario_builder import SUBCUENCAS  # noqa: E402

ZARR = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_HydroMLP_RecursiveGW"
            r"\data\_v3_900_fix2050\weap_weekly_merged.zarr")
WPY = 52
TX = {
    "es": {"sup": "Por que el acuerdo se apaga en las sequias severas",
           "x": "precipitacion media del periodo de decision (mm/anio)",
           "y1": "volumen cedido por el acuerdo\n(Mm3 en 33 anios)",
           "y2": "perdida de produccion por metro cubico cedido\n(CLP/m3)",
           "t1": "(a) Disponibilidad: cuanta agua hay para ceder",
           "t2": "(b) Costo de oportunidad: cuanto cuesta cederla",
           "tar": "compensacion al agricultor: {v:,.0f} CLP/m3",
           "sobre": "{n} de {t} corridas ({p:.0f} %) quedan POR ENCIMA: el agricultor pierde",
           "pie": "Cada punto es una corrida con SOLO el acuerdo activo, contra su "
                  "gemela sin acciones (mismo clima y demanda).\nVolumenes y perdidas "
                  "del modelo de referencia WMS2Ma, no del emulador.  rho = "
                  "correlacion de Spearman."},
    "en": {"sup": "Why the agreement switches off in severe droughts",
           "x": "mean precipitation over the decision period (mm/year)",
           "y1": "volume transferred by the agreement\n(Mm3 over 33 years)",
           "y2": "production loss per cubic metre transferred\n(CLP/m3)",
           "t1": "(a) Availability: how much water there is to transfer",
           "t2": "(b) Opportunity cost: what transferring it costs",
           "tar": "compensation to the farmer: {v:,.0f} CLP/m3",
           "sobre": "{n} of {t} runs ({p:.0f} %) fall ABOVE it: the farmer loses",
           "pie": "Each point is a run with ONLY the agreement active, against its "
                  "no-action twin (same climate and demand).\nVolumes and losses from "
                  "the WMS2Ma reference model, not from the emulator.  rho = Spearman "
                  "correlation."},
}


def precipitacion_por_run(ids):
    """Precipitacion media anual del periodo de decision, mm/anio, por run."""
    Z = zarr.open_group(str(ZARR), mode="r")
    fn = list(Z.attrs["feature_names"])
    rid = np.asarray(Z["run_ids"][:]).astype(int)
    cols = [fn.index(f"Precipitation__{s}") for s in SUBCUENCAS
            if f"Precipitation__{s}" in fn]
    out = {}
    for r in ids:
        w = np.where(rid == int(r))[0]
        if not len(w):
            continue
        X = np.nan_to_num(Z["X"][int(w[0])])
        # Media entre subcuencas y suma anual: mm/anio del periodo de decision.
        sem = X[WARMUP_WEEKS:, cols].mean(axis=1)
        n_y = len(sem) // WPY
        out[int(r)] = float(sem[:n_y * WPY].reshape(n_y, WPY).sum(axis=1).mean())
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pares", type=Path,
                   default=Path("results/balance_acuerdo_pares.csv"))
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    ap.add_argument("--panel", choices=("a", "b", "ambos"), default="ambos",
                    help="a = disponibilidad; b = costo de oportunidad")
    ap.add_argument("--ajuste", choices=("exp", "ninguno"), default="ninguno",
                    help="exp ajusta y = A*exp(k*x) por minimos cuadrados en log y")
    ap.add_argument("--logy", action="store_true",
                    help="eje vertical logaritmico: la exponencial se ve recta")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    T = TX[a.lang]
    if a.out is None:
        a.out = Path("results/figuras/D1_acuerdo_vs_sequia"
                     + ("" if a.panel == "ambos" else "_" + a.panel)
                     + ("" if a.lang == "es" else "_en") + ".png")

    d = pd.read_csv(a.pares, encoding="utf-8-sig")
    pp = precipitacion_por_run(d.ID.tolist())
    d["pp"] = d.ID.map(pp)
    d = d.dropna(subset=["pp"])
    d = d[d.vol_npv_m3 > 0].copy()
    d["por_m3"] = d.perdida / d.vol_npv_m3
    print(f"pares con precipitacion: {len(d)}")
    print(f"  precipitacion: {d.pp.min():.0f} a {d.pp.max():.0f} mm/anio")

    from scipy.stats import linregress, spearmanr
    especs = [("vol_Mm3", T["y1"], T["t1"], "#2874a6"),
              ("por_m3", T["y2"], T["t2"], "#c0392b")]
    if a.panel != "ambos":
        especs = [especs[0 if a.panel == "a" else 1]]
    fig, axes = plt.subplots(1, len(especs),
                             figsize=(6.6 * len(especs), 4.8), squeeze=False)
    for ax, (col, ylab, tit, c) in zip(axes[0], especs):
        rho, p = spearmanr(d.pp, d[col])
        ax.scatter(d.pp, d[col], s=40, color=c, alpha=.75, edgecolor="white",
                   linewidth=.6)
        extra = ""
        if a.ajuste == "exp":
            # y = A*exp(k*x): minimos cuadrados sobre log(y). Se declara el R2 en
            # log y el p del pendiente, para no presentar como tendencia lo que
            # puede ser ruido.
            m = d[col] > 0
            lr = linregress(d.pp[m], np.log(d[col][m]))
            xf = np.linspace(d.pp.min(), d.pp.max(), 200)
            yf = np.exp(lr.intercept) * np.exp(lr.slope * xf)
            ax.plot(xf, yf, "-", color="#1a1a1a", lw=1.8, zorder=3,
                    label=(f"y = {np.exp(lr.intercept):.3g}"
                           + chr(183) + f"e^({lr.slope:+.4f}x)"))
            extra = (f"   |   R2(log) = {lr.rvalue**2:.2f}, "
                     f"p = {lr.pvalue:.1e}")
            print(f"  {col:<10} exp: A={np.exp(lr.intercept):.4g} k={lr.slope:+.5f} "
                  f"R2log={lr.rvalue**2:.3f} p={lr.pvalue:.2e}")
        if col == "por_m3":
            # Referencia: lo que el acuerdo paga AL PREDIO. Sobre esa linea el
            # agricultor pierde produccion por mas valor del que recibe, asi que
            # la adhesion voluntaria deja de sostenerse.
            ax.axhline(ACUERDO_TARIFA_AGRICULTOR, color="#1a6b1a", lw=1.8,
                       ls=(0, (6, 3)), zorder=4,
                       label=T["tar"].format(v=ACUERDO_TARIFA_AGRICULTOR))
            n_sobre = int((d[col] > ACUERDO_TARIFA_AGRICULTOR).sum())
            ax.text(.98, .70, T["sobre"].format(n=n_sobre, t=len(d),
                                                p=100 * n_sobre / len(d)),
                    transform=ax.transAxes, ha="right", va="top", fontsize=8.6,
                    color="#1a6b1a", weight="bold")
            print(f"  por encima de {ACUERDO_TARIFA_AGRICULTOR:.0f} CLP/m3: "
                  f"{n_sobre} de {len(d)} ({100*n_sobre/len(d):.0f} %)")
        ax.set_xlabel(T["x"], fontsize=9)
        ax.set_ylabel(ylab, fontsize=9, linespacing=1.4)
        ax.set_title(f"{tit}\nrho = {rho:+.2f}  (p = {p:.1e}){extra}",
                     weight="bold")
        ax.legend(fontsize=8, frameon=False)
        ax.tick_params(labelsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.25, lw=.6)
        if a.logy:
            # Con eje logaritmico la exponencial se ve RECTA, que es comodo para
            # juzgar el ajuste; con eje lineal se ve como curva, que es comodo
            # para comunicar la forma. Se deja a eleccion.
            ax.set_yscale("log")
        print(f"  {col:<10} rho={rho:+.3f} p={p:.2e}")

    fig.suptitle(T["sup"], fontsize=12.5, weight="bold")
    fig.text(0.5, 0.008, T["pie"], ha="center", fontsize=8.2, style="italic")
    fig.tight_layout(rect=[0, 0.075, 1, 0.94])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=170)
    plt.close(fig)
    print(f"\nfigura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
