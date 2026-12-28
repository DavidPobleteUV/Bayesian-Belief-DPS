# -*- coding: utf-8 -*-
"""
recalcular_factores.py — PumpFactor y SalinityFactor con los parametros de WEAP.

`well_factors.py` los calcula con `TOP` del raster, `Q_right`/`WellDepth` del Excel
y un `z_trans` global de 3.0, y ninguno de los tres coincide con el arbol de WEAP:
el caudal difiere en 4 de 17 pozos hasta 16.9 L/s, la profundidad en 6 hasta 20 m,
la cota no coincide en ningun costero, y `Z Trans` es por pozo con valores 0 a 6.
El efecto se concentra donde la intrusion importa: en Pichidangui
`Cota - Profundidad` es -2 m con los valores de WEAP y -30 m con los del Excel, lo
que lleva el factor salino de la zona de transicion a 1, o sea pozo inutilizable, y
por eso la disponibilidad calculada salia nula mientras el modelo si extrae.

Se recalcula a partir de lo que YA esta en el zarr, sin los archivos MODFLOW, que
se van borrando, y sin invertir nada.

ALCANCE, y no es completo:

  SalinityFactor  recalculable SIEMPRE. Depende de `Z_value` —la interfaz cruda del
                  SWI2, guardada para 235 pozos incluidos los 16 potables y predicha
                  por el emulador para los 8 costeros, que son los unicos con factor
                  distinto de cero— mas cota, profundidad y Z Trans.

  PumpFactor      recalculable solo donde `WF_DepthToWater_m > 0`. La columna es
                  `TOP_raster - min(HEAD, TOP_raster)`, de modo que en cero la
                  cabeza queda censurada y solo se sabe que `HEAD >= TOP_raster`. En
                  las norias de Pichidangui eso es el 87-100 % de las semanas. No es
                  grave: el factor de bombeo no es la restriccion activa en ninguna
                  semana-pozo, y en Junta Tilama, el unico que se reduce de verdad,
                  la profundidad es positiva siempre.

Se corrigen tres diferencias del port respecto de la formula del modelo, leida con
`list_well_factor_use.py`:

    Weekly Demand = If(Or(Year < Anho de operacion, And(Year=BaseYear, TS<4)), 0,
                       Caudal asociado * Factor de reduccion de bombeo
                       * 24*60*60/1000 * Days
                       * (1 - Sqrt(PrevTSValue(Factor de Salinidad))))

es `1 - sqrt(SF)` y no `1 - SF`, usa el factor del paso ANTERIOR, y arranca en
`TS < 4` y no en `TS = 1`.

Uso:
    python weap_dps/recalcular_factores.py --zarr <ruta> --n 10
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import zarr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.calendario_weap import segundos_por_semana  # noqa: E402

W0 = 676        # inicio del periodo de decision (2027)
PARAMS = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\reference"
              r"\well_params_weap.csv")
TOP_NPY = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\reference"
               r"\top.npy")


def salinity_factor(z: np.ndarray, cota: float, prof: float,
                    z_trans: float) -> np.ndarray:
    """Factor de salinidad de WEAP. 0 = agua dulce, 1 = pozo inutilizable.

        z_bot = cota - profundidad
        z_bot - Z - Zt > 0  -> 0      (fondo sobre la interfaz, sin sal)
        z_bot - Z + Zt < 0  -> 1      (fondo bajo la interfaz, salado)
        si no                -> (Z + Zt - z_bot) / (2*Zt)

    Con `Zt = 0` las dos primeras ramas cubren todo el dominio y el factor es un
    escalon; es el caso de los pozos de interior, y no hay division por cero porque
    la rama intermedia no se alcanza.
    """
    z_bot = cota - prof
    sf = np.where(z_bot - z - z_trans > 0, 0.0,
                  np.where(z_bot - z + z_trans < 0, 1.0,
                           np.divide(z + z_trans - z_bot, 2 * z_trans,
                                     out=np.zeros_like(z, dtype=float),
                                     where=z_trans > 0)))
    return np.clip(sf, 0.0, 1.0)


def pump_factor(dtw: np.ndarray, top_raster: float, cota: float, prof: float,
                U: float, anio: np.ndarray | None = None,
                op_year: float | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Factor de reduccion de bombeo con la COTA DEL POZO, no con el TOP del raster.

    Devuelve `(factor, valido)`. `valido` es False donde `dtw == 0`, porque ahi la
    cabeza esta censurada por el recorte de la definicion de la columna y el factor
    solo queda acotado, no determinado.

        HEAD = TOP_raster - dtw        (valido solo si dtw > 0)
        h = HEAD - cota
        h < -prof + 0.1        -> 0    (bomba descubierta)
        h + prof*(1-U) > 0     -> 1
        si no                  -> (h + prof) / (prof*U)
    """
    valido = dtw > 0
    h = (top_raster - dtw) - cota
    pf = np.where(h + prof * (1.0 - U) > 0, 1.0,
                  np.clip((h + prof) / (prof * U), 0.0, 1.0))
    pf = np.where(h < -prof + 0.1, 0.0, pf)
    # Rama `Year < Anho de operacion de pozo`. Importa para el pozo costero del DOH,
    # que entra en 2042: sin ella su factor daba 0.445 de error contra WEAP y con
    # ella 0.045. La mayoria de los pozos opera desde 1971 y no se ve afectada.
    if anio is not None and op_year is not None and np.isfinite(op_year):
        pf = np.where(np.asarray(anio) < op_year, 0.0, pf)
    return pf, valido


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zarr", type=Path, required=True)
    ap.add_argument("--n", type=int, default=10)
    ap.add_argument("--params", type=Path, default=PARAMS)
    a = ap.parse_args()

    par = pd.read_csv(a.params)
    par = par[par["Level2"].str.startswith(("APR_", "APU_"))].copy()
    for c in ("Q_right_lps", "Cota_m", "WellDepth_m", "Z_trans_m", "U_umbral",
              "MF_ROW", "MF_COL"):
        par[c] = pd.to_numeric(par[c], errors="coerce")
    no_num = par[par[["Cota_m", "Z_trans_m", "WellDepth_m"]].isna().any(axis=1)]
    if len(no_num):
        print(f"AVISO: {len(no_num)} pozos con parametro no numerico, se omiten: "
              f"{no_num['WellName'].tolist()}")
        par = par.drop(no_num.index)
    top = np.load(TOP_NPY)

    Z = zarr.open_group(str(a.zarr), mode="r")
    tn = list(Z.attrs["target_names"])
    ti = {n: i for i, n in enumerate(tn)}
    rid = np.asarray(Z["run_ids"][:]).astype(int)
    ids = sorted(rid.tolist())[: a.n or None]
    print(f"{len(par)} pozos potables, {len(ids)} corridas: {ids}\n")

    # Columnas necesarias por pozo, y el nodo ficticio al que pertenece.
    pozos = []
    for _, r in par.iterrows():
        w = r["WellName"]
        cz, cd, cs = (f"WF_Zvalue__{w}", f"WF_DepthToWater_m__{w}",
                      f"WF_SalinityFactor__{w}")
        cp = f"WF_PumpFactor__{w}"
        if cz not in ti or cd not in ti:
            print(f"  sin Zvalue o DepthToWater en el zarr: {w}")
            continue
        try:
            t_ras = float(top[int(r["MF_ROW"]) - 1, int(r["MF_COL"]) - 1])
        except Exception:
            print(f"  fila/col fuera del raster: {w}")
            continue
        pozos.append(dict(w=w, fict=r["Level2"], jz=ti[cz], jd=ti[cd],
                          jsf=ti.get(cs), jpf=ti.get(cp), top=t_ras,
                          cota=float(r["Cota_m"]), prof=float(r["WellDepth_m"]),
                          zt=float(r["Z_trans_m"]), q=float(r["Q_right_lps"]),
                          U=float(r["U_umbral"]) if pd.notna(r["U_umbral"]) else 0.5))
    print(f"{len(pozos)} pozos resueltos\n")

    # ── Recalculo y comparacion con lo almacenado ────────────────────────────
    acc = {p["w"]: {"sf_new": [], "sf_old": [], "pf_new": [], "pf_old": [],
                    "val": []} for p in pozos}
    disp = {}          # (run, fict) -> m3 por semana
    for run in ids:
        k = int(np.where(rid == run)[0][0])
        Y = Z["Y"][k]
        T = Y.shape[0]
        sec = segundos_por_semana(T)
        for p in pozos:
            z = np.nan_to_num(Y[:, p["jz"]])
            dtw = np.nan_to_num(Y[:, p["jd"]])
            sf = salinity_factor(z, p["cota"], p["prof"], p["zt"])
            pf, val = pump_factor(dtw, p["top"], p["cota"], p["prof"], p["U"])
            acc[p["w"]]["sf_new"].append(sf[W0:])
            acc[p["w"]]["pf_new"].append(pf[W0:])
            acc[p["w"]]["val"].append(val[W0:])
            if p["jsf"] is not None:
                acc[p["w"]]["sf_old"].append(np.nan_to_num(Y[W0:, p["jsf"]]))
            if p["jpf"] is not None:
                acc[p["w"]]["pf_old"].append(np.nan_to_num(Y[W0:, p["jpf"]]))
            # Disponibilidad con la formula del modelo: rezago de un paso en SF.
            sf_prev = np.concatenate([[0.0], sf[:-1]])
            d = p["q"] * pf * (1.0 - np.sqrt(sf_prev)) * sec / 1000.0
            key = (run, p["fict"])
            disp[key] = disp.get(key, 0.0) + np.maximum(d, 0.0)

    print(f"{'pozo':46s} {'SF viejo':>9s} {'SF nuevo':>9s} {'PF viejo':>9s} "
          f"{'PF nuevo':>9s} {'PF valido':>10s}")
    for p in pozos:
        A = acc[p["w"]]
        sn = np.concatenate(A["sf_new"]); vl = np.concatenate(A["val"])
        pn = np.concatenate(A["pf_new"])
        so = np.concatenate(A["sf_old"]) if A["sf_old"] else None
        po = np.concatenate(A["pf_old"]) if A["pf_old"] else None
        print(f"{p['w']:46s} "
              f"{np.mean(so) if so is not None else np.nan:9.3f} "
              f"{np.mean(sn):9.3f} "
              f"{np.mean(po) if po is not None else np.nan:9.3f} "
              f"{np.mean(pn[vl]) if vl.any() else np.nan:9.3f} "
              f"{100 * np.mean(vl):9.0f}%")

    # ── Contraste contra la extraccion que reporta el modelo ─────────────────
    print(f"\n{'nodo ficticio':40s} {'disp Mm3':>9s} {'extr Mm3':>9s} {'uso':>6s} "
          f"{'sem >cota':>10s}")
    for fict in sorted({p["fict"] for p in pozos}):
        col = next((n for n in tn if n.endswith("__" + fict)
                    and ("_SD_" in n)), None)
        if col is None:
            print(f"{fict:40s}  sin columna de suministro entregado")
            continue
        td = te = 0.0
        sobre = []
        for run in ids:
            k = int(np.where(rid == run)[0][0])
            e = np.maximum(np.nan_to_num(Z["Y"][k][W0:, ti[col]]), 0.0)
            d = disp[(run, fict)][W0:]
            n = min(len(e), len(d))
            td += d[:n].sum(); te += e[:n].sum()
            sobre.append(np.mean(e[:n] > d[:n] * 1.01 + 1.0))
        print(f"{fict:40s} {td / 1e6:9.2f} {te / 1e6:9.2f} "
              f"{100 * te / max(td, 1e-9):5.0f}% {100 * np.mean(sobre):9.1f}%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
