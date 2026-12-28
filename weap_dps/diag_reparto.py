# -*- coding: utf-8 -*-
"""
diag_reparto.py — el reparto por fuente ANTES y DESPUES de la correccion.

El criterio 3 de `comparar_weap_mlp.py` compara el reparto de WMS2Ma contra la
prediccion CRUDA del emulador, sin la correccion de balance. Sobre el frente de
iter02 eso da razones de 0.36 a 0.66 en las fuentes de respaldo y 0.97 en los
pozos propios, que es la firma de la subestimacion global del suministro.

La pregunta que decide si hay que rehacer el cierre de balance es otra: DESPUES
de la correccion, ¿el reparto se acerca a 1.0 o sigue roto? La correccion actual
escala todos los enlaces por igual, de modo que puede arreglar el total y dejar
el reparto tan sesgado como antes —de hecho infla los pozos propios, que ya
estaban bien—. Esta es la medicion que lo muestra.

Se mide ademas el KGE del `WF_PumpFactor`, porque el cierre secuencial que se
evalua como reemplazo se apoya en el: si el PumpFactor esta sesgado, el cierre
hereda el sesgo.

Uso:
    python weap_dps/diag_reparto.py --zarr <ruta> --n 74
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import zarr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps import balance_correction as bc  # noqa: E402
from weap_dps import recalcular_factores as rf  # noqa: E402
from weap_dps.comparar_weap_mlp import W0, kge, normalizar_x  # noqa: E402
from weap_dps.calendario_weap import segundos_por_semana  # noqa: E402
from weap_dps.config_weap import TOWN_SOURCE_COST_CSV, ZARR_TEMPLATE_PATH  # noqa: E402


WELLS_XLSX = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data"
                  r"\reference\wells_data.xlsx")


def cargar_profundidades(csv: Path | None) -> dict[tuple[str, str], float]:
    """(Level2, WellName) -> profundidad del pozo, en metros.

    `venv_DPS` no trae openpyxl, de modo que el Excel se vuelca antes a CSV con
    el propio `load_wells` del repositorio —el formato de exportacion de WEAP
    tiene los encabezados en la tercera fila y una hoja por variable, asi que
    leerlo a mano se equivoca—. Si se entrega `--pozos-csv` se usa ese; si no,
    se intenta el Excel directamente.
    """
    if csv is not None:
        d = pd.read_csv(csv)
    else:
        sys.path.insert(0, r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\src")
        from groundwater.well_factors import load_wells
        d = load_wells(WELLS_XLSX)
    # `WellName` ya viene como "<Level2>__<pozo>", que es exactamente el sufijo
    # de las columnas WF_* del zarr. Separarlo en dos partes no emparejaba nada.
    return {str(r["WellName"]).strip(): float(r["WellDepth_m"])
            for _, r in d.iterrows() if pd.notna(r["WellDepth_m"])}


def pump_factor(dtw: np.ndarray, D: float, U: float) -> np.ndarray:
    """PumpFactor de WEAP a partir de la profundidad a la napa, en metros.

    Transcribe `_pump_factor` de well_factors.py sustituyendo HEAD - TOP por
    -dtw. Es exacta: `dtw = TOP - min(HEAD, TOP)`, y el recorte en cero solo
    actua cuando la napa esta sobre el terreno, caso en que la formula original
    ya devuelve 1 por la rama del medio.
    """
    pf = np.clip((D - dtw) / (D * U), 0.0, 1.0)
    pf[dtw < D * (1.0 - U)] = 1.0
    pf[dtw > D - 0.1] = 0.0
    return pf


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--zarr", type=Path, required=True)
    ap.add_argument("--n", type=int, default=0, help="0 = todas")
    ap.add_argument("--paso", type=int, default=1,
                    help="una corrida de cada k, para no medir politicas vecinas")
    ap.add_argument("--runs-file", type=Path, default=None,
                    help="archivo con un run_id por linea: mide SOLO esas corridas. "
                         "Para comparar modelos fuera de su propio entrenamiento, "
                         "pasando el split de test.")
    ap.add_argument("--pozos-csv", type=Path, default=None,
                    help="volcado de load_wells con WellName, Level2, WellDepth_m")
    ap.add_argument("--prefs-csv", type=Path,
                    default=Path(r"C:\Users\David\Documents\GitHub_DPL"
                                 r"\WEAP_2_ZARR\results\supply_preferences.csv"),
                    help="volcado de list_supply_preferences.py")
    a = ap.parse_args()

    import torch
    torch.set_num_threads(1)
    torch.set_grad_enabled(False)
    from weap_dps.main_robust_weap import RobustPipeWEAP
    pipe = RobustPipeWEAP(template_path=ZARR_TEMPLATE_PATH, lam=1.0)
    surr = pipe.surrogate
    Z = zarr.open_group(str(a.zarr), mode="r")
    rid = np.asarray(Z["run_ids"][:]).astype(int)
    fn_raw, tn_raw = list(Z.attrs["feature_names"]), list(Z.attrs["target_names"])
    ti = {n: i for i, n in enumerate(tn_raw)}
    ns, ng = list(surr.target_names_surf), list(surr.target_names_gw)

    # Agrupacion de enlaces por tipo de fuente, igual que el criterio 3.
    cm = pd.read_csv(TOWN_SOURCE_COST_CSV)
    cm["withdrawal_node"] = cm["withdrawal_node"].astype(str).str.strip()
    src = {"Withdrawal_Node_" + r["withdrawal_node"]: r["source_type"]
           for _, r in cm.iterrows()}
    grupos = {}
    for j, n in enumerate(ns):
        if not n.startswith("AP_TransmissionLinks__") or "_to_" not in n:
            continue
        t = n.split("__", 1)[1].rsplit("_to_", 1)[0].replace(
            "Transmission_Link_from_", "")
        g = src.get(t, "Acuerdo" if t.startswith("DemAGRO") else "PozosPropios")
        grupos.setdefault(g, []).append(j)

    # Enlaces de pozo propio: origen APR/APU_Q*_Fict_<pueblo>. Son los que el
    # emulador ya acierta y los que el escalado uniforme inflaba.
    j_pozos = [j for j in grupos.get("PozosPropios", [])]

    iL = [i for i, n in enumerate(ns) if n.startswith("AP_TransmissionLinks__")]
    iU = [i for i, n in enumerate(ns) if n.startswith("AP_UnmetDemand__")]
    dcols = [i for i, n in enumerate(fn_raw) if n.startswith("AP_WaterDemand__")]
    # El emulador NO predice WF_PumpFactor: su cabeza GW entrega
    # WF_DepthToWater_m y WF_Zvalue, y el PumpFactor se deriva despues en el
    # postproceso de flopy. Por lo tanto no hay un KGE de PumpFactor que leer;
    # hay que RECONSTRUIRLO desde la profundidad predicha con la misma formula
    # de WEAP y compararlo contra la columna PumpFactor del zarr de referencia.
    #
    #   dtw = TOP - min(HEAD, TOP) >= 0,  luego  HEAD - TOP = -dtw
    #   pf = 0                    si dtw > D - 0.1        (bomba descubierta)
    #   pf = 1                    si dtw < D*(1 - U)
    #   pf = (D - dtw)/(D*U)      en la franja intermedia
    #
    # Las condiciones de op_year y de la primera semana del anio base no
    # intervienen: la ventana empieza en 2027, despues de toda entrada en
    # operacion. U = 0.5 es el valor por defecto de well_factors.py.
    U_PF = 0.5
    D_by = cargar_profundidades(a.pozos_csv)

    # Parametros de WEAP por pozo, los mismos que usa la correccion del zarr. La
    # transcripcion local de `well_factors` supone que el TOP del raster ES la cota del
    # pozo, y no lo es: la diferencia mediana es de 8 m en los potables y 13 m en los
    # agricolas. Con la referencia del zarr ya corregida, reconstruir con la formula
    # vieja mide la distancia entre dos formulas en vez del error del emulador.
    par_pf = {}
    if a.pozos_csv is not None:
        _p = pd.read_csv(a.pozos_csv)
        for c in ("Cota_m", "WellDepth_m", "U_umbral", "MF_ROW", "MF_COL", "OpYear"):
            _p[c] = pd.to_numeric(_p[c], errors="coerce")
        _top = np.load(rf.TOP_NPY)
        for _, r in _p.dropna(subset=["Cota_m", "WellDepth_m", "MF_ROW",
                                      "MF_COL"]).iterrows():
            try:
                t_ras = float(_top[int(r["MF_ROW"]) - 1, int(r["MF_COL"]) - 1])
            except Exception:
                continue
            par_pf[str(r["WellName"]).strip()] = dict(
                top=t_ras, cota=float(r["Cota_m"]), prof=float(r["WellDepth_m"]),
                U=float(r["U_umbral"]) if pd.notna(r["U_umbral"]) else U_PF,
                op=r.get("OpYear"))

    pares = []          # (col PumpFactor en el zarr, col dtw en el emulador, params)
    sin_d, sin_dtw = [], []
    for n in tn_raw:
        if not n.startswith("WF_PumpFactor__"):
            continue
        clave = n[len("WF_PumpFactor__"):]
        dtw_n = n.replace("WF_PumpFactor__", "WF_DepthToWater_m__", 1)
        if dtw_n not in ng:
            sin_dtw.append(n)
        elif clave not in par_pf:
            sin_d.append(clave)
        else:
            pares.append((ti[n], ng.index(dtw_n), par_pf[clave]))
    print(f"enlaces {len(iL)} | unmet {len(iU)} | demanda {len(dcols)} | "
          f"pumpfactor reconstruibles {len(pares)}"
          + (f" | sin profundidad {len(sin_d)}" if sin_d else "")
          + (f" | sin dtw en el emulador {len(sin_dtw)}" if sin_dtw else ""))

    # ── Piezas para J4 ───────────────────────────────────────────────────────
    # El historial de acciones sale del PROPIO X del run, de modo que las siete
    # variantes y la referencia reciben el mismo y el CAPEX se cancela: lo que
    # queda medido es el costo de operacion, que es lo que el despacho cambia.
    from weap_dps.action_translator import (ACTION_NAMES_BINARY,
                                            ACTION_NAMES_QUANTITY)
    from weap_dps.cost_calculator import compute_objectives
    orden = ACTION_NAMES_BINARY + ACTION_NAMES_QUANTITY
    idx_dem = {n[len("AP_WaterDemand__"):]: i for i, n in enumerate(fn_raw)
               if n.startswith("AP_WaterDemand__")}
    jt = [idx_dem[t] for t in pipe.ap_town_order]

    def j4(gw_, s_, X_raw_):
        n_anios = (X_raw_.shape[0] - W0) // 52
        hist = np.zeros((n_anios, len(orden)))
        for y in range(n_anios):
            for jj, nom in enumerate(orden):
                if nom in fn_raw:
                    hist[y, jj] = X_raw_[W0 + y * 52, fn_raw.index(nom)]
        o = compute_objectives(
            gw_denorm=gw_, surf_denorm=s_,
            target_names_gw=ng, target_names_surf=ns,
            actions_history=hist, action_names_order=orden,
            decision_start_week=W0, ap_demand_m3s=X_raw_[:, jt],
            ap_town_order=list(pipe.ap_town_order))
        return float(o["J4_supply_cost"])

    # Las corridas CONTIGUAS del frente son politicas casi identicas, de modo que
    # tomar las primeras n mide una sola politica repetida n veces. `--paso` toma
    # una de cada k para barrer el frente entero con el mismo numero de corridas.
    if a.runs_file is not None:
        pedidos = {int(x) for x in a.runs_file.read_text().split() if x.strip()}
        ids = [r for r in sorted(rid.tolist()) if r in pedidos]
        print(f"split: {len(ids)} de {len(pedidos)} corridas del archivo estan "
              f"en este zarr")
        ids = ids[:: max(1, a.paso)][: a.n or None]
    else:
        ids = sorted(rid.tolist())[:: max(1, a.paso)][: a.n or None]
    # Cinco variantes, que es lo que hace falta para decidir: la referencia, la
    # prediccion cruda, el escalado uniforme solo, y las dos cascadas —orden de
    # merito y orden de WEAP— cada una seguida del escalado, que es el orden en
    # que corren dentro del pipe (waterfall.apply y despues correct_balance).
    # Las variantes se acumulan de a una para poder atribuir el cambio:
    #   merito      la cascada vigente
    #   +obra       el pozo costero con cupo COMPARTIDO entre sus dos localidades
    #   +balance    reparte k*D - U con el deficit como terminal, en vez de la
    #               necesidad bruta con los camiones absorbiendo el residuo
    #   weap_pref   lo mismo, con el orden y los topes leidos de WEAP
    #   respaldo    sin cascada: escala SOLO los respaldos y deja los pozos
    #               propios intactos, que el emulador ya predice con razon 0.974
    #   camiones    + tope de flota de 50 L/s compartido, con lo que los camiones
    #               dejan de absorber el residuo y aparece el deficit terminal
    #   cierre      el cierre determinista completo: el pozo propio entrega
    #               min(k*D - U, disponibilidad) con la disponibilidad calculada de
    #               los factores recalculados con los parametros de WEAP, y el resto
    #               se reparte por el orden de preferencia del modelo
    #   k_local     el cierre con k POR LOCALIDAD en vez del del sistema
    #   op2042      y ademas con el anio de entrada en operacion del pozo costero,
    #               que en WEAP es 2042 y la cascada ignoraba
    #   perdidas    el cierre con el requerimiento del modelo, sin constante
    #               ajustada: D/(1-LossRate) - U entregado, y cada enlace escrito con
    #               su caudal de entrada segun su Loss from System
    #   tope_real   y ademas el acuerdo POR ENLACE, que es como lo aplica el
    #               `Maximum Flow Volume` del modelo, en vez de compartido por SHAC
    VAR = ("weap", "crudo", "escalado", "respaldo", "merito", "obra", "camiones",
    #   determ      el deficit como RESULTADO: se reparte el requerimiento completo
    #               por nivel de prioridad con las capacidades reales y lo que no se
    #               cubre es el deficit, de modo que el balance cierra por
    #               construccion y no se aplica escalado
           "balance", "weap_pref", "cierre", "perdidas", "tope_real", "determ")
    from weap_dps.waterfall_alloc import WaterfallAllocator
    FN = list(pipe.feature_names)
    wf_mer = WaterfallAllocator(surr, FN, ns)
    wf_obr = WaterfallAllocator(surr, FN, ns, compartir_obra=True)
    wf_cam = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                                tope_camiones=True)
    wf_bal = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                                tope_camiones=True, objetivo="balance")
    wf_wea = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                                tope_camiones=True, objetivo="balance",
                                orden_weap_csv=a.prefs_csv)
    K_CSV = Path(__file__).resolve().parents[1] / "data_weap" / "k_por_localidad.csv"
    wf_kl = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                               tope_camiones=True, objetivo="balance",
                               orden_weap_csv=a.prefs_csv,
                               k_por_localidad=K_CSV)
    P_CSV = Path(__file__).resolve().parents[1] / "data_weap" / "perdidas_weap.csv"
    wf_pe = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                               tope_camiones=True, objetivo="perdidas",
                               orden_weap_csv=a.prefs_csv, perdidas_csv=P_CSV)
    wf_tr = WaterfallAllocator(surr, FN, ns, compartir_obra=True,
                               tope_camiones=True, objetivo="perdidas",
                               orden_weap_csv=a.prefs_csv, perdidas_csv=P_CSV,
                               compartir_acuerdo=False, topes_de_cuenca=True)
    from weap_dps import recalcular_factores as _rf
    from weap_dps.cierre_determinista import CierreDeterminista
    det = CierreDeterminista(wf_tr, _rf.PARAMS, P_CSV, _rf.TOP_NPY, a.prefs_csv)

    # ── Piezas del cierre determinista ───────────────────────────────────────
    # El pozo propio deja de ser la prediccion del emulador y pasa a ser
    # min(k*D - U, disponibilidad), con la disponibilidad de los factores
    # recalculados. Se reusa el registro del asignador para no duplicar el mapeo
    # localidad -> columnas.
    from weap_dps.balance_correction import K_BALANCE
    par = pd.read_csv(rf.PARAMS)
    par = par[par["Level2"].str.startswith(("APR_", "APU_"))].copy()
    for c in ("Q_right_lps", "Cota_m", "WellDepth_m", "Z_trans_m", "U_umbral",
              "MF_ROW", "MF_COL"):
        par[c] = pd.to_numeric(par[c], errors="coerce")
    par = par.dropna(subset=["Cota_m", "WellDepth_m", "Z_trans_m"])
    top_ras = np.load(rf.TOP_NPY)
    # Pozos agrupados por nodo ficticio, con sus columnas en el zarr.
    pozos_por_fict = {}
    for _, r in par.iterrows():
        w = r["WellName"]
        cz, cd = f"WF_Zvalue__{w}", f"WF_DepthToWater_m__{w}"
        # El emulador predice `Z_value` solo para los 8 pozos costeros de Q09. En
        # los de interior el factor salino es 0 en el 100 % de las semanas —el
        # fondo del pozo esta cientos de metros sobre la interfaz— de modo que se
        # toma como dulce en vez de descartar el pozo, que es lo que dejaba a
        # Guanguali y Quilimari sin cota.
        if cd not in ng:
            continue
        jz = ng.index(cz) if cz in ng else None
        try:
            t = float(top_ras[int(r["MF_ROW"]) - 1, int(r["MF_COL"]) - 1])
        except Exception:
            continue
        pozos_por_fict.setdefault(r["Level2"], []).append(
            dict(jz=jz, jd=ng.index(cd), top=t,
                 cota=float(r["Cota_m"]), prof=float(r["WellDepth_m"]),
                 zt=float(r["Z_trans_m"]), q=float(r["Q_right_lps"]),
                 U=float(r["U_umbral"]) if pd.notna(r["U_umbral"]) else 0.5))
    # Localidad del asignador -> nodo ficticio, por el nombre del enlace del pozo.
    fict_de_town = {}
    for town, R in wf_wea.towns.items():
        nm = ns[R["well_col"]]
        for f in pozos_por_fict:
            if f"from_{f}_to_" in nm:
                fict_de_town[town] = f
                break
    faltan_f = sorted(set(wf_wea.towns) - set(fict_de_town))
    print(f"cierre: {len(pozos_por_fict)} nodos ficticios con pozos, "
          f"{len(fict_de_town)} localidades emparejadas"
          + (f", sin emparejar {faltan_f}" if faltan_f else ""))

    def preparar_cierre(gw_, surf_, Xn_, wf):
        """Escribe en el enlace del pozo propio min(k*D - U, disponibilidad).

        `wf` decide el k: el del sistema o el de la localidad, segun el asignador
        con que se vaya a repartir despues, para que objetivo y reparto usen el
        mismo numero.
        """
        out = surf_.copy()
        T = out.shape[0]
        sec = segundos_por_semana(T)
        for town, R in wf.towns.items():
            f = fict_de_town.get(town)
            if f is None:
                continue
            avail = np.zeros(T)
            for p in pozos_por_fict[f]:
                sf = (rf.salinity_factor(np.nan_to_num(gw_[:, p["jz"]]),
                                         p["cota"], p["prof"], p["zt"])
                      if p["jz"] is not None else np.zeros(T))
                pf, _ = rf.pump_factor(np.nan_to_num(gw_[:, p["jd"]]), p["top"],
                                       p["cota"], p["prof"], p["U"])
                sf_prev = np.concatenate([[0.0], sf[:-1]])
                avail += p["q"] * pf * (1.0 - np.sqrt(sf_prev)) * sec / 1000.0
            # El objetivo lo calcula el PROPIO asignador, para que no haya dos
            # definiciones del requerimiento que puedan divergir.
            objetivo = wf._objetivo(out, Xn_, town, R)
            # Con el objetivo por perdidas el requerimiento es lo ENTREGADO, y en la
            # columna va el caudal que ENTRA al enlace.
            paso = wf._paso(town, "well")
            out[:, R["well_col"]] = np.minimum(objetivo / paso,
                                               np.maximum(avail, 0.0))
        return out

    # Por corrida, no acumulado: el criterio 3 reporta la MEDIANA entre corridas
    # y hay que poder comparar contra los 0.436 / 0.658 ya publicados.
    acum = {g: [[] for _ in VAR] for g in grupos}
    j4s = [[] for _ in VAR]
    pf = []
    for i, run in enumerate(ids, 1):
        k = int(np.where(rid == run)[0][0])
        X_raw, Y_raw = np.nan_to_num(Z["X"][k]), np.nan_to_num(Z["Y"][k])
        Xn = normalizar_x(surr, list(pipe.feature_names), X_raw, fn_raw)
        gw_n, surf_n = surr.model.model.forward_sequence(
            torch.tensor(Xn[None, ...], dtype=torch.float32), 104)
        gw = surr.denormalize_y(gw_n[0].numpy(), kind="gw")
        surf = surr.denormalize_y(surf_n[0].numpy(), kind="surface")
        sf_w = np.stack([Y_raw[:, ti[n]] for n in ns], axis=1)
        gw_w = np.stack([Y_raw[:, ti[n]] for n in ng], axis=1)
        dem_all = X_raw[:, dcols]
        def cerrar(s, exentos=None):
            return bc.apply_balance_correction(s, iL, iU, dem_all, W0,
                                               exentos=exentos)

        series = (sf_w, surf, cerrar(surf), cerrar(surf, exentos=j_pozos),
                  cerrar(wf_mer.apply(surf, Xn)),
                  cerrar(wf_obr.apply(surf, Xn)),
                  cerrar(wf_cam.apply(surf, Xn)),
                  cerrar(wf_bal.apply(surf, Xn)),
                  cerrar(wf_wea.apply(surf, Xn)),
                  cerrar(wf_wea.apply(preparar_cierre(gw, surf, Xn, wf_wea), Xn)),
                  cerrar(wf_pe.apply(preparar_cierre(gw, surf, Xn, wf_pe), Xn)),
                  cerrar(wf_tr.apply(preparar_cierre(gw, surf, Xn, wf_tr), Xn)),
                  # Sin `cerrar`: el balance ya cierra por construccion, escalarlo
                  # seria corregir dos veces.
                  det.resolver(gw, surf, Xn))
        for g, jj in grupos.items():
            for v, s in enumerate(series):
                acum[g][v].append(float(np.maximum(s[W0:, jj], 0).sum() / 1e6))
        for v, s in enumerate(series):
            # La referencia usa el GW de WEAP; las variantes, el predicho. El
            # costo de bombeo de los pozos propios depende de la profundidad a la
            # napa, de modo que tomar el GW correcto para las variantes ocultaria
            # parte del error que el DPS si arrastra.
            j4s[v].append(j4(gw_w if v == 0 else gw, s, X_raw))
        anio_pf = 2014 + np.arange(Y_raw.shape[0])[W0:] // 52
        for j_w, j_d, p in pares:
            pf_w = Y_raw[W0:, j_w]
            pf_m, _ = rf.pump_factor(gw[W0:, j_d], p["top"], p["cota"], p["prof"],
                                     p["U"], anio_pf, p["op"])
            pf.append((kge(pf_w, pf_m), float(np.mean(pf_w)),
                       float(np.mean(pf_m)),
                       kge(Y_raw[W0:, ti[ng[j_d]]], gw[W0:, j_d])))
        if i % 10 == 0 or i == len(ids):
            print(f"  {i}/{len(ids)}")

    med = {g: [float(np.median(v)) for v in acum[g]] for g in acum}
    print("\nVolumen mediano 2027-2060 por fuente, en Mm3, y razon contra WEAP.")
    print(f"\n{'fuente':14s} " + " ".join(f"{v:>10s}" for v in VAR)
          + "   " + " ".join(f"{v[:8] + '/W':>10s}" for v in VAR[1:]))
    for g in sorted(med):
        v = med[g]
        print(f"{g:14s} " + " ".join(f"{x:10.1f}" for x in v) + "   "
              + " ".join(f"{(x / v[0]) if v[0] > 1e-9 else np.nan:10.3f}"
                         for x in v[1:]))
    tot = [float(np.median([sum(acum[g][i][r] for g in acum)
                            for r in range(len(ids))])) for i in range(len(VAR))]
    print(f"{'TOTAL':14s} " + " ".join(f"{x:10.1f}" for x in tot) + "   "
          + " ".join(f"{x / tot[0]:10.3f}" for x in tot[1:]))
    # El criterio que importa no es el total sino cada fila: un total en 0.98 con
    # las filas repartidas entre 0.5 y 1.5 es una mala asignacion que se cancela.
    print("\nDesviacion media absoluta de las razones por fuente, sin el total:")
    for v, nom in enumerate(VAR[1:], start=1):
        r = [med[g][v] / med[g][0] for g in med if med[g][0] > 1e-9]
        print(f"  {nom:12s} {np.mean(np.abs(np.array(r) - 1.0)):.3f}")

    # ── J4 ───────────────────────────────────────────────────────────────────
    # Sin el factor de calibracion residual: esta ajustado sobre la configuracion
    # vigente por numero de acciones, de modo que aplicarlo aqui compensaria el
    # sesgo de una variante y no de las otras. El error se mide por corrida y
    # despues se resume, no sobre los agregados: un sesgo que se cancela entre
    # corridas no es exactitud.
    J = np.array(j4s, dtype=float)                       # (n_var, n_runs)
    err = np.abs(J[1:] - J[0]) / np.maximum(np.abs(J[0]), 1e-9)
    ses = J[1:] / np.maximum(np.abs(J[0]), 1e-9)
    print(f"\nJ4, {len(ids)} corridas. Error absoluto relativo contra WMS2Ma y "
          f"sesgo (1.0 = sin sesgo).")
    print(f"\n{'variante':12s} {'err mediana':>12s} {'err p75':>9s} "
          f"{'err p90':>9s} {'sesgo med':>10s} {'dentro de 5%':>13s}")
    for v, nom in enumerate(VAR[1:]):
        e, s = err[v], ses[v]
        print(f"{nom:12s} {np.median(e) * 100:11.1f}% {np.percentile(e, 75) * 100:8.1f}%"
              f" {np.percentile(e, 90) * 100:8.1f}% {np.median(s):10.3f}"
              f" {100 * np.mean(e <= 0.05):12.0f}%")

    A = np.array(pf, dtype=float)
    print(f"\nPumpFactor reconstruido, {len(ids)} corridas x {len(pares)} pozos "
          f"({len(A)} series)")
    for etq, col in (("KGE del PumpFactor reconstruido", 0),
                     ("KGE de la profundidad a la napa", 3)):
        v = A[np.isfinite(A[:, col]), col]
        if len(v) == 0:
            print(f"  {etq:34s} sin series validas "
                  f"(serie constante o menos de 10 semanas)")
            continue
        print(f"  {etq:34s} mediana {np.median(v):6.3f}  "
              f"p10 {np.percentile(v, 10):6.3f}  p90 {np.percentile(v, 90):6.3f}"
              f"  |  bajo 0.5: {100 * np.mean(v < 0.5):3.0f} %")
    # Sesgo en nivel: un PumpFactor medio mas bajo que el de referencia explicaria
    # por si solo una entrega insuficiente en el cierre secuencial.
    print(f"  {'PumpFactor medio WEAP / emulador':34s} "
          f"{np.nanmean(A[:, 1]):.3f} / {np.nanmean(A[:, 2]):.3f}  "
          f"(razon {np.nanmean(A[:, 2]) / max(np.nanmean(A[:, 1]), 1e-9):.3f})")
    n_const = int(np.sum(~np.isfinite(A[:, 0])))
    if n_const:
        print(f"  {n_const} series sin KGE: el PumpFactor de referencia es "
              f"constante en la ventana (pozo siempre a plena capacidad o "
              f"siempre seco), de modo que el KGE no esta definido.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
