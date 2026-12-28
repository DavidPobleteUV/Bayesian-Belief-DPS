# -*- coding: utf-8 -*-
"""
figura_opciones.py — la escalera de opciones: que gana cada lever que se agrega.

Dos figuras, porque el color no puede hacer dos trabajos a la vez. Si codifica el
tercer objetivo no puede codificar tambien de que opcion es cada punto, y la
pregunta —que curva domina a cual— es de IDENTIDAD, que es lo que el color hace
bien.

  comparacion  tres proyecciones de a pares, un color por opcion. Los frentes van
               como linea con ETIQUETA DIRECTA al final y marcador propio: con
               cinco series en dispersion la paleta no garantiza separacion para
               daltonismo (solo sus tres primeros slots pasan la prueba de todos
               los pares), asi que la identidad no puede descansar en el color.
               Un cuarto panel con el hipervolumen, que es el unico numero que
               ORDENA las opciones sin ambiguedad.
  paneles      un panel por opcion, con el tercer objetivo en rampa continua y la
               nube dominada de fondo. Aqui la opcion la da la posicion, no el color.

ADVERTENCIA que la figura no puede evitar: la dominancia se calcula en 3D y el
grafico muestra proyecciones. Un punto que aparece "encima" de otro puede no estar
dominado, porque gana en el eje que no se ve. Por eso la afirmacion cuantitativa
sale de la TABLA de dominancia cruzada que se imprime, no del grafico.

Uso:
    python weap_dps/figura_opciones.py
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DPS = Path(__file__).resolve().parents[1]
R = DPS / "runs_weap" / "restringido"
SAL = DPS / "results"

# Orden de la escalera: de menos a mas levers disponibles.
OPCIONES_ES = [
    ("acuerdo",      "Acuerdo solo"),
    ("acu_pozo3k",   "Acuerdo + pozo 5 km"),
    ("acu_pozo",     "Acuerdo + pozo 5 km"),        # respaldo si no esta el 3k
    ("acu_costera",  "Acuerdo + desal costera"),
    ("acu_completa", "Acuerdo + desal completa"),
    ("cuatro",       "Las cuatro acciones"),
]
OPCIONES_EN = [
    ("acuerdo",      "Agreement only"),
    ("acu_pozo3k",   "Agreement + 5 km well"),
    ("acu_pozo",     "Agreement + 5 km well"),
    ("acu_costera",  "Agreement + coastal desal"),
    ("acu_completa", "Agreement + full desal"),
    ("cuatro",       "All four actions"),
]
OBJ3 = ["J2_unmet_ap", "J4_supply_cost", "J3_agri_value"]
ETI_ES = {"J2_unmet_ap": ("Déficit de agua potable", 1e6, "hm³"),
          "J4_supply_cost": ("Costo de abastecimiento", 1e9,
                             "miles de millones CLP"),
          "J3_agri_value": ("Producción agrícola", -1e9, "miles de millones CLP")}
ETI_EN = {"J2_unmet_ap": ("Unmet drinking water", 1e6, "hm³"),
          "J4_supply_cost": ("Supply cost", 1e9, "billion CLP"),
          "J3_agri_value": ("Agricultural production", -1e9, "billion CLP")}

T = {
    "es": {
        "opciones": OPCIONES_ES, "eti": ETI_ES,
        "quitar": "Acuerdo + ",
        "d_tit": "d. El orden sin ambigüedad",
        "d_ejex": "hipervolumen 3D, relativo al mejor",
        "sup1": ("Qué gana cada acción que se agrega al catálogo  ·  "
                 "DPS restringido al SPI12  ·  12 climas, media + 1,4 × "
                 "semi-desviación"),
        "p_ejex": "Déficit (hm³)", "p_ejey": "Costo (miles de millones CLP)",
        "p_cb": "Producción agrícola (miles de millones CLP)",
        "sup2": ("Cada opción por separado  ·  gris: políticas dominadas  ·  "
                 "color: el tercer objetivo"),
        "n_nd": "no dominadas", "n_seeds": "semillas",
    },
    "en": {
        "opciones": OPCIONES_EN, "eti": ETI_EN,
        "quitar": "Agreement + ",
        "d_tit": "d. The unambiguous ordering",
        "d_ejex": "3-D hypervolume, relative to the best",
        "sup1": ("What each action added to the catalogue buys  ·  "
                 "DPS restricted to SPI12  ·  12 climates, mean + 1.4 × "
                 "semideviation"),
        "p_ejex": "Unmet water (hm³)", "p_ejey": "Cost (billion CLP)",
        "p_cb": "Agricultural production (billion CLP)",
        "sup2": ("Each option on its own  ·  grey: dominated policies  ·  "
                 "colour: the third objective"),
        "n_nd": "non-dominated", "n_seeds": "seeds",
    },
}

SUP, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BASE = "#e1e0d9", "#c3c2b7"
SERIE = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
MARCA = ["o", "s", "^", "D", "v"]
SEQ = LinearSegmentedColormap.from_list(
    "seq", ["#cde2fb", "#86b6ef", "#3987e5", "#256abf", "#104281"])

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 8.5, "figure.facecolor": SUP, "axes.facecolor": SUP,
    "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": BASE, "axes.linewidth": 0.8,
    "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
})


def no_dom(F):
    m = np.ones(len(F), bool)
    for i in range(len(F)):
        if np.any(np.all(F <= F[i], axis=1) & np.any(F < F[i], axis=1)):
            m[i] = False
    return m


def dominados_por(A, B):
    return int(sum(np.any(np.all(A <= b, axis=1) & np.any(A < b, axis=1))
                   for b in B))


def hv(F, lo, ref, n=120000):
    rng = np.random.default_rng(0)
    P = rng.random((n, F.shape[1])) * (ref - lo) + lo
    d = np.zeros(n, bool)
    for f in F:
        d |= np.all(P >= f, axis=1)
    return d.mean() * float(np.prod(ref - lo))


def cargar(opciones):
    datos, vistos = [], set()
    for clave, eti in opciones:
        fs = sorted(R.glob(f"{clave}_seed*.dat"))
        if not fs or eti in vistos:
            continue
        A = []
        for f in fs:
            d = pickle.load(open(f, "rb"))
            A.append(np.array(d["all_objectives"], float))
            nombres = list(d["objective_names"])
        A = np.vstack(A)
        i7 = {n: i for i, n in enumerate(nombres)}
        F = np.column_stack([A[:, i7[o]] for o in OBJ3])
        nd = no_dom(F)
        datos.append({"clave": clave, "eti": eti, "F": F[nd], "dom": F[~nd],
                      "n_seeds": len(fs)})
        vistos.add(eti)
    return datos


def envolvente(X, Y):
    """Frontera inferior de la proyeccion: el minimo acumulado de Y al avanzar X."""
    o = np.argsort(X)
    x, y = X[o], Y[o]
    keep, mejor = [], np.inf
    for i in range(len(x)):
        if y[i] < mejor - 1e-12:
            keep.append(i)
            mejor = y[i]
    return x[keep], y[keep]


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--lang", default="es", choices=("es", "en"))
    ap.add_argument("--outdir", default="")
    a = ap.parse_args()
    t = T[a.lang]
    ETI = t["eti"]
    sufijo = "_en" if a.lang == "en" else ""
    sal_dir = SAL / a.outdir if a.outdir else SAL
    sal_dir.mkdir(parents=True, exist_ok=True)

    datos = cargar(t["opciones"])
    if not datos:
        raise SystemExit(f"sin corridas en {R}")
    print(f"{len(datos)} opciones con datos:")
    for i, d in enumerate(datos):
        print(f"  {d['eti']:28s} {len(d['F']):4d} {t['n_nd']} "
              f"({d['n_seeds']} {t['n_seeds']})")

    todo = np.vstack([d["F"] for d in datos])
    lo, ref = todo.min(0), todo.max(0) * 1.05
    for d in datos:
        d["hv"] = hv(d["F"], lo, ref)

    print("\n=== DOMINANCIA CRUZADA en 3D (fila domina a columna)")
    print("    celda = cuantos puntos de la COLUMNA quedan dominados\n")
    anc = max(len(d["eti"]) for d in datos) + 1
    print(" " * anc + "".join(f"{d['eti'][:14]:>16s}" for d in datos))
    for a in datos:
        fila = f"{a['eti']:{anc}s}"
        for b in datos:
            if a is b:
                fila += f"{'—':>16s}"
            else:
                n = dominados_por(a["F"], b["F"])
                fila += f"{n:>10d}/{len(b['F']):<5d}"
        print(fila)

    # ── FIGURA 1: comparacion ───────────────────────────────────────────
    fig, ax = plt.subplots(2, 2, figsize=(12.6, 8.4))
    fig.subplots_adjust(left=0.08, right=0.975, top=0.9, bottom=0.08,
                        hspace=0.32, wspace=0.26)
    pares = [(0, 1), (0, 2), (1, 2)]
    for p, (jx, jy) in enumerate(pares):
        pos = ax.flat[p]
        nx, ex, ux = ETI[OBJ3[jx]]
        ny, ey, uy = ETI[OBJ3[jy]]
        for i, d in enumerate(datos):
            X, Y = d["F"][:, jx] / ex, d["F"][:, jy] / ey
            pos.plot(X, Y, MARCA[i % 5], ms=3, color=SERIE[i % 5], alpha=0.35,
                     markeredgecolor="none", zorder=2)
            ex_, ey_ = envolvente(X, Y) if ey > 0 else envolvente(X, -Y)
            if ey < 0:
                ey_ = -ey_
            pos.plot(ex_, ey_, "-", lw=2.0, color=SERIE[i % 5], zorder=4)
            # Las etiquetas se escalonan en vertical: tres de las curvas terminan
            # practicamente en el mismo punto y sin esto los textos se encabalgan.
            pos.annotate(d["eti"].replace(t["quitar"], "+ "),
                         (ex_[-1], ey_[-1]),
                         xytext=(6, 11 * (len(datos) - 1 - i) - 4),
                         textcoords="offset points", fontsize=7.2,
                         color=SERIE[i % 5], va="center", zorder=6,
                         arrowprops=dict(arrowstyle="-", lw=0.6,
                                         color=SERIE[i % 5], alpha=0.6))
        pos.set_xlabel(f"{nx} ({ux})")
        pos.set_ylabel(f"{ny} ({uy})")
        pos.set_title(f"{'abc'[p]}. {nx.split()[0]} vs {ny.split()[0]}",
                      loc="left", fontweight="bold")
        pos.grid(True, zorder=0)
        pos.set_axisbelow(True)
        # Aire a la derecha para las etiquetas directas, que van al final de cada
        # linea: sin esto la de la curva mas extendida se corta en el borde.
        x0, x1 = pos.get_xlim()
        pos.set_xlim(x0, x1 + 0.22 * (x1 - x0))

    b = ax.flat[3]
    h = np.array([d["hv"] for d in datos])
    h = h / h.max()
    y = np.arange(len(datos))[::-1]
    for i, d in enumerate(datos):
        b.barh(y[i], h[i], height=0.6, color=SERIE[i % 5], zorder=3)
        b.text(h[i] - 0.02, y[i], f"{h[i]:.2f}", va="center", ha="right",
               fontsize=8, color=SUP, fontweight="bold")
    b.set_yticks(y, [d["eti"] for d in datos], fontsize=7.8)
    b.set_xlim(0, 1.08)
    b.set_xlabel(t["d_ejex"])
    b.set_title(t["d_tit"], loc="left", fontweight="bold")
    b.xaxis.grid(True, zorder=0)
    b.set_axisbelow(True)

    fig.suptitle(t["sup1"],
                 fontsize=10, fontweight="bold", x=0.08, ha="left", y=0.965)
    f1 = sal_dir / f"fig_opciones_comparacion{sufijo}.png"
    fig.savefig(f1, dpi=200, facecolor=SUP)
    print(f"\nguardada {f1}")

    # ── FIGURA 2: un panel por opcion, tercer objetivo en color ─────────
    n = len(datos)
    fig2, bx = plt.subplots(1, n, figsize=(3.3 * n, 3.9), squeeze=False)
    fig2.subplots_adjust(left=0.07, right=0.93, top=0.78, bottom=0.17, wspace=0.3)
    v3 = np.concatenate([-d["F"][:, 2] / 1e9 for d in datos])
    vmin, vmax = v3.min(), v3.max()
    for i, d in enumerate(datos):
        pos = bx[0, i]
        if len(d["dom"]):
            pos.plot(d["dom"][:, 0] / 1e6, d["dom"][:, 1] / 1e9, "o", ms=3,
                     color=GRID, markeredgecolor="none", zorder=2)
        s = pos.scatter(d["F"][:, 0] / 1e6, d["F"][:, 1] / 1e9,
                        c=-d["F"][:, 2] / 1e9, cmap=SEQ, vmin=vmin, vmax=vmax,
                        s=26, edgecolor=SUP, linewidth=0.5, zorder=4)
        pos.set_title(f"{'abcde'[i]}. {d['eti']}", loc="left",
                      fontweight="bold", fontsize=8.6)
        pos.set_xlabel(t["p_ejex"])
        if i == 0:
            pos.set_ylabel(t["p_ejey"])
        pos.grid(True, zorder=0)
        pos.set_axisbelow(True)
    cb = fig2.colorbar(s, ax=bx[0, :], fraction=0.02, pad=0.015)
    cb.outline.set_visible(False)
    cb.ax.tick_params(length=0, labelsize=7.4)
    cb.set_label(t["p_cb"], fontsize=7.8, color=INK2)
    fig2.suptitle(t["sup2"],
                  fontsize=10, fontweight="bold", x=0.07, ha="left", y=0.95)
    f2 = sal_dir / f"fig_opciones_paneles{sufijo}.png"
    fig2.savefig(f2, dpi=200, facecolor=SUP)
    print(f"guardada {f2}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
