# -*- coding: utf-8 -*-
"""
resumen_reglas.py — la regla explicita de CADA politica, y que tienen en comun.

`regla_una_politica.py` produce la regla de una politica. Eso demuestra que la
interpretabilidad se recupera, pero no permite generalizar: una politica no es
el frente. Aqui se ajusta el mismo arbol a LAS 307 y se resume lo que aparece.

Tres preguntas, y ninguna se responde con el promedio de los umbrales:

  1. QUE VARIABLES deciden. Se cuenta en que fraccion de las politicas cada
     variable aparece en la regla, y en cuantas ocupa la RAIZ, que es la
     condicion que la politica evalua primero.
  2. DONDE estan los umbrales. Se reporta la distribucion del umbral de la raiz
     por variable. Si se concentra, hay una condicion compartida aunque las
     politicas sean distintas; si se dispersa, no la hay.
  3. EN QUE SENTIDO. Para cada politica se mira de que lado del corte caen sus
     disparos. Que el sentido sea mixto entre politicas es un resultado, no
     ruido: significa que el frente contiene logicas opuestas.

Se reporta ademas cuantas variables usa efectivamente cada regla: si la mediana
es 2 sobre una profundidad permitida de 4, las politicas son mas simples que el
presupuesto que se les dio.

Los arboles se ajustan sobre los datos de CADA politica y se evaluan sobre ellos:
miden compresibilidad, no capacidad predictiva. Declararlo al citar.

Uso:
    python weap_dps/resumen_reglas.py --accion costera acuerdo
"""
from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import balanced_accuracy_score
from sklearn.tree import DecisionTreeClassifier

CORTO = {"sgi_1": "SGI Q01 (headwaters)", "sgi_2": "SGI Q05 (mid-basin)",
         "sgi_3": "SGI Q09 (coast)", "spi_12": "SPI 12 months",
         "spi_24": "SPI 24 months", "ap_unmet_frac": "unmet demand",
         "truck_frac": "truck share",
         "built_desalacion_costera": "coastal plant built",
         "built_desalacion_completa": "full plant built",
         "built_nuevo_pozo_a_5km": "well built"}
CORTO_ES = {"sgi_1": "SGI Q01 (cabecera)", "sgi_2": "SGI Q05 (zona media)",
            "sgi_3": "SGI Q09 (costa)", "spi_12": "SPI 12 meses",
            "spi_24": "SPI 24 meses", "ap_unmet_frac": "deficit APR",
            "truck_frac": "fraccion camiones",
            "built_desalacion_costera": "costera construida",
            "built_desalacion_completa": "completa construida",
            "built_nuevo_pozo_a_5km": "pozo construido"}
ACC = {"act_desalacion_costera": ("Desalacion costera", "Coastal desalination"),
       "act_desalacion_completa": ("Desalacion completa", "Full desalination"),
       "act_nuevo_pozo_a_5km": ("Pozo 5 km", "Well at 5 km"),
       "act_acuerdo": ("Acuerdo", "Transfer agreement")}
TXF = {
    "es": {"c1": "En que fraccion de las politicas aparece",
           "c2": "Umbral de la primera pregunta",
           "usa": "aparece en la regla", "raiz": "es la PRIMERA pregunta",
           "x1": "% de las politicas", "x2": "valor del umbral (indice estandarizado)",
           "baj": "dispara por DEBAJO", "arr": "dispara por ENCIMA",
           "sup": "Que mira cada politica para decidir, y con que umbral",
           "pie": "Un arbol de profundidad 4 por politica, ajustado sobre sus propias "
                  "decisiones. Punto: mediana del umbral; barra: rango intercuartil.\n"
                  "Las banderas binarias se omiten del panel de umbrales: su corte es "
                  "siempre 0,5."},
    "en": {"c1": "Share of policies in which it appears",
           "c2": "Threshold of the first question",
           "usa": "appears in the rule", "raiz": "is the FIRST question",
           "x1": "% of policies", "x2": "threshold value (standardized index)",
           "baj": "triggers BELOW", "arr": "triggers ABOVE",
           "sup": "What each policy looks at to decide, and at what threshold",
           "pie": "One depth-4 tree per policy, fitted on its own decisions. Dot: median "
                  "threshold; bar: interquartile range.\n"
                  "Binary flags are omitted from the threshold panel: their cut is "
                  "always 0.5."},
}


def ventana(A, j, k):
    prev = np.concatenate([np.zeros_like(A[:, :, :1]), A[:, :, :-1]], axis=2)
    T = ((A == 1) & (prev == 0))[j, :, :, k]
    hay = T.any(axis=1)
    primero = np.where(hay, T.argmax(axis=1), A.shape[2])
    t = np.arange(A.shape[2])[None, :]
    disponible = t <= primero[:, None]
    disparo = np.zeros_like(T)
    for c in np.where(hay)[0]:
        disparo[c, primero[c]] = True
    return disponible, disparo


def figura(resumen, est, lang, out):
    """Dos paneles por accion: cuanto pesa cada variable y donde esta su umbral."""
    T = TXF[lang]
    nom = CORTO_ES if lang == "es" else CORTO
    AZ, GR, RJ = "#2874a6", "#16a085", "#c0392b"
    n = len(resumen)
    peso = np.zeros(len(est))
    for d in resumen:
        peso += d["raiz"] / max(d["n_pol"], 1)
    usado = np.zeros(len(est))
    for d in resumen:
        usado += d["usa"]
    orden_global = [v for v in np.argsort(-peso) if usado[v] > 0]
    fig, axes = plt.subplots(n, 2, figsize=(13.6, 3.9 * n), squeeze=False,
                             gridspec_kw={"width_ratios": [1, 1.05]})
    for r, d in enumerate(resumen):
        npol = d["n_pol"]
        col = GR if "costera" in d["accion"] else "#d68910"
        orden = orden_global
        y = np.arange(len(orden))

        ax = axes[r][0]
        ax.barh(y + .19, [100 * d["usa"][v] / npol for v in orden], height=.36,
                color=col, alpha=.38, label=T["usa"])
        ax.barh(y - .19, [100 * d["raiz"][v] / npol for v in orden], height=.36,
                color=col, label=T["raiz"])
        for i, v in enumerate(orden):
            ax.text(100 * d["usa"][v] / npol + 1.2, i + .19,
                    f"{100*d['usa'][v]/npol:.0f}%", va="center", fontsize=7.8)
            if d["raiz"][v]:
                ax.text(100 * d["raiz"][v] / npol + 1.2, i - .19,
                        f"{100*d['raiz'][v]/npol:.0f}%", va="center",
                        fontsize=7.8, weight="bold")
        ax.set_yticks(y)
        ax.set_yticklabels([nom.get(est[v], est[v]) for v in orden], fontsize=8.5)
        ax.invert_yaxis(); ax.set_xlim(0, 88)
        ax.set_xlabel(T["x1"], fontsize=8.5)
        ax.set_title(f"{ACC[d['accion']][0 if lang == 'es' else 1]}  —  {T['c1']}"
                     f"   (n={npol})", fontsize=10, weight="bold")
        ax.legend(fontsize=7.8, frameon=False, loc="lower right")

        ax = axes[r][1]
        vis = [v for v in orden if d["raiz"][v] >= max(2, .01 * npol)
               and not est[v].startswith("built_")]
        yy = np.arange(len(vis))
        for i, v in enumerate(vis):
            u = np.array(d["umbral"][v])
            baj = float(np.mean(d["sentido"][v]))
            c = AZ if baj >= .5 else RJ
            ax.plot([np.percentile(u, 25), np.percentile(u, 75)], [i, i],
                    color=c, lw=7.0, alpha=.45, solid_capstyle="round")
            ax.plot([np.median(u)], [i], "o", color=c, ms=8, zorder=3)
            ax.annotate("", xy=(np.median(u) + (-.20 if baj >= .5 else .20), i),
                        xytext=(np.median(u), i),
                        arrowprops=dict(arrowstyle="-|>,head_width=0.16,"
                                                   "head_length=0.34",
                                        color=c, lw=.9, shrinkA=6, shrinkB=0))
            x_txt = max(np.percentile(u, 75), np.median(u) + .20) + .10
            ax.text(x_txt, i,
                    f"{np.median(u):+.2f}   ({100*baj:.0f}% {T['baj'].split()[-1].lower()})",
                    va="center", fontsize=7.6, color=c)
        ax.set_yticks(yy)
        ax.set_yticklabels([nom.get(est[v], est[v]) for v in vis], fontsize=8.5)
        ax.invert_yaxis()
        ax.axvline(0, color="#aab7c4", lw=.9, ls=":")
        ax.set_xlim(-2.6, 1.9)
        ax.set_xlabel(T["x2"], fontsize=8.5)
        ax.set_title(T["c2"], fontsize=10, weight="bold")
        from matplotlib.lines import Line2D
        ax.legend(handles=[Line2D([], [], color=AZ, marker="o", ls="none",
                                  label=T["baj"]),
                           Line2D([], [], color=RJ, marker="o", ls="none",
                                  label=T["arr"])],
                  fontsize=7.8, frameon=False, loc="lower left")
        for e in axes[r]:
            e.tick_params(labelsize=8)
            e.spines[["top", "right"]].set_visible(False)
            e.grid(axis="x", alpha=.22, lw=.6)

    fig.suptitle(T["sup"], fontsize=12.5, weight="bold")
    fig.text(0.5, 0.008, T["pie"], ha="center", fontsize=8.2, style="italic")
    fig.tight_layout(rect=[0, 0.045, 1, 0.955])
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print(f"\nfigura: {out}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--npz", type=Path,
                    default=Path("results/estados_disparo_iter02.npz"))
    ap.add_argument("--accion", nargs="+", default=["costera", "acuerdo"])
    ap.add_argument("--profundidad", type=int, default=4)
    ap.add_argument("--csv", type=Path, default=Path("results/reglas_por_politica.csv"))
    ap.add_argument("--fig", type=Path, default=None)
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    a = ap.parse_args()

    z = np.load(a.npz, allow_pickle=True)
    S, A = z["S"], z["A"]
    est = [str(x) for x in z["estado"]]
    acc = [str(x) for x in z["acciones"]]
    filas = []
    resumen = []

    for nombre in a.accion:
        k = next(i for i, n in enumerate(acc) if nombre in n)
        usa = np.zeros(len(est))
        raiz = np.zeros(len(est))
        umbral = {v: [] for v in range(len(est))}
        sentido = {v: [] for v in range(len(est))}
        bal, n_vars, n_pol = [], [], 0

        for j in range(S.shape[0]):
            disponible, disparo = ventana(A, j, k)
            X, y = S[j][disponible], disparo[disponible].astype(int)
            ok = np.isfinite(X).all(axis=1)
            X, y = X[ok], y[ok]
            if y.sum() < 3 or len(y) - y.sum() < 3:
                continue
            arb = DecisionTreeClassifier(max_depth=a.profundidad,
                                         class_weight="balanced",
                                         min_samples_leaf=3, random_state=0)
            arb.fit(X, y)
            n_pol += 1
            bal.append(balanced_accuracy_score(y, arb.predict(X)))
            f = arb.tree_.feature
            usados = np.unique(f[f >= 0])
            n_vars.append(len(usados))
            for v in usados:
                usa[v] += 1
            v0, t0 = int(f[0]), float(arb.tree_.threshold[0])
            raiz[v0] += 1
            umbral[v0].append(t0)
            # De que lado del corte caen los disparos de ESTA politica.
            frac_bajo = float((X[y == 1, v0] <= t0).mean())
            sentido[v0].append(frac_bajo)
            filas.append({"accion": acc[k], "politica": j,
                          "raiz": est[v0], "umbral": t0,
                          "disparos_bajo_umbral": frac_bajo,
                          "n_variables": len(usados),
                          "exactitud_balanceada": bal[-1]})

        resumen.append({"accion": acc[k], "n_pol": n_pol, "usa": usa.copy(),
                        "raiz": raiz.copy(),
                        "umbral": {v: list(u) for v, u in umbral.items()},
                        "sentido": {v: list(u) for v, u in sentido.items()},
                        "bal": list(bal)})
        print("\n" + "=" * 78)
        print(f"{acc[k]}   —   {n_pol} politicas con disparos suficientes")
        print("=" * 78)
        print(f"  exactitud balanceada: mediana {np.median(bal):.3f} "
              f"[p25 {np.percentile(bal,25):.3f} - p75 {np.percentile(bal,75):.3f}]"
              f"  |  >= 0.95 en {100*np.mean(np.array(bal)>=.95):.0f} % de las politicas")
        print(f"  variables que usa cada regla: mediana {np.median(n_vars):.0f} "
              f"de {len(est)} (permitidas hasta {2**a.profundidad - 1} divisiones)")
        print()
        print(f"  {'variable':<28} {'en la regla':>12} {'en la RAIZ':>11} "
              f"{'umbral raiz (mediana [p25-p75])':>34} {'disparos bajo':>14}")
        orden = np.argsort(-raiz)
        for v in orden:
            if usa[v] == 0:
                continue
            u = np.array(umbral[v])
            txt = (f"{np.median(u):+.2f} [{np.percentile(u,25):+.2f} - "
                   f"{np.percentile(u,75):+.2f}]" if len(u) >= 4 else
                   (f"{np.median(u):+.2f}" if len(u) else "-"))
            sg = (f"{100*np.mean(sentido[v]):.0f} %" if len(sentido[v]) else "-")
            print(f"  {est[v]:<28} {100*usa[v]/n_pol:>11.0f}% {100*raiz[v]/n_pol:>10.0f}% "
                  f"{txt:>34} {sg:>14}")

    if resumen:
        figura(resumen, est, a.lang,
               a.fig or Path("results/figuras/M3_reglas"
                             + ("" if a.lang == "es" else "_en") + ".png"))
    if filas:
        import csv as _csv
        a.csv.parent.mkdir(parents=True, exist_ok=True)
        with open(a.csv, "w", newline="", encoding="utf-8-sig") as fh:
            w = _csv.DictWriter(fh, fieldnames=list(filas[0]))
            w.writeheader(); w.writerows(filas)
        print(f"\ndetalle por politica: {a.csv}  ({len(filas)} filas)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
