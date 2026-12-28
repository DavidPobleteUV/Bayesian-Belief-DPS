# -*- coding: utf-8 -*-
"""
figura_decreto.py — curvas de cada objetivo contra el umbral del SPI12.

Dos figuras:

  curvas   cada objetivo en funcion del umbral, con las dos referencias del SPI
           superpuestas y el -1.04 del decreto marcado. Es la figura que el
           barrido por enumeracion permite y que NSGA-II no daria: muestra DONDE
           esta el codo, no solo cual es el frente.
  frente   el frente de tres objetivos (deficit, costo, valor agricola) con las
           celdas no dominadas destacadas y los casos del decreto identificados.

El eje horizontal se lee de derecha a izquierda: umbral 0 es "el Acuerdo casi
siempre vigente" y -2.5 es "casi nunca". Si las curvas son planas, el indice de
sequia no aporta sobre operar el Acuerdo de forma permanente.

Uso:
    python weap_dps/figura_decreto.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RES = Path(__file__).resolve().parents[1] / "results"
SUP, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BASE = "#e1e0d9", "#c3c2b7"
SERIE = ["#2a78d6", "#eb6834"]           # slots 1-2: historica, movil
UMBRAL_DECRETO, D_DECRETO = -1.04, 26

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 8.5, "figure.facecolor": SUP, "axes.facecolor": SUP,
    "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": BASE, "axes.linewidth": 0.8,
    "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})

# Nombre legible, signo para mostrar (J1 y J3 vienen negados) y unidad.
PRETTY_ES = {
    "J2_unmet_ap":        ("Déficit de agua potable", 1, 1e6, "hm³ acumulados"),
    "J4_supply_cost":     ("Costo de abastecimiento", 1, 1e9, "miles de millones CLP"),
    "J3_agri_value":      ("Valor de producción agrícola", -1, 1e9,
                           "miles de millones CLP"),
    "J51_mean_town_fail": ("Semanas de falla por pueblo", 1, 1, "semanas"),
    "J52_worst_year_frac": ("Peor año (déficit/demanda)", 1, 1, "razón"),
    "J1_gw_storage":      ("Almacenamiento subterráneo", -1, 1e6, "hm³"),
}
PRETTY_EN = {
    "J2_unmet_ap":        ("Unmet drinking water", 1, 1e6, "cumulative hm³"),
    "J4_supply_cost":     ("Supply cost", 1, 1e9, "billion CLP"),
    "J3_agri_value":      ("Agricultural production value", -1, 1e9, "billion CLP"),
    "J51_mean_town_fail": ("Weeks in failure per town", 1, 1, "weeks"),
    "J52_worst_year_frac": ("Worst year (deficit/demand)", 1, 1, "ratio"),
    "J1_gw_storage":      ("Groundwater storage", -1, 1e6, "hm³"),
}
PRETTY_BY_LANG = {"es": PRETTY_ES, "en": PRETTY_EN}

# Textos de la figura. El primer elemento de `eti` es el que la leyenda muestra.
T = {
    "es": {
        "eti": {"historica": "SPI12 con referencia histórica fija",
                "movil": "SPI12 re-estandarizado cada 10 años"},
        "ejex": "umbral de SPI12",
        "a_tit": "a. Cuánto tiempo rige el Acuerdo",
        "a_ejey": "% del horizonte vigente",
        "decreto": "decreto\n−1,04",
        "no_dom": "no dominadas",
        "estrella": "umbral del decreto (−1,04)",
        "sup1": ("La regla del decreto de escasez: cada objetivo contra el umbral"
                 "  ·  vigencia {d} semanas  ·  {n} escenarios, media + {lam:g} × "
                 "{met}"),
        "sup2": ("Frente de tres objetivos del decreto  ·  no dominancia sobre "
                 "déficit, costo y valor agrícola  ·  {n} escenarios"),
    },
    "en": {
        "eti": {"historica": "SPI12, fixed historical reference",
                "movil": "SPI12, re-standardised every 10 years"},
        "ejex": "SPI12 threshold",
        "a_tit": "a. How long the Agreement is in force",
        "a_ejey": "% of the horizon in force",
        "decreto": "decree\n−1.04",
        "no_dom": "non-dominated",
        "estrella": "threshold in force (−1.04)",
        "sup1": ("The scarcity-decree rule: each objective against the threshold"
                 "  ·  {d}-week duration  ·  {n} worlds, mean + {lam:g} × {met}"),
        "sup2": ("Three-objective front of the decree rule  ·  non-dominance over "
                 "unmet water, cost and agricultural value  ·  {n} worlds"),
    },
}
TRES = ["J2_unmet_ap", "J4_supply_cost", "J3_agri_value"]


def cargar(modo: str, prefijo: str = "decreto"):
    f = RES / f"{prefijo}_{modo}.npz"
    if not f.exists():
        raise SystemExit(f"falta {f}: corre decreto_sequia.py --modo {modo}")
    z = np.load(f, allow_pickle=True)
    cols = [str(c) for c in z["columnas"]]
    return z["tabla"], {c: i for i, c in enumerate(cols)}


def no_dominadas(F: np.ndarray) -> np.ndarray:
    m = np.ones(len(F), bool)
    for i in range(len(F)):
        if np.any(np.all(F <= F[i], axis=1) & np.any(F < F[i], axis=1)):
            m[i] = False
    return m


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--prefijo", default="decreto",
                    help="prefijo de los .npz; 'decreto_sow12' para el ensamble "
                         "de 12 climas con poblacion y area fijas")
    ap.add_argument("--n_sow", type=int, default=27,
                    help="cuantos escenarios trae el ensamble de esos .npz")
    ap.add_argument("--metrica", default="desviación",
                    help="nombre de la metrica de robustez, para el encabezado")
    ap.add_argument("--lam_eti", type=float, default=1.0,
                    help="lambda con que se corrieron esos .npz")
    ap.add_argument("--sal", default="",
                    help="sufijo para los PNG, para no pisar los anteriores")
    ap.add_argument("--lang", default="es", choices=("es", "en"),
                    help="idioma de los rotulos; 'en' agrega el sufijo _en")
    ap.add_argument("--outdir", default="",
                    help="subcarpeta de results/ donde guardar")
    a = ap.parse_args()
    datos = {m: cargar(m, a.prefijo) for m in ("historica", "movil")}
    t = T[a.lang]
    PRETTY = PRETTY_BY_LANG[a.lang]
    ETI = t["eti"]
    sufijo = a.sal + ("_en" if a.lang == "en" else "")
    sal_dir = RES / a.outdir if a.outdir else RES
    sal_dir.mkdir(parents=True, exist_ok=True)
    col = dict(zip(("historica", "movil"), SERIE))

    # Solo las celdas de la vigencia del decreto: los casos 1-4 viven ahi.
    def fila(modo):
        M, ix = datos[modo]
        M = M[M[:, ix["D_semanas"]] == D_DECRETO]
        return M[np.argsort(M[:, ix["umbral"]])], ix

    # ─── figura 1: curvas ────────────────────────────────────────────────
    objs = TRES + ["J51_mean_town_fail", "J52_worst_year_frac"]
    fig, ax = plt.subplots(2, 3, figsize=(13.2, 7.0))
    fig.subplots_adjust(left=0.07, right=0.985, top=0.88, bottom=0.085,
                        hspace=0.45, wspace=0.3)

    # (a) con que frecuencia rige el Acuerdo
    a0 = ax[0, 0]
    # Decisiones por rollout = semanas de decision / D, por los 27 escenarios.
    from weap_dps.config_weap import (SPIN_UP_YEARS, WARMUP_WEEKS,
                                      WEEKS_PER_YEAR)
    sem_dec = 2392 - (WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR)
    for modo in datos:
        M, ix = fila(modo)
        total = (sem_dec // D_DECRETO) * a.n_sow
        frac = 100.0 * M[:, ix["disparos"]] / total
        a0.plot(M[:, ix["umbral"]], frac, lw=2.0, color=col[modo], label=ETI[modo])
    a0.set_title(t["a_tit"], loc="left", fontweight="bold")
    a0.set_xlabel(t["ejex"])
    a0.set_ylabel(t["a_ejey"])
    a0.yaxis.grid(True, zorder=0)
    a0.set_axisbelow(True)

    for k, nom in enumerate(objs):
        pos = ax[(k + 1) // 3, (k + 1) % 3]
        tit, sg, esc, uni = PRETTY[nom]
        for modo in datos:
            M, ix = fila(modo)
            u, v = M[:, ix["umbral"]], sg * M[:, ix[nom]] / esc
            pos.plot(u, v, lw=2.0, color=col[modo], label=ETI[modo])
            j = int(np.argmin(np.abs(u - UMBRAL_DECRETO)))
            pos.plot(u[j], v[j], "o", ms=7, color=col[modo],
                     markeredgecolor=SUP, markeredgewidth=1.2, zorder=5)
        pos.axvline(UMBRAL_DECRETO, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=1)
        pos.set_title(f"{'abcdef'[k + 1]}. {tit}", loc="left", fontweight="bold")
        pos.set_xlabel(t["ejex"])
        pos.set_ylabel(uni)
        pos.yaxis.grid(True, zorder=0)
        pos.set_axisbelow(True)

    ax[0, 1].annotate(t["decreto"], xy=(UMBRAL_DECRETO, ax[0, 1].get_ylim()[1]),
                      xytext=(UMBRAL_DECRETO + 0.25, ax[0, 1].get_ylim()[1] * 0.97),
                      fontsize=7.6, color=INK2, va="top")
    h, l = ax[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", fontsize=8.2, ncol=2,
               bbox_to_anchor=(0.985, 0.955))
    # El encabezado describe el ensamble y la metrica REALES de estos .npz. Estaban
    # escritos a mano y quedaron mintiendo al cambiar de ensamble: la figura decia
    # "27 escenarios, media + 1 desviacion" sobre datos de 12 con semi-desviacion.
    _lam = float(datos["historica"][0][0, datos["historica"][1]["umbral"]] * 0 +
                 a.lam_eti)
    fig.suptitle(t["sup1"].format(d=D_DECRETO, n=a.n_sow, lam=_lam, met=a.metrica),
                 fontsize=10, fontweight="bold", x=0.07, ha="left", y=0.975)
    f1 = sal_dir / f"fig_decreto_curvas{sufijo}.png"
    fig.savefig(f1, dpi=200, facecolor=SUP)
    print(f"guardada {f1}")

    # ─── figura 2: frente de tres objetivos ──────────────────────────────
    fig2, bx = plt.subplots(1, 3, figsize=(13.2, 4.2))
    fig2.subplots_adjust(left=0.07, right=0.985, top=0.8, bottom=0.165, wspace=0.3)
    pares = [("J2_unmet_ap", "J4_supply_cost"), ("J2_unmet_ap", "J3_agri_value"),
             ("J4_supply_cost", "J3_agri_value")]
    for p, (xa, ya) in enumerate(pares):
        pos = bx[p]
        for modo in datos:
            M, ix = fila(modo)
            F = np.column_stack([M[:, ix[o]] for o in TRES])   # ya en minimizacion
            nd = no_dominadas(F)
            tx, sx, ex, _ = PRETTY[xa]
            ty, sy, ey, _ = PRETTY[ya]
            X, Y = sx * M[:, ix[xa]] / ex, sy * M[:, ix[ya]] / ey
            pos.plot(X, Y, "-", lw=1.0, color=col[modo], alpha=0.35, zorder=2)
            pos.plot(X[~nd], Y[~nd], "o", ms=3.5, color=col[modo], alpha=0.3,
                     markeredgecolor="none", zorder=3)
            pos.plot(X[nd], Y[nd], "o", ms=6, color=col[modo],
                     markeredgecolor=SUP, markeredgewidth=0.9, zorder=4,
                     label=f"{ETI[modo]} — {int(nd.sum())} {t['no_dom']}")
            j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
            pos.plot(X[j], Y[j], "*", ms=15, color=col[modo],
                     markeredgecolor=INK, markeredgewidth=0.8, zorder=6)
        pos.set_xlabel(f"{PRETTY[xa][0]} ({PRETTY[xa][3]})", fontsize=8)
        pos.set_ylabel(f"{PRETTY[ya][0]} ({PRETTY[ya][3]})", fontsize=8)
        pos.set_title(f"{'abc'[p]}. {PRETTY[xa][0].split()[0]} vs "
                      f"{PRETTY[ya][0].split()[0]}", loc="left", fontweight="bold")
        pos.grid(True, zorder=0)
        pos.set_axisbelow(True)
    bx[0].plot([], [], "*", ms=13, color=MUTED, markeredgecolor=INK,
               markeredgewidth=0.8, label=t["estrella"])
    h, l = bx[0].get_legend_handles_labels()
    fig2.legend(h, l, loc="upper right", fontsize=8, ncol=3,
                bbox_to_anchor=(0.985, 0.93))
    fig2.suptitle(t["sup2"].format(n=a.n_sow),
                  fontsize=10, fontweight="bold", x=0.07, ha="left", y=0.975)
    f2 = sal_dir / f"fig_decreto_frente{sufijo}.png"
    fig2.savefig(f2, dpi=200, facecolor=SUP)
    print(f"guardada {f2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
