# fig6: UN caso de la red abierto en sus 12 mundos, con zoom a su vecindad.
#
#   python panel_climas.py <J7 objetivo> <sufijo>
#
# El caso se elige por J7 y, entre los de J7 parecido, por menor deficit, que
# es el mismo criterio del guion de series: las dos figuras deben hablar de la
# MISMA politica o la comparacion entre ellas no significa nada.
#
# El panel de contexto se conserva arriba porque un zoom sin referencia no dice
# si la zona es grande o chica.
import pickle
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches      # noqa: E402
import matplotlib.pyplot as plt            # noqa: E402
import numpy as np                         # noqa: E402

RAIZ = Path(r"C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS")
SALIDA = RAIZ / "results" / "experimento_planta_chica" / "figuras"
CLP_USD = 980.0
J2i, J4i, J7i = 1, 3, 7
CLIMAS = [0, 45, 63, 9, 27, 18, 36, 54, 526, 693, 779, 882]
ES_GCM = np.array([c < 100 for c in CLIMAS])
PP = {0: 130, 45: 158, 9: 185, 63: 185, 18: 201, 27: 201, 36: 216, 54: 235}
TRES = {0: ("seco", "dry"), 18: ("normal", "normal"), 54: ("húmedo", "wet")}

J7_OBJ = float(sys.argv[1]) if len(sys.argv) > 1 else 5794.0
SUF = sys.argv[2] if len(sys.argv) > 2 else "vertice"

T = {
 "es": dict(x4="J4  costo de suministro  [MUSD]",
            x2="J2  déficit de agua potable  [Mm³]",
            y="J7  empleo agrícola  [jornadas]",
            reg="regla, 1452 celdas", freg="frente de la regla",
            red="red, 200 soluciones", fred="frente de la red",
            gcm="los 8 GCM", sin="las 4 sequías sintéticas",
            rob="agregado robusto del caso (12 mundos)",
            ctx="contexto", zoom="zoom a la vecindad del caso",
            tit="Un solo caso de la red abierto en sus 8 GCM",
            sub="★ agregado robusto sobre los 12 mundos (media + "
                "semidesviación)   ● cada GCM por separado   ·   las 4 "
                "sequías sintéticas no se dibujan",
            pie="DATOS DEL ACUERDO DECRETADO", jor="jornadas", i=0),
 "en": dict(x4="J4  supply cost  [MUSD]",
            x2="J2  unmet drinking-water demand  [Mm³]",
            y="J7  agricultural employment  [person-days]",
            reg="rule, 1452 cells", freg="rule front",
            red="network, 200 solutions", fred="network front",
            gcm="the 8 GCMs", sin="the 4 synthetic droughts",
            rob="robust aggregate of the case (12 worlds)",
            ctx="context", zoom="zoom to the neighbourhood of the case",
            tit="A single network policy opened into its 8 GCMs",
            sub="★ robust aggregate over all 12 worlds (mean + semideviation)"
                "   ● each GCM separately   ·   the 4 synthetic droughts are "
                "not plotted",
            pie="DECREED-AGREEMENT DATA", jor="person-days", i=1),
}

z = np.load(RAIZ / "results/experimento_decreto/crec_obra_bsat_fija.npz",
            allow_pickle=True)
c, Tb = list(z["columnas"]), z["tabla"]
g_J2 = Tb[:, c.index("J2_unmet_ap")] / 1e6
g_J4 = Tb[:, c.index("J4_supply_cost")] / CLP_USD / 1e6
g_J7 = -Tb[:, c.index("J7_agri_labor")]

rA, rPE, origen = [], [], []
for f in sorted((RAIZ / "runs_weap/dps_decretado").glob("*.dat")):
    o = pickle.load(open(f, "rb"))
    A = np.array(o["all_objectives"], float)
    rA.append(A)
    rPE.append(np.array(o["por_escenario"], float))
    origen += [(f.name, i) for i in range(len(A))]
rA, rPE = np.vstack(rA), np.concatenate(rPE, 0)
r_J2, r_J4, r_J7 = rA[:, J2i] / 1e6, rA[:, J4i] / CLP_USD / 1e6, -rA[:, J7i]

cand = sorted(range(len(r_J7)), key=lambda i: (round(abs(r_J7[i] - J7_OBJ)),
                                               r_J2[i]))
SEL = cand[0]
print(f"caso: {origen[SEL]}  J2 {r_J2[SEL]:.4f}  J4 {r_J4[SEL]:.2f}  "
      f"J7 {r_J7[SEL]:.0f}")
x2, x4, x7 = (rPE[SEL, :, J2i] / 1e6, rPE[SEL, :, J4i] / CLP_USD / 1e6,
              -rPE[SEL, :, J7i])


def frente(x, y):
    o = np.lexsort((-y, x))
    keep, mejor = [], -np.inf
    for i in o:
        if y[i] > mejor:
            keep.append(i)
            mejor = y[i]
    return np.array(keep)


GRIS, AZUL, ROJO, VERDE = "#b9b9b9", "#1f4e79", "#c0392b", "#1e8449"

for lang, t in T.items():
    fig = plt.figure(figsize=(13.6, 9.4))
    gs = fig.add_gridspec(2, 2, height_ratios=[1, 1.25], hspace=.30, wspace=.18)

    def dibuja(ax, gx, rx, xs, etq, zoom):
        ax.scatter(gx, g_J7, s=7, c=GRIS, lw=0, zorder=1,
                   label=None if zoom else t["reg"])
        f = frente(gx, g_J7)
        ax.plot(gx[f], g_J7[f], "-", color=AZUL, lw=1.5, zorder=2,
                label=None if zoom else t["freg"])
        f = frente(rx, r_J7)
        ax.plot(rx[f], r_J7[f], "--", color=ROJO, lw=1.5, zorder=2,
                label=None if zoom else t["fred"])
        ax.scatter(rx, r_J7, s=14, facecolors="none", edgecolors=ROJO, lw=.8,
                   zorder=2, label=None if zoom else t["red"])
        # SOLO LOS 8 GCM. Las cuatro sequias sinteticas —runs 526, 693, 779 y
        # 882— se dejan fuera del dibujo: son series impuestas, no proyecciones
        # climaticas, y sus cuadrados cargaban el panel sin agregar lectura.
        #
        # La ESTRELLA NO CAMBIA: sigue siendo el agregado robusto sobre los 12
        # mundos, que es el valor con que se optimizo. Dibujar 8 puntos y
        # recalcular la estrella con 8 daria una figura coherente consigo misma
        # pero ajena al frente que la rodea, asi que se conserva el agregado de
        # los 12 y se dice en el subtitulo.
        for a in np.flatnonzero(ES_GCM):
            ax.plot([rx[SEL], xs[a]], [r_J7[SEL], x7[a]], "-", color=VERDE,
                    lw=.7, alpha=.5, zorder=3)
        ax.scatter(xs[ES_GCM], x7[ES_GCM], s=34, color=VERDE, lw=0, zorder=4,
                   label=None if zoom else t["gcm"])
        ax.scatter([rx[SEL]], [r_J7[SEL]], s=230, marker="*", color=VERDE,
                   edgecolors="k", lw=.9, zorder=6,
                   label=None if zoom else t["rob"])
        if zoom:
            # Solo los tres climas de referencia llevan etiqueta, y sin el
            # numero de run: el identificador interno no le dice nada al lector
            # y los otros cinco GCM solo necesitan estar, no nombrarse.
            for a in np.flatnonzero(ES_GCM):
                if CLIMAS[a] in TRES:
                    ax.annotate(TRES[CLIMAS[a]][t["i"]], (xs[a], x7[a]),
                                fontsize=9.5, weight="bold",
                                xytext=(9, -4), textcoords="offset points",
                                color="#145a32")
            # El encuadre se calcula sobre los 8 GCM mas la estrella. Si se
            # calculara solo sobre los 8, la estrella —agregado de los 12—
            # podria quedar fuera del zoom.
            zx = np.append(xs[ES_GCM], rx[SEL])
            zy = np.append(x7[ES_GCM], r_J7[SEL])
            mx = (zx.max() - zx.min()) * .20
            my = (zy.max() - zy.min()) * .16
            ax.set_xlim(zx.min() - mx, zx.max() + mx * 2.4)
            ax.set_ylim(zy.min() - my, zy.max() + my)
        ax.set_xlabel(etq)
        ax.grid(alpha=.25, lw=.6)
        ax.set_axisbelow(True)

    for col, (etq, gx, rx, xs) in enumerate(
            [(t["x4"], g_J4, r_J4, x4), (t["x2"], g_J2, r_J2, x2)]):
        a0 = fig.add_subplot(gs[0, col])
        dibuja(a0, gx, rx, xs, etq, zoom=False)
        a1 = fig.add_subplot(gs[1, col])
        dibuja(a1, gx, rx, xs, etq, zoom=True)
        x0, x1 = a1.get_xlim()
        y0, y1 = a1.get_ylim()
        a0.add_patch(mpatches.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False,
                                        ec=VERDE, lw=1.6, ls=":", zorder=7))
        if col == 0:
            a0.set_ylabel(t["y"])
            a1.set_ylabel(t["y"])
            a0.legend(fontsize=8, loc="lower right", framealpha=.93)
        a0.set_title(t["ctx"], fontsize=9.5)
        a1.set_title(t["zoom"], fontsize=9.5)

    fig.suptitle(
        f"{t['tit']}  ·  {origen[SEL][0].replace('.dat', '')} "
        f"#{origen[SEL][1]}  (J7 {r_J7[SEL]:.0f} {t['jor']})\n"
        f"{t['sub']}  ·  {t['pie']}", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, .935))
    SALIDA.mkdir(parents=True, exist_ok=True)
    sfx = "" if lang == "es" else "_en"
    out = SALIDA / f"fig6_caso_{SUF}_por_clima_DATOS_VIEJOS{sfx}.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print(f"guardado {out.name}")

print("\nel caso, mundo por mundo:")
for a in np.argsort(-x7):
    et = f"{PP[CLIMAS[a]]} mm/año" if ES_GCM[a] else "sequía sintética"
    print(f"  run {CLIMAS[a]:4d} {et:17s} J2 {x2[a]:7.4f} Mm³  "
          f"J4 {x4[a]:6.2f} MUSD  J7 {x7[a]:6.0f}")
print(f"  ROBUSTO  {'':18s} J2 {r_J2[SEL]:7.4f} Mm³  "
      f"J4 {r_J4[SEL]:6.2f} MUSD  J7 {r_J7[SEL]:6.0f}")
