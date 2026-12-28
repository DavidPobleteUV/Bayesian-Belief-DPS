# -*- coding: utf-8 -*-
"""Las dos figuras del experimento del decreto: barrido de umbral y frentes 2D.

LOS SIETE CASOS. La politica nula mas seis configuraciones, que son el cruce de
tres conjuntos de accion por dos tipos de ventana:

    sin adaptacion                      familia 0
    Acuerdo solo            fija/movil  familia 1, D = 26
    + desaladora 0.10, SPI  fija/movil  familia 3, cap 0.10, gatillo spi_48
    + desaladora 0.10, pozos fija/movil familia 3, cap 0.10, gatillo bsat

POR QUE cap = 0.10 Y NO EL BARRIDO COMPLETO. En las seis configuraciones de la
familia 3 el eje de capacidad es monotono y la mas chica gana siempre, de modo que
fijarla en 0.10 no descarta ningun optimo y deja el umbral del Acuerdo como unico
eje del grafico. Mezclar las cinco capacidades en la misma curva haria que cada
punto viniera de una planta distinta y el eje X dejaria de significar una cosa.

ORIENTACION. J3 y J7 se maximizan, asi que en `tabla` van NEGADOS. Se des-niegan
solo para graficar; olvidarlo invierte dos de los cuatro paneles.

Uso:  python weap_dps/figuras_casos_decreto.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
RES = RAIZ / "results" / "experimento_decreto"
OUT = RAIZ / "results" / "acuerdo_decretado" / "figuras"
OUT.mkdir(parents=True, exist_ok=True)

# Color de la cruz de «sin adaptacion» (escenario de referencia).
ROJO_NULA = "#d62728"

# Tipografia de figura de poster/charla: estas van a AGU y se leen a dos metros.
# Se fija aqui y no por llamada para que los tres generadores de este archivo
# queden consistentes entre si.
import matplotlib as _mpl                                    # noqa: E402
_mpl.rcParams.update({
    "axes.labelsize": 15, "axes.titlesize": 15,
    "xtick.labelsize": 13, "ytick.labelsize": 13,
    "legend.fontsize": 12, "figure.titlesize": 16,
})
USD, TECHO, U_DECRETO = 980.0, 0.10, -1.04

# ─── IDIOMA ────────────────────────────────────────────────────────────────
# Las figuras del paper van en ingles y las del cuaderno de trabajo en espaniol.
# En vez de duplicar el generador se traduce SOLO el texto visible: los nombres
# de columna, las claves de los diccionarios y los nombres de archivo siguen en
# espaniol, de modo que una figura traducida y su original son el mismo dato.
IDIOMA = "es"
_EN = {
    "mejor": "better",
    "Los tres objetivos contra el umbral, referencia fija":
        "The three objectives against the threshold, fixed reference",
    "Acuerdo solo, fija": "Agreement only, fixed reference",
    "Acuerdo solo, movil": "Agreement only, moving reference",
    "+ Desal {c}, SPI, fija": "+ Desal {c}, SPI, fixed",
    "+ Desal {c}, SPI, movil": "+ Desal {c}, SPI, moving",
    "+ Desal {c}, pozos, fija": "+ Desal {c}, wells, fixed",
    "+ Desal {c}, pozos, movil": "+ Desal {c}, wells, moving",
    "DPS, fija": "DPS, fixed reference",
    "DPS, movil": "DPS, moving reference",
    "deficit de agua potable  [Mm3]":
        "unmet drinking-water demand  [Mm³]",
    "costo de suministro  [MUSD]": "water-supply cost  [MUSD]",
    "produccion agricola  [MUSD]": "agricultural output  [MUSD]",
    "trabajo agricola  [jornadas/anio]":
        "agricultural labour  [person-days/year]",
    "sin adaptacion": "no adaptation",
    "norma actual (-1.04, D=26)": "drought policy (-1.04, D=26)",
    "norma actual": "drought policy",
    "referencia fija": "fixed reference",
    "referencia movil": "moving reference",
    "norma actual, referencia movil": "drought policy, moving reference",
    "umbral del Acuerdo sobre el SPI12  (se activa por debajo)":
        "Agreement threshold on SPI12  (activates below)",
    "umbral del decreto  -1.04": "drought policy  -1.04",
    "   (menos es mejor)": "   (lower is better)",
    "   (MAS es mejor)": "   (HIGHER is better)",
    "techo de servicio  {v}": "service ceiling  {v}",
    "techo {v}": "ceiling {v}",
    "Deficit contra costo\nel optimo esta abajo a la izquierda":
        "Unmet demand vs cost\noptimum is bottom-left",
    "Costo contra trabajo agricola, entre las factibles\n"
    "el optimo esta arriba a la izquierda":
        "Cost vs agricultural labour, feasible policies only\n"
        "optimum is top-left",
    "Produccion contra empleo agricola, entre las factibles\n"
    "el optimo esta arriba a la derecha":
        "Output vs employment, feasible policies only\n"
        "optimum is top-right",
    "y = x: produccion y empleo caerian a la par":
        "y = x: output and employment would fall together",
}


def T(s):
    """El texto visible en el idioma activo. Sin traduccion, devuelve el
    original: una clave nueva sale en espaniol en vez de romper la figura."""
    return _EN.get(s, s) if IDIOMA == "en" else s

# ─── LA CAPACIDAD QUE SE GRAFICA ───────────────────────────────────────────
# Las rejillas de la familia 3 viven en DOS barridos que no se pueden mezclar en
# un archivo: `cap_obra_*` trae 0.10 a 0.30 y `capmin_obra_*` trae 0.01 a 0.10.
# El 0.10 esta en los dos a proposito, como control de regresion. CAP elige la
# capacidad y de ahi sale el barrido del que hay que leer.
CAP = 0.10


def archivo(base, es_obra):
    """La RUTA del `.npz` que corresponde a `base` para la capacidad CAP.

    Para las capacidades chicas se prefiere `respaldo_cap001/` cuando existe. No
    es una preferencia arbitraria: el barrido de 0.01 a 0.10 se esta reescribiendo
    en este momento sobre los mismos nombres, de modo que leer de `RES` podria
    tomar un archivo a medio escribir o, peor, uno que cambia entre la figura
    absoluta y la relativa y las deja inconsistentes. El respaldo es inmutable y
    contiene el 0.01 ya verificado.
    """
    if not es_obra:
        return RES / f"{base}.npz"        # la familia 1 no tiene desaladora
    if CAP >= 0.10:
        return RES / f"cap_{base}.npz"
    resp = RES / "respaldo_cap001" / f"capmin_{base}.npz"
    return resp if resp.exists() else RES / f"capmin_{base}.npz"


# (etiqueta, base, es_obra, color, trazo). El color distingue el CONJUNTO DE
# ACCIONES y el trazo la VENTANA, de modo que las dos variables experimentales se
# leen por separado en vez de mezclarse en seis colores sin estructura.
CASOS_DEF = [
    ("Acuerdo solo, fija",   "superficie_spi12_historica", False, "#1b4965", "-"),
    ("Acuerdo solo, movil",  "superficie_spi12_movil",     False, "#1b4965", "--"),
    ("+ Desal {c}, SPI, fija",    "obra_spi48_fija",  True, "#c1121f", "-"),
    ("+ Desal {c}, SPI, movil",   "obra_spi48_movil", True, "#c1121f", "--"),
    ("+ Desal {c}, pozos, fija",  "obra_bsat_fija",   True, "#2a9d8f", "-"),
    ("+ Desal {c}, pozos, movil", "obra_bsat_movil",  True, "#2a9d8f", "--"),
]


def casos():
    """Los casos disponibles para CAP, en el formato (etiqueta, archivo, color,
    trazo). Omite —avisando— los que todavia no tienen `.npz`: el barrido de
    capacidades chicas corrio primero solo las dos configuraciones de referencia
    fija, de modo que a 0.02 faltan las moviles y la figura sale con cuatro
    curvas en vez de seis. Es preferible a inventar la curva o a no graficar."""
    out = []
    for etiq, base, es_obra, col, ls in CASOS_DEF:
        a = archivo(base, es_obra)
        if not a.exists():
            print(f"  OJO: falta {a.name}, se omite '{etiq.format(c=CAP)}'")
            continue
        # Con SOLO_ACUERDO el conjunto de acciones es uno solo, de modo que el
        # color queda libre y pasa a codificar la VENTANA. Asi las dos curvas se
        # distinguen por color y por trazo a la vez, y no solo por trazo.
        if SOLO_ACUERDO:
            col = COL_MOVIL if ls == "--" else COL_FIJA
        out.append((T(etiq).format(c=f"{CAP:g}"), a, col, ls))
    return out


CASOS = []                                # se llena en `main` segun CAP
OBJ = [("J2_unmet_ap", "deficit de agua potable  [Mm3]", 1e-6, False),
       ("J4_supply_cost", "costo de suministro  [MUSD]", 1 / (USD * 1e6), False),
       ("J3_agri_value", "produccion agricola  [MUSD]", 1 / (USD * 1e6), True),
       ("J7_agri_labor", "trabajo agricola  [jornadas/anio]", 1.0, True)]

# Politica nula, robusta con lam = 1.0 y la orientacion de cada objetivo.
NULA = {"J2_unmet_ap": 2.1808, "J4_supply_cost": 65.15,
        "J3_agri_value": 55.36, "J7_agri_labor": 5865.0}

# ─── LAS DOS VERSIONES DE CADA FIGURA ──────────────────────────────────────
# En version RELATIVA cada objetivo se divide por su valor sin adaptacion y se
# expresa en por ciento, de modo que la politica nula queda en 100 en los cuatro
# paneles. Sirve para lo que la version absoluta no deja ver: comparar entre si
# objetivos que estan en unidades distintas —Mm3, MUSD y jornadas— y leer de
# inmediato cuanto se mueve cada uno. A cambio pierde la magnitud, que es lo que
# permite juzgar si una diferencia importa, asi que las dos versiones se generan
# y se leen juntas. El 100% NO es un optimo: es el punto de partida, y en J3 y J7
# bajar es empeorar mientras que en J2 y J4 bajar es mejorar.
REL = False


def rel_esc(clave, esc):
    """La escala de `clave`, en por ciento del caso sin adaptacion si REL."""
    return esc / NULA[clave] * 100.0 if REL else esc


def rel_val(clave, v):
    """Un valor ya en unidades de grafico, pasado a por ciento si REL."""
    return v / NULA[clave] * 100.0 if REL else v


def rel_etiq(clave, etiq):
    """La etiqueta del eje. En relativo va solo `[%]`: el titulo ya dice en por
    ciento DE QUE, y la version larga desbordaba el panel y se superponia con el
    de abajo."""
    etiq = T(etiq)
    if not REL:
        return etiq
    return etiq.split("  [")[0] + "  [%]"


# Subconjunto, titulo y formato de salida se fijan desde la linea de ordenes.
SOLO_ACUERDO = False
SIN_TITULO = False
POR_VARIABLE = False
# El techo de servicio se dibuja salvo que se pida lo contrario. Con
# SOLO_ACUERDO se omite siempre: en la familia 1 NINGUNA celda lo cumple —el
# Acuerdo solo nunca baja de 0.195 Mm3— de modo que la linea no separa nada y
# solo agrega una referencia que ninguna curva alcanza.
SIN_TECHO = False
# La cruz roja y la horizontal punteada del caso SIN ADAPTACION, en fig1c.
# Se pueden apagar (pedido del 07-12): en la lamina del poster la cruz cae
# fuera de la region de datos —el eje X se estira 0.34 solo para alojarla— y
# las dos punteadas se leen como marcas de eje y no como un escenario. El
# anexo de por ciento de `marcas_con_pct` sigue dando la misma referencia.
SIN_NULA = False


def con_techo():
    return not (SIN_TECHO or SOLO_ACUERDO)

# Colores de la VENTANA, solo con SOLO_ACUERDO (ver `casos`).
COL_FIJA, COL_MOVIL = "#1b4965", "#e07a1f"


def sufijo():
    """El sufijo del nombre de archivo: la capacidad si no es la de referencia,
    `_rel` en version porcentual, y el subconjunto y el idioma cuando no son los
    de siempre. El 0.10 no lleva sufijo de capacidad para no renombrar las
    figuras que ya estan citadas en el leame."""
    s = "" if abs(CAP - 0.10) < 1e-12 else f"_cap{CAP:g}"
    s += "_acuerdo" if SOLO_ACUERDO else ""
    s += "_rel" if REL else ""
    return s + ("_en" if IDIOMA == "en" else "")


def cargar(ruta):
    z = np.load(ruta, allow_pickle=True)
    cols = [str(c) for c in z["columnas"]]
    return np.asarray(z["tabla"], float), {c: i for i, c in enumerate(cols)}


def valor(M, ix, filas, clave, esc, maxim):
    """La columna `clave` de esas filas, en unidades de grafico y des-negada."""
    v = M[filas, ix[clave]] * esc
    return -v if maxim else v


def curva_umbral(nombre):
    """Por cada umbral del Acuerdo, la celda de menor J4 que cumple el techo.

    Es una curva de MEJOR RESPUESTA: fija el umbral del Acuerdo —que es lo que el
    decreto legisla— y deja que el resto de la politica se acomode. Donde ningun
    valor del otro eje alcanza el techo, el punto queda sin graficar en vez de
    rellenarse con la celda menos mala, que seria una comparacion falsa.
    """
    M, ix = cargar(nombre)
    k = "u_act_acuerdo" if "u_act_acuerdo" in ix else "umbral"
    sel = np.ones(len(M), bool)
    if "D_semanas" in ix:                    # la familia 1 barre D; se fija en 26
        sel &= M[:, ix["D_semanas"]] == 26
    if "cap_desal_m3s" in ix:                # la familia 3 barre capacidad
        sel &= np.isclose(M[:, ix["cap_desal_m3s"]], CAP)
    us, xs, filas = sorted(set(M[sel, ix[k]])), [], []
    for u in us:
        sub = np.where(sel & (M[:, ix[k]] == u))[0]
        ok = sub[M[sub, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12]
        pool = ok if len(ok) else sub        # familia 1: nunca cumple el techo
        xs.append(u)
        filas.append(int(pool[np.argmin(M[pool, ix["J4_supply_cost"]])]))
    return np.array(xs), M, ix, np.array(filas), bool(len(ok))


def panel_umbral(ax, clave, etiq, esc, maxim, xmin, con_label):
    """Un objetivo contra el umbral del Acuerdo.

    `con_label` decide si este panel aporta las entradas de la leyenda. En la
    rejilla 2x2 la leyenda es unica y la pone solo el primer objetivo; con una
    figura por variable cada una necesita la suya, de modo que va en todas.
    """
    # Las curvas de SPI y de pozos se SUPERPONEN casi exactamente —ese es uno
    # de los resultados— asi que la de SPI va gruesa y translucida por debajo y
    # la de pozos fina por encima. Con el mismo grosor la de arriba tapa a la de
    # abajo y el grafico aparenta tener cuatro curvas.
    trazado = []
    for nom, arch, col, ls in CASOS:
        x, M, ix, filas, _ = curva_umbral(arch)
        ancho, alfa, z = (4.2, 0.55, 3) if "SPI" in nom else (1.9, 1.0, 4)
        y = valor(M, ix, filas, clave, rel_esc(clave, esc), maxim)
        trazado.append(np.asarray(y, float))
        ax.plot(x, y, ls, color=col, lw=ancho, alpha=alfa,
                marker="o" if len(x) < 20 else None,
                ms=3.4, label=nom if con_label else None, zorder=z)
    # La estrella: lo que entrega la norma actual en ese objetivo. Va sobre la
    # curva del caso, en la vertical del -1.04, para que se lea de un golpe
    # cuanto separa a la norma vigente de lo mejor de su propia configuracion
    # —que es el extremo derecho de la misma curva.
    for nom, arch, col, ls in CASOS:
        M, ix = cargar(arch)
        i = fila_decreto(M, ix, seleccion(M, ix))
        if i is None:
            continue
        ax.scatter([U_DECRETO],
                   valor(M, ix, [i], clave, rel_esc(clave, esc), maxim),
                   marker="*", s=240, color=col, edgecolors="#20232a",
                   linewidths=0.8, zorder=7,
                   label=T("norma actual (-1.04, D=26)")
                         if (con_label and nom == CASOS[0][0]) else None)
    base = rel_val(clave, NULA[clave])
    ax.axhline(base, color="#6c757d", lw=1.2, ls=":", zorder=1)
    ax.scatter([xmin - 0.30], [base], marker="X", s=130,
               color=ROJO_NULA, zorder=6, clip_on=False,
               label=T("sin adaptacion") if con_label else None)
    ax.axvline(U_DECRETO, color="#e09f3e", lw=1.6, zorder=2)
    # Anclada ABAJO y no arriba: con el subconjunto de la familia 1 las curvas
    # pasan por la mitad del panel y la etiqueta caia sobre las estrellas.
    ax.annotate(T("umbral del decreto  -1.04"), xy=(U_DECRETO, 0.02),
                xycoords=("data", "axes fraction"), rotation=90,
                fontsize=11, color="#b07d1e", ha="right", va="bottom")
    ax.set_xlim(xmin - 0.55, 1.72)
    if clave == "J2_unmet_ap":
        tech = rel_val(clave, TECHO)
        if con_techo():
            ax.axhline(tech, color="#8e44ad", lw=1.3, ls="-.", zorder=1)
            ax.annotate(T("techo de servicio  {v}").format(
                            v=f"{tech:.1f}%" if REL else "0.10"),
                        xy=(0.985, tech),
                        xycoords=("axes fraction", "data"), fontsize=11,
                        color="#8e44ad", ha="right", va="bottom")
        if REL:
            # En por ciento el eje va LINEAL, de 0 a 100: la escala logaritmica
            # obligaba a leer potencias de diez para un eje que ya esta
            # normalizado, que es justo lo que el porcentaje viene a evitar. El
            # limite inferior baja de cero para que las politicas con obra
            # —que valen 0% exacto— se vean enteras y no cortadas por el borde.
            ax.set_ylim(-6.0, 106.0)
        else:
            # En unidades fisicas el eje depende de QUE casos se grafican. Con
            # desaladora J2 va de 0 exacto a 2.18 Mm3 —cuatro ordenes de
            # magnitud— y en lineal esas curvas quedarian pegadas al eje:
            # `symlog` es la unica escala que admite el cero exacto, que aqui no
            # es un redondeo sino el resultado. Con el Acuerdo solo el minimo es
            # 0.195 Mm3 y nunca hay un cero, de modo que lineal basta y evita
            # las potencias de diez.
            lo = min(float(np.nanmin(v)) for v in trazado) if trazado else 0.0
            if lo > 1e-9:
                pad = 0.06 * (NULA[clave] - lo)
                ax.set_ylim(max(0.0, lo - pad), NULA[clave] + pad)
            else:
                ax.set_yscale("symlog", linthresh=tech)
                ax.set_ylim(0, 3.0)
    ax.set_xlabel(T("umbral del Acuerdo sobre el SPI12  (se activa por debajo)"))
    ax.set_ylabel(rel_etiq(clave, etiq))
    ax.grid(alpha=0.25, lw=0.6)


def fig_tres_fija():
    """Deficit, trabajo y valor agricola contra el umbral, SOLO referencia fija.

    POR QUE ESTA FIGURA. Las figuras por variable llevan las dos referencias y
    sirven para comparar fija contra movil. Esta hace lo contrario: fija la
    referencia y pone los tres objetivos uno sobre otro, para que se vea de un
    golpe que los tres bajan a la vez y que eso NO es ausencia de conflicto.
    J2 se minimiza —bajar es mejor— y J3 y J7 se maximizan —bajar es peor—, de
    modo que tres curvas paralelas son exactamente el trade-off: cada Mm3 de
    deficit que el Acuerdo evita se paga en jornadas y en valor del predio.
    Por eso cada panel lleva en su eje la direccion deseable.

    Comparten el eje X porque el umbral es el mismo parametro de control; las
    unidades no se pueden compartir —Mm3, MUSD y jornadas— asi que cada panel
    conserva la suya en vez de normalizar, que es lo que haria la version
    relativa.
    """
    xmin = _xmin()
    tres = [o for o in OBJ if o[0] in
            ("J2_unmet_ap", "J7_agri_labor", "J3_agri_value")]
    tres.sort(key=lambda o: ("J2_unmet_ap", "J7_agri_labor",
                             "J3_agri_value").index(o[0]))
    # Solo la fija: se filtra CASOS a los de trazo continuo.
    global CASOS
    guardado = CASOS
    CASOS = [c for c in CASOS if c[3] == "-"]
    if not CASOS:
        CASOS = guardado
        raise SystemExit("no hay ningun caso de referencia fija en CASOS")
    flecha = {"J2_unmet_ap": "↓", "J7_agri_labor": "↑",
              "J3_agri_value": "↑"}
    # Etiquetas CORTAS y en dos lineas. Las de `OBJ` son las de las figuras de
    # una variable, donde el panel ocupa el alto entero; apiladas de a tres se
    # desbordan unas sobre otras.
    corta = {
        "J2_unmet_ap": ("déficit de agua potable\n[Mm³]",
                        "unmet demand\n[Mm³]"),
        "J7_agri_labor": ("trabajo agrícola\n[jornadas/año]",
                          "agricultural labour\n[person-days/year]"),
        "J3_agri_value": ("producción agrícola\n[MUSD]",
                          "agricultural output\n[MUSD]"),
    }
    try:
        fig, axes = plt.subplots(3, 1, figsize=(10.6, 10.4), sharex=True)
        for (clave, etiq, esc, maxim), ax in zip(tres, axes):
            panel_umbral(ax, clave, etiq, esc, maxim, xmin,
                         con_label=(clave == tres[0][0]))
            ax.set_xlabel("")
            ax.set_ylabel(corta[clave][1 if IDIOMA == "en" else 0],
                          fontsize=14)
            # La direccion deseable, DENTRO del panel: es lo unico que
            # distingue «esta curva baja y eso es bueno» de lo contrario.
            ax.annotate(f"{flecha[clave]} {T('mejor')}", xy=(0.982, 0.52),
                        xycoords="axes fraction", rotation=90, va="center",
                        ha="right", fontsize=13, color="#4a4a4a")
        axes[-1].set_xlabel(
            T("umbral del Acuerdo sobre el SPI12  (se activa por debajo)"))
        h, l = axes[0].get_legend_handles_labels()
        axes[0].legend_.remove() if axes[0].legend_ else None
        fig.legend(h, l, loc="lower center", ncol=2, frameon=False,
                   bbox_to_anchor=(0.5, 0.004))
        if not SIN_TITULO:
            fig.suptitle(T("Los tres objetivos contra el umbral, referencia "
                           "fija"), fontsize=15)
        fig.tight_layout(rect=(0, 0.065, 1, 0.995 if SIN_TITULO else 0.95))
        f = OUT / f"fig1b_tres_objetivos_fija{sufijo()}.png"
        fig.savefig(f, dpi=160)
        plt.close(fig)
        print(f"escrito: {f}")
        return f
    finally:
        CASOS = guardado


def _xmin():
    """El umbral mas bajo de la rejilla: donde va la cruz del caso sin
    adaptacion. No hacer nada es exactamente la regla que nunca dispara, asi que
    la cruz esta SOBRE la curva y no al lado. Verificado celda a celda en su
    momento (diferencia relativa maxima 4.16e-06 contra `caso_cero.py`)."""
    return min(curva_umbral(a)[0].min() for _, a, _, _ in CASOS)


def fig_umbral():
    """La rejilla 2x2, o una figura por objetivo si POR_VARIABLE."""
    xmin = _xmin()
    if POR_VARIABLE:
        escritos = []
        for clave, etiq, esc, maxim in OBJ:
            fig, ax = plt.subplots(figsize=(7.4, 5.0))
            panel_umbral(ax, clave, etiq, esc, maxim, xmin, con_label=True)
            # Abajo a la izquierda y no en `best`: al agrandar la tipografia
            # `best` la empujo arriba a la derecha, donde tapa la linea de
            # referencia del caso sin adaptacion y el arranque de las curvas.
            # Esa esquina esta vacia en los cuatro objetivos porque todos
            # decrecen con el umbral.
            ax.legend(loc="lower left", frameon=False)
            if not SIN_TITULO:
                ax.set_title(rel_etiq(clave, etiq).split("  [")[0]
                             + T("  contra el umbral del Acuerdo"),
                             fontsize=15)
            fig.tight_layout()
            f = OUT / f"fig1_{clave}_vs_umbral{sufijo()}.png"
            fig.savefig(f, dpi=160)
            plt.close(fig)
            escritos.append(f)
        return escritos

    fig, axes = plt.subplots(2, 2, figsize=(12.5, 9.4))
    for (clave, etiq, esc, maxim), ax in zip(OBJ, axes.ravel()):
        panel_umbral(ax, clave, etiq, esc, maxim, xmin,
                     con_label=(clave == OBJ[0][0]))
    # Leyenda UNICA al pie y fuera de los ejes: dentro tapaba datos en el panel
    # de J2, que es justo donde las curvas con obra valen cero y hay que poder
    # verlas pegadas al eje.
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4,
               frameon=False, bbox_to_anchor=(0.5, 0.004))
    # Sin titulo la figura gana el espacio superior: es lo que se quiere cuando
    # va dentro de un articulo, donde el pie de figura dice todo esto.
    arriba = 0.945
    if not SIN_TITULO:
        fig.suptitle("Los cuatro objetivos contra el umbral del Acuerdo"
                     + (",  en % del caso sin adaptacion\n" if REL else "\n")
                     + "trazo continuo = referencia fija;  cortado = referencia "
                     "movil.  Cada punto es la celda mas barata que cumple el "
                     "techo con ese umbral", fontsize=15)
    else:
        arriba = 0.995
    fig.tight_layout(rect=(0, 0.085, 1, arriba))
    f = OUT / f"fig1_objetivos_vs_umbral{sufijo()}.png"
    fig.savefig(f, dpi=160); plt.close(fig)
    return f


def fila_decreto(M, ix, sel):
    """La celda que corresponde a la NORMA ACTUAL dentro de `sel`.

    O sea la mas barata, entre las que cumplen el techo, con el umbral del
    Acuerdo clavado en el -1.04 del decreto y D = 26 semanas. Es el mismo
    criterio que para el resto de la figura; lo unico que cambia es que el
    umbral no se optimiza sino que lo fija la norma. Si con ese umbral ninguna
    celda cumple el techo —que es lo que pasa con el Acuerdo solo, y tambien con
    la planta de 0.01— se toma la mas barata igual, y por eso la estrella puede
    caer por encima de la linea del techo. Devuelve None si no hay celdas.
    """
    sub = np.where(sel & (np.abs(M[:, ix[clave_umbral(ix)]] - U_DECRETO) < 1e-9))[0]
    if not len(sub):
        return None
    ok = sub[M[sub, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12]
    pool = ok if len(ok) else sub
    return int(pool[np.argmin(M[pool, ix["J4_supply_cost"]])])


def clave_umbral(ix):
    return "u_act_acuerdo" if "u_act_acuerdo" in ix else "umbral"


def seleccion(M, ix):
    """Las filas que esta figura usa de ese archivo: D = 26 y capacidad CAP."""
    sel = np.ones(len(M), bool)
    if "D_semanas" in ix:
        sel &= M[:, ix["D_semanas"]] == 26
    if "cap_desal_m3s" in ix:
        sel &= np.isclose(M[:, ix["cap_desal_m3s"]], CAP)
    return sel


# ─── EL DPS EN EL PLANO DE PARETO ──────────────────────────────────────────
# El DPS solo entra en la figura 2. En la figura 1 no tiene donde ir: ese eje es
# el umbral del Acuerdo y el DPS no tiene umbral —su decision es una funcion
# continua de la red—, de modo que no hay valor que ponerle en X.
#
# SALVEDAD AL COMPARARLO: el DPS elige su propia capacidad de planta dentro de
# [0.10, 0.30] m3/s, asi que NO esta fijado a la capacidad CAP del resto de la
# figura. Su frente es el mismo en la version de 0.10 y en la de 0.01, y cuando
# CAP != 0.10 la comparacion deja de ser a igual tamanio de obra: ahi el DPS
# entra como referencia de "lo mejor alcanzable sin restriccion de forma", no
# como una fila mas de la tabla.
DPS_DIR = RAIZ / "runs_weap" / "dps_decretado"
DPS_CASOS = [("DPS, fija", "acu_completa_seed*.dat", "#6a4c93", "-"),
             ("DPS, movil", "acu_completa_movil_seed*.dat", "#6a4c93", "--")]


def dps_casos():
    """Los casos del DPS, traducidos. Vacio con SOLO_ACUERDO: esa figura compara
    el Acuerdo contra si mismo a distintos umbrales, y el DPS no es una variante
    del Acuerdo sino otra familia de politicas."""
    if SOLO_ACUERDO:
        return []
    return [(T(n), p, c, l) for n, p, c, l in DPS_CASOS]


def nube_dps(patron, cy, cx="J2_unmet_ap", esc_x=1e-6, esc_y=1.0):
    """Las politicas de todas las semillas de una rama, en convencion de
    minimizacion. Se indexa POR NOMBRE sobre `objective_names`: `result` trae
    solo los cinco objetivos optimizados y en otro orden, de modo que indexar
    por posicion mezclaria objetivos distintos."""
    import pickle
    pts = []
    for f in sorted(DPS_DIR.glob(patron)):
        d = pickle.load(open(f, "rb"))
        nm = list(d["objective_names"])
        ix, iy = nm.index(cx), nm.index(cy)
        for o in np.asarray(d["all_objectives"], float):
            pts.append([o[ix] * rel_esc(cx, esc_x), o[iy] * rel_esc(cy, esc_y)])
    return np.array(pts) if pts else None


def frente(xy):
    """Frente minimizando las dos columnas, ordenado por x."""
    xy = xy[np.lexsort((xy[:, 1], xy[:, 0]))]
    out, mejor = [], np.inf
    for p in xy:
        if p[1] < mejor - 1e-12:
            out.append(p); mejor = p[1]
    return np.array(out)


def nube(nombre, cx, cy, solo_factibles):
    """Todas las celdas de un caso como (x, y) EN CONVENCION DE MINIMIZACION.

    Devuelve la y tal como esta guardada, o sea negada cuando el objetivo se
    maximiza, porque `frente` minimiza las dos columnas. Des-negarla aqui y otra
    vez al graficar fue un error real: el panel de J7 salio con el eje en -4800.
    La regla es una sola: se des-niega UNA vez, en el `plot`.
    """
    M, ix = cargar(nombre)
    sel = np.ones(len(M), bool)
    if "D_semanas" in ix:
        sel &= M[:, ix["D_semanas"]] == 26
    if "cap_desal_m3s" in ix:
        sel &= np.isclose(M[:, ix["cap_desal_m3s"]], CAP)
    if solo_factibles:
        sel &= M[:, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12
    f = np.where(sel)[0]
    if not len(f):
        return None
    return np.column_stack([M[f, ix[cx[0]]] * cx[1], M[f, ix[cy[0]]] * cy[1]])


def dps_factible(pat):
    """Mascara de las politicas de `pat` que cumplen el techo de servicio.

    Se calcula aparte porque las nubes de los paneles 2 y 3 ya no traen J2 y sin
    este filtro el DPS competiria con las ~85 politicas que no dan el servicio,
    y su frente apareceria mucho mas barato —y con mas empleo— de lo que es.
    El orden de las filas es determinista (glob ordenado, luego `all_objectives`
    tal cual), de modo que la mascara vale para cualquier par de objetivos.
    """
    J2 = nube_dps(pat, "J2_unmet_ap", cx="J4_supply_cost",
                  esc_x=1 / (USD * 1e6), esc_y=1e-6)
    if J2 is None:
        return None
    # En version relativa la columna viene en % de la nula: se vuelve a Mm3
    # para compararla con el techo, que esta en unidades fisicas.
    v = J2[:, 1] * (NULA["J2_unmet_ap"] / 100.0 if REL else 1.0)
    return v <= TECHO + 1e-12


def panel_factibles(ax, cx, cy, xmax, ymax):
    """Un panel de dos objetivos, SOLO entre las celdas que cumplen el techo.

    `cx` y `cy` son (clave, escala). `xmax`/`ymax` dicen si ese objetivo se
    MAXIMIZA, o sea si viene negado en la tabla y hay que des-negarlo al
    graficar. El frente se calcula siempre sobre los valores guardados, que
    estan en convencion de minimizacion: se des-niega una sola vez, en el plot.

    Restringir al conjunto factible es lo que hace legible el compromiso: sin
    eso el frente lo ocupan politicas baratas que no dan servicio.
    """
    sx, sy = (-1.0 if xmax else 1.0), (-1.0 if ymax else 1.0)
    ex, ey = rel_esc(cx[0], cx[1]), rel_esc(cy[0], cy[1])
    for nom, arch, col, ls in CASOS:
        P = nube(arch, (cx[0], ex), (cy[0], ey), True)
        if P is None or not len(P):
            continue
        ancho, z = (3.6, 3) if "SPI" in nom else (1.9, 4)
        ax.scatter(sx * P[:, 0], sy * P[:, 1], s=9, color=col, alpha=0.18,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(sx * F[:, 0], sy * F[:, 1], ls, color=col, lw=ancho,
                alpha=0.6 if "SPI" in nom else 1.0, label=nom, zorder=z)
        # La estrella solo si la celda de la norma CUMPLE el techo: este panel
        # grafica unicamente factibles, y meterla igual la pondria a competir
        # con politicas que si dan el servicio.
        M, ix = cargar(arch)
        i = fila_decreto(M, ix, seleccion(M, ix))
        if i is not None and M[i, ix["J2_unmet_ap"]] * 1e-6 <= TECHO + 1e-12:
            ax.scatter([sx * M[i, ix[cx[0]]] * ex], [sy * M[i, ix[cy[0]]] * ey],
                       marker="*", s=260, color=col, edgecolors="#20232a",
                       linewidths=0.8, zorder=7)
    # La cruz va en todos los paneles aunque quede lejos de la nube: esa
    # distancia ES el resultado —ninguna politica factible se le acerca— y sin
    # ella el panel no dice contra que se esta midiendo la mejora.
    ax.scatter([rel_val(cx[0], NULA[cx[0]])], [rel_val(cy[0], NULA[cy[0]])],
               marker="X", s=130, color=ROJO_NULA, zorder=5,
               label=T("sin adaptacion"))
    for nom, pat, col, ls in dps_casos():
        P = nube_dps(pat, cy[0], cx=cx[0], esc_x=cx[1], esc_y=cy[1])
        ok = dps_factible(pat)
        if P is None or ok is None or not ok.any():
            continue
        P = P[ok]
        ax.scatter(sx * P[:, 0], sy * P[:, 1], s=10, color=col, alpha=0.22,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(sx * F[:, 0], sy * F[:, 1], ls, color=col, lw=2.1,
                label=nom, zorder=5)
    ax.grid(alpha=0.25, lw=0.6)


# Escala global de texto, para laminas. 1.0 es el tamanio de paper; con 1.6 la
# misma figura se lee proyectada. Se aplica SOLO a los tamanios explicitos de
# fig1c, que son los que de otro modo quedan fijos por mas que se cambie el
# rcParams.
ESC_TXT = 1.0


def fz(x):
    return x * ESC_TXT


def leyenda_aparte(manejos, etiquetas, nombre, ncol=3, ancho=12.2,
                   fontsize=13):
    """Escribe la leyenda como una figura independiente.

    Una leyenda dentro del panel compite con los datos por el espacio, y en una
    diapositiva se termina achicando la figura entera para que quepa. Separarla
    deja el panel limpio y permite ponerla donde convenga en la lamina —o
    suprimirla, si el pie ya dice lo mismo.
    """
    alto = 0.42 + 0.36 * np.ceil(len(etiquetas) / ncol)
    f = plt.figure(figsize=(ancho, alto))
    f.legend(manejos, etiquetas, loc="center", ncol=ncol, frameon=False,
             fontsize=fontsize)
    r = OUT / nombre
    f.savefig(r, dpi=160, bbox_inches="tight", facecolor="white")
    plt.close(f)
    print(f"escrito: {r}")
    return r


def marcas_con_pct(a, base):
    """Agrega, bajo la marca MAS ALTA y la MAS BAJA de `a`, el por ciento que
    ese valor representa del caso sin adaptacion.

    Los tres ejes estan en unidades distintas —Mm3, jornadas, MUSD— y anclados
    cada uno a su propia escala, de modo que la figura NO deja comparar cuanto
    se mueve cada variable: una curva que baja mucho en pantalla puede estar
    moviendose un 2%. Los dos porcentajes de los extremos devuelven esa
    magnitud sin agregar una cuarta escala ni una segunda version de la figura.

    Solo en los extremos a proposito: ponerlo en todas las marcas duplica el
    largo de cada rotulo y la columna de numeros se vuelve ilegible.
    """
    lo, hi = sorted(a.get_ylim())
    tk = [float(t) for t in a.get_yticks() if lo - 1e-9 <= t <= hi + 1e-9]
    if len(tk) < 2:
        return
    a.set_yticks(tk)
    ext = (min(tk), max(tk))
    a.set_yticklabels([f"{t:g}\n({t / base * 100:.0f}%)" if t in ext
                       else f"{t:g}" for t in tk])


def fig_tres_un_eje(con_movil=False):
    """Los mismos tres objetivos de `fig_tres_fija`, pero en UN solo panel con
    tres ejes Y.

    Con `con_movil` se dibujan SEIS curvas: la referencia fija en trazo continuo
    y la movil en punteado, dos por eje y del mismo color. El color sigue
    codificando la VARIABLE —que es lo que la liga a su eje— y el trazo pasa a
    codificar la VENTANA. Es mas denso, pero es la unica forma de ver si el
    reajuste de la normal mueve el intercambio o solo lo desplaza.

    Tres ejes en un panel imponen una advertencia que la version apilada no
    necesita: la ALTURA RELATIVA de las curvas no significa nada, porque cada
    una esta escalada a su propio rango. Lo unico comparable es la FORMA —donde
    sube, donde baja, donde se quiebra— y es justamente lo que esta figura
    muestra mejor que tres paneles separados, porque las tres pendientes quedan
    sobre la misma horizontal.

    Solo referencia fija: con seis curvas en tres ejes el panel deja de leerse.
    """
    global CASOS
    guardado = CASOS
    fijos = [c for c in CASOS if c[3] == "-"]
    moviles = [c for c in CASOS if c[3] == "--"]
    CASOS = fijos
    try:
        if not CASOS:
            raise SystemExit("no hay ningun caso de referencia fija en CASOS")
        nom0, arch0, _, _ = CASOS[0]
        arch1 = moviles[0][1] if moviles else None
        if con_movil and arch1 is None:
            raise SystemExit("no hay ningun caso de referencia movil en CASOS")
        en = IDIOMA == "en"
        # Con tres ejes el color deja de codificar la VENTANA —hay una sola— y
        # pasa a codificar la VARIABLE: es el unico vinculo entre cada curva y
        # el eje que le corresponde, de modo que la etiqueta y las marcas del
        # eje van del mismo color que su curva.
        VARS = [
            ("J2_unmet_ap", 1e-6, False, "#1b4965",
             ("Déficit de agua potable  [Mm³/año]",
              "Unmet drinking-water demand  [Mm³/year]")),
            ("J7_agri_labor", 1.0, True, "#2a9d8f",
             ("Trabajo agrícola  [jornadas/año]",
              "Agricultural labour  [person-days/year]")),
            ("J3_agri_value", 1 / (USD * 1e6), True, "#bc6c25",
             ("Valor agrícola  [MUSD/año]",
              "Agricultural value  [MUSD/year]")),
        ]
        # El lienzo crece con la letra: con tres ejes Y los dos de la derecha
        # necesitan mas ancho fisico, no solo mas puntos de fuente, o los
        # rotulos se montan uno sobre otro.
        fig, ax = plt.subplots(figsize=(12.2 + 5.2 * (ESC_TXT - 1),
                                        7.0 + 2.0 * (ESC_TXT - 1)))
        ejes = [ax, ax.twinx(), ax.twinx()]
        # El tercer eje se separa hacia afuera; sin esto queda encima del
        # segundo y los dos juegos de marcas se entreveran.
        ejes[2].spines["right"].set_position(("outward", 68 * ESC_TXT))
        # ORDEN DE DIBUJO DE LOS TRES EJES, explicito. `twinx` crea los dos
        # gemelos con zorder 0, de modo que se dibujaban en orden de creacion:
        # el tercero DESPUES del segundo. Como la vertical del umbral vive en
        # el tercero, terminaba pasando por encima de las estrellas del
        # segundo —las de J7—, que es justo lo que no se queria. Fijando
        # 1/2/3 el eje de la linea queda al FONDO y los otros dos se dibujan
        # encima, con lo que ninguna estrella queda tapada. Las estrellas de
        # J3, que viven en ese mismo eje del fondo, quedan igual delante de la
        # linea por su propio zorder interno.
        ejes[2].set_zorder(1)
        ejes[1].set_zorder(2)
        ax.set_zorder(3)
        for a_ in ejes:
            a_.patch.set_visible(False)
        xmin = _xmin()
        # ANCLAJE DE DOS PUNTOS. Cada eje tiene dos grados de libertad —el
        # minimo y el maximo— y aqui se gastan los dos a proposito:
        #
        #   F_NULA   el caso sin adaptacion de las tres variables cae en la
        #            MISMA altura, de modo que una sola cruz las representa a
        #            las tres sin mentir;
        #   F_ESTR   la estrella del decreto de cada variable cae en una altura
        #            ELEGIDA, separada de las otras dos.
        #
        # Sin lo segundo, J2 y J7 quedaban en 0.653 y 0.661 de la altura: las
        # dos estrellas se tapaban. Separarlas corriendolas en X era peor, pues
        # las sacaba de la vertical del umbral que es donde deben leerse.
        # El precio es que la altura relativa ya NO mide fraccion del camino
        # andado —la escala de cada eje se estira distinto—, asi que las curvas
        # se comparan por su FORMA, no por cual va mas arriba.
        F_NULA = 0.95
        F_ESTR = [0.64, 0.72, 0.80]
        manejos, etiquetas, nulas = [], [], []
        for a, (clave, esc, maxim, col, etq), fe in zip(ejes, VARS, F_ESTR):
            x, M, ix, filas, _ = curva_umbral(arch0)
            y = np.asarray(valor(M, ix, filas, clave, rel_esc(clave, esc),
                                 maxim), float)
            ln, = a.plot(x, y, "-", color=col, lw=2.3, zorder=4)
            manejos.append(ln)
            etiquetas.append(etq[1 if en else 0])
            if con_movil:
                # La movil se dibuja AQUI, antes de fijar los limites, pero el
                # anclaje de abajo se calcula solo con la fija: si cada version
                # moviera su propia escala las dos curvas de un mismo eje
                # dejarian de ser comparables, que es justo lo que se quiere
                # mirar.
                xm, Mm, ixm, fm, _ = curva_umbral(arch1)
                ym = np.asarray(valor(Mm, ixm, fm, clave, rel_esc(clave, esc),
                                      maxim), float)
                a.plot(xm, ym, "--", color=col, lw=2.0, alpha=.85, zorder=3)
                im = fila_decreto(Mm, ixm, seleccion(Mm, ixm))
                if im is not None:
                    em = float(valor(Mm, ixm, [im], clave,
                                     rel_esc(clave, esc), maxim)[0])
                    # Estrella HUECA para la movil: mismo simbolo, misma
                    # posicion en X, relleno distinto. Rellenarlas las dos
                    # igual las hacia indistinguibles cuando casi coinciden.
                    a.scatter([U_DECRETO], [em], marker="*", s=290,
                              facecolors="white", edgecolors=col,
                              linewidths=1.6, zorder=29)
            nula = rel_val(clave, NULA[clave])
            i = fila_decreto(M, ix, seleccion(M, ix))
            estr = (float(valor(M, ix, [i], clave, rel_esc(clave, esc),
                                maxim)[0]) if i is not None else None)
            if estr is not None:
                a.scatter([U_DECRETO], [estr], marker="*", s=290, color=col,
                          edgecolors="#20232a", linewidths=0.9, zorder=30)
                # Dos puntos conocidos, dos alturas pedidas: el alto del eje
                # queda determinado y con el los dos limites.
                alto = (nula - estr) / (F_NULA - fe)
                lo = nula - F_NULA * alto
                # La curva tiene que caber: si el minimo quedara por debajo del
                # piso, el eje recortaria datos y la figura mentiria mucho mas
                # de lo que separar dos estrellas vale.
                vmin = float(np.min(y))
                if vmin < lo:
                    print(f"  OJO: {clave} no cabe con F_ESTR={fe:.2f}; "
                          f"se baja el piso y la estrella se corre")
                    lo = vmin - 0.04 * alto
                a.set_ylim(lo, lo + alto)
            else:
                R = nula - float(np.min(y))
                a.set_ylim(np.min(y) - 0.10 * R, nula + 0.06 * R)
            # ORIENTACION POR BONDAD. Los tres ejes quedan con «lo bueno
            # arriba»: J7 y J3 ya lo estaban —mas jornadas y mas valor son
            # mejores— y J2 no, porque es un deficit. Voltear el eje de J2 lo
            # alinea con los otros dos, al precio de que las curvas dejan de
            # ser paralelas: J2 sube y las otras dos bajan, que es exactamente
            # el conflicto que la figura quiere mostrar.
            if not maxim:
                a.invert_yaxis()
            nulas.append((a, nula))
            # En modo relativo las unidades no son Mm3 ni MUSD sino por ciento
            # del caso sin adaptacion: la etiqueta tiene que decirlo.
            rotulo = rel_etiq(clave, etq[1 if en else 0])
            etiquetas[-1] = rotulo
            a.set_ylabel(rotulo, color=col, fontsize=fz(13))
            # En modo RELATIVO el eje YA esta en por ciento del caso sin
            # adaptacion, de modo que el anexo diria dos veces lo mismo.
            if not REL:
                marcas_con_pct(a, rel_val(clave, NULA[clave]))
            a.tick_params(axis="y", colors=col, labelsize=fz(12))
            a.spines["right"].set_color(col)
            if a is ax:
                a.spines["left"].set_color(col)
        # DOS cruces, no tres ni una. Con los ejes orientados por bondad el
        # caso sin adaptacion ya no cae a una sola altura: es el PEOR valor de
        # J2 —abajo— y a la vez el MEJOR de J7 y J3 —arriba—. Son dos alturas
        # distintas porque significan cosas distintas, y dibujarlas a la misma
        # altura, como antes, solo se podia mientras J2 estaba al reves.
        # J7 y J3 siguen coincidiendo por construccion (mismo F_NULA), asi que
        # una sola marca arriba las representa a las dos.
        if not SIN_NULA:
            for a, nula in (nulas[0], nulas[1]):
                a.axhline(nula, color="#6c757d", lw=1.1, ls=":", zorder=1)
                a.scatter([xmin - 0.34], [nula], marker="X", s=140,
                          color=ROJO_NULA, zorder=30, clip_on=False)
        # La vertical del decreto va en el eje de ATRAS: dibujada en `ax`, que
        # esta al frente, cruzaba por encima de las estrellas de J7 y J3.
        ejes[2].axvline(U_DECRETO, color="#e09f3e", lw=1.6, zorder=0)
        # EL ROTULO, FUERA DEL AREA DE DATOS. Iba rotado 90 grados y anclado al
        # pie del eje, y con seis curvas el texto subia hasta chocar con la
        # estrella de J2, que cae justo en -1.04 por construccion —ahi es donde
        # se leen todas las estrellas—. Cualquier posicion DENTRO del panel
        # tiene el mismo problema: la vertical pasa por los cinco marcadores.
        #
        # Horizontal y sobre el marco se lee de corrido, no puede chocar con
        # nada, y sigue senalando su linea porque va centrado en su x. Las
        # estrellas no se mueven: el pedido era justamente que siguieran sobre
        # las curvas.
        ax.annotate(T("umbral del decreto  -1.04"),
                    xy=(U_DECRETO, 1.012), xycoords=("data", "axes fraction"),
                    ha="center", va="bottom", fontsize=fz(11),
                    color="#b07d1e")
        # EJE X FIJO, -3 a 2 (pedido del 07-12). Antes se ajustaba al barrido
        # —de -2.5 a 1.72— y eso ataba los limites a que celdas tiene la
        # rejilla: dos versiones de la figura con rejillas distintas no se
        # podian superponer. Con el rango escrito a mano el eje es el mismo
        # siempre y, de paso, -3 y 2 son numeros redondos que el lector lee de
        # un vistazo. El barrido ocupa el centro y las curvas no llegan a los
        # bordes: eso ES el dato —fuera de ese rango el umbral no se barrio—.
        ax.set_xlim(-3.0, 2.0)
        # ax ya quedo adelante por `set_zorder(3)` mas arriba; la linea
        # siguiente seria redundante y ademas volveria a dejar a ejes[1]
        # detras de ejes[2].
        ax.set_xlabel(T("umbral del Acuerdo sobre el SPI12  "
                        "(se activa por debajo)"), fontsize=fz(14))
        ax.tick_params(axis="x", labelsize=fz(12))
        ax.grid(alpha=0.22, lw=0.6)
        extra = [plt.Line2D([], [], ls="", marker="*", ms=15, color="#555",
                            mec="#20232a")]
        et_extra = [T("norma actual")]
        if not SIN_NULA:
            extra.append(plt.Line2D([], [], ls="", marker="X", ms=11,
                                    color=ROJO_NULA))
            et_extra.append(T("sin adaptacion"))
        if con_movil:
            # El trazo se explica con dos entradas NEUTRAS, en gris: lo que
            # distingue continuo de punteado es la ventana, no la variable, y
            # repetirlo en los tres colores serian seis entradas diciendo lo
            # mismo.
            extra = [plt.Line2D([], [], ls="-", lw=2.3, color="#555"),
                     plt.Line2D([], [], ls="--", lw=2.0, color="#555")] + extra
            et_extra = [T("referencia fija"), T("referencia movil")] + et_extra
            extra.append(plt.Line2D([], [], ls="", marker="*", ms=15,
                                    markerfacecolor="white", color="#555"))
            et_extra.append(T("norma actual, referencia movil"))
        marca = "_6lineas" if con_movil else ""
        leyenda_aparte(manejos + extra, etiquetas + et_extra,
                       f"fig1c_leyenda{marca}{sufijo()}.png", ncol=3,
                       fontsize=fz(13))
        if not SIN_TITULO:
            fig.suptitle(T("Los tres objetivos contra el umbral, referencia "
                           "fija"), fontsize=fz(15))
        # El tope baja de 0.995 a 0.955: el rotulo del umbral vive ahora ENCIMA
        # del marco y sin esa franja queda cortado por el borde de la figura
        # (este `savefig` no usa bbox_inches="tight").
        fig.tight_layout(rect=(0, 0.0, 1, 0.955 if SIN_TITULO else 0.95))
        f = OUT / f"fig1c_tres_un_eje_fija{marca}{sufijo()}.png"
        fig.savefig(f, dpi=160)
        plt.close(fig)
        print(f"escrito: {f}")
        return f
    finally:
        CASOS = guardado


def fig_frente_j2_j7():
    """El intercambio central: deficit de agua potable contra trabajo agricola.

    Es el unico par donde el conflicto es DIRECTO: el Acuerdo traslada agua del
    riego al consumo humano, de modo que cada m3 que deja de faltar en la red
    sale de una hectarea que no se riega. Los otros dos pares del frente
    (deficit-costo, costo-trabajo) mezclan ese traslado con la sustitucion de
    camiones, que es un efecto de precio y no de agua.

    NO se filtra por el techo de servicio: J2 es el eje X, y recortarlo dejaria
    fuera justamente el tramo que muestra cuanto cuesta llegar al techo.
    """
    ejes = (("J2_unmet_ap", 1e-6, False), ("J7_agri_labor", 1.0, True))
    (cxk, cxe, _), (cyk, cye, _) = ejes
    ex, ey = rel_esc(cxk, cxe), rel_esc(cyk, cye)
    sy = -1.0                                    # J7 se maximiza: viene negada
    etq = {
        "x": ("déficit de agua potable  [Mm³]   (menos es mejor)",
              "unmet drinking-water demand  [Mm³]   (less is better)"),
        "y": ("trabajo agrícola  [jornadas/año]   (MÁS es mejor)",
              "agricultural labour  [person-days/year]   (MORE is better)"),
    }
    en = IDIOMA == "en"
    fig, ax = plt.subplots(figsize=(9.4, 7.2))
    for nom, arch, col, ls in CASOS:
        P = nube(arch, (cxk, ex), (cyk, ey), False)
        if P is None or not len(P):
            continue
        ancho, z = (3.6, 3) if "SPI" in nom else (1.9, 4)
        ax.scatter(P[:, 0], sy * P[:, 1], s=11, color=col, alpha=0.20,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(F[:, 0], sy * F[:, 1], ls, color=col, lw=ancho,
                alpha=0.6 if "SPI" in nom else 1.0, label=nom, zorder=z)
        M, ix = cargar(arch)
        i = fila_decreto(M, ix, seleccion(M, ix))
        if i is not None:
            ax.scatter([M[i, ix[cxk]] * ex], [sy * M[i, ix[cyk]] * ey],
                       marker="*", s=300, color=col, edgecolors="#20232a",
                       linewidths=0.9, zorder=7,
                       label=T("norma actual (-1.04, D=26)")
                             if nom == CASOS[0][0] else None)
    for nom, pat, col, ls in dps_casos():
        P = nube_dps(pat, cyk, cx=cxk, esc_x=cxe, esc_y=cye)
        if P is None:
            continue
        ax.scatter(P[:, 0], sy * P[:, 1], s=10, color=col, alpha=0.22,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(F[:, 0], sy * F[:, 1], ls, color=col, lw=2.1, label=nom,
                zorder=5)
    # La cruz: no adaptar es el extremo del frente, no un punto suelto. Queda
    # arriba a la DERECHA —el maximo de empleo y el maximo de deficit— que es
    # lo que hace visible que el empleo que se conserva se paga en agua.
    ax.scatter([rel_val(cxk, NULA[cxk])], [rel_val(cyk, NULA[cyk])],
               marker="X", s=150, color=ROJO_NULA, zorder=6,
               label=T("sin adaptacion"))
    if con_techo():
        tech = rel_val(cxk, TECHO)
        ax.axvline(tech, color="#8e44ad", lw=1.4, ls="-.", zorder=1)
        ax.annotate(T("techo {v}").format(
                        v=f"{tech:.1f}%" if REL else "0.10 Mm3"),
                    xy=(tech, 0.985), xycoords=("data", "axes fraction"),
                    rotation=90, fontsize=10, color="#8e44ad", ha="right",
                    va="top")
    ax.set_xlabel(etq["x"][1 if en else 0], fontsize=14)
    ax.set_ylabel(etq["y"][1 if en else 0], fontsize=14)
    if not SIN_TITULO:
        ax.set_title(T("Deficit contra trabajo agricola\n"
                       "el optimo esta abajo a la izquierda"), fontsize=13)
    ax.grid(alpha=0.25, lw=0.6)
    # Arriba a la izquierda es el unico cuadrante vacio: el frente va de abajo
    # a la izquierda hacia arriba a la derecha.
    ax.legend(loc="upper left", frameon=False, fontsize=12)
    fig.tight_layout()
    f = OUT / f"fig2b_frente_j2_j7{sufijo()}.png"
    fig.savefig(f, dpi=160)
    plt.close(fig)
    print(f"escrito: {f}")
    return f


def fig_pareto():
    fig, axes = plt.subplots(1, 3, figsize=(18.6, 6.5))

    # ─── Panel 1: deficit contra costo. Los dos se minimizan. ──────────────
    ax = axes[0]
    for nom, arch, col, ls in CASOS:
        P = nube(arch, ("J2_unmet_ap", rel_esc("J2_unmet_ap", 1e-6)),
                 ("J4_supply_cost", rel_esc("J4_supply_cost", 1 / (USD * 1e6))),
                 False)
        ancho, z = (3.6, 3) if "SPI" in nom else (1.9, 4)
        ax.scatter(P[:, 0], P[:, 1], s=9, color=col, alpha=0.18,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(F[:, 0], F[:, 1], ls, color=col, lw=ancho,
                alpha=0.6 if "SPI" in nom else 1.0, label=nom, zorder=z)
        M, ix = cargar(arch)
        i = fila_decreto(M, ix, seleccion(M, ix))
        if i is not None:
            ax.scatter([M[i, ix["J2_unmet_ap"]] * rel_esc("J2_unmet_ap", 1e-6)],
                       [M[i, ix["J4_supply_cost"]]
                        * rel_esc("J4_supply_cost", 1 / (USD * 1e6))],
                       marker="*", s=260, color=col, edgecolors="#20232a",
                       linewidths=0.8, zorder=7,
                       label=T("norma actual (-1.04, D=26)")
                             if nom == CASOS[0][0] else None)
    for nom, pat, col, ls in dps_casos():
        P = nube_dps(pat, "J4_supply_cost", esc_y=1 / (USD * 1e6))
        if P is None:
            print(f"  OJO: no hay .dat de '{nom}', se omite")
            continue
        ax.scatter(P[:, 0], P[:, 1], s=10, color=col, alpha=0.22,
                   marker="o" if ls == "-" else "^", zorder=2)
        F = frente(P)
        ax.plot(F[:, 0], F[:, 1], ls, color=col, lw=2.1, label=nom, zorder=5)
    ax.scatter([rel_val("J2_unmet_ap", NULA["J2_unmet_ap"])],
               [rel_val("J4_supply_cost", NULA["J4_supply_cost"])], marker="X",
               s=110, color=ROJO_NULA, zorder=5, label=T("sin adaptacion"))
    tech = rel_val("J2_unmet_ap", TECHO)
    if con_techo():
        ax.axvline(tech, color="#8e44ad", lw=1.4, ls="-.", zorder=1)
        # La etiqueta va ARRIBA: abajo a la izquierda es donde se amontonan los
        # frentes con obra, que es justo lo que no hay que tapar.
        ax.annotate(T("techo {v}").format(
                        v=f"{tech:.1f}%" if REL else "0.10 Mm3"),
                    xy=(tech, 0.98), xycoords=("data", "axes fraction"),
                    rotation=90, fontsize=8, color="#8e44ad", ha="right",
                    va="top")
    # Mismo criterio que en la figura 1: lineal y con margen bajo el cero en
    # version relativa, symlog en unidades fisicas.
    if REL:
        ax.set_xlim(-6.0, 112.0)
    else:
        ax.set_xscale("symlog", linthresh=tech)
        ax.set_xlim(0, 2.6)
    ax.set_xlabel(rel_etiq("J2_unmet_ap",
                           "deficit de agua potable  [Mm3]")
                  + T("   (menos es mejor)"))
    ax.set_ylabel(rel_etiq("J4_supply_cost",
                           "costo de suministro  [MUSD]")
                  + T("   (menos es mejor)"))
    ax.set_title(T("Deficit contra costo\n"
                   "el optimo esta abajo a la izquierda"), fontsize=10)
    ax.grid(alpha=0.25, lw=0.6)

    # ─── Panel 2: costo contra trabajo agricola, SOLO entre las factibles ──
    ax = axes[1]
    panel_factibles(ax, ("J4_supply_cost", 1 / (USD * 1e6)),
                    ("J7_agri_labor", 1.0), xmax=False, ymax=True)
    ax.set_xlabel(rel_etiq("J4_supply_cost",
                           "costo de suministro  [MUSD]")
                  + T("   (menos es mejor)"))
    ax.set_ylabel(rel_etiq("J7_agri_labor",
                           "trabajo agricola  [jornadas/anio]")
                  + T("   (MAS es mejor)"))
    ax.set_title(T("Costo contra trabajo agricola, entre las factibles\n"
                   "el optimo esta arriba a la izquierda"), fontsize=10)

    # ─── Panel 3: valor agricola contra trabajo agricola ───────────────────
    # LOS DOS SE MAXIMIZAN, de modo que este panel no muestra un compromiso
    # entre objetivos sino la RELACION entre produccion y empleo dentro del
    # sector. Si la agricultura se ajustara de forma homogenea los puntos
    # caerian sobre la diagonal; la pregunta que responde el panel es si el
    # ajuste es proporcional o si una de las dos cae mucho mas que la otra.
    ax = axes[2]
    panel_factibles(ax, ("J3_agri_value", 1 / (USD * 1e6)),
                    ("J7_agri_labor", 1.0), xmax=True, ymax=True)
    # La diagonal de ajuste proporcional, solo en version relativa: ahi los dos
    # ejes estan en % de la misma referencia y la recta y = x tiene sentido.
    # En unidades fisicas une MUSD con jornadas y no significa nada.
    #
    # Se dibuja DESPUES de los datos y sobre el rango que ellos ya fijaron, con
    # los limites restaurados al final. Darle un rango propio —70 a 102— obligaba
    # al eje X a abarcar 30 puntos cuando las reglas ocupan menos de 3, y las
    # dejaba apiladas en una franja ilegible del borde derecho.
    if REL:
        xl, yl = ax.get_xlim(), ax.get_ylim()
        d = (min(xl[0], yl[0]), max(xl[1], yl[1]))
        ax.plot(d, d, color="#6c757d", lw=1.1, ls=":", zorder=1)
        # Arriba a la IZQUIERDA: la diagonal sube hacia la derecha y ahi esta
        # tambien la cruz del caso sin adaptacion, que la etiqueta tapaba.
        ax.annotate(T("y = x: produccion y empleo caerian a la par"),
                    xy=(0.025, 0.975), xycoords="axes fraction", fontsize=11,
                    color="#6c757d", ha="left", va="top")
        ax.set_xlim(xl); ax.set_ylim(yl)
    ax.set_xlabel(rel_etiq("J3_agri_value",
                           "produccion agricola  [MUSD]")
                  + T("   (MAS es mejor)"))
    ax.set_ylabel(rel_etiq("J7_agri_labor",
                           "trabajo agricola  [jornadas/anio]")
                  + T("   (MAS es mejor)"))
    ax.set_title(T("Produccion contra empleo agricola, entre las factibles\n"
                   "el optimo esta arriba a la derecha"), fontsize=10)

    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=4, frameon=False,
               bbox_to_anchor=(0.5, 0.004))
    # El titulo va en DOS lineas: en version relativa el texto de una sola linea
    # excede el ancho de la figura y matplotlib lo recorta por los dos extremos.
    arriba = 0.92
    if not SIN_TITULO:
        fig.suptitle("Frentes en dos objetivos"
                     + (",  en % del caso sin adaptacion\n" if REL else "\n")
                     + "Puntos tenues = todas las celdas;  linea = frente de "
                     "Pareto.  Circulo y trazo continuo = referencia fija;"
                     "  triangulo y trazo cortado = movil", fontsize=15)
    else:
        arriba = 0.985
    fig.tight_layout(rect=(0, 0.125, 1, arriba))
    f = OUT / f"fig2_frentes_pareto{sufijo()}.png"
    fig.savefig(f, dpi=160); plt.close(fig)
    return f


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--capacidad", type=float, default=0.10,
                    help="capacidad de la desaladora en m3/s (0.10 por omision)")
    ap.add_argument("--absolutas", action="store_true",
                    help="ademas, las mismas figuras en unidades fisicas")
    ap.add_argument("--solo-acuerdo", action="store_true",
                    help="solo la familia 1 (Acuerdo sin obra), fija y movil")
    ap.add_argument("--ingles", action="store_true",
                    help="texto visible en ingles")
    ap.add_argument("--sin-titulo", action="store_true",
                    help="sin el bloque de texto superior, para articulo")
    ap.add_argument("--por-variable", action="store_true",
                    help="una figura por objetivo en vez de la rejilla 2x2")
    ap.add_argument("--unidades", action="store_true",
                    help="SOLO en unidades fisicas (Mm3, MUSD, jornadas)")
    ap.add_argument("--sin-nula", action="store_true",
                    help="fig1c sin la cruz roja ni las horizontales "
                         "punteadas del caso sin adaptacion")
    ap.add_argument("--sin-techo", action="store_true",
                    help="sin la linea del techo de servicio")
    ap.add_argument("--tres-fija", action="store_true",
                    help="deficit, trabajo y valor agricola en tres paneles, "
                         "SOLO referencia fija, con la direccion deseable en "
                         "cada eje")
    ap.add_argument("--tres-un-eje", action="store_true",
                    help="los tres objetivos en UN panel con tres ejes Y")
    ap.add_argument("--tres-un-eje-6", action="store_true",
                    help="igual, pero con las dos ventanas: fija en trazo "
                         "continuo y movil en punteado, seis curvas")
    ap.add_argument("--escala-texto", type=float, default=1.0,
                    dest="escala_texto",
                    help="multiplica los tamanios de letra de fig1c (1.6 para "
                         "lamina)")
    ap.add_argument("--frente-j2j7", action="store_true",
                    help="el frente deficit contra trabajo agricola, solo")
    a = ap.parse_args()
    CAP = a.capacidad
    IDIOMA = "en" if a.ingles else "es"
    SOLO_ACUERDO = a.solo_acuerdo
    SIN_TITULO = a.sin_titulo
    POR_VARIABLE = a.por_variable
    SIN_TECHO = a.sin_techo
    SIN_NULA = a.sin_nula
    ESC_TXT = a.escala_texto
    if SOLO_ACUERDO:
        # La familia 1 no tiene desaladora, de modo que la capacidad deja de
        # significar algo: se filtra por `es_obra` y no por el nombre.
        CASOS_DEF = [c for c in CASOS_DEF if not c[2]]
    CASOS = casos()
    if not CASOS:
        raise SystemExit(f"no hay ningun .npz con capacidad {CAP:g} m3/s")
    print(f"capacidad {CAP:g} m3/s   {len(CASOS)} casos")
    # Por omision se escriben SOLO las versiones en por ciento, y todas con ejes
    # lineales: ningun panel queda en potencias de diez. La escala logaritmica
    # solo hacia falta para J2 en Mm3, que cubre de cero a 2.18; normalizado por
    # el caso sin adaptacion el mismo eje entra lineal entre 0 y 100.
    modos = [False] if a.unidades else ([True, False] if a.absolutas else [True])
    for modo in modos:
        REL = modo
        # Con --por-variable la figura 1 devuelve una LISTA de rutas. La figura
        # 2 no se parte: sus paneles son planos de dos objetivos, no un objetivo
        # cada uno, de modo que "una por variable" no esta definido ahi.
        if a.tres_fija:
            # Esta figura es un modo aparte: fija la referencia y apila los tres
            # objetivos. No sustituye a las por variable, que comparan fija
            # contra movil, asi que se pide explicitamente.
            fig_tres_fija()
            continue
        if a.tres_un_eje or a.tres_un_eje_6:
            fig_tres_un_eje(con_movil=a.tres_un_eje_6)
            continue
        if a.frente_j2j7:
            fig_frente_j2_j7()
            continue
        salidas = fig_umbral()
        for f in (salidas if isinstance(salidas, list) else [salidas]):
            print(f"escrito: {f}")
        if not POR_VARIABLE:
            print(f"escrito: {fig_pareto()}")
