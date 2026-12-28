# -*- coding: utf-8 -*-
"""
figura_pozos_historico.py — nivel de los tres pozos de monitoreo, en metros.

El estado de la politica observa `sgi_1..3`, que son adimensionales. Para una
mesa tecnica eso no sirve: un operador mide METROS desde el brocal, no z-scores.
Esta figura muestra la serie observada de los tres pozos sobre el registro
historico 1989-2020 y traduce los umbrales de la politica a metros.

DOS REFERENCIAS DE ESTANDARIZACION, Y NO DAN LO MISMO. El codigo vigente
estandariza el SGI contra la distribucion de ENTRENAMIENTO —las 949 corridas,
que incluyen las sequias impuestas— mientras el SPI se estandariza contra la
gamma del REGISTRO HISTORICO. Por lo tanto un SGI de -0.60 y un SPI de -1.02 no
son percentiles de la misma cosa, y cualquier lectura del tipo "el 27 % de los
anios mas secos" solo vale para el SPI.

La figura dibuja el umbral bajo las dos referencias para que la diferencia sea
visible y se pueda decidir cual usar. Reportar el umbral contra el registro
historico es lo que corresponde si el criterio va a verificarse contra datos
observados.

Uso:
    python weap_dps/figura_pozos_historico.py --sgi -0.60 --lang en
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import zarr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from weap_dps.config_weap import POZOS_OBSERVACION  # noqa: E402

HIST = Path(r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\results"
            r"\training_data\historico_1985_2019\weap_weekly.zarr")
ETQ = ["Q01 - Junta Tilama (headwaters)", "Q05 - Los Condores (mid-basin)",
       "Q09 - coast"]
ETQ_ES = ["Q01 - Junta Tilama (cabecera)", "Q05 - Los Condores (zona media)",
          "Q09 - costa"]
TX = {
    "es": {"sup": "Nivel observado en los tres pozos de monitoreo, registro "
                  "1989-2020" + chr(10) + "y traduccion del umbral SGI = {s:+.2f} a metros",
           "y": "profundidad al agua (m bajo el brocal)", "x": "anio",
           "hist": "umbral con referencia HISTORICA",
           "entr": "umbral con referencia de ENTRENAMIENTO",
           "med": "mediana historica",
           "pie": "El eje vertical esta invertido: arriba es MAS agua. La "
                  "profundidad es el nivel salvo por la cota del brocal, que es "
                  "constante en cada pozo." + chr(10) + "SGI = -(profundidad - media) / "
                  "desviacion, de modo que un SGI negativo corresponde a una "
                  "profundidad mayor que la media."},
    "en": {"sup": "Observed level at the three monitoring wells, 1989-2020 record"
                  + chr(10) + "and the SGI = {s:+.2f} threshold translated into metres",
           "y": "depth to water (m below wellhead)", "x": "year",
           "hist": "threshold, HISTORICAL reference",
           "entr": "threshold, TRAINING reference",
           "med": "historical median",
           "pie": "The vertical axis is inverted: up means MORE water. Depth is the "
                  "level up to the wellhead elevation, constant per well."
                  + chr(10) + "SGI = -(depth - mean) / sd, so a negative SGI "
                  "corresponds to a depth greater than the mean."},
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sgi", type=float, default=-0.60,
                    help="umbral SGI a traducir a metros")
    ap.add_argument("--lang", choices=("es", "en"), default="es")
    ap.add_argument("--out", type=Path, default=None)
    a = ap.parse_args()
    T = TX[a.lang]
    if a.out is None:
        a.out = Path("results/figuras/D2_pozos_historico"
                     + ("" if a.lang == "es" else "_en") + ".png")

    Z = zarr.open_group(str(HIST), mode="r")
    tn = list(Z.attrs["target_names"])
    Y = np.asarray(Z["Y"][0])
    t0 = str(Z.attrs.get("weekly_index_start", "1989-04-02"))[:4]
    n = Y.shape[0]
    t = float(t0) + np.arange(n) / 52.0

    # Referencia de entrenamiento: la que usa hoy el estado de la politica.
    from weap_dps.mlp_surrogate import MLPSurrogate
    surr = MLPSurrogate()
    gwn = list(surr.target_names_gw)

    fig, axes = plt.subplots(1, 3, figsize=(14.6, 4.9))
    print(f"umbral SGI = {a.sgi:+.2f}")
    for k, (pozo, ax) in enumerate(zip(POZOS_OBSERVACION, axes)):
        j = tn.index(pozo)
        d = np.nan_to_num(Y[:, j])
        # Los extremos del registro traen ceros de relleno —52 semanas al inicio
        # y 52 al final— y en Los Condores el 85 % de la serie es exactamente
        # cero. Incluirlos hunde la media y la desviacion, de modo que el umbral
        # traducido a metros quedaria calculado sobre relleno y no sobre el
        # registro. Se excluyen y se informa cuantos eran.
        val = d != 0
        frac_cero = 100.0 * float((~val).mean())
        dv = d[val]
        mu, sd = float(dv.mean()), float(dv.std())
        # SGI = -(d - mu)/sd  ->  d = mu - sgi*sd
        d_hist = mu - a.sgi * sd
        pct_hist = 100.0 * float((dv >= d_hist).mean())   # mas profundo = mas seco

        # Referencia de entrenamiento: la z-score del emulador esta en espacio
        # TRANSFORMADO (log en estas tres columnas), asi que hay que invertir la
        # transformada completa. Tomar y_mean/y_std como metros da un numero que
        # no significa nada: en Q01 daba 2.80 m contra los 16.32 m reales.
        jm = gwn.index(pozo) if pozo in gwn else None
        d_entr = None
        if jm is not None:
            yv = np.zeros((1, len(gwn)), dtype=np.float32)
            yv[0, jm] = -a.sgi
            d_entr = float(surr.denormalize_y(yv, kind="gw")[0, jm])

        ax.plot(t, d, color="#2874a6", lw=.8, alpha=.9)
        ax.axhline(mu, color="#7f8c8d", lw=1.1, ls=":", label=T["med"])
        ax.axhline(d_hist, color="#c0392b", lw=1.6, ls="--", label=T["hist"])
        if d_entr is not None:
            ax.axhline(d_entr, color="#1a6b1a", lw=1.6, ls=(0, (6, 3)),
                       label=T["entr"])
        ax.invert_yaxis()
        ax.set_title((ETQ_ES if a.lang == "es" else ETQ)[k], fontsize=10,
                     weight="bold")
        ax.set_xlabel(T["x"], fontsize=9)
        if k == 0:
            ax.set_ylabel(T["y"], fontsize=9)
        ax.tick_params(labelsize=8)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.22, lw=.6)
        ax.legend(fontsize=7.4, frameon=False, loc="upper left")
        nota = f"{d_hist:.2f} m  (p{pct_hist:.0f} del registro)"
        if frac_cero > 20:
            nota += f"  -  ATENCION: {frac_cero:.0f} % del registro es cero"
        ax.text(.02, .04, nota, transform=ax.transAxes, fontsize=8.4,
                color="#c0392b", weight="bold", va="bottom")
        print(f"  {pozo.split('__')[1]:<28} media {mu:6.2f} m  sd {sd:5.2f}  "
              f"ceros {frac_cero:4.0f} %  |  "
              f"umbral historico {d_hist:6.2f} m (p{pct_hist:4.0f})"
              + (f"  |  umbral entrenamiento {d_entr:6.2f} m"
                 f"  (dif {d_entr - d_hist:+.2f} m)" if d_entr is not None else ""))

    fig.suptitle(T["sup"].format(s=a.sgi), fontsize=12.5, weight="bold")
    fig.text(0.5, 0.012, T["pie"], ha="center", fontsize=8.2, style="italic")
    fig.tight_layout(rect=[0, 0.09, 1, 0.9])
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=170)
    plt.close(fig)
    print(f"\nfigura: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
