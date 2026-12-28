# -*- coding: utf-8 -*-
"""
resultados_mlp.py — paquete de resultados del emulador: tablas y series.

Genera, en la carpeta de resultados del repo de ENTRENAMIENTO (que es a donde
pertenecen por la frontera entre repos):

  kge_por_familia.csv     KGE por familia de variables, con n, mediana, IQR y PBIAS
  M1_kge_familias.png     la misma tabla como figura, separada por bloque
  M2_series_superficie.png series de producción agrícola y déficit de agua potable
  M3_series_gw.png        series de almacenamiento subterráneo (ver también S1)

NOTA DE UBICACION. El script vive en el repo del DPS porque reutiliza su cargador
del surrogate (MLPSurrogate + template). La evaluación del emulador pertenece
conceptualmente a WEAP_HydroMLP_RecursiveGW, de modo que las SALIDAS se escriben
allí. Moverlo del todo exige portar el cargador; queda anotado.

Uso:
    python weap_dps/resultados_mlp.py --runs 1 12 26 37
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
import zarr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.comparar_weap_mlp import kge, normalizar_x
from weap_dps.config_weap import WARMUP_WEEKS, ZARR_TEMPLATE_PATH

HYD = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_HydroMLP_RecursiveGW")
ZARR = HYD / "data" / "_v3_900_fix2050" / "weap_weekly_merged.zarr"
LOG = HYD / "results" / "eval_metrics_detail.log"
OUT = HYD / "results" / "iter1_fix2050"
MASTER = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\RunIDs_Q_full.csv")
ANIO0, AZ, GR, RJ = 2014, "#3b6ea5", "#31a354", "#c0392b"

# Familias legibles. El orden define el de la figura.
BONITO = {
    "SHAC_storage": "Almacenamiento por acuífero",
    "WF_DepthToWater_m": "Profundidad al nivel freático",
    "SHAC_wells_lateralrecharge": "Recarga lateral",
    "SHAC_intershac": "Flujo inter-acuífero",
    "SHAC_drains": "Drenes",
    "SHAC_recharge": "Recarga areal",
    "SHAC_wells_demagro_returnflow": "Retorno de riego",
    "SHAC_wells_demagro_extraction": "Extracción agrícola",
    "SHAC_wells_demotras_extraction": "Extracción, otros usos",
    "WF_Zvalue": "Interfaz salina",
    "ETPotential": "Evapotranspiración potencial",
    "ETActual": "Evapotranspiración real",
    "AGR_AnnualCropProduction": "Producción agrícola anual",
    "AGR_UnmetDemand": "Déficit agrícola",
    "AGR_DailyIrrigation_m3": "Riego diario",
    "AP_UnmetDemand": "Déficit de agua potable",
    "AP_TransmissionLinks": "Enlaces de transmisión",
    "Caudales_rio": "Caudales del río",
}


BONITO_EN = {
    "SHAC_storage": "Storage per aquifer",
    "WF_DepthToWater_m": "Depth to water table",
    "SHAC_wells_lateralrecharge": "Lateral recharge",
    "SHAC_intershac": "Inter-aquifer flow",
    "SHAC_drains": "Drains",
    "SHAC_recharge": "Areal recharge",
    "SHAC_wells_demagro_returnflow": "Irrigation return flow",
    "SHAC_wells_demagro_extraction": "Agricultural abstraction",
    "SHAC_wells_demotras_extraction": "Abstraction, other uses",
    "SHAC_wells_demotras_returnflow": "Return flow, other uses",
    "WF_Zvalue": "Saline interface",
    "ETPotential": "Potential evapotranspiration",
    "ETActual": "Actual evapotranspiration",
    "AGR_AnnualCropProduction": "Annual crop production",
    "AGR_UnmetDemand": "Agricultural deficit",
    "AGR_DailyIrrigation_m3": "Daily irrigation",
    "AP_UnmetDemand": "Unmet drinking-water demand",
    "AP_TransmissionLinks": "Transmission links",
    "Caudales_rio": "River flows",
}
BLOQUE_EN = {"Subterráneo": "Groundwater", "Superficie": "Surface"}
TX_KGE = {
    "es": {"sup": "Emulador: KGE por familia de variables (rollout libre, {n} runs)",
           "x": "KGE (mediana y rango intercuartil)",
           "pie": "Punto: mediana entre variables de la familia. Barra: rango "
                  "intercuartil. La línea roja marca KGE = 0,5.",
           "tit": "{b}  —  {v} variables"},
    "en": {"sup": "Surrogate: KGE by variable family (free rollout, {n} runs)",
           "x": "KGE (median and interquartile range)",
           "pie": "Dot: median across the family's variables. Bar: interquartile "
                  "range. The red line marks KGE = 0.5.",
           "tit": "{b}  —  {v} variables"},
}


def cabecera_log():
    """Checkpoint y numero de runs que declara el propio log de evaluacion."""
    txt = LOG.read_text(encoding="utf-8", errors="replace")[:4000]
    ck = re.search(r"Checkpoint:\s*(\S+)", txt)
    rr = re.search(r"Runs evaluados:\s*\[([^\]]*)\]", txt)
    n = len([x for x in rr.group(1).split(",") if x.strip()]) if rr else 0
    return (ck.group(1) if ck else "?"), n


def familia(nombre: str, lang: str = "es") -> str:
    tabla = BONITO if lang == "es" else BONITO_EN
    for k, v in tabla.items():
        if nombre.startswith(k):
            return v
    return nombre.split("__")[0][:30]


# ── tabla de KGE por familia ────────────────────────────────────────────────
def tabla_kge(lang: str = "es") -> pd.DataFrame:
    bloque, filas = None, []
    for ln in LOG.read_text(encoding="utf-8", errors="replace").splitlines():
        if "METRICAS GW" in ln: bloque = "Subterráneo"; continue
        if "METRICAS SURFACE" in ln: bloque = "Superficie"; continue
        m = re.match(r"^(\S.*?)\s+(\d+)\s+(-?[\d.]+|nan)\s+(-?[\d.eE+]+|nan)\s+"
                     r"(\S+)\s+(-?[\d.]+|nan)\s*$", ln)
        if m and bloque:
            try:
                filas.append({"bloque": bloque, "var": m.group(1).strip(),
                              "kge": float(m.group(3)), "pbias": float(m.group(6))})
            except ValueError:
                pass
    d = pd.DataFrame(filas)
    d["familia"] = d["var"].map(lambda n: familia(n, lang))
    # Mediana por VARIABLE primero (entre runs), luego se agrega por familia:
    # promediar sobre pares variable-run daría más peso a las familias con más
    # variables dentro de cada run.
    v = d.groupby(["bloque", "familia", "var"]).agg(
        kge=("kge", "median"), pbias=("pbias", "median")).reset_index()
    t = v.groupby(["bloque", "familia"]).agg(
        n_variables=("var", "count"),
        kge_mediana=("kge", "median"),
        kge_p25=("kge", lambda s: s.quantile(.25)),
        kge_p75=("kge", lambda s: s.quantile(.75)),
        pbias_mediana=("pbias", "median")).reset_index()
    return t.sort_values(["bloque", "kge_mediana"], ascending=[True, False])


def fig_kge(t: pd.DataFrame, lang: str = "es"):
    T = TX_KGE[lang]
    ck, n_runs = cabecera_log()
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.2),
                             gridspec_kw={"width_ratios": [1, 1]})
    for ax, (b, col) in zip(axes, (("Subterráneo", AZ), ("Superficie", GR))):
        s = t[t.bloque == b].sort_values("kge_mediana")
        y = np.arange(len(s))
        ax.hlines(y, s.kge_p25, s.kge_p75, color=col, lw=5, alpha=.35)
        ax.scatter(s.kge_mediana, y, s=64, color=col, zorder=3)
        for i, (k_, n_) in enumerate(zip(s.kge_mediana, s.n_variables)):
            ax.text(min(k_, 1.0) + .03, i, f"{k_:.3f}  (n={n_})", va="center",
                    fontsize=8.5)
        ax.set_yticks(y); ax.set_yticklabels(s.familia, fontsize=9)
        ax.axvline(0.5, color=RJ, ls="--", lw=1.1)
        ax.set_xlim(-0.7, 1.45); ax.set_xlabel(T["x"])
        nb = b if lang == "es" else BLOQUE_EN[b]
        ax.set_title(T["tit"].format(b=nb, v=int(s.n_variables.sum())),
                     fontsize=11, weight="bold")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle(T["sup"].format(n=n_runs), fontsize=13, weight="bold")
    fig.text(0.5, 0.005, T["pie"], ha="center", fontsize=9, style="italic")
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    sal = OUT / f"M1_kge_familias{'' if lang == 'es' else '_en'}.png"
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(sal, dpi=160); plt.close(fig)
    print(f"  {sal}   |  checkpoint del log: {ck}   runs: {n_runs}")


# ── series de superficie ────────────────────────────────────────────────────
ACC_TIT = {
    "es": {"act_desalacion_costera": "desal. costera",
           "act_desalacion_completa": "desal. completa",
           "act_nuevo_pozo_a_5km": "pozo 5 km",
           "act_acuerdo": "acuerdo", "nada": "sin acciones"},
    "en": {"act_desalacion_costera": "coastal desal.",
           "act_desalacion_completa": "full desal.",
           "act_nuevo_pozo_a_5km": "well 5 km",
           "act_acuerdo": "agreement", "nada": "no actions"},
}


def _acciones_de(fila, lang):
    """Etiqueta corta con las acciones activas del run, para el titulo."""
    d = ACC_TIT[lang]
    on = [v for k, v in d.items() if k != "nada" and float(fila.get(k, 0)) > 0.5]
    return " + ".join(on) if on else d["nada"]


TX_SER = {
    "es": {"prod": "Producción agrícola", "def": "Déficit de agua potable",
           "emu": "Emulador", "x": "año",
           "u_prod": "miles ton/año", "u_def_a": "Mm³/año", "u_def_s": "Mm³/sem",
           "sup": "Emulador contra WEAP/MABIA/SWI2 — variables de superficie{suf}",
           "suf": " — agregado anual",
           "pie_a": "Desde el fin del calentamiento. Producción: media del año. "
                    "Déficit: volumen acumulado del año.",
           "pie_s": "Desde el fin del calentamiento. La producción agrícola "
                    "es anual (escalones); el déficit es semanal e intermitente."},
    "en": {"prod": "Crop production", "def": "Unmet drinking-water demand",
           "emu": "Surrogate", "x": "year",
           "u_prod": "thousand t/yr", "u_def_a": "Mm³/yr", "u_def_s": "Mm³/week",
           "sup": "Surrogate vs WEAP/MABIA/SWI2 — surface variables{suf}",
           "suf": " — annual aggregation",
           "pie_a": "From the end of warm-up. Production: annual mean. "
                    "Deficit: volume accumulated over the year.",
           "pie_s": "From the end of warm-up. Crop production is annual (steps); "
                    "the deficit is weekly and intermittent."},
}


def series(runs: list[int], anual: bool = False, lang: str = "es",
           sufijo: str = "", zarr_path=None):
    # El zarr por defecto (_v3_900_fix2050) no contiene las corridas del frente
    # 2200-2249, y en el es donde las acciones se apagan en 2050. Para ilustrar
    # el regimen vigente hay que apuntar a _v4_iter02.
    TS = TX_SER[lang]
    torch.set_num_threads(1); torch.set_grad_enabled(False)
    Z = zarr.open_group(str(zarr_path or ZARR), mode="r")
    rid = np.asarray(Z["run_ids"][:]).astype(int)
    fn, tn = list(Z.attrs["feature_names"]), list(Z.attrs["target_names"])
    m = pd.read_csv(MASTER, encoding="utf-8-sig").set_index("ID")
    from weap_dps.main_robust_weap import RobustPipeWEAP
    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=1.0)
    surr = pipe.surrogate
    ti = {n: i for i, n in enumerate(tn)}
    ns = surr.target_names_surf
    j_prod = [j for j, n in enumerate(ns) if n.startswith("AGR_AnnualCropProduction")]
    j_unm = [j for j, n in enumerate(ns) if n.startswith("AP_UnmetDemand")]
    print(f"producción agrícola: {len(j_prod)} vars · déficit AP: {len(j_unm)} vars")

    t = ANIO0 + np.arange(2392) / 52.0
    w = WARMUP_WEEKS
    fig, axes = plt.subplots(2, len(runs), figsize=(3.9 * len(runs), 7),
                             sharex=True)
    for c, r in enumerate(runs):
        k = int(np.where(rid == r)[0][0])
        X_raw, Y_raw = np.nan_to_num(Z["X"][k]), np.nan_to_num(Z["Y"][k])
        Xn = normalizar_x(surr, list(pipe.feature_names), X_raw, fn)
        _, sf_n = surr.model.model.forward_sequence(
            torch.tensor(Xn[None, ...], dtype=torch.float32), w)
        sf = surr.denormalize_y(sf_n[0].numpy(), kind="surface")
        sf_w = np.stack([Y_raw[:, ti[n]] for n in ns], axis=1)

        for fila, (jj, nom, esc, uni) in enumerate((
                (j_prod, TS["prod"], 1e3, "ton"),
                (j_unm, TS["def"], 1 / 604800 * 1e6, "Mm3"))):
            ax = axes[fila, c] if len(runs) > 1 else axes[fila]
            vw = sf_w[:, jj].sum(axis=1)
            vp = sf[:, jj].sum(axis=1)
            if fila == 1:                       # déficit viene en m³/s
                vw, vp = vw * 604800 / 1e6, vp * 604800 / 1e6
            else:
                vw, vp = vw / 1e3, vp / 1e3

            if anual:
                # Agregacion natural de cada variable, no una media indiscriminada:
                # la produccion ya es una TASA anual que WEAP mantiene constante
                # dentro del ano (promediar recupera ese valor y elimina el ruido
                # semanal del emulador); el deficit es un VOLUMEN semanal, cuyo
                # agregado con sentido fisico es la suma del ano.
                n_y = (len(vw) - w) // 52
                ejex = ANIO0 + w / 52 + np.arange(n_y)
                red = (lambda a: a[w:w + n_y * 52].reshape(n_y, 52).mean(axis=1))                     if fila == 0 else                     (lambda a: a[w:w + n_y * 52].reshape(n_y, 52).sum(axis=1))
                yw, yp = red(vw), red(vp)
                kk = kge(yw, yp)
                ax.plot(ejex, yw, color="black", lw=1.6, marker="o", ms=2.6,
                        label="WEAP/MABIA/SWI2")
                ax.plot(ejex, yp, color=AZ if fila == 0 else GR, lw=1.4,
                        marker="o", ms=2.6, alpha=.9, label=TS["emu"])
            else:
                kk = kge(vw[w:], vp[w:])
                ax.plot(t[w:], vw[w:], color="black", lw=1.3, label="WEAP/MABIA/SWI2")
                ax.plot(t[w:], vp[w:], color=AZ if fila == 0 else GR, lw=1.1,
                        alpha=.9, label=TS["emu"])
            if fila == 0:
                ax.set_title(f"run {r} · {m.loc[r].GCM}\n{_acciones_de(m.loc[r], lang)}", fontsize=9.5)
            # La unidad del déficit cambia con la agregación: semanal es un
            # caudal por semana, anual es el volumen acumulado del año.
            uni_txt = (TS["u_prod"] if fila == 0
                       else (TS["u_def_a"] if anual else TS["u_def_s"]))
            ax.set_ylabel(f"{nom}\n({uni_txt})",
                          fontsize=8.5)
            ax.text(.02, .93, f"KGE = {kk:.3f}", transform=ax.transAxes,
                    fontsize=8.5, va="top")
            if c == 0 and fila == 0:
                ax.legend(fontsize=8, frameon=False)
            ax.spines[["top", "right"]].set_visible(False)
            print(f"  run {r:4d}  {nom:26s} KGE={kk:6.3f}")
        (axes[1, c] if len(runs) > 1 else axes[1]).set_xlabel(TS["x"])
    fig.suptitle(TS["sup"].format(suf=TS["suf"] if anual else ""),
                 fontsize=12.5, weight="bold")
    pie = TS["pie_a"] if anual else TS["pie_s"]
    fig.text(0.5, 0.005, pie, ha="center", fontsize=9, style="italic")
    fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    nom_out = (("M2b_series_superficie_anual" if anual else "M2_series_superficie")
               + sufijo + ("" if lang == "es" else "_en") + ".png")
    fig.savefig(OUT / nom_out, dpi=160); plt.close(fig)
    return nom_out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", type=int, nargs="+", default=[1, 12, 26, 37])
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t = tabla_kge()
    t.to_csv(OUT / "kge_por_familia.csv", index=False, encoding="utf-8-sig")
    print(f"tabla: {OUT / 'kge_por_familia.csv'}  ({len(t)} familias)")
    fig_kge(t); print("  M1_kge_familias.png")
    print("\n[resolución semanal]")
    print("  " + series(args.runs, anual=False))
    print("\n[agregado anual]")
    print("  " + series(args.runs, anual=True))
    print(f"\ntodo en {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
