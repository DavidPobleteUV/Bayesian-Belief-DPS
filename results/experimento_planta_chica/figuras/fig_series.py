# Series de tiempo de UNA politica de la red en tres climas, en los dos idiomas.
#
#   python fig_series.py <sufijo>
#
# Tres paneles: los dos objetivos que se mueven —deficit de agua potable y
# empleo agricola— y las ACCIONES que los producen. Las dos palancas van en el
# mismo panel porque la pregunta es cual de los dos instrumentos usa la
# politica, y comparadas en ejes distintos esa lectura se pierde.
import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt            # noqa: E402
import numpy as np                         # noqa: E402

RAIZ = Path(r"C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS")
SALIDA = RAIZ / "results" / "experimento_planta_chica" / "figuras"
os.environ.setdefault("DPS_CAP_CONTINUA", "1")
sys.path.insert(0, str(RAIZ))
from weap_dps.config_weap import (ACTION_NAMES_BINARY,   # noqa: E402
                                 ACTION_NAMES_QUANTITY, BASE_YEAR,
                                 JORNADAS_POR_SHORT_TON)

NOM = ACTION_NAMES_BINARY + ACTION_NAMES_QUANTITY
iACU = NOM.index("act_acuerdo")
iQACU, iQCOM = NOM.index("q_acuerdo"), NOM.index("q_desalacion_completa")
SUF = sys.argv[1] if len(sys.argv) > 1 else "vertice"

T = {
 "es": dict(
  clim={"seco": "seco", "intermedio": "intermedio", "húmedo": "húmedo"},
  y0="déficit de agua potable\n[miles de m³/año]",
  y1="empleo agrícola\n[jornadas/año]",
  y2="caudal entregado\n[L/s]",
  x="año hidrológico (abril Y – marzo Y+1, rotulado por Y)", run="run",
  planta="desaladora", acuerdo="Acuerdo",
  prom="línea punteada: el promedio del horizonte, que es lo que entra en J7",
  tit="Una política de la red en tres climas",
  nota_no="el Acuerdo NO se activa en ninguna decisión de ningún clima:\n"
          "esta política es puramente estructural",
  nota_si="banda sombreada: decisiones con el Acuerdo activo",
  pie="DATOS DEL ACUERDO DECRETADO, no de la planta chica",
  jor="jornadas"),
 "en": dict(
  clim={"seco": "dry", "intermedio": "mid", "húmedo": "wet"},
  y0="unmet drinking-water demand\n[thousand m³/year]",
  y1="agricultural employment\n[person-days/year]",
  y2="delivered flow\n[L/s]",
  x="water year (April Y – March Y+1, labelled by Y)", run="run",
  planta="desalination plant", acuerdo="Agreement",
  prom="dotted line: the horizon average, which is what enters J7",
  tit="One network policy under three climates",
  nota_no="the Agreement is NEVER activated, in any decision of any climate:\n"
          "this policy is purely structural",
  nota_si="shaded band: decisions with the Agreement active",
  pie="DECREED-AGREEMENT DATA, not the small-plant experiment",
  jor="person-days"),
}

d = json.load(open(RAIZ / "results/experimento_planta_chica"
                   / f"series_dps_{SUF}.json", encoding="utf-8"))
pol, per = d["politica"], d["periodo"]
ORDEN = ["seco", "intermedio", "húmedo"]
COL = {"seco": "#b03a2e", "intermedio": "#b7950b", "húmedo": "#1f6fb4"}
hay_acu = any(np.array(d["climas"][n]["acciones"], float)[:, iACU].max() > 0
              for n in ORDEN)

for lang, t in T.items():
    fig, axes = plt.subplots(3, 1, figsize=(12.2, 10.2), sharex=True)
    for nom in ORDEN:
        c, col = d["climas"][nom], COL[nom]
        et = f"{t['clim'][nom]}  ·  {t['run']} {c['run']}"

        j2 = np.array(c["j2_anual_m3"], float)
        axes[0].plot(BASE_YEAR + np.arange(len(j2)), j2 / 1e3, "-", color=col,
                     lw=1.7, label=et)

        p = c["prod_anual_short_ton"]
        if p is not None:
            jo = np.array(p, float) * JORNADAS_POR_SHORT_TON
            axes[1].plot(BASE_YEAR + np.arange(len(jo)), jo, "-", color=col,
                         lw=1.7, label=et)
            axes[1].axhline(jo.mean(), color=col, lw=.8, ls=":", alpha=.75)

        H = np.array(c["acciones"], float)
        tq = BASE_YEAR + np.arange(len(H)) * per / 52.0
        # Continua la desaladora, a trazos el Acuerdo: el mismo eje en L/s deja
        # ver de una vez cual de los dos aporta el caudal.
        axes[2].step(tq, H[:, iQCOM] * 1000, where="post", color=col, lw=1.9,
                     label=f"{et} — {t['planta']}")
        if H[:, iQACU].max() > 0:
            # Sin banda sombreada: con tres climas las bandas se superponen y
            # el panel se vuelve ilegible. El trazo a 25 L/s ya dice cuando el
            # Acuerdo esta activo, y de paso deja ver la desproporcion frente
            # a la planta.
            axes[2].step(tq, H[:, iQACU] * 1000, where="post", color=col,
                         lw=1.5, ls="--", alpha=.95,
                         label=f"{et} — {t['acuerdo']}")

    axes[0].set_ylabel(t["y0"])
    axes[1].set_ylabel(t["y1"])
    axes[2].set_ylabel(t["y2"])
    axes[2].set_xlabel(t["x"])
    if not hay_acu:
        axes[2].annotate(t["nota_no"], xy=(.015, .07),
                         xycoords="axes fraction", fontsize=9.5, color="#444",
                         bbox=dict(boxstyle="round,pad=0.45", fc="#f6f6f6",
                                   ec="#bbb"))
    for i, ax in enumerate(axes):
        ax.grid(alpha=.25, lw=.6)
        ax.set_axisbelow(True)
        if i < 2:
            ax.legend(fontsize=8.5, loc="upper left", framealpha=.93, ncol=3)
        else:
            # Fuera del area de datos: con seis entradas cualquier esquina tapa
            # o la planta o el Acuerdo.
            ax.legend(fontsize=8.5, ncol=3, framealpha=.95,
                      loc="upper center", bbox_to_anchor=(.5, -.17))
    fig.suptitle(
        f"{t['tit']}  ·  {pol['archivo'].replace('.dat', '')} "
        f"#{pol['indice']}  (J2 {pol['J2_Mm3']:.3f} Mm³, "
        f"J4 {pol['J4_MUSD']:.1f} MUSD, J7 {pol['J7']:.0f} {t['jor']})\n"
        f"{t['prom']}  ·  {t['pie']}", fontsize=11.5)
    fig.tight_layout(rect=(0, .045, 1, .945))
    SALIDA.mkdir(parents=True, exist_ok=True)
    sfx = "" if lang == "es" else "_en"
    out = SALIDA / f"fig8_series_red_{SUF}_DATOS_VIEJOS{sfx}.png"
    fig.savefig(out, dpi=160)
    plt.close(fig)
    print(f"guardado {out.name}")

print()
for nom in ORDEN:
    c = d["climas"][nom]
    H = np.array(c["acciones"], float)
    q, qa = H[:, iQCOM] * 1000, H[:, iQACU] * 1000
    j2 = np.array(c["j2_anual_m3"], float)
    saltos = np.flatnonzero(np.diff(q) > 1e-9)
    print(f"{nom} (run {c['run']}): planta de {q[q > 0].min():.1f} a "
          f"{q.max():.1f} L/s, {len(saltos)} ampliaciones | "
          f"Acuerdo {int((qa > 0).sum())}/{len(qa)} decisiones a "
          f"{qa.max():.1f} L/s | déficit {j2.sum() / 1e6:.4f} Mm³, "
          f"{(j2 > 0).sum()}/{len(j2)} años")
