# -*- coding: utf-8 -*-
"""Gatillos por escenario climatico, y su efecto sobre deficit y costo.

QUE PREGUNTA RESPONDE. Las figuras 1 y 2 muestran objetivos ROBUSTOS, o sea ya
colapsados sobre los 12 mundos con `media + 1.0 x semidesviacion`. Eso esconde
justamente lo que hace falta para entender por que la regla falla donde falla:
en que mundo se activa cada accion, cuantas veces, y con que resultado. Aca se
abre ese colapso.

POR QUE HAY QUE RE-EVALUAR. El `.npz` del barrido guarda `por_escenario` con los
8 objetivos en cada mundo, pero los contadores de activacion (`disparos`,
`anio_primero`) van AGREGADOS sobre los 12. El numero de gatillos por escenario
no esta en ningun archivo, asi que hay que volver a correr la celda ganadora y
registrar el contador mundo por mundo. Son ~30 s por configuracion.

COMO SE INSTRUMENTA. No se toca `ReglaDecreto`: se envuelve su `__call__` y se
mide el INCREMENTO de `self.disparos` en cada decision, atribuyendolo al
`self.i_scen` que la propia regla lleva. El envoltorio se quita al terminar. Un
subclase no serviria porque `decreto_sequia.evaluar` instancia la clase por
nombre.

ORIENTACION. J3 y J7 se maximizan y en `_ultimo_M` van NEGADOS; aca solo se usan
J2 y J4, que se minimizan y van tal cual.

Uso:  python weap_dps/figura_gatillos_clima.py
      python weap_dps/figura_gatillos_clima.py --caso bsat_fija --capacidad 0.10
"""
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# `sys.path[0]` es la carpeta del script —o sea `weap_dps/`— asi que el paquete
# que la contiene no es importable por su nombre. Los lanzadores del proyecto
# corren los modulos desde la raiz y no lo notan.
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

# ─── ENTORNO ───────────────────────────────────────────────────────────────
# IDENTICO al de `lanzar_capacidad_chica.ps1` y al de la familia 3. Va ANTES de
# importar `config_weap`, que lee estas variables al importarse: ponerlas
# despues no tiene ningun efecto y la figura saldria de otro experimento.
_ENV = {
    "DPS_CIERRE": "1", "DPS_SOW_SOLO_CLIMA": "1", "DPS_ROBUSTEZ": "semidesv",
    "DPS_BSAT": "1", "DPS_TORCH_THREADS": "1", "DPS_CAP_CONTINUA": "1",
    "DPS_CAPEX_FORMA": "afin", "DPS_ESTADO_SEPARADO": "0",
    "DPS_CLIMATE_SET": "gcm_seq", "DPS_SOW_POP_SET": "0.005",
    "DPS_ACUERDO_TARIFA": "1000", "DPS_ACUERDO_TRANSACCION": "200",
    "DPS_ACUERDO_CAP_LPS": "25", "DPS_ACUERDO_K": "0",
    "DPS_BSAT_REF": str(RAIZ / "data_weap/reference/bsat_ratio_w208.json"),
    "DPS_SGI_W_REF": str(RAIZ / "data_weap/reference/sgi_quantiles_w208.json"),
}
os.environ.update(_ENV)
for _v in ("DPS_CAPEX_LEGADO", "DPS_SOW_AREA"):
    os.environ.pop(_v, None)

import matplotlib                                              # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                # noqa: E402
import numpy as np                                             # noqa: E402

RES = RAIZ / "results" / "experimento_decreto"
OUT = RAIZ / "results" / "acuerdo_decretado" / "figuras"
OUT.mkdir(parents=True, exist_ok=True)
USD, TECHO = 980.0, 0.10

# Los 12 mundos en el ORDEN de DPS_CLIMATE_RUNS_GCM_SEQ, que es el orden de la
# segunda dimension de `por_escenario`. La media anual es la del registro
# completo 2014-2060 sobre las 6 subcuencas; la historica 1989-2020 es 223.2.
MUNDOS = [(0, 130.5), (45, 158.4), (63, 184.5), (9, 184.8), (27, 201.0),
          (18, 202.0), (36, 216.3), (54, 234.1),
          (526, None), (693, None), (779, None), (882, None)]
SEQ = {526: "sev 0.72 desde 2025", 693: "sev 0.85 desde 2040",
       779: "sev 0.83 desde 2040", 882: "sev 0.70 desde 2035"}

# (clave, archivo, indice del lever estructural, modo, rejilla del observable)
CASOS = {
    "spi48_fija": dict(npz="obra_spi48_fija", obs_obra="spi_48",
                       modo="historica"),
    "spi48_movil": dict(npz="obra_spi48_movil", obs_obra="spi_48",
                        modo="movil"),
    "bsat_fija": dict(npz="obra_bsat_fija", obs_obra="bsat", modo="historica"),
    "bsat_movil": dict(npz="obra_bsat_movil", obs_obra="bsat", modo="movil"),
}


def ruta_npz(base, cap):
    """El barrido del que hay que leer. `cap_*` trae 0.10 a 0.30 y `capmin_*`
    trae 0.01 a 0.10; el 0.10 esta en los dos como control de regresion."""
    if cap >= 0.10:
        return RES / f"cap_{base}.npz"
    r = RES / "respaldo_cap001" / f"capmin_{base}.npz"
    return r if r.exists() else RES / f"capmin_{base}.npz"


def celda_ganadora(ruta, cap):
    """Umbrales de la celda mas barata que cumple el techo, con D = 26.

    Mismo criterio que las figuras 1 y 2. Si ninguna celda cumple el techo se
    toma la mas barata igual y se avisa: para la planta de 0.01 el conjunto
    factible puede quedar vacio en algunas configuraciones.
    """
    z = np.load(ruta, allow_pickle=True)
    ix = {str(c): i for i, c in enumerate(z["columnas"])}
    M = np.asarray(z["tabla"], float)
    sel = M[:, ix["D_semanas"]] == 26
    sel &= np.isclose(M[:, ix["cap_desal_m3s"]], cap)
    f = np.where(sel)[0]
    ok = f[M[f, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12]
    if not len(ok):
        print("  OJO: ninguna celda cumple el techo; se toma la mas barata")
        ok = f
    i = int(ok[np.argmin(M[ok, ix["J4_supply_cost"]])])
    return ({"act_acuerdo": float(M[i, ix["u_act_acuerdo"]]),
             "act_desalacion_completa":
                 float(M[i, ix["u_act_desalacion_completa"]])},
            np.asarray(z["por_escenario"], float)[i])


def medir(umbrales, cap, obs_obra, modo):
    """Re-evalua la celda registrando los gatillos de CADA escenario.

    Devuelve, por mundo: gatillos del Acuerdo, gatillos de la planta y el anio
    en que la planta se construyo (NaN si no se construyo nunca en ese mundo).
    """
    from weap_dps import decreto_sequia as ds

    # `indices_extra` son VENTANAS de SPI para las que hay que ajustar gamma.
    # `bsat` no es una de ellas: sale del estado del emulador —cociente de
    # espesor saturado— y su referencia viene de DPS_BSAT_REF, no de la gamma.
    # Pasarlo aqui aborta con "Indice desconocido: bsat".
    extra = (obs_obra,) if obs_obra in ds.VENTANAS else ()
    ctx = ds.construir(indice="spi_12", lam=1.0, indices_extra=extra)
    # `obs` va como {lever: (observable, modo)} y NO como la cadena
    # 'spi_12:historica' del CLI: el parseo a tupla ocurre en el bloque de
    # argparse, que aca no se ejecuta porque se entra por `evaluar`.
    obs = {"act_acuerdo": ("spi_12", modo),
           "act_desalacion_completa": (obs_obra, modo)}

    reg = {}                       # i_scen -> {lever: gatillos}
    construida = {}                # i_scen -> anio de construccion
    orig = ds.ReglaDecreto.__call__

    def espia(self, state, k):
        antes = dict(self.disparos)
        out = orig(self, state, k)
        s = self.i_scen
        d = reg.setdefault(s, {})
        for lev, v in self.disparos.items():
            d[lev] = d.get(lev, 0) + (v - antes[lev])
        if "act_desalacion_completa" in self._built:
            construida.setdefault(s, self._built["act_desalacion_completa"])
        return out

    ds.ReglaDecreto.__call__ = espia
    try:
        J, diag, M_esc = ds.evaluar(
            ctx, umbrales, 26, modo, obs=obs,
            q_over={"q_desalacion_completa": cap})
    finally:
        ds.ReglaDecreto.__call__ = orig       # siempre, aunque evaluar falle

    n = len(ctx["series"])
    g_acu = np.array([reg.get(i, {}).get("act_acuerdo", 0) for i in range(n)])
    g_des = np.array([reg.get(i, {}).get("act_desalacion_completa", 0)
                      for i in range(n)])
    anio = np.array([construida.get(i, np.nan) for i in range(n)], float)
    return g_acu, g_des, anio, M_esc


def figura(g_acu, g_des, anio, PE, caso, cap):
    """Tres paneles: clima -> gatillos -> deficit y costo."""
    J2 = PE[:, 1] * 1e-6                       # Mm3, se minimiza
    J4 = PE[:, 3] / USD / 1e6                  # MUSD, se minimiza
    mm = np.array([m if m is not None else np.nan for _, m in MUNDOS])
    gcm = ~np.isnan(mm)
    obra = ~np.isnan(anio)                     # mundos donde la planta se armo

    fig, axes = plt.subplots(1, 3, figsize=(18.2, 6.2))

    def pinta(ax, x, y, etiq_x, etiq_y, titulo):
        # Relleno = la planta se construyo en ese mundo; hueco = no. Es la
        # variable que explica casi todo lo demas, de modo que va codificada en
        # el marcador y no en un panel aparte.
        for m, c, lab in ((gcm & obra, "#1b4965", "GCM, con planta"),
                          (gcm & ~obra, "#1b4965", "GCM, sin planta"),
                          (~gcm & obra, "#c1121f", "sequia sintetica, con planta"),
                          (~gcm & ~obra, "#c1121f", "sequia sintetica, sin planta")):
            if not m.any():
                continue
            lleno = "con planta" in lab
            ax.scatter(x[m], y[m], s=95, zorder=4, label=lab,
                       color=c if lleno else "none", edgecolors=c,
                       linewidths=1.6, marker="o" if "GCM" in lab else "s")
        for i, (r, _) in enumerate(MUNDOS):
            if np.isnan(x[i]) or np.isnan(y[i]):
                continue
            ax.annotate(str(r), (x[i], y[i]), fontsize=7.5, zorder=5,
                        xytext=(6, 4), textcoords="offset points",
                        color="#20232a")
        ax.set_xlabel(etiq_x)
        ax.set_ylabel(etiq_y)
        ax.set_title(titulo, fontsize=10)
        ax.grid(alpha=0.25, lw=0.6)

    # ── Panel 1: cuanto llueve contra cuantas veces se activa el Acuerdo ───
    # Solo los 8 GCM: las sinteticas no tienen una media anual comparable,
    # porque su rasgo es la PERSISTENCIA y no el nivel.
    ax = axes[0]
    pinta(ax, mm, g_acu.astype(float),
          "precipitacion media 2014-2060  [mm/anio]",
          "gatillos del Acuerdo  [decisiones de 26 semanas]",
          "Clima contra activacion\nsolo los 8 GCM tienen media comparable")
    ax.axvline(223.2, color="#e09f3e", lw=1.6, zorder=2)
    ax.annotate("media historica 1989-2020  223.2", xy=(223.2, 0.02),
                xycoords=("data", "axes fraction"), rotation=90, fontsize=7.5,
                color="#b07d1e", ha="right", va="bottom")
    # El techo del eje: TODAS las decisiones del horizonte. Sin esta linea el
    # panel se lee como una relacion fuerte entre clima y activacion, cuando lo
    # que muestra es que los 12 mundos estan pegados al maximo —el Acuerdo esta
    # practicamente siempre encendido— y el rango entero son 6 decisiones.
    n_dec = 66
    ax.axhline(n_dec, color="#8e44ad", lw=1.3, ls="-.", zorder=1)
    ax.annotate(f"siempre activo: las {n_dec} decisiones del horizonte",
                xy=(0.985, n_dec), xycoords=("axes fraction", "data"),
                fontsize=7.5, color="#8e44ad", ha="right", va="bottom")
    ax.set_ylim(top=n_dec + 1.4)

    # ── Panel 2: gatillos contra deficit ──────────────────────────────────
    ax = axes[1]
    pinta(ax, g_acu.astype(float), J2,
          "gatillos del Acuerdo  [decisiones de 26 semanas]",
          "J2  deficit de agua potable  [Mm3]",
          "Activacion contra deficit\nel techo robusto es 0.10 Mm3")
    ax.axhline(TECHO, color="#8e44ad", lw=1.3, ls="-.", zorder=1)
    ax.annotate("techo de servicio  0.10", xy=(0.985, TECHO),
                xycoords=("axes fraction", "data"), fontsize=7.5,
                color="#8e44ad", ha="right", va="bottom")

    # ── Panel 3: gatillos contra costo ────────────────────────────────────
    ax = axes[2]
    pinta(ax, g_acu.astype(float), J4,
          "gatillos del Acuerdo  [decisiones de 26 semanas]",
          "J4  costo de suministro  [MUSD]",
          "Activacion contra costo\nel costo lo domina la planta, no el Acuerdo")

    # La misma referencia en los dos paneles de gatillos, ahora como vertical.
    for ax_ in (axes[1], axes[2]):
        ax_.axvline(66, color="#8e44ad", lw=1.3, ls="-.", zorder=1)
        ax_.set_xlim(right=66.7)

    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, fontsize=9, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.005))
    fig.suptitle(
        f"Los 12 mundos por separado — {caso}, planta {cap:g} m3/s, "
        "celda mas barata que cumple el techo\n"
        "cada punto es UN escenario; el numero es su run en el catalogo. "
        "Relleno = la planta llego a construirse en ese mundo", fontsize=10.5)
    fig.tight_layout(rect=(0, 0.095, 1, 0.9))
    f = OUT / (f"fig3_gatillos_clima_{caso}"
               + ("" if abs(cap - 0.10) < 1e-12 else f"_cap{cap:g}") + ".png")
    fig.savefig(f, dpi=160)
    plt.close(fig)
    return f


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--caso", default="spi48_fija", choices=sorted(CASOS))
    ap.add_argument("--capacidad", type=float, default=0.10)
    a = ap.parse_args()

    cfg = CASOS[a.caso]
    rz = ruta_npz(cfg["npz"], a.capacidad)
    if not rz.exists():
        raise SystemExit(f"falta {rz}")
    um, PE = celda_ganadora(rz, a.capacidad)
    print(f"{a.caso}  cap {a.capacidad:g}  umbrales {um}")
    g_acu, g_des, anio, M_esc = medir(um, a.capacidad, cfg["obs_obra"],
                                      cfg["modo"])
    # Control: la re-evaluacion tiene que reproducir el `por_escenario` del
    # barrido. Si no, el entorno de este script no es el de la corrida y
    # cualquier lectura de la figura seria sobre otro experimento.
    dif = np.abs(M_esc[:, 1] - PE[:, 1]).max() / max(abs(PE[:, 1]).max(), 1.0)
    print(f"control contra el barrido: diferencia relativa maxima {dif:.2e}")
    if dif > 1e-6:
        print("  OJO: la re-evaluacion NO reproduce el barrido. Revisar entorno.")
    for i, (r, mm) in enumerate(MUNDOS):
        print(f"  run {r:>3}  {mm if mm else SEQ[r]:>18}  "
              f"acuerdo {g_acu[i]:>3}  planta {g_des[i]:>3}  "
              f"construida {anio[i] if not np.isnan(anio[i]) else '  -'}  "
              f"J2 {PE[i, 1]*1e-6:.4f}  J4 {PE[i, 3]/USD/1e6:.2f}")
    print("escrito:", figura(g_acu, g_des, anio, PE, a.caso, a.capacidad))
