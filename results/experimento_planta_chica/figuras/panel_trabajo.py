# Panel del compromiso entre EMPLEO AGRICOLA y los dos objetivos que mejoran:
# costo de suministro y deficit de agua potable.
#
# DATOS VIEJOS, a proposito. La rejilla y las redes de este panel comparten el
# entorno del experimento del Acuerdo decretado —sin planta inicial, paso minimo
# 0.020 m3/s, fijo de campania 1905 MCLP— asi que son comparables ENTRE SI. No
# son comparables con el experimento de la planta chica, y por eso el archivo
# sale rotulado: es la plantilla, no el resultado.
#
# Cada panel trae su propio frente BICRITERIO, no la proyeccion del frente de
# cuatro objetivos. La proyeccion de un frente tetradimensional sobre dos ejes
# no es un frente: deja puntos dominados en el plano que se ve, y el borde se
# lee mal. El frente bicriterio es exactamente «lo mejor que se puede hacer en
# estos dos ejes», que es lo que se quiere mirar.
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt          # noqa: E402
import numpy as np                       # noqa: E402

RAIZ = Path(r"C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS")
SALIDA = RAIZ / "results" / "experimento_planta_chica" / "figuras"
CLP_USD = 980.0
N8 = ['J1_gw_storage', 'J2_unmet_ap', 'J3_agri_value', 'J4_supply_cost',
      'J51_mean_town_fail', 'J52_worst_year_frac', 'J6_coastal_salinity',
      'J7_agri_labor']

# ─── rejilla ───────────────────────────────────────────────────────────────
z = np.load(RAIZ / "results/experimento_decreto/crec_obra_bsat_fija.npz",
            allow_pickle=True)
c, T = list(z["columnas"]), z["tabla"]
g_J2 = T[:, c.index("J2_unmet_ap")] / 1e6
g_J4 = T[:, c.index("J4_supply_cost")] / CLP_USD / 1e6
g_J7 = -T[:, c.index("J7_agri_labor")]

# ─── redes ─────────────────────────────────────────────────────────────────
r_J2, r_J4, r_J7 = [], [], []
for f in sorted((RAIZ / "runs_weap/dps_decretado").glob("*.dat")):
    A = np.array(pickle.load(open(f, "rb"))["all_objectives"], float)
    r_J2.append(A[:, N8.index("J2_unmet_ap")] / 1e6)
    r_J4.append(A[:, N8.index("J4_supply_cost")] / CLP_USD / 1e6)
    r_J7.append(-A[:, N8.index("J7_agri_labor")])
r_J2, r_J4, r_J7 = (np.concatenate(x) for x in (r_J2, r_J4, r_J7))


def frente(x, y):
    """Indices no dominados minimizando x y MAXIMIZANDO y, ordenados por x."""
    o = np.lexsort((-y, x))
    keep, mejor = [], -np.inf
    for i in o:
        if y[i] > mejor:
            keep.append(i)
            mejor = y[i]
    return np.array(keep)


GRIS, AZUL, ROJO, NARANJA = "#b9b9b9", "#1f4e79", "#c0392b", "#e8820c"

# ─── EL TRAMO DEL CODO ─────────────────────────────────────────────────────
# En el panel del deficit el frente cambia de pendiente alrededor de
# J2 = 0.1 Mm3: a la derecha es casi horizontal —el deficit baja casi sin
# costo en empleo— y a la izquierda cae en vertical. Estas son las politicas
# de ese tramo vertical, las que exprimen el ultimo 5% del deficit.
#
# Son los puntos DEL FRENTE J7-J2 que caen en ese tramo, no todas las celdas
# con deficit bajo: la region J2 <= 0.18 contiene 672 de las 1452 celdas, casi
# la mitad de la rejilla, y resaltarla entera no marca ningun quiebre.
#
# El MISMO conjunto se marca en los dos paneles. Ese es el punto del pedido:
# en el panel del deficit estos puntos forman el borde vertical, y en el del
# costo se ve cuanto dinero cuestan esas mismas politicas.
#
# Son DOS por familia: los dos puntos del vertice, o sea los de mayor empleo
# dentro del tramo. Marcar los 23 del tramo entero no dejaba ver donde cae el
# vertice en el panel del costo, que es la pregunta.
CODO = 0.18
N_VERTICE = 2


def vertice(x, y, n=N_VERTICE):
    """Los `n` puntos de mayor `y` entre los no dominados con x <= CODO."""
    f = frente(x, y)
    f = f[x[f] <= CODO]
    m = np.zeros(len(x), bool)
    m[f[np.argsort(-y[f])[:n]]] = True
    return m


codo_g = vertice(g_J2, g_J7)
codo_r = vertice(r_J2, r_J7)

fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.6))

for ax, (gx, rx, etq) in zip(axes, [
        (g_J4, r_J4, "J4  costo de suministro  [MUSD]"),
        (g_J2, r_J2, "J2  déficit de agua potable  [Mm³]")]):

    ax.scatter(gx, g_J7, s=9, c=GRIS, lw=0, zorder=1,
               label=f"regla, las {len(gx)} celdas")
    fg = frente(gx, g_J7)
    ax.plot(gx[fg], g_J7[fg], "-o", color=AZUL, ms=5, lw=1.8, zorder=3,
            label=f"frente de la regla ({len(fg)})")

    ax.scatter(rx, r_J7, s=26, facecolors="none", edgecolors=ROJO, lw=1.1,
               zorder=2, label=f"red de 42 pesos, {len(rx)} soluciones")
    fr = frente(rx, r_J7)
    ax.plot(rx[fr], r_J7[fr], "--s", color=ROJO, ms=5, lw=1.6, zorder=4,
            label=f"frente de la red ({len(fr)})")

    # El halo va DEBAJO de los frentes para no taparlos, y abarca las dos
    # familias: el conjunto resaltado es el mismo en los dos paneles.
    ax.scatter(np.concatenate([gx[codo_g], rx[codo_r]]),
               np.concatenate([g_J7[codo_g], r_J7[codo_r]]),
               s=190, facecolors="none", edgecolors=NARANJA, lw=2.4, zorder=5,
               label=f"vértice del codo: {N_VERTICE} por familia")

    ax.set_xlabel(etq)
    ax.grid(alpha=.25, lw=.6)
    ax.set_axisbelow(True)

axes[0].set_ylabel("J7  empleo agrícola  [jornadas]")
axes[1].tick_params(labelleft=False)
axes[1].sharey(axes[0])

fig.suptitle(
    "El empleo agrícola es lo que se entrega a cambio de costo y de déficit\n"
    "arriba y a la izquierda es mejor en los dos paneles  ·  "
    "DATOS DEL ACUERDO DECRETADO, no de la planta chica",
    fontsize=11)
axes[0].legend(fontsize=8.5, loc="lower right", framealpha=.92)
fig.tight_layout(rect=(0, 0, 1, .93))

SALIDA.mkdir(parents=True, exist_ok=True)
out = SALIDA / "fig5_trabajo_vs_costo_y_deficit_DATOS_VIEJOS.png"
fig.savefig(out, dpi=160)
print(f"guardado {out}")

print(f"\nvertice del codo ({N_VERTICE} por familia):")
for n, m, x2 in [("regla", codo_g, g_J2), ("red  ", codo_r, r_J2)]:
    J4m = (g_J4 if n == "regla" else r_J4)[m]
    J7m = (g_J7 if n == "regla" else r_J7)[m]
    for a in range(m.sum()):
        print(f"  {n}  J2 {x2[m][a]:7.4f} Mm3   J4 {J4m[a]:6.2f} MUSD"
              f"   J7 {J7m[a]:.0f} jornadas")

# ─── lo que el panel dice en numeros ───────────────────────────────────────
for nom, x, y, et in [("regla ", g_J4, g_J7, "J4"), ("red   ", r_J4, r_J7, "J4"),
                      ("regla ", g_J2, g_J7, "J2"), ("red   ", r_J2, r_J7, "J2")]:
    f = frente(x, y)
    print(f"{nom} frente en J7-{et}: {len(f):4d} puntos | "
          f"{et} de {x[f].min():8.3f} a {x[f].max():8.3f} | "
          f"J7 de {y[f].min():.0f} a {y[f].max():.0f}")
