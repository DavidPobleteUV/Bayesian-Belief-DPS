# -*- coding: utf-8 -*-
"""
build_bsat_reference.py — referencia del COCIENTE DE ESPESOR SATURADO.

QUÉ ARREGLA. El SGI del estado es una transformación de probabilidad contra el
registro observado 1989-2020 (`build_sgi_reference.py`). El diagnóstico mostró
que la profundidad simulada queda FUERA de ese registro desde el primer punto de
decisión —16,7 m en Junta Tilama contra un máximo observado de 14,6 m—, y una CDF
empírica no extrapola: el índice se pega en el piso (−4,75) en todos los puntos
de decisión de todos los escenarios. Un umbral sobre él se dispara siempre, la
obra se construye el primer año en todos los mundos y la dispersión del año de
construcción —que es la medida de adaptación— sale idénticamente cero.

QUÉ SE HACE EN CAMBIO. El análogo del Resuelvo 5 de la Resolución DGA 1331/2022,
que para embalses de regulación interanual relaja el umbral cuando el volumen
almacenado cae bajo el 60 % del promedio del mes. El equivalente subterráneo es
un cociente sobre el ESPESOR SATURADO:

    b(t)     = TOP − profundidad(t) − BOTM          [m]
    razon(t) = media_movil(b, W) / promedio histórico de esa media móvil

TOP y BOTM son la cota y la base de la celda MODFLOW del pozo, de modo que b es
el espesor de acuífero con agua. Bajo área y coeficiente de almacenamiento
constantes el cociente es proporcional al cociente de volúmenes, que es
exactamente la magnitud que el Resuelvo 5 compara. Es adimensional —requisito de
un instrumento NACIONAL, que debe comparar zonas— y, a diferencia del paso por la
CDF, EXTRAPOLA: no satura fuera del registro.

DOS ADVERTENCIAS MEDIDAS, NO SUPUESTAS.

  · El NÚMERO del Resuelvo 5 no se traslada aunque el dispositivo sí. Un embalse
    se vacía; un acuífero tiene bajo la zona de fluctuación decenas de metros que
    nunca drenan. El mínimo histórico del cociente en Junta Tilama es 0,91 y el
    simulado más seco llega a 0,67: el 60 % es inalcanzable. La grilla de umbrales
    va en 0,65-1,02 y el umbral se trata como parámetro libre, no como constante
    importada.

  · No todos los pozos informan. Sobre 12 escenarios y 33 puntos de decisión, el
    rango ENTRE MUNDOS del cociente es 0,312 en Junta Tilama (cabecera) y 0,018 y
    0,053 en Los Cóndores y en la costa de Q09. Cerca de la costa el espesor
    saturado está amortiguado y el cociente no distingue un mundo seco de uno
    húmedo: como gatillo sería un reloj, no un sensor.

Salida: data_weap/reference/bsat_ratio.json

Uso:
    python weap_dps/build_bsat_reference.py
    python weap_dps/build_bsat_reference.py --ventana 104 --pozos <feature> ...
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

W2Z = PROJECT_ROOT.parent / "WEAP_2_ZARR"
# Se lee el CSV y no wells_data.xlsx: `load_wells` arrastra flopy y `read_excel`
# pide openpyxl, y ninguno de los dos está en venv_DPS. De aquí solo salen
# WellName y la celda MODFLOW; la geometría viene de top.npy/botm.npy y NO del
# `Cota_m` de este CSV, que son los parámetros desfasados de WEAP.
PARAMS = W2Z / "data" / "reference" / "well_params_weap.csv"
TOPN = W2Z / "data" / "reference" / "top.npy"
BOTMN = W2Z / "data" / "reference" / "botm.npy"
OUT = PROJECT_ROOT / "data_weap" / "reference" / "bsat_ratio.json"

VENTANA = 104            # 2 años, según la minuta del 19/11
COBERTURA_MIN = 0.5      # fracción de semanas válidas que exige cada ventana
PREFIJO = "WF_DepthToWater_m__"


def geometria(nombres: list[str]) -> dict[str, tuple[float, float]]:
    """TOP y BOTM de la celda MODFLOW de cada pozo, por nombre de feature."""
    w = pd.read_csv(PARAMS)
    top = np.load(TOPN)
    botm = np.load(BOTMN)
    if botm.ndim == 3:            # botm.npy trae la dimensión de capa
        botm = botm[0]
    r = w["MF_ROW"].astype(int).to_numpy() - 1
    c = w["MF_COL"].astype(int).to_numpy() - 1
    w["TOP"], w["BOTM"] = top[r, c], botm[r, c]
    g = w.drop_duplicates("WellName").set_index("WellName")[["TOP", "BOTM"]]
    out, faltan = {}, []
    for feat in nombres:
        nom = feat.split(PREFIJO)[-1]
        if nom not in g.index:
            faltan.append(nom)
            continue
        out[feat] = (float(g.loc[nom, "TOP"]), float(g.loc[nom, "BOTM"]))
    if faltan:
        raise SystemExit(
            "Sin celda MODFLOW para:\n  " + "\n  ".join(faltan)
            + f"\nRevisa los nombres contra la columna WellName de {PARAMS}.")
    return out


def registro(nombres: list[str]) -> tuple[int, np.ndarray]:
    """Profundidad semanal observada de esos pozos, y el año inicial."""
    import zarr
    from weap_dps.build_sgi_reference import HIST
    Z = zarr.open_group(str(HIST), mode="r")
    tn = list(Z.attrs["target_names"])
    faltan = [p for p in nombres if p not in tn]
    if faltan:
        raise SystemExit(
            "El registro histórico no trae:\n  " + "\n  ".join(faltan)
            + "\nRevisa los nombres contra Z.attrs['target_names'].")
    # Se indexa POR NOMBRE y nunca por posición: el orden de `target_names` no
    # coincide con el de ningún otro listado del proyecto.
    cols = [tn.index(p) for p in nombres]
    Y = np.asarray(Z["Y"][0])
    anio0 = int(str(Z.attrs.get("weekly_index_start", "1989-04-02"))[:4])
    return anio0, Y[:, cols]


def main() -> int:
    from weap_dps.build_sgi_reference import media_ventana
    from weap_dps.config_weap import POZOS_OBSERVACION

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pozos", nargs="+", default=list(POZOS_OBSERVACION),
                    help="nombres de feature; por omisión POZOS_OBSERVACION")
    ap.add_argument("--ventana", type=int, default=VENTANA)
    ap.add_argument("--out", type=Path, default=OUT)
    a = ap.parse_args()

    geo = geometria(a.pozos)
    anio0, P = registro(a.pozos)
    W = int(a.ventana)
    print(f"\nregistro desde {anio0}: {P.shape[0]} semanas, {P.shape[1]} pozos"
          f"  ·  ventana de {W} semanas")

    pozos, descartados = {}, []
    print("\n  clave   pozo                              TOP     BOTM  espesor"
          "   b_min   b_med   b_max   DENOM  relleno")
    for i, feat in enumerate(a.pozos, 1):
        clave = f"bsat_{i}"
        TOPv, BOTMv = geo[feat]
        prof = P[:, i - 1].astype(float)
        # Los ceros son relleno del registro, no profundidad cero: se excluyen,
        # igual que en build_sgi_reference.
        val = np.isfinite(prof) & (prof != 0.0)
        b = np.where(val, TOPv - prof - BOTMv, np.nan)
        bm = media_ventana(b, W, COBERTURA_MIN)
        ok = bm[np.isfinite(bm)]
        relleno = 1.0 - float(val.mean())
        nom = feat.split(PREFIJO)[-1]
        if ok.size < 52:
            descartados.append((clave, nom, "sin ventanas válidas suficientes"))
            print(f"  {clave}  {nom[:30]:30s}  SIN REGISTRO USABLE "
                  f"(relleno {100*relleno:.0f} %)")
            continue
        q = np.percentile(ok, [0, 50, 100])
        den = float(ok.mean())
        pozos[clave] = {
            "feature": feat, "pozo": nom, "semanas": W,
            "top": TOPv, "botm": BOTMv, "espesor_total": TOPv - BOTMv,
            "denom": den, "n": int(ok.size),
            "b_min": float(q[0]), "b_med": float(q[1]), "b_max": float(q[2]),
            "razon_min": float(q[0] / den), "razon_max": float(q[2] / den),
            "frac_relleno": relleno,
        }
        print(f"  {clave}  {nom[:30]:30s} {TOPv:8.2f} {BOTMv:8.2f} "
              f"{TOPv - BOTMv:7.2f} {q[0]:7.2f} {q[1]:7.2f} {q[2]:7.2f} "
              f"{den:7.2f} {100*relleno:6.1f} %")

    if not pozos:
        raise SystemExit("Ningún pozo quedó con referencia utilizable.")

    print("\n  rango HISTÓRICO del cociente (el simulado baja más):")
    for clave, p in pozos.items():
        print(f"    {clave}: [{p['razon_min']:.3f}, {p['razon_max']:.3f}]"
              f"   ·  el 0.60 del Resuelvo 5 queda "
              f"{'FUERA' if p['razon_min'] > 0.60 else 'dentro'} del registro")

    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(
        {"ventana": W, "cobertura_min": COBERTURA_MIN, "anio0": anio0,
         "definicion": "razon = media_movil(TOP - prof - BOTM, W) / denom",
         "pozos": pozos,
         "descartados": [{"clave": c, "pozo": n, "motivo": m}
                         for c, n, m in descartados]},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nescrito: {a.out}  ({len(pozos)} pozos, "
          f"{len(descartados)} descartados)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
