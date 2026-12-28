# -*- coding: utf-8 -*-
"""La REGLA que aprendio el DPS, dibujada entera, contra la del decreto.

QUE MUESTRA. El estado que la red observa tiene solo dos entradas —el SPI12 y
la capacidad ya instalada— de modo que la politica no hay que resumirla: se
puede graficar la funcion completa. Eje X el SPI12, eje Y lo que la red decide.
El decreto, que es un escalon en -1.04, va sobre los mismos ejes.

Asi la comparacion deja de ser un numero de costo y pasa a ser una forma.

COMO SE RECONSTRUYE, Y POR QUE NO HACE FALTA SIMULAR. El `.dat` guarda los 42
parametros de cada politica. La red es

    pi = sigmoide( tanh(s @ W1 + b1) @ W2 + b2 )          s = [spi, cap/Qmax]

con N=2 entradas, M=8 ocultas y K=2 salidas (42 = N*M + M + M*K + K). Evaluarla
en una grilla de SPI no toca el emulador ni el zarr: es aritmetica de matrices.
El mapeo de `pi` a accion es el de `dps_restringido._build_policy_from_params`:

    pi[0] > 0.5                   -> el Acuerdo se activa (palanca binaria)
    Q_MAX_DESAL * pi[1]           -> capacidad COMPROMETIDA de planta, con piso
                                     Q_MIN_DESAL y tope Q_INICIAL_MAX_DESAL en
                                     el primer compromiso

EL FRENTE CONTRA EL RESTO. Las 50 politicas de cada semilla son el archivo no
dominado en CINCO objetivos, pero proyectado al plano J2-J4 la mayoria queda
dominada. Se dibujan todas: en gris las dominadas o infactibles —las corridas
menos optimas— y en color las que cumplen el techo y estan sobre el frente
J2-J4. El contraste es el punto de la figura.

EL CORTE EN CAPACIDAD. `built_desalacion_completa` NO es binario: es la
capacidad instalada dividida por Q_MAX_DESAL, o sea continua en [0,1]. Por eso
la figura es un CORTE y no la superficie entera; por omision en 0, que es el
estado en que se toma la decision de construir.

Uso:  python weap_dps/figura_politica_dps.py
      python weap_dps/figura_politica_dps.py --modo movil --ingles
"""
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
DPS_DIR = RAIZ / "runs_weap" / "dps_decretado"
OUT = RAIZ / "results" / "acuerdo_decretado" / "figuras"
OUT.mkdir(parents=True, exist_ok=True)

USD, TECHO, U_DECRETO = 980.0, 0.10, -1.04
Q_MAX_DESAL, Q_MIN_DESAL = 0.30, 0.005
N_EST, M_OCULTAS, K_SAL = 2, 8, 2

COL_FRENTE, COL_RESTO, COL_DECRETO = "#6a4c93", "#b8b8b8", "#c1121f"

IDIOMA = "es"
_EN = {
    "SPI12 observado  (mas seco hacia la izquierda)":
        "Observed SPI12  (drier to the left)",
    "Acuerdo: salida de la red": "Agreement: network output",
    "Planta: capacidad comprometida  [m3/s]":
        "Plant: committed capacity  [m³/s]",
    "se activa por encima de 0.5": "activates above 0.5",
    "umbral del decreto  -1.04": "decree threshold  -1.04",
    "regla del decreto": "decree rule",
    "frente J2-J4  (no dominadas)": "J2-J4 front  (non-dominated)",
    "politicas dominadas": "dominated policies",
    "Que decide la red segun lo seco que este":
        "What the network decides, given how dry it is",
    "Cuanta planta compromete": "How much plant it commits",
}


def T(s):
    return _EN.get(s, s) if IDIOMA == "en" else s


def red(P, spi, cap_frac):
    """Las K salidas de la politica `P` en cada valor de `spi`, con la capacidad
    instalada fijada en `cap_frac`. Replica exactamente la expresion de
    `_build_policy_from_params`; cualquier cambio alla hay que traerlo aca."""
    N, M, K = N_EST, M_OCULTAS, K_SAL
    P = np.asarray(P, float)
    W1 = P[:N * M].reshape(N, M)
    b1 = P[N * M:N * M + M]
    W2 = P[N * M + M:N * M + M + M * K].reshape(M, K)
    b2 = P[N * M + M + M * K:]
    s = np.column_stack([spi, np.full_like(spi, cap_frac)])
    return 1.0 / (1.0 + np.exp(-(np.tanh(s @ W1 + b1) @ W2 + b2)))


def capacidad(pi_desal):
    """De la salida continua a capacidad comprometida, con el piso de
    Q_MIN_DESAL: bajo ese caudal no se moviliza ninguna obra."""
    q = Q_MAX_DESAL * pi_desal
    return np.where(q < Q_MIN_DESAL, 0.0, q)


def cargar(modo):
    """Politicas y objetivos de las dos semillas de una rama."""
    pat = "acu_completa_movil_seed*.dat" if modo == "movil" else "acu_completa_seed*.dat"
    Ps, Js = [], []
    for f in sorted(DPS_DIR.glob(pat)):
        d = pickle.load(open(f, "rb"))
        nm = list(d["objective_names"])
        i2, i4 = nm.index("J2_unmet_ap"), nm.index("J4_supply_cost")
        for (v, _o), todo in zip(d["result"], d["all_objectives"]):
            Ps.append(np.asarray(v, float))
            Js.append((todo[i2] * 1e-6, todo[i4] / USD / 1e6))
    if not Ps:
        raise SystemExit(f"no hay .dat de '{modo}' en {DPS_DIR}")
    return np.array(Ps), np.array(Js)


def en_frente(J):
    """Mascara de las politicas NO DOMINADAS en el plano (J2, J4).

    Sin filtrar por el techo de servicio, y no por descuido. Cruzar las dos
    condiciones deja UNA sola politica en la rama fija y dos en la movil: entre
    las 15 factibles la mas barata tiene ademas J2 = 0 exacto, de modo que
    domina a todas las demas y el 'frente' degenera en un punto. Un punto no se
    puede contrastar contra 99 lineas grises. El frente sin restringir son 4
    politicas en las dos ramas, que es el compromiso real entre deficit y costo
    y lo que la figura quiere mostrar.
    """
    m = np.zeros(len(J), bool)
    for i in range(len(J)):
        dom = ((J[:, 0] <= J[i, 0]) & (J[:, 1] <= J[i, 1])
               & ((J[:, 0] < J[i, 0]) | (J[:, 1] < J[i, 1])))
        m[i] = not dom.any()
    return m


def figura(modo, cap_frac, sin_titulo):
    Ps, J = cargar(modo)
    frente = en_frente(J)
    spi = np.linspace(-3.0, 1.6, 400)
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 5.0))

    # Las del resto PRIMERO y en gris, para que el frente quede encima: son el
    # fondo contra el que se lee la forma de las buenas, no un dato en si.
    for ax, k in zip(axes, (0, 1)):
        # El gris va MUY tenue: son 96 lineas y su papel es dar la nube contra
        # la que se lee la forma de las cuatro buenas, no leerse una por una.
        for grupo, col, lw, alfa, z in ((~frente, COL_RESTO, 0.8, 0.35, 2),
                                        (frente, COL_FRENTE, 2.4, 0.95, 4)):
            for P in Ps[grupo]:
                y = red(P, spi, cap_frac)[:, k]
                ax.plot(spi, y if k == 0 else capacidad(y),
                        color=col, lw=lw, alpha=alfa, zorder=z)
        ax.axvline(U_DECRETO, color="#e09f3e", lw=1.6, zorder=3)
        ax.annotate(T("umbral del decreto  -1.04"), xy=(U_DECRETO, 0.02),
                    xycoords=("data", "axes fraction"), rotation=90,
                    fontsize=8, color="#b07d1e", ha="right", va="bottom")
        ax.set_xlim(spi[0], spi[-1])
        ax.set_xlabel(T("SPI12 observado  (mas seco hacia la izquierda)"))
        ax.grid(alpha=0.25, lw=0.6)

    # ── Izquierda: el Acuerdo, en los mismos terminos que el decreto ────────
    ax = axes[0]
    ax.axhline(0.5, color="#444444", lw=1.1, ls=":", zorder=3)
    ax.annotate(T("se activa por encima de 0.5"), xy=(0.985, 0.5),
                xycoords=("axes fraction", "data"), fontsize=8,
                color="#444444", ha="right", va="bottom")
    # El decreto como escalon: 1 por debajo de -1.04, 0 por encima. Es la unica
    # forma que la regla puede tomar, y la comparacion es justamente esa.
    ax.step([spi[0], U_DECRETO, spi[-1]], [1.0, 0.0, 0.0], where="post",
            color=COL_DECRETO, lw=2.2, ls="--", zorder=5,
            label=T("regla del decreto"))
    ax.set_ylim(-0.04, 1.04)
    ax.set_ylabel(T("Acuerdo: salida de la red"))
    if not sin_titulo:
        ax.set_title(T("Que decide la red segun lo seco que este"), fontsize=10)

    # ── Derecha: la planta ──────────────────────────────────────────────────
    ax = axes[1]
    ax.set_ylabel(T("Planta: capacidad comprometida  [m3/s]"))
    if not sin_titulo:
        ax.set_title(T("Cuanta planta compromete"), fontsize=10)

    import matplotlib.lines as mlines
    h = [mlines.Line2D([], [], color=COL_FRENTE, lw=2.4,
                       label=T("frente J2-J4  (no dominadas)")),
         mlines.Line2D([], [], color=COL_RESTO, lw=0.9,
                       label=T("politicas dominadas")),
         mlines.Line2D([], [], color=COL_DECRETO, lw=2.2, ls="--",
                       label=T("regla del decreto"))]
    fig.legend(handles=h, fontsize=9, loc="lower center", ncol=3,
               frameon=False, bbox_to_anchor=(0.5, 0.004))
    fig.tight_layout(rect=(0, 0.085, 1, 1.0))
    tag = f"_{modo}" + ("" if cap_frac == 0 else f"_cap{cap_frac:g}")
    tag += "_en" if IDIOMA == "en" else ""
    f = OUT / f"fig4_politica_dps{tag}.png"
    fig.savefig(f, dpi=160)
    plt.close(fig)
    ok = (J[:, 0] <= TECHO + 1e-12).sum()
    print(f"  {frente.sum()} de {len(Ps)} politicas en el frente J2-J4 "
          f"({ok} cumplen el techo de {TECHO} Mm3)")
    return f


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modo", default="historica", choices=("historica", "movil"))
    ap.add_argument("--cap", type=float, default=0.0,
                    help="capacidad instalada del corte, como fraccion de Qmax")
    ap.add_argument("--ingles", action="store_true")
    ap.add_argument("--sin-titulo", action="store_true")
    a = ap.parse_args()
    IDIOMA = "en" if a.ingles else "es"
    print("escrito:", figura(a.modo, a.cap, a.sin_titulo))
