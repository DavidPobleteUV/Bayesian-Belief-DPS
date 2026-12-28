# -*- coding: utf-8 -*-
"""
figura_experimento_decreto.py — las figuras del experimento del decreto, con el
conjunto de objetivos vigente: J2 deficit, J4 costo, J3 valor agricola y
J7 trabajo agricola. Sin J51 ni J52.

Reemplaza a figura_decreto.py, que todavia graficaba J51 y J52 y leia los .npz
del prefijo viejo en results/.

  fig1  CASOS 1 Y 2: cada objetivo contra el umbral de SPI12, con las dos
        referencias superpuestas y el -1.04 del decreto marcado. El caso 1 es el
        punto de la curva historica en -1.04; el caso 2, el de la movil.
  fig2  FRENTE deficit vs trabajo. Es el intercambio que J2 y J4 no muestran:
        el Acuerdo mejora el servicio y abarata el suministro a la vez, asi que
        en (J2, J4) no hay intercambio ninguno. El precio aparece en J7.
  fig3  LA MESETA. Año de primera construccion de la obra sobre la grilla de
        121 celdas, y su rango entre los 12 mundos. Donde el rango es 0 la regla
        no discrimina: construye lo mismo pase lo que pase.
  fig4  ESCALERA DE CONDICIONALIDAD. Construir ya / mejor regla unica / vision
        perfecta, por observable.

UNIDADES. J3 y J4 estan en CLP acumulados (NPV al 10%) en los .npz; aqui se
pasan a millones de USD a 980 CLP/USD, que es la convencion de presentacion de
`cost_calculator`. J2 en hm3 acumulados. J7 en jornadas/ano promedio del
horizonte.

Uso:
    python weap_dps/figura_experimento_decreto.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results" / "experimento_decreto"
SUP, INK, INK2, MUTED = "#fcfcfb", "#0b0b0b", "#52514e", "#898781"
GRID, BASE = "#e1e0d9", "#c3c2b7"
SERIE = ["#2a78d6", "#eb6834"]            # historica, movil
UMBRAL_DECRETO, D_DECRETO = -1.04, 26
USD = 980.0                               # CLP por USD, solo presentacion
TECHO = 0.10                              # Mm3 por mundo, para fig4

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Segoe UI", "DejaVu Sans"],
    "font.size": 8.5, "figure.facecolor": SUP, "axes.facecolor": SUP,
    "text.color": INK, "axes.labelcolor": INK2,
    "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.edgecolor": BASE, "axes.linewidth": 0.8,
    "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False,
})

# nombre, signo para mostrar, escala, unidad
OBJ = {
    "J2_unmet_ap":    ("Déficit de agua potable", 1, 1e6, "hm³ acumulados"),
    "J4_supply_cost": ("Costo de abastecimiento", 1, USD * 1e6, "MUSD"),
    "J3_agri_value":  ("Valor de producción agrícola", -1, USD * 1e6, "MUSD"),
    "J7_agri_labor":  ("Trabajo agrícola", -1, 1.0, "jornadas/año"),
}
CUATRO = ["J2_unmet_ap", "J4_supply_cost", "J3_agri_value", "J7_agri_labor"]
ETI = {"historica": "SPI12 con referencia histórica fija",
       "movil": "SPI12 re-estandarizado en 2030/2040/2050"}
# por_escenario: [J1, J2, J3, J4, J51, J52, J6, J7]
IX_PE = {"J2_unmet_ap": 1, "J3_agri_value": 2, "J4_supply_cost": 3,
         "J7_agri_labor": 7}
OBSERVABLES = [("obra_spi48_fija", "SPI48"), ("obra_bsat_fija", "bsat"),
               ("obra_sgi", "SGI"), ("obra_spi48_o_sgi", "SPI48 O SGI")]


def cargar(nombre):
    f = RES / f"{nombre}.npz"
    if not f.exists():
        raise SystemExit(f"falta {f}")
    z = np.load(f, allow_pickle=True)
    cols = [str(c) for c in z["columnas"]]
    return z, z["tabla"], {c: i for i, c in enumerate(cols)}


def no_dominadas(F: np.ndarray) -> np.ndarray:
    """F en convencion de MINIMIZACION."""
    m = np.ones(len(F), bool)
    for i in range(len(F)):
        if np.any(np.all(F <= F[i], axis=1) & np.any(F < F[i], axis=1)):
            m[i] = False
    return m


def val(M, ix, nom):
    _, sg, esc, _ = OBJ[nom]
    return sg * M[:, ix[nom]] / esc


# ══ fig1: casos 1 y 2, cada objetivo contra el umbral ════════════════════
def fig1(sup):
    from weap_dps.config_weap import (SPIN_UP_YEARS, WARMUP_WEEKS,
                                      WEEKS_PER_YEAR)
    col = dict(zip(("historica", "movil"), SERIE))
    fig, ax = plt.subplots(2, 3, figsize=(13.2, 7.0))
    fig.subplots_adjust(left=0.065, right=0.985, top=0.87, bottom=0.085,
                        hspace=0.42, wspace=0.30)

    # (a) cuanto tiempo rige el Acuerdo
    a0 = ax[0, 0]
    sem = 2392 - (WARMUP_WEEKS + SPIN_UP_YEARS * WEEKS_PER_YEAR)
    for modo, (M, ix, n_esc) in sup.items():
        total = (sem // D_DECRETO) * n_esc
        a0.plot(M[:, ix["umbral"]], 100.0 * M[:, ix["disparos"]] / total,
                lw=2.0, color=col[modo], label=ETI[modo])
    a0.set_title("a. Cuánto tiempo rige el Acuerdo", loc="left",
                 fontweight="bold")
    a0.set_xlabel("umbral de SPI12")
    a0.set_ylabel("% del horizonte vigente")
    a0.axvline(UMBRAL_DECRETO, color=INK2, lw=0.9, ls=(0, (4, 3)), zorder=1)
    a0.yaxis.grid(True, zorder=0)
    a0.set_axisbelow(True)

    for k, nom in enumerate(CUATRO):
        pos = ax[(k + 1) // 3, (k + 1) % 3]
        tit, _, _, uni = OBJ[nom]
        for modo, (M, ix, _) in sup.items():
            u, v = M[:, ix["umbral"]], val(M, ix, nom)
            pos.plot(u, v, lw=2.0, color=col[modo])
            j = int(np.argmin(np.abs(u - UMBRAL_DECRETO)))
            pos.plot(u[j], v[j], "o", ms=7, color=col[modo],
                     markeredgecolor=SUP, markeredgewidth=1.2, zorder=5)
        pos.axvline(UMBRAL_DECRETO, color=INK2, lw=0.9, ls=(0, (4, 3)),
                    zorder=1)
        if nom == "J3_agri_value":
            # J3 se mueve 0.55% en todo el eje, MENOS que la fidelidad del
            # emulador en produccion agricola (+-0.5% contra WEAP). La curva
            # entera cabe en su propia banda de error, asi que su forma no es
            # interpretable. Se dibuja la banda para que eso se vea.
            M0, ix0, _ = sup["historica"]
            base = float(np.mean(val(M0, ix0, nom)))
            pos.axhspan(base * 0.995, base * 1.005, color=BASE, alpha=0.45,
                        zorder=0, lw=0)
            pos.annotate("±0,5% — fidelidad del emulador\nen producción "
                         "agrícola contra WEAP",
                         xy=(0.03, 0.06), xycoords="axes fraction",
                         fontsize=7.2, color=INK2)
        pos.set_title(f"{'abcdef'[k + 1]}. {tit}", loc="left",
                      fontweight="bold")
        pos.set_xlabel("umbral de SPI12")
        pos.set_ylabel(uni)
        pos.yaxis.grid(True, zorder=0)
        pos.set_axisbelow(True)
    ax[0, 1].annotate("caso 1 / caso 2\ndecreto −1,04",
                      xy=(UMBRAL_DECRETO, ax[0, 1].get_ylim()[1]),
                      xytext=(UMBRAL_DECRETO + 0.18,
                              ax[0, 1].get_ylim()[1] * 0.97),
                      fontsize=7.4, color=INK2, va="top")

    # (f) lo que cuesta re-estandarizar, en el umbral del decreto
    pf = ax[1, 2]
    Mh, ixh, _ = sup["historica"]
    Mm, ixm, _ = sup["movil"]
    jh = int(np.argmin(np.abs(Mh[:, ixh["umbral"]] - UMBRAL_DECRETO)))
    jm = int(np.argmin(np.abs(Mm[:, ixm["umbral"]] - UMBRAL_DECRETO)))
    nombres, difs = [], []
    for nom in CUATRO:
        a = val(Mh, ixh, nom)[jh]
        b = val(Mm, ixm, nom)[jm]
        nombres.append(OBJ[nom][0].split()[0])
        difs.append(100.0 * (b - a) / abs(a) if a else 0.0)
    y = np.arange(len(nombres))
    pf.barh(y, difs, color=[SERIE[1] if d > 0 else SERIE[0] for d in difs],
            height=0.6)
    pf.set_yticks(y)
    pf.set_yticklabels(nombres, fontsize=8)
    pf.invert_yaxis()
    pf.axvline(0, color=INK2, lw=0.9)
    for i, d in enumerate(difs):
        pf.annotate(f"{d:+.1f}%", (d, i), fontsize=7.6, color=INK2,
                    va="center", ha="left" if d >= 0 else "right",
                    xytext=(3 if d >= 0 else -3, 0),
                    textcoords="offset points")
    pf.set_title("f. Caso 2 contra caso 1, en el umbral del decreto",
                 loc="left", fontweight="bold")
    pf.set_xlabel("cambio al re-estandarizar (%)")
    pf.xaxis.grid(True, zorder=0)
    pf.set_axisbelow(True)
    pf.margins(x=0.22)

    h, l = a0.get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", fontsize=8.2, ncol=2,
               bbox_to_anchor=(0.985, 0.95))
    fig.suptitle("Casos 1 y 2 — la regla del decreto: cada objetivo contra el "
                 "umbral de SPI12  ·  vigencia 26 semanas  ·  12 mundos, "
                 "media + 1,4 × semidesviación",
                 fontsize=10, fontweight="bold", x=0.065, ha="left", y=0.975)
    f = RES / "fig1_casos12_curvas.png"
    fig.savefig(f, dpi=200, facecolor=SUP)
    plt.close(fig)
    return f


# ══ fig2: frente deficit vs trabajo ═════════════════════════════════════
def fig2(sup):
    col = dict(zip(("historica", "movil"), SERIE))
    fig, bx = plt.subplots(1, 2, figsize=(11.0, 4.6))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.78, bottom=0.145,
                        wspace=0.27)

    # (a) el intercambio que SI existe: deficit vs trabajo
    pa = bx[0]
    for modo, (M, ix, _) in sup.items():
        X = val(M, ix, "J2_unmet_ap")
        Y = val(M, ix, "J7_agri_labor")
        # minimizacion: J2 tal cual, J7 negado porque se maximiza
        nd = no_dominadas(np.column_stack([M[:, ix["J2_unmet_ap"]],
                                           M[:, ix["J7_agri_labor"]]]))
        o = np.argsort(X)
        pa.plot(X[o], Y[o], "-", lw=1.0, color=col[modo], alpha=0.35, zorder=2)
        pa.plot(X[~nd], Y[~nd], "o", ms=3.5, color=col[modo], alpha=0.3,
                markeredgecolor="none", zorder=3)
        pa.plot(X[nd], Y[nd], "o", ms=6, color=col[modo],
                markeredgecolor=SUP, markeredgewidth=0.9, zorder=4,
                label=f"{ETI[modo]} — {int(nd.sum())} no dominadas")
        j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
        pa.plot(X[j], Y[j], "*", ms=16, color=col[modo],
                markeredgecolor=INK, markeredgewidth=0.8, zorder=6)
    pa.set_xlabel(f"{OBJ['J2_unmet_ap'][0]} ({OBJ['J2_unmet_ap'][3]})")
    pa.set_ylabel(f"{OBJ['J7_agri_labor'][0]} ({OBJ['J7_agri_labor'][3]})")
    pa.set_title("a. Déficit contra trabajo — el intercambio real",
                 loc="left", fontweight="bold")
    pa.grid(True, zorder=0)
    pa.set_axisbelow(True)
    pa.annotate("mejor", xy=(0.04, 0.95), xycoords="axes fraction",
                fontsize=7.6, color=MUTED)

    # (b) el intercambio que NO existe: deficit vs costo
    pb = bx[1]
    for modo, (M, ix, _) in sup.items():
        X = val(M, ix, "J2_unmet_ap")
        Y = val(M, ix, "J4_supply_cost")
        o = np.argsort(X)
        pb.plot(X[o], Y[o], "-o", lw=1.2, ms=4, color=col[modo], alpha=0.8,
                markeredgecolor="none", label=ETI[modo])
        j = int(np.argmin(np.abs(M[:, ix["umbral"]] - UMBRAL_DECRETO)))
        pb.plot(X[j], Y[j], "*", ms=16, color=col[modo],
                markeredgecolor=INK, markeredgewidth=0.8, zorder=6)
    pb.set_xlabel(f"{OBJ['J2_unmet_ap'][0]} ({OBJ['J2_unmet_ap'][3]})")
    pb.set_ylabel(f"{OBJ['J4_supply_cost'][0]} ({OBJ['J4_supply_cost'][3]})")
    pb.set_title("b. Déficit contra costo — sin intercambio", loc="left",
                 fontweight="bold")
    pb.grid(True, zorder=0)
    pb.set_axisbelow(True)
    pb.annotate("las dos cosas mejoran juntas:\nel Acuerdo domina en este plano",
                xy=(0.30, 0.82), xycoords="axes fraction", fontsize=7.6,
                color=INK2)

    pa.plot([], [], "*", ms=14, color=MUTED, markeredgecolor=INK,
            markeredgewidth=0.8, label="umbral del decreto (−1,04)")
    h, l = pa.get_legend_handles_labels()
    fig.legend(h, l, loc="upper right", fontsize=8, ncol=3,
               bbox_to_anchor=(0.985, 0.925))
    fig.suptitle("El Acuerdo agro→AP: el déficit de agua potable se paga con "
                 "jornadas agrícolas, no con dinero  ·  12 mundos",
                 fontsize=10, fontweight="bold", x=0.075, ha="left", y=0.975)
    f = RES / "fig2_frente_deficit_trabajo.png"
    fig.savefig(f, dpi=200, facecolor=SUP)
    plt.close(fig)
    return f


# ══ fig3: la meseta ═════════════════════════════════════════════════════
def fig3():
    _, M, ix = cargar("obra_spi48_fija")
    ua = M[:, ix["u_act_acuerdo"]]
    ud = M[:, ix["u_act_desalacion_completa"]]
    UA, UD = np.unique(ua), np.unique(ud)

    def pivote(col):
        Z = np.full((UD.size, UA.size), np.nan)
        for r in range(M.shape[0]):
            Z[np.searchsorted(UD, ud[r]), np.searchsorted(UA, ua[r])] = M[r, ix[col]]
        return Z

    Zmin = pivote("anio1_min_act_desalacion_completa")
    Zran = pivote("anio1_rango_act_desalacion_completa")

    fig, cx = plt.subplots(1, 2, figsize=(11.6, 4.8))
    fig.subplots_adjust(left=0.075, right=0.955, top=0.80, bottom=0.145,
                        wspace=0.30)
    for p, (Z, tit, cmap, uni) in enumerate([
            (Zmin, "a. Año en que se construye la obra (el más temprano de los "
                   "12 mundos)", "YlGnBu_r", "año"),
            (Zran, "b. Diferencia entre mundos de ese año", "YlOrRd", "años")]):
        pos = cx[p]
        im = pos.imshow(Z, origin="lower", aspect="auto", cmap=cmap,
                        extent=(-0.5, UA.size - 0.5, -0.5, UD.size - 0.5))
        pos.set_xticks(range(UA.size))
        pos.set_xticklabels([f"{v:.2f}" for v in UA], rotation=90, fontsize=6.8)
        pos.set_yticks(range(UD.size))
        pos.set_yticklabels([f"{v:.2f}" for v in UD], fontsize=6.8)
        pos.set_xlabel("umbral del Acuerdo (SPI12)")
        pos.set_ylabel("umbral de la obra (SPI48)")
        pos.set_title(tit, loc="left", fontweight="bold", fontsize=9)
        cb = fig.colorbar(im, ax=pos, fraction=0.046, pad=0.02)
        cb.set_label(uni, fontsize=8)
        cb.ax.tick_params(labelsize=7)
        for sp in pos.spines.values():
            sp.set_visible(False)
    n0 = int(np.nansum(Zran == 0))
    cx[1].annotate(f"{n0} de {M.shape[0]} celdas con diferencia 0:\n"
                   f"la regla construye lo mismo en los 12 mundos",
                   xy=(0.04, 0.92), xycoords="axes fraction", fontsize=7.6,
                   color=INK, va="top")
    fig.suptitle("La meseta: dónde la regla de umbral deja de discriminar  ·  "
                 "obra gatillada por SPI48, grilla de 121 celdas",
                 fontsize=10, fontweight="bold", x=0.075, ha="left", y=0.975)
    f = RES / "fig3_meseta.png"
    fig.savefig(f, dpi=200, facecolor=SUP)
    plt.close(fig)
    return f


# ══ fig4: escalera de condicionalidad ═══════════════════════════════════
def fig4():
    etiquetas, ya_v, un_v, pf_v = [], [], [], []
    for nombre, eti in OBSERVABLES:
        _, M, ix = cargar(nombre)
        z = np.load(RES / f"{nombre}.npz", allow_pickle=True)
        P = z["por_escenario"]
        j2 = P[:, :, IX_PE["J2_unmet_ap"]] * 1e-6
        j4 = P[:, :, IX_PE["J4_supply_cost"]] / (USD * 1e6)
        disp = M[:, ix["disparos_act_desalacion_completa"]]
        meseta = np.where(disp >= 792)[0]
        i_ya = meseta[np.argmin(j4[meseta].mean(axis=1))]
        ok = np.where((j2 <= TECHO + 1e-12).all(axis=1))[0]
        i_un = ok[np.argmin(j4[ok].mean(axis=1))]
        pm = [j4[np.where(j2[:, s] <= TECHO + 1e-12)[0], s].min()
              for s in range(j2.shape[1])]
        etiquetas.append(eti)
        ya_v.append(j4[i_ya].mean())
        un_v.append(j4[i_un].mean())
        pf_v.append(float(np.mean(pm)))

    x = np.arange(len(etiquetas))
    w = 0.26
    fig, dx = plt.subplots(1, 2, figsize=(11.6, 4.4))
    fig.subplots_adjust(left=0.075, right=0.985, top=0.78, bottom=0.135,
                        wspace=0.26)
    pa = dx[0]
    for k, (v, c, et) in enumerate([
            (ya_v, BASE, "construir en 2027 siempre"),
            (un_v, SERIE[0], "mejor regla única (robusta)"),
            (pf_v, SERIE[1], "visión perfecta (no implementable)")]):
        pa.bar(x + (k - 1) * w, v, w, color=c, label=et)
    pa.set_xticks(x)
    pa.set_xticklabels(etiquetas, fontsize=8)
    pa.set_ylabel(f"{OBJ['J4_supply_cost'][0]} ({OBJ['J4_supply_cost'][3]})")
    pa.set_title("a. Costo de las tres políticas", loc="left",
                 fontweight="bold")
    pa.set_ylim(0, max(ya_v) * 1.18)
    pa.yaxis.grid(True, zorder=0)
    pa.set_axisbelow(True)

    pb = dx[1]
    cap = [100 * (u - y) / y for u, y in zip(un_v, ya_v)]
    disp_ = [100 * (p - y) / y for p, y in zip(pf_v, ya_v)]
    pb.barh(x - w / 2, disp_, w, color=SERIE[1],
            label="disponible (visión perfecta)")
    pb.barh(x + w / 2, cap, w, color=SERIE[0], label="capturado por la regla")
    for i in range(len(x)):
        pb.annotate(f"{cap[i]:.1f}%", (cap[i], x[i] + w / 2), fontsize=7.6,
                    color=INK2, va="center", ha="right",
                    xytext=(-3, 0), textcoords="offset points")
        pb.annotate(f"{disp_[i]:.1f}%", (disp_[i], x[i] - w / 2), fontsize=7.6,
                    color=INK2, va="center", ha="right",
                    xytext=(-3, 0), textcoords="offset points")
    pb.set_yticks(x)
    pb.set_yticklabels(etiquetas, fontsize=8)
    pb.invert_yaxis()
    pb.axvline(0, color=INK2, lw=0.9)
    pb.set_xlabel("ahorro contra construir en 2027 siempre (%)")
    pb.set_title("b. Cuánto del ahorro posible alcanza la regla", loc="left",
                 fontweight="bold")
    pb.xaxis.grid(True, zorder=0)
    pb.set_axisbelow(True)
    pb.margins(x=0.16)

    h1, l1 = pa.get_legend_handles_labels()
    h2, l2 = pb.get_legend_handles_labels()
    fig.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=7.8, ncol=5,
               bbox_to_anchor=(0.985, 0.93))
    fig.suptitle(f"La brecha de condicionalidad: cambiar el observable no la "
                 f"cierra  ·  techo de déficit {TECHO} Mm³ por mundo  ·  "
                 f"12 mundos",
                 fontsize=10, fontweight="bold", x=0.075, ha="left", y=0.975)
    f = RES / "fig4_escalera_condicionalidad.png"
    fig.savefig(f, dpi=200, facecolor=SUP)
    plt.close(fig)
    return f


# ══ fig5: la escalera, con el peldaño del DPS vacio ═════════════════════
def fig5():
    """Cuatro politicas ordenadas por cuanta libertad tienen para adaptarse.

    Cada peldano puede hacer todo lo que hace el anterior y algo mas, asi que
    cuesta menos o igual. Las DISTANCIAS entre peldanos son lo que se mide:
    cada una responde una pregunta distinta. El tercer peldano, el DPS, esta
    vacio a proposito: es lo que falta por correr.
    """
    _, M, ix = cargar("obra_spi48_fija")
    P = np.load(RES / "obra_spi48_fija.npz", allow_pickle=True)["por_escenario"]
    j2 = P[:, :, IX_PE["J2_unmet_ap"]] * 1e-6
    j4 = P[:, :, IX_PE["J4_supply_cost"]] / (USD * 1e6)
    disp = M[:, ix["disparos_act_desalacion_completa"]]
    i_ya = np.where(disp >= 792)[0]
    i_ya = i_ya[np.argmin(j4[i_ya].mean(axis=1))]
    ok = np.where((j2 <= TECHO + 1e-12).all(axis=1))[0]
    i_un = ok[np.argmin(j4[ok].mean(axis=1))]
    pm = [j4[np.where(j2[:, s] <= TECHO + 1e-12)[0], s].min()
          for s in range(j2.shape[1])]
    v1, v2, v4 = j4[i_ya].mean(), j4[i_un].mean(), float(np.mean(pm))

    fig, pa = plt.subplots(figsize=(11.4, 5.6))
    fig.subplots_adjust(left=0.085, right=0.975, top=0.80, bottom=0.21)
    x, w = np.arange(4), 0.62

    pa.bar(0, v1, w, color=BASE, zorder=3)
    pa.bar(1, v2, w, color=SERIE[0], zorder=3)
    # El peldano vacio: el DPS puede quedar en cualquier punto del tramo.
    pa.bar(2, v2 - v4, w, bottom=v4, color="none", edgecolor=INK2, lw=1.4,
           ls=(0, (5, 3)), hatch="///", zorder=3)
    pa.bar(3, v4, w, color=SERIE[1], zorder=3)
    pa.errorbar(3, v4, yerr=[[v4 - min(pm)], [max(pm) - v4]], fmt="none",
                ecolor=INK2, elinewidth=1.1, capsize=5, zorder=4)

    for i, v in [(0, v1), (1, v2), (3, v4)]:
        pa.annotate(f"{v:.1f}", (i, v), fontsize=10, fontweight="bold",
                    color=INK, ha="center", va="bottom",
                    xytext=(0, 4), textcoords="offset points")
    pa.annotate("?", (2, (v2 + v4) / 2), fontsize=26, fontweight="bold",
                color=INK2, ha="center", va="center")
    pa.annotate("por medir", (2, v4), fontsize=8.4, color=INK2, ha="center",
                va="top", xytext=(0, -6), textcoords="offset points")

    # Las dos distancias que interesan.
    for xi, a, b, txt, col in [
            (0.5, v1, v2, f"−{100*(v1-v2)/v1:.1f}%\nlo que compra\ncondicionar "
                          f"con un umbral", SERIE[0]),
            (2.5, v2, v4, f"−{100*(v2-v4)/v1:.1f}%\nlo que queda\nsobre la mesa",
             SERIE[1])]:
        pa.annotate("", xy=(xi, a), xytext=(xi, b),
                    arrowprops=dict(arrowstyle="<->", color=col, lw=1.3))
        pa.annotate(txt, (xi, (a + b) / 2), fontsize=8, color=col,
                    ha="center", va="center",
                    bbox=dict(boxstyle="round,pad=0.35", fc=SUP, ec="none"))

    pa.set_xticks(x)
    pa.set_xticklabels([
        "1. Construir en 2027\nsiempre\n\nno mira nada",
        "2. Mejor regla de\numbral\n\nmira el índice, decide\nuna vez y se olvida",
        "3. DPS\n\ncapacidad continua,\nrealimentación de estado,\nrevisa cada período",
        "4. Visión perfecta\n\nsabe en qué mundo está\n(no implementable)"],
        fontsize=8.2)
    pa.set_ylabel(f"{OBJ['J4_supply_cost'][0]} ({OBJ['J4_supply_cost'][3]})")
    pa.set_ylim(0, v1 * 1.3)
    pa.yaxis.grid(True, zorder=0)
    pa.set_axisbelow(True)
    pa.tick_params(axis="x", length=0)
    pa.annotate("la barra de error del peldaño 4 es la dispersión entre los 12\n"
                f"mundos: {min(pm):.1f} a {max(pm):.1f} MUSD. En los mundos más "
                f"secos\nla visión perfecta cuesta MÁS que construir ya, porque "
                "la\nplanta hace falta igual.",
                xy=(0.985, 0.97), xycoords="axes fraction", fontsize=7.6,
                color=INK2, ha="right", va="top")

    fig.suptitle("La escalera: cuatro políticas ordenadas por su libertad para "
                 "adaptarse  ·  obra gatillada por SPI48  ·  techo de déficit "
                 f"{TECHO} Mm³ por mundo",
                 fontsize=10, fontweight="bold", x=0.085, ha="left", y=0.975)
    f = RES / "fig5_escalera_dps_hueco.png"
    fig.savefig(f, dpi=200, facecolor=SUP)
    plt.close(fig)
    return f


def main() -> int:
    sup = {}
    for modo in ("historica", "movil"):
        z, M, ix = cargar(f"superficie_spi12_{modo}")
        M = M[M[:, ix["D_semanas"]] == D_DECRETO]
        M = M[np.argsort(M[:, ix["umbral"]])]
        sup[modo] = (M, ix, int(z["por_escenario"].shape[1]))
    for f in (fig1(sup), fig2(sup), fig3(), fig4(), fig5()):
        print(f"guardada {f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
