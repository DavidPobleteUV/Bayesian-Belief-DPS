# -*- coding: utf-8 -*-
"""
series_gw_baseline.py — series de tiempo del almacenamiento subterráneo,
WMMaS2 contra el emulador, en runs SIN ninguna acción de adaptación.

Por qué runs sin acciones: aíslan la dinámica hidrológica del efecto de las
decisiones. Lo que se ve es si el emulador reproduce la evolución del acuífero
bajo clima y demanda solamente, que es la base sobre la que después se apilan
las acciones.

Los runs se toman del conjunto de TEST, de modo que el modelo no los vio durante
el entrenamiento, y se recorren en rollout recursivo LIBRE: tras el calentamiento
de 104 semanas el emulador se alimenta de sus propias predicciones, sin ninguna
corrección externa a lo largo de los 44 años restantes.

Uso:
    python weap_dps/series_gw_baseline.py --runs 1 12 26 37
"""
from __future__ import annotations

import argparse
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

ZARR = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_HydroMLP_RecursiveGW"
            r"\data\_v3_900_fix2050\weap_weekly_merged.zarr")
MASTER = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\RunIDs_Q_full.csv")
# Fidelidad del emulador: la salida pertenece al repo de entrenamiento.
OUT = Path(__file__).resolve().parents[2] / "WEAP_HydroMLP_RecursiveGW" / "results" / "iter1_fix2050"
ANIO0 = 2014


TX_GW = {
    "es": {"emu": "Emulador", "y": "almacenamiento total (Mm³)", "x": "año",
           "pob": "población",
           "sup": "Almacenamiento subterráneo — runs SIN acciones de "
                  "adaptación (rollout libre)",
           "pie": "Se muestra desde el fin del calentamiento (104 semanas): a partir "
                  "de ahí el emulador se alimenta solo de sus propias predicciones "
                  "durante 44 años."},
    "en": {"emu": "Surrogate", "y": "total storage (Mm³)", "x": "year",
           "pob": "population",
           "sup": "Groundwater storage — runs WITHOUT adaptation actions "
                  "(free rollout)",
           "pie": "Shown from the end of warm-up (104 weeks): from there on the "
                  "emulator is fed only by its own predictions for 44 years."},
}
AREA_EN = {"Disminuye 50%": "−50% irrigated area",
           "Disminuye 15%": "−15% irrigated area",
           "Sin cambio en": "no change in irrigated area",
           "Aumenta 10%": "+10% irrigated area",
           "Aumenta 20%": "+20% irrigated area",
           "Aumenta 30%": "+30% irrigated area"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--runs", type=int, nargs="+", default=[1, 12, 26, 37])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    # Para lamina: con dos paneles en una fila el texto puede crecer mucho sin
    # que la figura se desarme, que es justo lo que no se puede hacer con la
    # version de 2x2.
    ap.add_argument("--escala-texto", type=float, default=1.0,
                    dest="escala", help="multiplica todos los tamanios de letra")
    ap.add_argument("--sin-titulos", action="store_true",
                    help="quita los titulos de cada panel; el KGE pasa adentro")
    args = ap.parse_args()
    E = float(args.escala)

    def fs(x):
        return x * E

    T = TX_GW[args.lang]
    if args.out is None:
        args.out = OUT / ("S1_gw_baseline.png" if args.lang == "es"
                          else "S1_gw_baseline_en.png")

    torch.set_num_threads(1); torch.set_grad_enabled(False)
    Z = zarr.open_group(str(ZARR), mode="r")
    rid = np.asarray(Z["run_ids"][:]).astype(int)
    fn = list(Z.attrs["feature_names"]); tn = list(Z.attrs["target_names"])
    m = pd.read_csv(MASTER, encoding="utf-8-sig").set_index("ID")

    from weap_dps.main_robust_weap import RobustPipeWEAP
    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=1.0)
    surr = pipe.surrogate
    # Almacenamiento por acuífero: es la variable de J1 y la de dinámica más lenta.
    j_alm = [j for j, n in enumerate(surr.target_names_gw)
             if n.startswith("SHAC_storage_")]
    ti = {n: i for i, n in enumerate(tn)}
    print(f"acuíferos con almacenamiento: {len(j_alm)}")

    # El arreglo se deduce del numero de runs en vez de estar fijo en 2x2: con
    # dos paneles una sola fila deja el doble de alto por panel, que es lo que
    # permite subir la letra sin que las series se aplasten.
    n = len(args.runs)
    nf, nc = (1, n) if n <= 3 else (2, (n + 1) // 2)
    fig, axes = plt.subplots(nf, nc, figsize=(6.9 * nc, 5.4 * nf),
                             sharex=True, squeeze=False)
    t = ANIO0 + np.arange(2392) / 52.0
    for ax, r in zip(axes.ravel(), args.runs):
        k = int(np.where(rid == r)[0][0])
        X_raw, Y_raw = np.nan_to_num(Z["X"][k]), np.nan_to_num(Z["Y"][k])
        Xn = normalizar_x(surr, list(pipe.feature_names), X_raw, fn)
        gw_n, _ = surr.model.model.forward_sequence(
            torch.tensor(Xn[None, ...], dtype=torch.float32), WARMUP_WEEKS)
        gw = surr.denormalize_y(gw_n[0].numpy(), kind="gw")
        gw_w = np.stack([Y_raw[:, ti[n]] for n in surr.target_names_gw], axis=1)

        sw = gw_w[:, j_alm].sum(axis=1) / 1e6          # Mm3
        sp = gw[:, j_alm].sum(axis=1) / 1e6
        k_post = kge(sw[WARMUP_WEEKS:], sp[WARMUP_WEEKS:])

        # Se grafica DESDE el fin del calentamiento. Durante esas 104 semanas el
        # emulador aun se alimenta de rezagos observados y su salida no es
        # comparable: produce un transitorio de arranque que no forma parte de
        # la evaluacion (el KGE tambien se calcula post-calentamiento).
        w = WARMUP_WEEKS
        # Negro contra naranja fuerte: el azul acero original y el negro se
        # confunden proyectados, que es el uso de esta lamina.
        ax.plot(t[w:], sw[w:], color="#101010", lw=1.7, label="WEAP/MABIA/SWI2",
                zorder=3)
        ax.plot(t[w:], sp[w:], color="#ef7215", lw=1.5, alpha=0.95,
                label=T["emu"], zorder=4)
        row = m.loc[r]
        area = str(row.Demanda_Agro).replace(" Areas Regadas", " sup. regada")
        if args.lang == "en":
            area = next((v for kk, v in AREA_EN.items()
                         if str(row.Demanda_Agro).startswith(kk)), area)
        pob = str(row.Demanda_Poblacion).split(":")[-1].strip()
        if args.sin_titulos:
            # Sin titulo, el panel tiene que seguir diciendo QUE corrida es: el
            # KGE no significa nada sin saber con que GCM y que run se midio.
            # Las dos cosas van DENTRO, que ademas las deja grandes.
            ax.text(.025, .128, f"run {r} · {row.GCM} {row.SSP}",
                    transform=ax.transAxes, fontsize=fs(7.6), va="bottom",
                    bbox=dict(fc="white", ec="none", alpha=.78, pad=2.5))
            ax.text(.025, .035, f"KGE = {k_post:.3f}", transform=ax.transAxes,
                    fontsize=fs(11.5), va="bottom", weight="bold",
                    bbox=dict(fc="white", ec="none", alpha=.78, pad=2.5))
        else:
            ax.set_title(f"run {r} · {row.GCM} {row.SSP}\n{area} · "
                         f"{T['pob']} {pob}   |   KGE = {k_post:.3f}",
                         fontsize=fs(9.5))
        ax.set_ylabel(T["y"], fontsize=fs(9))
        ax.tick_params(labelsize=fs(9))
        # La leyenda, UNA sola vez y en sitio fijo: es identica en los dos
        # paneles, y `loc="best"` la mandaba abajo a la derecha del segundo,
        # justo encima del rotulo del run.
        if ax is axes.ravel()[0]:
            ax.legend(fontsize=fs(8.5), frameon=False, loc="upper right")
        ax.spines[["top", "right"]].set_visible(False)
        print(f"  run {r:4d}  KGE={k_post:.3f}  "
              f"WEAP {sw[WARMUP_WEEKS:].mean():.1f} vs MLP {sp[WARMUP_WEEKS:].mean():.1f} Mm3")
    # MISMO eje Y en todos los paneles: con escalas distintas el ojo compara
    # amplitudes que no son comparables, y la diferencia entre acuiferos mas y
    # menos llenos desaparece. El precio es que el panel de menor rango se ve
    # mas plano, que es justamente la informacion que antes se perdia.
    lo = min(a.get_ylim()[0] for a in axes.ravel())
    hi = max(a.get_ylim()[1] for a in axes.ravel())
    for a in axes.ravel():
        a.set_ylim(lo, hi)
    for ax in axes[-1]:
        ax.set_xlabel(T["x"], fontsize=fs(9))
    if args.sin_titulos:
        fig.tight_layout()
    else:
        fig.suptitle(T["sup"], fontsize=fs(12.5), weight="bold")
        fig.text(0.5, 0.005, T["pie"], ha="center", fontsize=fs(9),
                 style="italic")
        fig.tight_layout(rect=[0, 0.03, 1, 0.94])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=160); plt.close(fig)
    print(f"\nfigura: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
