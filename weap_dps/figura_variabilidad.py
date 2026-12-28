# -*- coding: utf-8 -*-
"""
figura_variabilidad.py — la incertidumbre climatica que vive DENTRO de cada punto.

Cada punto de las curvas del decreto es `media + 1.4 x semi-desviacion` sobre los 12
escenarios climaticos: una politica se simula en los 12 mundos y esos 12 resultados
se colapsan en uno. Por eso el caso de umbral fijo es UN punto aunque haya
incertidumbre climatica — la incertidumbre esta adentro, y lo que separa a los
puntos de la curva no es el clima sino el umbral.

Esta figura la abre:

  a  el punto del decreto con sus 12 mundos alrededor. El decreto no es un punto,
     es una distribucion.
  b,c  la banda entre el mejor y el peor mundo a lo largo de la curva, junto al
     agregado. Muestra si aflojar el umbral ademas ESTABILIZA o si solo mejora el
     promedio.
  d  cuanto del agregado viene del termino de riesgo. Si la fraccion crece al
     aflojar el umbral, el desempeno medio se compra con mas dispersion.

Uso:
    python weap_dps/figura_variabilidad.py
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RES = Path(__file__).resolve().parents[1] / "results"
UMBRAL_DECRETO, D_DECRETO = -1.04, 26
SUP, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BASE = "#e1e0d9", "#c3c2b7"
AZUL, NARANJA = "#2a78d6", "#eb6834"
COL = {"historica": AZUL, "movil": NARANJA}

T = {
    "es": {
        "eti": {"historica": "referencia histórica fija",
                "movil": "re-estandarizado cada 10 años"},
        "mundos": "los {n} mundos",
        "a_ejex": "Déficit de agua potable (hm³)",
        "a_ejey": "Costo de abastecimiento (miles de millones CLP)",
        "a_tit": "a. El decreto no es un punto, es una distribución",
        "a_nota": ("la estrella = media + 1,4 × semi-desviación\n"
                   "(lo que se optimiza)"),
        "ejex": "umbral de SPI12",
        "banda": "mejor a peor mundo",
        "bc_tit": "{l}. {nom}: agregado y rango entre mundos",
        "d_ejey": "% del agregado que aporta el riesgo",
        "d_tit": "d. Cuánto del valor optimizado es dispersión",
        "objs": [("Déficit de agua potable", 1e6, "hm³", "déficit"),
                 ("Costo de abastecimiento", 1e9, "miles de millones CLP",
                  "costo")],
        "sup": ("La incertidumbre climática dentro de cada punto  ·  "
                "{n} climas, población 2 %, área −15 %  ·  "
                "el Acuerdo como único instrumento"),
    },
    "en": {
        "eti": {"historica": "fixed historical reference",
                "movil": "re-standardised every 10 years"},
        "mundos": "the {n} worlds",
        "a_ejex": "Unmet drinking water (hm³)",
        "a_ejey": "Supply cost (billion CLP)",
        "a_tit": "a. The decree is not a point, it is a distribution",
        "a_nota": ("star = mean + 1.4 × semideviation\n"
                   "(what is optimised)"),
        "ejex": "SPI12 threshold",
        "banda": "best to worst world",
        "bc_tit": "{l}. {nom}: aggregate and range across worlds",
        "d_ejey": "% of the aggregate contributed by risk",
        "d_tit": "d. How much of the optimised value is dispersion",
        "objs": [("Unmet drinking water", 1e6, "hm³", "unmet water"),
                 ("Supply cost", 1e9, "billion CLP", "cost")],
        "sup": ("The climate uncertainty inside each point  ·  "
                "{n} climates, population +2 %, area −15 %  ·  "
                "the Agreement as the only instrument"),
    },
}

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 8.5, "figure.facecolor": SUP, "axes.facecolor": SUP,
    "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": BASE, "axes.linewidth": 0.8,
    "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prefijo", default="decreto_sow12")
    ap.add_argument("--lam", type=float, default=1.4)
    ap.add_argument("--lang", default="es", choices=("es", "en"))
    ap.add_argument("--outdir", default="")
    a = ap.parse_args()
    t = T[a.lang]
    ETI = t["eti"]
    sufijo = "_en" if a.lang == "en" else ""
    sal_dir = RES / a.outdir if a.outdir else RES
    sal_dir.mkdir(parents=True, exist_ok=True)

    D = {}
    for modo in ("historica", "movil"):
        f = RES / f"{a.prefijo}_{modo}.npz"
        z = np.load(f, allow_pickle=True)
        if "por_escenario" not in z.files:
            raise SystemExit(f"{f.name} no trae 'por_escenario': vuelve a correr "
                             f"decreto_sequia.py con la version que lo guarda")
        cols = [str(c) for c in z["columnas"]]
        ix = {n: i for i, n in enumerate(cols)}
        M, PE = z["tabla"], z["por_escenario"]
        sel = M[:, ix["D_semanas"]] == D_DECRETO
        M, PE = M[sel], PE[sel]
        o = np.argsort(M[:, ix["umbral"]])
        D[modo] = (M[o], PE[o], ix)
    n_sow = D["historica"][1].shape[1]
    print(f"{n_sow} escenarios por celda | "
          f"{len(D['historica'][0])} celdas por referencia")

    # Indices dentro de la matriz por escenario (orden de OBJECTIVE_NAMES)
    iJ2, iJ4 = 1, 3

    fig, ax = plt.subplots(2, 2, figsize=(12.4, 8.2))
    fig.subplots_adjust(left=0.075, right=0.98, top=0.87, bottom=0.08,
                        hspace=0.34, wspace=0.26)

    # ── a. el decreto con sus 12 mundos ─────────────────────────────────
    p = ax[0, 0]
    for modo in D:
        M, PE, ix = D[modo]
        j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
        pe = PE[j]
        p.plot(pe[:, iJ2] / 1e6, pe[:, iJ4] / 1e9, "o", ms=6, color=COL[modo],
               alpha=0.45, markeredgecolor="none", zorder=3,
               label=f"{ETI[modo]}: {t['mundos'].format(n=n_sow)}")
        p.plot(M[j, ix["J2_unmet_ap"]] / 1e6, M[j, ix["J4_supply_cost"]] / 1e9,
               "*", ms=20, color=COL[modo], markeredgecolor=INK,
               markeredgewidth=0.9, zorder=6)
    p.set_xlabel(t["a_ejex"])
    p.set_ylabel(t["a_ejey"])
    p.set_title(t["a_tit"], loc="left", fontweight="bold")
    p.grid(True, zorder=0)
    p.set_axisbelow(True)
    p.legend(fontsize=7.4, loc="upper left")
    # La estrella Unicode no existe en Segoe UI y sale como caja vacia.
    p.annotate(t["a_nota"],
               xy=(0.97, 0.05), xycoords="axes fraction", fontsize=7.4,
               color=INK2, ha="right", va="bottom", linespacing=1.4)

    # ── b, c. banda entre mundos a lo largo de la curva ──────────────────
    _claves = ["J2_unmet_ap", "J4_supply_cost"]
    for q, (iobj, clave, (nom, esc, uni, _)) in enumerate(
            zip((iJ2, iJ4), _claves, t["objs"])):
        pos = ax.flat[q + 1]
        for modo in D:
            M, PE, ix = D[modo]
            u = M[:, ix["umbral"]]
            lo, hi = PE[:, :, iobj].min(1) / esc, PE[:, :, iobj].max(1) / esc
            pos.fill_between(u, lo, hi, color=COL[modo], alpha=0.16, lw=0,
                             zorder=2, label=f"{ETI[modo]}: {t['banda']}")
            pos.plot(u, M[:, ix[clave]] / esc, lw=2.0, color=COL[modo], zorder=4)
        pos.axvline(UMBRAL_DECRETO, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=1)
        pos.set_xlabel(t["ejex"])
        pos.set_ylabel(f"{nom} ({uni})")
        pos.set_title(t["bc_tit"].format(l="bc"[q], nom=nom.split()[0]),
                      loc="left", fontweight="bold")
        pos.grid(True, zorder=0)
        pos.set_axisbelow(True)
        pos.legend(fontsize=7.2, loc="lower left")

    # ── d. cuanto del agregado es riesgo ────────────────────────────────
    p = ax[1, 1]
    for modo in D:
        M, PE, ix = D[modo]
        u = M[:, ix["umbral"]]
        for iobj, clave, ls, nom in (
                (iJ2, "J2_unmet_ap", "-", t["objs"][0][3]),
                (iJ4, "J4_supply_cost", (0, (4, 2)), t["objs"][1][3])):
            X = PE[:, :, iobj]
            mu = X.mean(1)
            sd = np.sqrt((np.maximum(X - mu[:, None], 0.0) ** 2).mean(1))
            frac = 100.0 * a.lam * sd / (mu + a.lam * sd)
            p.plot(u, frac, color=COL[modo], lw=1.8, ls=ls, zorder=4,
                   label=f"{nom} · {ETI[modo].split()[0]}")
    p.axvline(UMBRAL_DECRETO, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=1)
    p.set_xlabel(t["ejex"])
    p.set_ylabel(t["d_ejey"])
    p.set_title(t["d_tit"], loc="left", fontweight="bold")
    p.grid(True, zorder=0)
    p.set_axisbelow(True)
    p.legend(fontsize=7.2, ncol=2)

    fig.suptitle(t["sup"].format(n=n_sow),
                 fontsize=10, fontweight="bold", x=0.075, ha="left", y=0.955)
    f1 = sal_dir / f"fig_variabilidad_sow12{sufijo}.png"
    fig.savefig(f1, dpi=200, facecolor=SUP)
    print(f"guardada {f1}")

    # Numeros para el texto
    print("\n=== ancho de la nube en el umbral del decreto")
    for modo in D:
        M, PE, ix = D[modo]
        j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
        for iobj, nom, esc, uni in ((iJ2, "déficit", 1e6, "hm³"),
                                    (iJ4, "costo", 1e9, "e9 CLP")):
            v = PE[j, :, iobj] / esc
            print(f"  {ETI[modo]:32s} {nom:8s} {v.min():7.2f} a {v.max():7.2f} {uni}"
                  f"   (rango {100*(v.max()-v.min())/v.mean():.0f} % de la media)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
