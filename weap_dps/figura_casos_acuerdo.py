# -*- coding: utf-8 -*-
"""
figura_casos_acuerdo.py — los CUATRO casos del Acuerdo, identificados uno por uno.

Los cuatro salen de dos barridos y por eso conviene nombrarlos explicitamente, o la
figura parece tener solo dos series:

    caso 1   SPI12 con referencia historica fija, umbral FIJO en -1.04 (el decreto)
    caso 2   SPI12 re-estandarizado cada 10 anios, umbral FIJO en -1.04
    caso 3   referencia historica, umbral OPTIMIZADO (la curva completa)
    caso 4   referencia movil,     umbral OPTIMIZADO (la curva completa)

Los casos 1 y 2 son CELDAS de los barridos 3 y 4, no corridas aparte: por eso van
como marcador sobre su propia curva. Esa es justamente la ventaja de haber
enumerado en vez de optimizar — la comparacion "decreto contra optimo" es entre dos
puntos de la misma superficie y no entre dos experimentos.

Uso:
    python weap_dps/figura_casos_acuerdo.py --prefijo decreto_sow12 --n_sow 12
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

OBJ_ES = [("J2_unmet_ap", "Déficit de agua potable", 1e6, "hm³"),
          ("J4_supply_cost", "Costo de abastecimiento", 1e9,
           "miles de millones CLP"),
          ("J3_agri_value", "Producción agrícola", -1e9, "miles de millones CLP")]
OBJ_EN = [("J2_unmet_ap", "Unmet drinking water", 1e6, "hm³"),
          ("J4_supply_cost", "Supply cost", 1e9, "billion CLP"),
          ("J3_agri_value", "Agricultural production", -1e9, "billion CLP")]

T = {
    "es": {
        "obj": OBJ_ES,
        "casos": ["decreto · ref. fija", "decreto · ref. móvil",
                  "óptimo · ref. fija", "óptimo · ref. móvil"],
        "nom": ["caso 1", "caso 2", "caso 3", "caso 4"],
        "d_tit": "d. Los cuatro casos evaluados",
        "enc": ["", "umbral", "déficit\n(hm³)", "costo\n(e9 CLP)",
                "agro\n(e9 CLP)", "Acuerdo\nvigente"],
        "pie": ("Los casos 3 y 4 se muestran en su mejor costo; la curva\n"
                "completa está en los paneles a-c. Casos 1 y 2 son celdas\n"
                "de esas mismas curvas, no corridas aparte."),
        "sup": ("Los cuatro casos del Acuerdo como único instrumento  ·  "
                "{n} climas, población 2 %, área −15 %  ·  "
                "media + 1,4 × semi-desviación"),
    },
    "en": {
        "obj": OBJ_EN,
        "casos": ["decree · fixed ref.", "decree · moving ref.",
                  "optimal · fixed ref.", "optimal · moving ref."],
        "nom": ["case 1", "case 2", "case 3", "case 4"],
        "d_tit": "d. The four cases evaluated",
        "enc": ["", "threshold", "unmet\n(hm³)", "cost\n(e9 CLP)",
                "agric.\n(e9 CLP)", "Agreement\nin force"],
        "pie": ("Cases 3 and 4 are shown at their lowest cost; the full\n"
                "curve is in panels a-c. Cases 1 and 2 are cells of those\n"
                "same curves, not separate runs."),
        "sup": ("The four cases of the Agreement as the only instrument  ·  "
                "{n} climates, population +2 %, area −15 %  ·  "
                "mean + 1.4 × semideviation"),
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
    ap.add_argument("--n_sow", type=int, default=12)
    ap.add_argument("--sal", default="_sow12")
    ap.add_argument("--lang", default="es", choices=("es", "en"))
    ap.add_argument("--outdir", default="")
    a = ap.parse_args()
    t = T[a.lang]
    OBJ = t["obj"]
    sufijo = a.sal + ("_en" if a.lang == "en" else "")
    sal_dir = RES / a.outdir if a.outdir else RES
    sal_dir.mkdir(parents=True, exist_ok=True)

    D = {}
    for modo in ("historica", "movil"):
        f = RES / f"{a.prefijo}_{modo}.npz"
        if not f.exists():
            raise SystemExit(f"falta {f}")
        z = np.load(f, allow_pickle=True)
        cols = [str(c) for c in z["columnas"]]
        ix = {n: i for i, n in enumerate(cols)}
        M = z["tabla"]
        M = M[M[:, ix["D_semanas"]] == D_DECRETO]
        D[modo] = (M[np.argsort(M[:, ix["umbral"]])], ix)

    CASOS = [
        (t["nom"][0], "historica", True,  AZUL,    t["casos"][0]),
        (t["nom"][1], "movil",     True,  NARANJA, t["casos"][1]),
        (t["nom"][2], "historica", False, AZUL,    t["casos"][2]),
        (t["nom"][3], "movil",     False, NARANJA, t["casos"][3]),
    ]

    fig, ax = plt.subplots(2, 2, figsize=(12.4, 8.2))
    fig.subplots_adjust(left=0.075, right=0.98, top=0.88, bottom=0.08,
                        hspace=0.33, wspace=0.26)
    pares = [(0, 1), (0, 2), (1, 2)]
    for p, (jx, jy) in enumerate(pares):
        pos = ax.flat[p]
        kx, nx, ex, ux = OBJ[jx]
        ky, ny, ey, uy = OBJ[jy]
        for nom, modo, es_punto, col, _ in CASOS:
            M, ix = D[modo]
            X, Y = M[:, ix[kx]] / ex, M[:, ix[ky]] / ey
            if es_punto:
                j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
                pos.plot(X[j], Y[j], "*", ms=19, color=col, markeredgecolor=INK,
                         markeredgewidth=0.9, zorder=8)
                pos.annotate(nom, (X[j], Y[j]), xytext=(9, -11),
                             textcoords="offset points", fontsize=7.6,
                             color=INK, fontweight="bold", zorder=9)
            else:
                pos.plot(X, Y, "-o", lw=1.6, ms=3.2, color=col, alpha=0.9,
                         markeredgecolor="none", zorder=4)
                pos.annotate(nom, (X[-1], Y[-1]), xytext=(6, 0),
                             textcoords="offset points", fontsize=7.6, color=col,
                             fontweight="bold", va="center", zorder=9)
        pos.set_xlabel(f"{nx} ({ux})")
        pos.set_ylabel(f"{ny} ({uy})")
        pos.set_title(f"{'abc'[p]}. {nx.split()[0]} vs {ny.split()[0]}",
                      loc="left", fontweight="bold")
        pos.grid(True, zorder=0)
        pos.set_axisbelow(True)
        x0, x1 = pos.get_xlim()
        pos.set_xlim(x0, x1 + 0.14 * (x1 - x0))

    # ── panel d: los cuatro casos en numeros ────────────────────────────
    tab = ax.flat[3]
    # Todo el panel en coordenadas de EJES y con los limites fijados: mezclar
    # coordenadas de datos y de ejes dejo los textos de las filas fuera de vista
    # mientras los marcadores si se dibujaban.
    tab.set_xlim(0, 1)
    tab.set_ylim(0, 1)
    tab.set_autoscale_on(False)
    tab.axis("off")
    tab.set_title(t["d_tit"], loc="left", fontweight="bold")
    enc = t["enc"]
    xs = [0.0, 0.40, 0.55, 0.69, 0.83, 0.96]
    for x, h in zip(xs, enc):
        tab.text(x, 0.88, h, fontsize=7.8, color=INK2, va="bottom",
                 ha="left" if x == 0 else "center", linespacing=1.3,
                 transform=tab.transAxes)
    tab.plot([0, 1], [0.855, 0.855], color=BASE, lw=0.8, transform=tab.transAxes)
    sem = (2392 - 676) // D_DECRETO * a.n_sow
    for i, (nom, modo, es_punto, col, desc) in enumerate(CASOS):
        M, ix = D[modo]
        if es_punto:
            j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
            u = f"{UMBRAL_DECRETO:+.2f}"
        else:                       # el optimo en costo, de toda la curva
            j = int(np.argmin(M[:, ix["J4_supply_cost"]]))
            u = f"{M[j, ix['umbral']]:+.2f}"
        y = 0.72 - i * 0.165
        tab.plot(0.02, y + 0.02, "*" if es_punto else "o",
                 ms=13 if es_punto else 7, color=col,
                 markeredgecolor=INK if es_punto else "none",
                 markeredgewidth=0.8, transform=tab.transAxes, clip_on=False)
        tab.text(0.06, y + 0.02, f"{nom}  {desc}", fontsize=7.8, va="center",
                 transform=tab.transAxes)
        vals = [u,
                f"{M[j, ix['J2_unmet_ap']]/1e6:.2f}",
                f"{M[j, ix['J4_supply_cost']]/1e9:.1f}",
                f"{-M[j, ix['J3_agri_value']]/1e9:.1f}",
                f"{100*M[j, ix['disparos']]/sem:.0f} %"]
        for x, v in zip(xs[1:], vals):
            tab.text(x, y + 0.02, v, fontsize=8.2, ha="center", va="center",
                     fontweight="bold" if not es_punto else "normal",
                     transform=tab.transAxes)
    tab.text(0.0, 0.04, t["pie"], fontsize=7.2, color=MUTED, va="bottom",
             linespacing=1.5, transform=tab.transAxes)

    fig.suptitle(t["sup"].format(n=a.n_sow),
                 fontsize=10, fontweight="bold", x=0.075, ha="left", y=0.955)
    f1 = sal_dir / f"fig_casos_acuerdo{sufijo}.png"
    fig.savefig(f1, dpi=200, facecolor=SUP)
    print(f"guardada {f1}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
