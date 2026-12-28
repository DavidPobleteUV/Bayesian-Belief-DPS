# -*- coding: utf-8 -*-
"""
validacion_acciones.py — validacion del emulador CON y SIN acciones (2027-2050).

Tres figuras, y las tres sobre la misma ventana 2027-2050. El recorte no es
cosmetico: en el bloque de accion unica las obras operan de 2027 a 2050 y se
apagan despues, de modo que incluir el tramo final mezclaria dos regimenes y
diluiria justamente el efecto que se quiere validar.

  V1  EFECTO de la accion, no nivel. Para cada par —corrida con UNA accion y su
      gemela sin ninguna, mismo clima y misma demanda— se compara el DELTA que
      la accion produce en WMS2Ma contra el que produce el emulador. Es la
      validacion que le corresponde al DPS: el optimizador no elige por el
      nivel de cada objetivo sino por la diferencia que hace cada obra. Un
      emulador que acierte los dos niveles y falle en la resta guiaria mal la
      busqueda sin que ninguna de las validaciones habituales lo detecte.

  V2  FIDELIDAD con y sin acciones, por familia de variables. Responde directo
      si el emulador se degrada cuando hay obras operando.

  V3  ERROR por tipo de accion activa. Hipotesis a poner a prueba: desalacion y
      acuerdo entran por los enlaces de transmision, que son el eslabon debil;
      el pozo entra por el subterraneo, que es el bloque fuerte. Si se cumple,
      el error deberia ordenarse desal ~ acuerdo > pozo > sin acciones.

El calculo por corrida se delega en `comparar_weap_mlp.evaluar_run`, que ya
resuelve la normalizacion de X, el rollout libre, la correccion de balance y la
calibracion de J4. Aqui solo se elige el conjunto de corridas, se cachea y se
grafica.

Uso:
    python weap_dps/validacion_acciones.py --calcular      # una vez, ~10 min
    python weap_dps/validacion_acciones.py --lang en       # solo figuras
"""
from __future__ import annotations

import argparse
import pickle
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import zarr

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.comparar_weap_mlp import W0, error_objetivo, evaluar_run  # noqa: E402
from weap_dps.config_weap import ZARR_TEMPLATE_PATH  # noqa: E402

ZARR = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_HydroMLP_RecursiveGW"
            r"\data\_v3_900_fix2050\weap_weekly_merged.zarr")
MASTER = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\RunIDs_Q_full.csv")
CACHE = Path("results/validacion_acciones.pkl")
NL = chr(10)
ANIO0, W_FIN = 2014, 1872          # 2050 = (2050-2014)*52
ACC = ["act_desalacion_costera", "act_desalacion_completa",
       "act_nuevo_pozo_a_5km", "act_acuerdo"]
NOM = {"es": {"act_desalacion_costera": "desal. costera",
              "act_desalacion_completa": "desal. completa",
              "act_nuevo_pozo_a_5km": "pozo 5 km",
              "act_acuerdo": "acuerdo", "nada": "sin acciones"},
       "en": {"act_desalacion_costera": "coastal desal.",
              "act_desalacion_completa": "full desal.",
              "act_nuevo_pozo_a_5km": "well 5 km",
              "act_acuerdo": "agreement", "nada": "no actions"}}
OBJ = [("J2_unmet_ap", "J2 deficit AP", "J2 unmet demand", 1e-6, "Mm3"),
       ("J3_agri_value", "J3 valor agricola", "J3 crop value", 1 / 980e6, "MUSD"),
       ("J4_supply_cost", "J4 costo", "J4 supply cost", 1 / 980e6, "MUSD"),
       ("J51_mean_town_fail", "J51 semanas falla", "J51 weeks in failure", 1.0, "sem"),
       ("J52_worst_year_frac", "J52 peor ano", "J52 worst year", 1.0, "-")]


TIT = {
    "es": {"v1": "V1  El EFECTO de cada accion: delta en el modelo de referencia "
                 "contra delta en el emulador  (2027-2050)",
           "v2": "V2  Fidelidad por familia de variables, con y sin acciones  "
                 "(2027-2050)",
           "v3": "V3  Error del emulador segun la accion activa  (2027-2050); "
                 "linea roja = tolerancia del 5 %"},
    "en": {"v1": "V1  The EFFECT of each action: delta in the reference model "
                 "versus delta in the emulator  (2027-2050)",
           "v2": "V2  Fidelity by variable family, with and without actions  "
                 "(2027-2050)",
           "v3": "V3  Emulator error by active action  (2027-2050); "
                 "red line = the 5 % tolerance"},
}
PIE = {
    "es": {"v1": "Cada punto es un par: una corrida con UNA accion menos su gemela "
                 "sin acciones, mismo clima y misma demanda. La diagonal es el "
                 "acierto perfecto."},
    "en": {"v1": "Each point is a pair: a run with ONE action minus its no-action "
                 "twin, same climate and demand. The dashed line is a perfect match."},
}


def conjunto():
    """Corridas sin acciones y corridas con EXACTAMENTE una, presentes en el zarr."""
    Z = zarr.open_group(str(ZARR), mode="r")
    rid = set(np.asarray(Z["run_ids"][:]).astype(int).tolist())
    m = pd.read_csv(MASTER, encoding="utf-8-sig")
    m = m[m.ID.isin(rid)].copy()
    m["k"] = m[ACC].sum(axis=1)
    base = m[m.k == 0]
    uno = m[m.k == 1]
    # Emparejamiento por clima y demanda: el delta queda atribuible a la accion.
    llave = ["GCM", "SSP", "Demanda_Agro", "Demanda_Poblacion"]
    par = uno.merge(base, on=llave, suffixes=("_a", "_b"))
    par["accion"] = [next(a for a in ACC if r[a + "_a"] == 1)
                     for _, r in par.iterrows()]
    par = par.drop_duplicates(subset=["ID_a"])
    return base, uno, par[["ID_a", "ID_b", "accion"] + llave]


def calcular(pares, base):
    import torch
    # Sin esto, forward_sequence devuelve tensores con grad y evaluar_run falla
    # al llamar .numpy(). comparar_weap_mlp lo hace en su propio main, no dentro
    # de evaluar_run, asi que hay que repetirlo aqui.
    torch.set_num_threads(1)
    torch.set_grad_enabled(False)
    from weap_dps.main_robust_weap import RobustPipeWEAP
    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=1.0)
    Z = zarr.open_group(str(ZARR), mode="r")
    ids = sorted(set(pares.ID_a) | set(pares.ID_b) | set(base.ID))
    print(f"corridas a evaluar: {len(ids)}   ventana semanas {W0}-{W_FIN} "
          f"({ANIO0 + W0 // 52}-{ANIO0 + W_FIN // 52})")
    r = {}
    for i, run in enumerate(ids, 1):
        try:
            r[int(run)] = evaluar_run(pipe, Z, int(run), verbose=False, w_fin=W_FIN)
        except Exception as e:                      # una corrida mala no aborta
            print(f"  run {run}: {type(e).__name__} {e}")
            continue
        if i % 10 == 0 or i == len(ids):
            print(f"  {i}/{len(ids)}")
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with open(CACHE, "wb") as f:
        pickle.dump({"res": r, "pares": pares, "base_ids": base.ID.tolist()}, f)
    print(f"cache: {CACHE}  ({len(r)} corridas)")
    return r


def _obj(res, run, cual, clave):
    return float(res[run][cual][clave])


def fig_delta(res, pares, lang, out):
    """V1: el DELTA que produce la accion, WMS2Ma contra emulador."""
    from scipy.stats import spearmanr
    from matplotlib.lines import Line2D
    N = NOM[lang]
    cols = {"act_desalacion_costera": "#16a085", "act_desalacion_completa": "#c0392b",
            "act_nuevo_pozo_a_5km": "#2874a6", "act_acuerdo": "#d68910"}
    fig, axes = plt.subplots(1, len(OBJ), figsize=(3.55 * len(OBJ), 4.9))
    for q, (clave, nes, nen, f, uni) in enumerate(OBJ):
        ax = axes[q]
        xs, ys, cs = [], [], []
        for _, r in pares.iterrows():
            ia, ib = int(r.ID_a), int(r.ID_b)
            if ia not in res or ib not in res:
                continue
            xs.append((_obj(res, ia, "weap", clave) - _obj(res, ib, "weap", clave)) * f)
            ys.append((_obj(res, ia, "corr", clave) - _obj(res, ib, "corr", clave)) * f)
            cs.append(cols[r.accion])
        xs, ys = np.array(xs), np.array(ys)
        if not len(xs):
            continue
        ax.scatter(xs, ys, s=34, c=cs, alpha=.8, edgecolor="white", linewidth=.5)
        lo, hi = min(xs.min(), ys.min()), max(xs.max(), ys.max())
        m = .08 * ((hi - lo) or 1.0)
        ax.plot([lo, hi], [lo, hi], ls="--", color="#888888", lw=1.1, zorder=1)
        ax.axhline(0, color="#cfd8dc", lw=.8, zorder=0)
        ax.axvline(0, color="#cfd8dc", lw=.8, zorder=0)
        ax.set_xlim(lo - m, hi + m)
        ax.set_ylim(lo - m, hi + m)
        ax.set_aspect("equal", adjustable="box")
        # El estadistico que importa: en que fraccion de los pares el emulador
        # acierta el SIGNO del efecto. Si falla el signo, el optimizador puede
        # elegir la accion equivocada por mas que el nivel este bien.
        ok = float(np.mean(np.sign(xs) == np.sign(ys)))
        rho, _ = spearmanr(xs, ys)
        etq = "signo" if lang == "es" else "sign"
        ax.set_title(nes if lang == "es" else nen, fontsize=9.5, weight="bold")
        ax.set_xlabel("WMS2Ma  [" + uni + "]", fontsize=8.5)
        ax.text(.03, .97, etq + " " + format(100 * ok, ".0f") + " %" + NL
                + "rho " + format(rho, "+.2f"), transform=ax.transAxes,
                va="top", fontsize=8.4, weight="bold")
        if q == 0:
            ax.set_ylabel("emulador" if lang == "es" else "emulator", fontsize=8.5)
        ax.tick_params(labelsize=7.5)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.2, lw=.5)
        print("    " + format(clave, "<22") + " n=" + str(len(xs))
              + "  signo " + format(100 * ok, "5.1f") + " %  rho "
              + format(rho, "+.3f"))
    axes[-1].legend(handles=[Line2D([], [], marker="o", ls="none", color=c,
                                    label=N[k]) for k, c in cols.items()],
                    fontsize=7.4, frameon=False, loc="lower right")
    fig.suptitle(TIT[lang]["v1"], fontsize=12, weight="bold")
    fig.text(0.5, 0.018, PIE[lang]["v1"], ha="center", fontsize=8.4, style="italic")
    fig.tight_layout(rect=[0, 0.10, 1, 0.91])
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print("  " + str(out))


def fig_familias(res, grupos, lang, out):
    """V2: KGE por familia, corridas sin acciones contra corridas con una."""
    fams = {}
    for et, ids in grupos.items():
        for r in ids:
            for f, v in res[r]["fam"].items():
                fams.setdefault(f, {}).setdefault(et, []).append(v)
    et0, et1 = list(grupos)
    filas = []
    for f, d in fams.items():
        a0 = np.nanmedian(d.get(et0, [np.nan]))
        a1 = np.nanmedian(d.get(et1, [np.nan]))
        if np.isfinite(a0) and np.isfinite(a1):
            filas.append((f, a0, a1))
    filas.sort(key=lambda r: r[2])
    y = np.arange(len(filas))
    fig, ax = plt.subplots(figsize=(9.8, .33 * len(filas) + 2.2))
    ax.barh(y + .2, [r[1] for r in filas], height=.38, color="#7f8c8d",
            alpha=.75, label=et0)
    ax.barh(y - .2, [r[2] for r in filas], height=.38, color="#2874a6", label=et1)
    for i, r in enumerate(filas):
        ax.text(max(r[1], r[2]) + .02, i, format(r[2] - r[1], "+.3f"),
                va="center", fontsize=7.3, color="#1a1a1a")
    ax.axvline(0.5, color="#c0392b", ls="--", lw=1.1)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in filas], fontsize=7.4)
    ax.set_xlabel("KGE " + ("mediano" if lang == "es" else "median"), fontsize=9)
    ax.set_xlim(min(0.0, min(r[1] for r in filas) - .1), 1.3)
    ax.legend(fontsize=8.5, frameon=False, loc="lower right")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=.22, lw=.6)
    ax.set_title(TIT[lang]["v2"], fontsize=11.5, weight="bold")
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print("  " + str(out))


def fig_por_accion(res, etiqueta, lang, out):
    """V3: error por objetivo, agrupado por la accion activa."""
    N = NOM[lang]
    orden = ["nada"] + ACC
    colores = ["#95a5a6", "#16a085", "#c0392b", "#2874a6", "#d68910"]
    fig, axes = plt.subplots(1, len(OBJ), figsize=(3.3 * len(OBJ), 4.4))
    for q, (clave, nes, nen, f, uni) in enumerate(OBJ):
        ax = axes[q]
        datos, etq, cc = [], [], []
        for g, c in zip(orden, colores):
            v = []
            for r in res:
                if etiqueta.get(r) != g:
                    continue
                e = error_objetivo(clave, _obj(res, r, "weap", clave),
                                   _obj(res, r, "corr", clave),
                                   res[r]["dem_total"])[0]
                if np.isfinite(e):
                    v.append(e)
            if v:
                datos.append(np.array(v) * 100)
                etq.append(N[g])
                cc.append(c)
        if not datos:
            continue
        bp = ax.boxplot(datos, patch_artist=True, widths=.62,
                        medianprops=dict(color="#1a1a1a", lw=1.4))
        for caja, c in zip(bp["boxes"], cc):
            caja.set_facecolor(c)
            caja.set_alpha(.55)
        ax.set_xticks(range(1, len(etq) + 1))
        ax.set_xticklabels(etq, fontsize=7.3, rotation=35, ha="right")
        ax.axhline(5, color="#c0392b", ls="--", lw=1.1)
        ax.set_title(nes if lang == "es" else nen, fontsize=9.5, weight="bold")
        if q == 0:
            ax.set_ylabel("error (% / p.p.)", fontsize=8.5)
        ax.tick_params(labelsize=7.5)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=.22, lw=.6)
        med = [format(np.median(d), ".1f") for d in datos]
        print("    " + format(clave, "<22") + "  medianas: " + ", ".join(med))
    fig.suptitle(TIT[lang]["v3"], fontsize=11.5, weight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.91])
    fig.savefig(out, dpi=170)
    plt.close(fig)
    print("  " + str(out))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calcular", action="store_true")
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    a = ap.parse_args()

    base, uno, pares = conjunto()
    print(f"sin acciones: {len(base)}   con una accion: {len(uno)}   "
          f"pares emparejados: {len(pares)}")
    print(pares.accion.value_counts().to_string())

    if a.calcular or not CACHE.exists():
        res = calcular(pares, base)
    else:
        with open(CACHE, "rb") as f:
            d = pickle.load(f)
        res, pares = d["res"], d["pares"]
        print(f"cache: {len(res)} corridas")

    suf = "" if a.lang == "es" else "_en"
    F = Path("results/figuras")
    m = pd.read_csv(MASTER, encoding="utf-8-sig").set_index("ID")
    etiqueta = {}
    for r in res:
        act = [x for x in ACC if int(m.loc[r, x]) == 1]
        etiqueta[r] = act[0] if len(act) == 1 else ("nada" if not act else "varias")
    g0 = [r for r in res if etiqueta[r] == "nada"]
    g1 = [r for r in res if etiqueta[r] in ACC]
    et = {"es": ("sin acciones", "con una accion"),
          "en": ("no actions", "one action")}[a.lang]
    print("grupos: " + str(len(g0)) + " " + et[0] + "  |  "
          + str(len(g1)) + " " + et[1])
    fig_delta(res, pares, a.lang, F / ("V1_delta_acciones" + suf + ".png"))
    fig_familias(res, {et[0]: g0, et[1]: g1}, a.lang,
                 F / ("V2_familias_acciones" + suf + ".png"))
    fig_por_accion(res, etiqueta, a.lang, F / ("V3_error_por_accion" + suf + ".png"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
