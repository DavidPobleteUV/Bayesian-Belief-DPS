# -*- coding: utf-8 -*-
"""
config_weap.py — Constantes del case study Quilimari para Standard DPS.

Cualquier ajuste de hiperparámetro de la simulación, tarifas, áreas base o
horizonte debe pasar por aquí. NO hardcodear valores en otros módulos.
"""

from __future__ import annotations

import math
import os
from pathlib import Path

# ─── Paths ─────────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR     = PROJECT_ROOT / "data_weap"
# Checkpoint puede sobreescribirse por entorno (DPS_CKPT) para correr variantes
# de modelo (v2/v3) sin tocar el default. Default = best_model.ckpt.
# CKPT_PATH se resuelve mas abajo, junto con el resto de los artefactos.

# Cascada de despacho: J4 usa la asignación determinista anclada en el pozo
# propio (pozo nativo -> resto de fuentes por ORDEN DE MÉRITO) en vez del reparto
# nativo del emulador. El orden ya no está escrito a mano: lo deriva
# waterfall_alloc.merit_order() de UNIT_COST_BY_SOURCE, las mismas tarifas con
# que cost_calculator factura, de modo que despacho y costo no puedan divergir.
#
# ON por omisión desde iter1-fix2050. Antes estaba en 0 y además el allocator
# leía su registro de un zarr vacío, así que la cascada nunca llegó a correr:
# el reparto entre fuentes venía del emulador —es decir, de las preferencias de
# WEAP— y no respondía a los costos. Con la cascada activa, barrer tarifas sí
# mueve el reparto físico, que es lo que permite mapear vulnerabilidad.
#
# Supuesto de modelación asociado: se representa un operador que despacha por
# costo. Las políticas del frente que se re-simulen en WEAP deben configurarse
# con estas MISMAS tarifas y el mismo orden de preferencia entre fuentes; si no,
# emulador y modelo de referencia resuelven asignaciones distintas y la
# verificación mide esa diferencia en vez del error del emulador.
# DPS_WATERFALL=0 la apaga para reproducir corridas anteriores.
DPS_WATERFALL = os.environ.get("DPS_WATERFALL", "1") == "1"

# Correccion de balance: impone S + U = k*D, la identidad que WEAP cumple con
# CV 2.6% y el surrogate no (cierra 16% abajo y con 5x mas dispersion).
# Reduce el error de J4 de 25.2% a 7.6%. Ver weap_dps/balance_correction.py.
# ON por defecto; DPS_BALANCE=0 la apaga para reproducir corridas antiguas.
DPS_BALANCE = os.environ.get("DPS_BALANCE", "1") == "1"
# Artefactos del emulador. Los cinco van juntos: checkpoint, scalers, parámetros
# de transformada, manifest y template describen la MISMA iteración y mezclarlos
# desalinea columnas en silencio. Cada uno admite override por entorno para poder
# evaluar una iteración distinta sin tocar los archivos vigentes:
#
#   DPS_DATA_DIR=... (los cinco de una vez, si viven en la misma carpeta)
#   DPS_CKPT / DPS_SCALERS / DPS_TRANSFORM / DPS_MANIFEST / DPS_TEMPLATE
#
# El override individual manda sobre DPS_DATA_DIR.
_ART_DIR = Path(os.environ["DPS_DATA_DIR"]) if os.environ.get("DPS_DATA_DIR") else DATA_DIR


def _art(env: str, nombre: str) -> Path:
    return Path(os.environ[env]) if os.environ.get(env) else _ART_DIR / nombre


CKPT_PATH     = _art("DPS_CKPT", "best_model.ckpt")
MANIFEST_PATH = _art("DPS_MANIFEST", "manifest_inputs.csv")
SCALERS_PATH  = _art("DPS_SCALERS", "scalers_weap.npz")
TRANSFORM_PARAMS_PATH = _art("DPS_TRANSFORM", "transform_params_weap.npz")
CLIMATE_DIR   = DATA_DIR / "climate_base"
ZARR_TEMPLATE_PATH = _art("DPS_TEMPLATE", "X_template.npz")   # 1 run baseline

RESULTS_DIR  = PROJECT_ROOT / "runs_weap"

# Repo del modelo (para `extract_data.py`)
MODEL_REPO = PROJECT_ROOT.parent / "WEAP_HydroMLP_RecursiveGW"

# Zarr de entrenamiento del MODELO (lo usa scenario_builder para armar el
# ensamble climático: necesita los runs crudos, no solo el template).
# Se resuelve por orden de preferencia; override con DPS_TRAIN_ZARR.
def _resolve_train_zarr() -> Path:
    if os.environ.get("DPS_TRAIN_ZARR"):
        return Path(os.environ["DPS_TRAIN_ZARR"])
    # 1) subconjunto local (~30 MB): baseline + runs climáticos. Viaja con los
    #    artefactos del modelo, así el DPS corre SIN el repo del MLP ni el zarr
    #    completo de ~6 GB. Lo genera weap_dps/build_train_subset.py.
    local = DATA_DIR / "train_subset.zarr"
    if local.exists():
        return local
    # 2) dataset completo, si está disponible en el repo del modelo
    # OJO: el orden importa. _v3_900_fix2050 es el único dataset cuyo X coincide
    # con lo que el modelo entregó: en los anteriores, las acciones figuran
    # activas después de 2050 mientras no entregan agua. Mezclar el checkpoint
    # actual con un zarr anterior también desalinea los scalers.
    for rel in ("data/_v3_900_fix2050/weap_weekly_merged.zarr",  # iter1 corregido
                "data/_v3_900_clean/weap_weekly_merged.zarr",    # iter1 sin corregir
                "data/_v3_900/weap_weekly_merged.zarr",          # iter0 (900 runs)
                "data/weap_weekly.zarr"):                        # layout antiguo (773)
        p = MODEL_REPO / rel
        if p.exists():
            return p
    # Nada encontrado: se devuelve el path histórico igual, pero avisando. Sin
    # esto el fallo aparece más tarde como un traceback de zarr al abrir un
    # directorio inexistente, que no dice qué falta ni cómo arreglarlo.
    import warnings
    warnings.warn(
        f"No se encontró ningún zarr de entrenamiento.\n"
        f"  Buscado:\n"
        f"    1) $DPS_TRAIN_ZARR (no seteado)\n"
        f"    2) {local}\n"
        f"    3) {MODEL_REPO}/data/...\n"
        f"  Para correr el DPS basta el subconjunto (~16 MB): cópialo desde la PC\n"
        f"  donde se entrenó el modelo a  data_weap/train_subset.zarr\n"
        f"  (se genera con: python weap_dps/build_train_subset.py)",
        RuntimeWarning, stacklevel=2)
    return MODEL_REPO / "data" / "weap_weekly.zarr"             # fallback histórico


TRAIN_ZARR_PATH = _resolve_train_zarr()

# ─── Horizonte temporal ────────────────────────────────────────────────────
# MLP iter0_900 (900 runs): 2392 weeks (2014-04-02 → 2060-03, calendario WEAP).
# El modelo ANTERIOR era de 1872 weeks (→2050-03); si vuelves a ese checkpoint,
# hay que revertir este valor o el surrogate fallará por shape.
TOTAL_WEEKS_MLP = 2392

# Timeline real (week0 = 2014-04-02, año hidrológico inicia 2-abril):
#   warmup   : wk   0..103   = 2014-04 .. 2016-04  (2 años, recursión MLP)
#   spin-up  : wk 104..675   = 2016-04 .. 2027-04  (11 años, datos hist.)
#   decisión : wk 676..2391  = 2027-04 .. 2060-03  (33 años-agua disponibles)
# OJO: las decisiones DPS arrancan en 2027-04 (NO 2025). decision_start_week
#   = WARMUP + SPIN_UP*52 = 104 + 572 = 676 -> 2027-04-02 (verificado vs time[].
#   Por eso start_year del export = 2027 y BASE_YEAR = 2027.
SPIN_UP_YEARS = 11        # 2016-04 .. 2027-04
# 33 = TODO el horizonte del MLP nuevo: (2392 - 104 - 11*52)/52 = 1716/52 = 33
# años-agua de decisión (2027-04 .. 2060-03). Con el modelo viejo (1872 wk) solo
# cabían 23. Si cambias este valor, mueve ANALYSIS_HORIZON_Y igual para que J4
# anualice exactamente el período simulado.
DECISION_YEARS = 33
WARMUP_WEEKS = 104        # primeros 2 años, fixed por el MLP
WEEKS_PER_YEAR = 52

# Cuántas semanas usar en total = warmup + spin-up + decision
N_WEEKS_HORIZON = min(TOTAL_WEEKS_MLP, WARMUP_WEEKS + (SPIN_UP_YEARS + DECISION_YEARS) * WEEKS_PER_YEAR)

# ─── Espacio de acción ─────────────────────────────────────────────────────
# Las 5 acciones son BINARIAS PURAS (on/off). En los datos de entrenamiento del
# MLP cada acción aparece SOLO con un único valor de cantidad (q canónico), así
# que NO hay decisión continua: al activarse una binaria se inyecta su q fijo.
# Tratarlas como continuas haría que el MLP extrapole a cantidades nunca vistas.
# Set vigente (K=4): las dos acciones de prorrateo fueron ELIMINADAS del catálogo
# WEAP (no generaban mejoras) y se incorporó "acuerdo". Coincide con los 4 pares
# act_*/q_* que mergea el pipeline de WEAP_2_ZARR en el zarr de entrenamiento.
ACTION_NAMES_BINARY = [
    "act_desalacion_costera",
    "act_desalacion_completa",
    "act_nuevo_pozo_a_5km",
    "act_acuerdo",
]

# q canónico (valor único observado en el zarr de entrenamiento) que se inyecta
# cuando la binaria correspondiente está activa.
CANONICAL_Q = {
    "q_desalacion_costera":  0.1,    # planta pequeña
    "q_desalacion_completa": 0.3,    # planta grande
    "q_nuevo_pozo_a_5km":    0.12,
    "q_acuerdo":             0.025,  # reasignación agro→AP (sin obra)
}

# Nombres de las columnas q en el MISMO orden que ACTION_NAMES_BINARY.
ACTION_NAMES_QUANTITY = [
    "q_desalacion_costera",
    "q_desalacion_completa",
    "q_nuevo_pozo_a_5km",
    "q_acuerdo",
]

# Acciones de INFRAESTRUCTURA: su construcción es irreversible (built = cummax).
# El acuerdo NO está aquí: es administrativo, reversible y sin costo hundido.
ACTION_NAMES_INFRA = [
    "act_desalacion_costera",
    "act_desalacion_completa",
    "act_nuevo_pozo_a_5km",
]

# Compat: bounds degenerados (lo=hi=canónico). Ya NO se usan como rango de
# decisión, pero se mantienen por si algún script viejo los referencia.
Q_BOUNDS = {q: (v, v) for q, v in CANONICAL_Q.items()}

# ─── Tarifas y precios ─────────────────────────────────────────────────────
PRECIO_PALTO_CLP_PER_KG = 2200.0                    # CLP/kg (Poblete et al. 2025)

# ─── Factor de empleo agrícola (J7 Trabajo Agrícola) ───────────────────────
# Poblete et al. (2025), §Methods: el palto tiene rendimiento potencial de 10
# t/ha y "the labor requirement is 2.5 person-days per ton per year".
#
# CUIDADO CON LAS UNIDADES. El factor del paper es por tonelada MÉTRICA, pero
# `AGR_AnnualCropProduction` sale del emulador en toneladas CORTAS. Usar 2.5
# directamente sobre la salida del emulador sobreestima el empleo en 10%.
JORNADAS_POR_TON_METRICA = 2.5                      # jornadas-hombre / t / año
# El que se aplica a la producción tal como la entrega el emulador. La constante
# canónica de conversión es `cost_calculator.KG_PER_SHORT_TON = 907.18474`; no se
# importa acá porque `cost_calculator` importa este módulo (sería circular).
JORNADAS_POR_SHORT_TON = JORNADAS_POR_TON_METRICA * 907.18474 / 1000.0   # ≈ 2.268

# GUARDA DE ORDEN DE MAGNITUD, no calibración. Es deliberadamente ancha: su único
# trabajo es atrapar un J7 disparatado (columnas equivocadas, producción en kg).
# NO sirve para detectar la confusión tonelada corta/métrica, porque ese error es
# del 10% y la diferencia legítima con el dato publicado es mayor que eso.
#
# La validación de verdad son dos comprobaciones independientes del nivel:
#
#  1. CONSISTENCIA INTERNA DEL PAPER. Poblete et al. (2025) reportan para 2009
#     6.075 jornadas y 5,35 MUSD de valor. Con factor 2,5 jorn/ton métrica eso da
#     2.430 ton; con precio 2.200 CLP/kg y 980 CLP/USD da 2.383 ton. Concuerdan
#     al 2%, lo que confirma que ambos factores operan sobre la MISMA producción
#     física y que la cadena de unidades es la correcta.
#
#  2. ELASTICIDAD AL ÁREA. El paper reporta que a −15% de área de riego el empleo
#     cae entre 3,5% y 9,8%. Medido sobre los 12 mundos de `gcm_seq` sin acciones:
#     6.167 jornadas/año a área 100% y 5.791 a 85%, o sea −6,1%, dentro del rango
#     publicado. Valida la cadena producción → empleo como RESPUESTA y no como
#     nivel, que es la prueba más fuerte de las dos.
#
# BRECHA CONOCIDA EN EL NIVEL: 6.167 jornadas/año a área 100% contra la mediana
# de 7,19 mil del paper, un 14% menos. NO es error de unidades (ver 1) ni del
# horizonte (J7 es plano por década: 6200/6130/6123, y el subperíodo 2027-2050 da
# 6155 contra 6167 del horizonte completo). Las explicaciones abiertas son el
# ensamble climático, el área base del template, y la fidelidad del emulador en
# la producción agrícola —que afectaría también a J3—. Pendiente de cerrar
# comparando contra la salida de WEAP para los mismos runs.
J7_VALIDACION_JORNADAS_ANUALES = (3_000.0, 12_000.0)

# Path al CSV con tarifas por transmission link (town × source × node)
REFERENCE_DIR = DATA_DIR / "reference"
TOWN_SOURCE_COST_CSV = REFERENCE_DIR / "town_source_cost_mapping.csv"

# ─── Cierre determinista del balance de agua potable ───────────────────────
# El reparto entre fuentes se deriva de la demanda —que es DATO— y de la
# disponibilidad física de cada fuente, calculada con el estado subterráneo que
# predice el MLP, en vez de tomarse de la predicción por enlace del emulador.
#
# Medido fuera de muestra sobre las 123 corridas de test de iter02: error de J4 de
# 3.9 % mediano y 6.4 % en p90, contra 10.9 % y 38.1 % de la cascada de mérito que
# usaba el DPS. DPS_CIERRE=0 vuelve a la cascada para reproducir corridas antiguas.
DPS_CIERRE = os.environ.get("DPS_CIERRE", "1") == "1"

# Volcados del modelo de referencia que el cierre necesita. Los dos primeros se
# regeneran con `list_supply_preferences.py` y `dump_well_params.py` de WEAP_2_ZARR;
# si el área cambia, hay que regenerarlos o el reparto queda con el orden viejo.
SUPPLY_PREFS_CSV = Path(os.environ.get(
    "DPS_SUPPLY_PREFS",
    r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\results"
    r"\supply_preferences.csv"))
WELL_PARAMS_CSV = Path(os.environ.get(
    "DPS_WELL_PARAMS",
    r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\reference"
    r"\well_params_weap.csv"))
TOP_RASTER_NPY = Path(os.environ.get(
    "DPS_TOP_RASTER",
    r"C:\Users\David\Documents\GitHub_DPL\WEAP_2_ZARR\data\reference\top.npy"))
PERDIDAS_CSV = Path(os.environ.get("DPS_PERDIDAS",
                                   str(DATA_DIR / "perdidas_weap.csv")))

# Costos unitarios por tipo de fuente (CLP/m³), PARÁMETROS tuneables.
# El CSV town_source_cost_mapping.csv solo MAPEA qué nodo es cada tipo; el
# PRECIO sale de aquí → sensibilidad/robustez sin re-simular ni regenerar el zarr.
UNIT_COST_BY_SOURCE = {
    "Camiones":    8000.0,
    "Desal":       2300.0,
    "Aduccion":    1200.0,
    "PozoCostero": 1500.0,
    "Acuerdo":     1500.0,      # = 1200 al agricultor + 300 de transacción
}

# Desglose de la tarifa del acuerdo de reasignación. Solo la primera componente
# llega al predio; la segunda es costo de transacción y conducción. La distinción
# no cambia el costo del operador —J4 factura el total— pero sí el balance del
# agricultor, que es lo que determina si el instrumento consigue adhesión, y
# desde la incorporación de J7 también entra en J3 como ingreso del predio.
# Ver `balance_acuerdo.py` y §4.9 de la metodología.
#
# POR QUÉ 1200 Y NO 1000 NI 1500. El costo de oportunidad del agua de riego NO es
# un parámetro libre: lo calcula el modelo como producción de palto perdida. De
# `results/balance_acuerdo.csv` se despeja un costo de oportunidad mediano de
# ≈1040 CLP/m³, y el balance del predio por tarifa queda:
#
#   tarifa   pago/pérdida   % de casos con balance positivo
#   1000         0.96                 42%     <- el agricultor PIERDE en la mediana
#   1200         1.15                 78%     <- adoptado
#   1500         1.44                 89%     <- valor anterior, prima del 44%
#
# A 1000 CLP/m³ el instrumento deja de ser voluntario: el predio tiene mejor
# negocio quedándose el agua en el 58% de los casos. Ávila et al. (2025) estiman
# 729 CLP/m³ (central) para el Aconcagua, pero sobre una canasta MIXTA de
# cultivos; acá el modelo es monocultivo de palto a 2200 CLP/kg, mucho más
# valioso por m³, así que un costo de oportunidad 40% mayor es esperable. Ávila
# se cita como cota inferior independiente, no como la cifra adoptada.
#
# OJO: 1200 + 300 = 1500, idéntico a PozoCostero. NO importa para el reparto:
# bajo DPS_CIERRE=1 el orden de despacho está escrito a mano en
# `cierre_determinista.py` (Aduccion, PozoCostero, Acuerdo, Desal, Camiones) y NO
# se deriva de las tarifas, así que `merit_order()` no se usa. La consecuencia es
# que el análisis de umbrales de precio del Acuerdo (§4.7) no puede funcionar
# bajo el cierre: por mucho que suba la tarifa, el Acuerdo se despacha tercero.
# ACUERDO VOLUNTARIO vs DECRETADO. Los 1200 suponen adhesión voluntaria del
# predio, y por eso tienen que superar el costo de oportunidad de ≈1040. Si el
# traspaso lo DECRETA la autoridad —como el propio decreto de escasez hace con
# otras medidas— la tarifa deja de tener que competir con el cultivo y pasa a
# ser una compensación fijada, que puede quedar por debajo. Con
# DPS_ACUERDO_TARIFA=1000 y DPS_ACUERDO_TRANSACCION=200 se corre ese supuesto.
# Hay que declarar CUÁL de los dos se usó: cambian el instrumento, no solo el
# número.
ACUERDO_TARIFA_AGRICULTOR = float(
    os.environ.get("DPS_ACUERDO_TARIFA", "1200"))   # CLP/m³ que recibe el predio
# EL 300 ES UN SUPUESTO ADOPTADO, NO UN VALOR DERIVADO, y conviene declararlo así
# en el texto. Representa corretaje, medición, administración del traspaso y
# conducción hasta la red de AP: la cuña entre lo que paga el operador urbano y
# lo que entra a la caja del predio. No hay fuente empírica detrás de la cifra, y
# en la sensibilidad de tarifa de `balance_acuerdo.py` se mantiene congelada en
# 300 mientras varía lo que recibe el agricultor.
#
# Qué mueve y qué no. J4 factura el total (1500) y J3 acredita solo 1200, de modo
# que estos 300 son una pérdida seca: salen del operador y no los recibe ningún
# objetivo. NO tocan el orden de despacho (está escrito a mano en
# `cierre_determinista.py`) NI la decisión de adhesión del predio (esa se juega
# entre los 1200 y el costo de oportunidad de ≈1040). Lo único que mueven es el
# NIVEL de J4: son el 20% de lo facturado por agua del Acuerdo, del orden de
# 1 MUSD sobre un J4 de 58-70 MUSD.
#
# No confundir con la cota baja de Ávila et al. (0.35 USD/m³ ≈ 300 CLP/m³): esa
# es un COSTO DE OPORTUNIDAD, otra cantidad. La coincidencia numérica es eso.
ACUERDO_COSTO_TRANSACCION = float(
    os.environ.get("DPS_ACUERDO_TRANSACCION", "300"))  # CLP/m³ que no llega
# La tarifa TOTAL que factura J4 es la suma de las dos componentes, no un tercer
# numero suelto: antes estaba escrita a mano como 1500 en UNIT_COST_BY_SOURCE y
# podia quedar inconsistente con el desglose al mover una de las partes.
UNIT_COST_BY_SOURCE["Acuerdo"] = (ACUERDO_TARIFA_AGRICULTOR
                                  + ACUERDO_COSTO_TRANSACCION)
# Compat: fallback de Acuerdo (= UNIT_COST_BY_SOURCE["Acuerdo"])
TARIFA_ACUERDO_CLP_PER_M3 = UNIT_COST_BY_SOURCE["Acuerdo"]

# ─── Tope de entrega por conexión del Acuerdo ──────────────────────────────
# Los 25 L/s son el `Maximum Flow Volume` del enlace en el modelo WEAP, y son
# una CONVENCIÓN: no hay conducción física detrás, así que relajarlos no implica
# obra ni CAPEX. Medido sobre los 12 mundos con el Acuerdo siempre vigente,
# Pichidangui pide más de 25 L/s el 18,1 % de las semanas y Quilimarí el 5,1 %;
# las otras seis localidades nunca se acercan. Liberar el tope dejaría pasar
# 7,14 Mm³ más —el 45 % de lo que hoy se cubre con camiones a 8000 CLP/m³—
# respetando el cupo del acuífero, que sí es físico.
# Valor <= 0 significa SIN TOPE.
ACUERDO_CAP_ENLACE_LPS = float(
    os.environ.get("DPS_ACUERDO_CAP_LPS", "25"))

# ─── Corrección de producción agrícola al liberar el tope ──────────────────
# EL PROBLEMA QUE RESUELVE. El tope se aplica en `cierre_determinista`, o sea
# DESPUÉS de que el emulador predijo las 2392 semanas. El vector de entrada del
# emulador es idéntico con tope o sin tope, así que la producción agrícola ya
# está predicha y no puede responder. Eso parte los objetivos en dos:
#   `volumen_acuerdo_anual`      lee las columnas de enlace, que el cierre SÍ
#                                reescribe  -> el pago a J3 y el costo a J4 sí
#                                escalan con el tope liberado
#   `_produccion_anual_short_ton` lee AGR_AnnualCropProduction, que el cierre NO
#                                toca  -> la producción y J7 no se mueven
# Sin corregir, los cuatro objetivos mejoran a la vez y el Acuerdo ampliado
# aparece como dinero gratis. Tampoco sirve subir `q_acuerdo`: en el
# entrenamiento toma solo los valores 0 y 1, es un interruptor y no una
# magnitud, de modo que cualquier valor intermedio sería extrapolación.
#
# LA CORRECCIÓN. Lineal, con la pendiente MEDIDA del propio emulador apagando y
# encendiendo `act_acuerdo` en los mismos 12 mundos:
#
#   producción_corregida = producción_emulador - k × volumen_cedido_de_más
#
# `k` se midió en las zonas Q05 y Q06, las únicas donde el mecanismo se
# verifica —baja el agua, baja la producción— y que dan 1005 y 1092 por
# separado. Las otras cuatro zonas SUBEN su entrega 0,4-1,8 % y aun así bajan
# su producción 0,3-7,5 % de forma consistente en 12 de 12 mundos: no puede ser
# respuesta física al agua, es confusión de entrenamiento, porque el Acuerdo se
# usó en los escenarios secos y `act_acuerdo` quedó correlacionado con la
# sequía. Son el 15 % de la pérdida total, y por eso la pendiente global de
# cuenca (1188) está contaminada y no se usa.
#
# LÍMITE DE VALIDEZ, que hay que declarar en el texto. Q05 y Q06 ya pierden
# 64,9 % y 60,2 % de su agua con el tope nominal; liberarlo las lleva a 88 % y
# 81 %. La recta extrapola a un régimen donde el palto, que es perenne, no baja
# rendimiento en proporción sino que se pierde. El sesgo SUBESTIMA la pérdida,
# o sea hace ver el tope liberado mejor de lo que es.
#
# Valor 0 (omisión) = sin corrección, para no alterar los resultados ya
# calculados. Se activa con DPS_ACUERDO_K.
ACUERDO_K_SHORT_TON_POR_MM3 = float(
    os.environ.get("DPS_ACUERDO_K", "0"))

# ─── Corrección análoga para la DESALADORA ────────────────────────────────
#
# EL MISMO DEFECTO, LA OTRA PALANCA. Lo que el bloque de arriba diagnostica
# para `act_acuerdo` —entrega que sube y producción que baja, en 12 de 12
# mundos, o sea confusión de entrenamiento y no respuesta al agua— se repite
# con `q_desalacion_completa`, y se midió con el mismo procedimiento en
# `barrido_capacidad_agro.py`: capacidad forzada en los cinco escalones, Acuerdo
# apagado en las 792 decisiones para cerrar el canal de ACUERDO_K, y los tres
# eslabones de la cadena medidos por separado.
#
# LO MEDIDO, de 10 a 70 L/s:
#     producción de palto        -1,74 %   monótona, 12 de 12 mundos
#     entrega de agua al agro    +0,61 %   <- sube
#     extracción de pozos agro   +0,87 %   <- sube
#     déficit agrícola           -2,28 %   <- baja
#     ET real del cultivo        -0,44 %   no monótona
# La producción se mueve EN CONTRA del agua, y su propio motor —la ET real, con
# la que MABIA calcula el rendimiento— apenas se mueve y sin monotonía. La causa
# probable es la misma que en el Acuerdo: la desaladora se programó en los
# escenarios secos, así que su capacidad quedó correlacionada con la sequía.
#
# POR QUÉ MULTIPLICATIVO Y NO UNA RESTA. El del Acuerdo se resta porque hay un
# volumen cedido al que engancharlo. Acá no hay volumen análogo: el gradiente
# cuelga directamente de la capacidad, que es una ENTRADA del emulador. El
# factor se define entonces como el cociente producción(10)/producción(q) del
# barrido, de modo que escala con el nivel de producción de cada mundo en vez de
# restar una cantidad fija a mundos secos y húmedos por igual.
#
# POR QUÉ UNA TABLA Y NO UNA PENDIENTE. Los decrementos por escalón de 15 L/s
# son -18,0, -13,3, -8,8 y -5,5 ton cortas: la respuesta es cóncava, no lineal.
# Una sola pendiente erraría por un factor 3 entre los extremos del rango, así
# que se interpola entre los puntos medidos.
#
# LÍMITE DE VALIDEZ, a declarar en el texto. El barrido fija la capacidad desde
# el inicio y se salta el trinquete, el paso mínimo y el plazo de obra: mide la
# respuesta del emulador a su entrada, no una trayectoria de obra realista. Y
# corrige el gradiente, NO la exactitud de la cabeza agrícola, cuyo PBIAS propio
# llega a -8,3 %. Es una corrección de sesgo DIFERENCIAL —el que no se cancela
# al comparar políticas entre sí— y no de nivel.
#
# Vacío (omisión) = sin corrección, para no alterar los resultados ya
# calculados. Se activa con DPS_DESAL_K=1.
DESAL_K_ACTIVO = os.environ.get("DPS_DESAL_K", "") == "1"

# (capacidad L/s, factor multiplicativo sobre la producción anual)
DESAL_K_TABLA = ((10.0, 1.000000), (25.0, 1.006923), (40.0, 1.012121),
                 (55.0, 1.015565), (70.0, 1.017742))

# ── Corrección de ENCOGIMIENTO de la producción agrícola ────────────────────
#
# APAGADA POR DEFECTO. La medición que la motivaba resultó ser un artefacto de
# agregación, y aplicarla al ensamble que usa la búsqueda INYECTA sesgo en vez
# de quitarlo. El detalle importa porque la conclusión se invirtió al medirla
# bien, así que queda escrita entera.
#
# QUÉ SE MIDIÓ PRIMERO. Sobre los 123 runs retenidos de _v4_iter02, la regresión
# de la producción media del horizonte da
#
#     produccion_emulador = 0.8785 * produccion_weap + 284.7     (r = 0.9934)
#
# es decir, leída así, el emulador comprimiría el rango al 87,9 % del real.
#
# POR QUÉ ESO ESTÁ MAL. Esa pendiente mezcla variación DENTRO de un escenario de
# demanda agrícola con variación ENTRE escenarios. Separadas:
#
#     escenario de demanda        n    pendiente   error de nivel
#     area -15 %                 44      1.0419        -0,06 %
#     area -50 %                 31      1.0044        +2,31 %
#     sin cambio                 41      0.9003        -2,62 %
#     agregado de los tres      123      0.8785        -0,52 %
#
# Dentro de cada escenario la pendiente está cerca de uno. La pendiente agregada
# de 0,8785 aparece porque los escenarios tienen DESPLAZAMIENTOS DE NIVEL
# distintos, y la regresión conjunta los convierte en pendiente. El defecto real
# no es una compresión del rango: es un desplazamiento de nivel que depende del
# escenario de demanda.
#
# POR QUÉ ESO CAMBIA LA DECISIÓN. Un desplazamiento de NIVEL se cancela al
# comparar políticas entre sí dentro de un mismo ensamble. Y el ensamble de la
# búsqueda tiene la demanda FIJA: los 12 mundos son solo clima, todos con
# area -15 % y poblacion 0,5 % (DPS_SOW_SOLO_CLIMA=1). Justo el escenario donde
# el error de nivel es -0,06 % y la pendiente 1,0419, o sea donde no hay nada
# que corregir.
#
# CUÁNTO COSTARÍA APLICARLA IGUAL. Entre 45 y 143 jornadas de sesgo inyectado
# sobre el rango de producción del ensamble, contra un piso de ruido propio de
# ese ensamble de +-63 jornadas. Es decir, más que el ruido que pretende limpiar.
#
# BANDA CORRECTA PARA LEER EL FRENTE, medida sobre los 44 runs del escenario que
# la búsqueda usa, y no sobre los 123 agregados:
#
#     error de nivel        -0,06 %
#     dispersion total       1,10 %  = +-65 jornadas
#     residuo                1,06 %  = +-63 jornadas
#
# CUÁNDO SÍ ACTIVARLA: solo para un ensamble que VARÍE el escenario de demanda
# agrícola, y en ese caso con la pendiente del escenario correspondiente de la
# tabla de arriba, no con la agregada. Los escenarios de expansión (+10, +20,
# +30 %) tienen n = 1, 5 y 1, así que no admiten ajuste propio.
#
# DPS_SHRINK=1 la activa con la pendiente agregada, que es la que quedó medida.
SHRINK_ACTIVO = os.environ.get("DPS_SHRINK", "") == "1"
SHRINK_PENDIENTE = 0.8785
SHRINK_INTERCEPTO = 284.7

# Pendiente e intercepto POR escenario de demanda agrícola, para el caso de un
# ensamble que varíe demanda. No se aplican automáticamente.
SHRINK_POR_ESCENARIO = {
    "Disminuye 15% Areas Regadas": (1.0419, None),
    "Disminuye 50% Areas Regadas": (1.0044, None),
    "Sin cambio en Areas Regadas": (0.9003, None),
}

# Régimen en el que el emulador fue entrenado, y por lo tanto el que su
# producción ya tiene descontado. El exceso que la corrección cobra es la parte
# del caudal de cada enlace que supera ESTE valor, no el que se esté aplicando:
# si se cambia `DPS_ACUERDO_CAP_LPS` sin tocar esto, la corrección sigue
# midiendo bien lo que la convención estaba bloqueando.
ACUERDO_CAP_NOMINAL_LPS = float(
    os.environ.get("DPS_ACUERDO_CAP_NOMINAL_LPS", "25"))

# ─── Parámetros para costo eléctrico de bombeo (pozos regulares) ───────────
# Aplica SOLO a transmission links desde APR_Q*_Fict_<town> (pozos baseline
# de cada utility). PozoCostero, Desal, Aduccion, Camiones, Acuerdo usan
# UNIT_COST_BY_SOURCE (arriba).
PUMPING_RHO_KG_PER_M3   = 1000.0    # densidad del agua
PUMPING_G_M_PER_S2      = 9.81      # gravedad
PUMPING_EFFICIENCY      = 0.80      # eficiencia del sistema (80%)
PUMPING_EXTRA_LIFT_M    = 10.0      # carga adicional sobre depth_to_water
ENERGY_PRICE_CLP_PER_KWH = 300.0    # CLP/kWh (alineado con WEAP_2_ZARR)
J_PER_KWH               = 3.6e6     # conversión J → kWh

# ─── Anualización de costos (NPV + EAC) ────────────────────────────────────
# Todos los flujos de caja (CAPEX y OPEX) se descuentan al año t=0 = BASE_YEAR.
# NSGA-II minimiza el NPV total. EAC se reporta solo para interpretación.
# NOTA: el descuento es por ÍNDICE de año-decisión (año 0 = primera decisión),
#   así que BASE_YEAR solo fija las etiquetas calendario de display; cambiarlo
#   NO altera los valores NPV (las fronteras del baseline siguen válidas).
DISCOUNT_RATE       = 0.10          # 10% anual
BASE_YEAR           = 2027          # t = 0 = primera decisión DPS (2027-04, verificado)
# Debe coincidir con los años de decisión que SIMULA el rollout:
#   (N_WEEKS_HORIZON - WARMUP_WEEKS - SPIN_UP_YEARS*52) / 52
# Con el MLP de 2392 wk son 33 (antes 23, truncados por el horizonte de 1872).
# Si cambias DECISION_YEARS, cambia esto también o J4 anualizará un período
# distinto al simulado.
ANALYSIS_HORIZON_Y  = 33            # años-agua de análisis (2027-2060)
# Tipo de cambio para PRESENTACIÓN. Los objetivos se calculan y se optimizan en
# CLP; esta constante solo convierte para mostrar. Cambiarla no altera el frente,
# solo las unidades del reporte. Es la ÚNICA definición: no duplicarla en los
# módulos de gráficos.
USD_CLP_RATE        = 980.0         # CLP por USD

# CAPEX + parámetros temporales por acción nueva.
# Camiones, Aduccion, baseline Desal, baseline PozoCostero, baseline Pozos
# Regulares NO tienen CAPEX (son fuentes existentes / contratos por m³).
ACTION_INFRA_PARAMS = {
    "act_desalacion_costera": {
        "capex_clp":                5.0e9,    # 5.000 millones CLP (~$5.3M USD)
        "construction_lead_years":  2,
        "lifetime_years":           25,
    },
    "act_desalacion_completa": {
        "capex_clp":                12.0e9,   # 12.000 millones CLP (~$12.6M USD)
        "construction_lead_years":  3,
        "lifetime_years":           25,
    },
    "act_nuevo_pozo_a_5km": {
        "capex_clp":                1.5e9,    # 1.500 millones CLP (~$1.6M USD)
        "construction_lead_years":  1,
        "lifetime_years":           30,
    },
    "act_acuerdo": {
        "capex_clp":                0.0,      # administrativo, sin obra: solo OPEX
        "construction_lead_years":  0,
        "lifetime_years":           25,
    },
}

# ─── Capacidad de desalación como VARIABLE DE DECISIÓN ─────────────────────
# Con DPS_CAP_CONTINUA=1 la política no elige entre dos plantas del catálogo:
# elige un caudal en [0, Q_MAX_DESAL] y el CAPEX escala con él. Apagado por
# omisión, de modo que todo lo corrido antes sigue siendo reproducible.
#
# POR QUÉ. Medido sobre los 12 escenarios: el déficit de agua potable llega a
# cero exacto en 0.15 m³/s y de ahí a 0.40 no cambia nada. La planta "completa"
# del catálogo, 0.3 m³/s, es el doble de lo que la cuenca necesita. Como el
# CAPEX se cobraba fijo —12e9 sea cual fuere el caudal—, sobredimensionar era
# GRATIS y la política construía el máximo en la primera decisión de los doce
# mundos. Esa es la causa de que la decisión estructural saliera degenerada:
# sin costo marginal de capacidad no hay nada que una observación pueda decidir.
#
# EL CANAL ES EXACTO, NO EMULADO. El caudal nunca se varió en los 1036 runs de
# WEAP (el maestro solo trae act_*, on_* y off_*), así que un tamaño intermedio
# es formalmente extrapolación para el MLP. Pero con DPS_CIERRE=1 la capacidad
# entra al balance como TOPE calculado en Python —ver cierre_determinista.py,
# `_cupo`, que desnormaliza la columna y la usa como oferta— y no como una
# respuesta aprendida. El efecto sobre la predicción de niveles del MLP es de
# segundo orden: más desalación significa algo menos de bombeo. Verificado que
# la respuesta es monótona y suave en una grilla de 0 a 0.40.
DPS_CAP_CONTINUA = os.environ.get("DPS_CAP_CONTINUA", "0") == "1"
# Cual de las dos acciones del catalogo pasa a ser la planta de tamanio libre.
# Es `completa` y no `costera` porque su CAPEX del catalogo fija el extremo
# superior de la curva de escala. Con capacidad continua la OTRA queda sin
# sentido: el cierre suma `q_costera + q_completa` en un solo cupo de cuenca,
# asi que dos plantas continuas serian la misma variable escrita dos veces.
LEVER_DESAL_CONTINUA = "act_desalacion_completa"
LEVER_DESAL_REDUNDANTE = "act_desalacion_costera"
Q_MAX_DESAL = float(os.environ.get("DPS_Q_MAX_DESAL", "0.30"))   # m³/s
# Por debajo de esto no se construye nada: evita que la búsqueda deje plantas
# de ruido numérico encendidas. No hace falta más barrera, porque con exponente
# de escala < 1 el costo POR UNIDAD de una planta minúscula tiende a infinito.
Q_MIN_DESAL = float(os.environ.get("DPS_Q_MIN_DESAL", "0.005"))  # m³/s

# ─── Cómo escala el CAPEX con la capacidad ─────────────────────────────────
# Dos formas, las dos forzadas a pasar EXACTAMENTE por los dos puntos del
# catálogo (0.1 m³/s → 5e9 CLP y 0.3 → 12e9), así que ninguna introduce un
# parámetro libre: con dos puntos se identifican exactamente dos incógnitas.
#
#   "afin"     CAPEX(Q) = F + v·Q           (por omisión)
#   "potencia" CAPEX(Q) = CAPEX_REF · (Q/Q_REF)^exp
#
# POR QUÉ LA AFÍN ES LA OMISIÓN. Hay obras cuyo costo no depende del caudal
# —captación, descarga, terreno, permisos, empalme eléctrico— y son las que
# encarecen el m³ instalado de una planta chica. Despejadas del catálogo dan
# F = 1.5e9 CLP fijos (30 % del CAPEX de la planta de 0.1 m³/s, el rango
# habitual de 20-40 % en osmosis inversa) más 35e9 por m³/s.
#
# La ley de potencia reproduce el mismo efecto cualitativo —su exponente 0.797
# hace que el costo unitario suba de 40 a 57.6 e9/(m³/s) al bajar de 0.3 a
# 0.05— pero tiende a CERO cuando Q tiende a cero, lo que es falso: una planta
# de 5 L/s igual necesita todas esas obras. Con la afín hay un boleto de
# entrada de 1.5e9 y la búsqueda no puede estacionarse en una micro-planta que
# entrega casi nada por casi nada.
#
# En la zona que importa, 0.1 a 0.3, las dos formas coinciden dentro del 2 %.
# La elección NO la deciden los datos —haría falta un tercer punto de costo
# para distinguir fijo de curvatura— es un juicio de modelación.
#
# Y la afín resuelve sola la contabilidad de la AMPLIACIÓN: el fijo se paga una
# vez, de modo que pasar de 0.10 a 0.20 cuesta solo 35e9 · 0.10 = 3.5e9, puro
# costo variable. La ampliación reutiliza las obras compartidas sin que haya
# que descontarlas a mano.
CAPEX_FORMA_DESAL = os.environ.get("DPS_CAPEX_FORMA", "afin")
Q_REF_DESAL = CANONICAL_Q["q_desalacion_costera"]                # 0.1 m³/s
_Q2 = CANONICAL_Q["q_desalacion_completa"]                       # 0.3 m³/s

# ─── Calibración del CAPEX: costo específico por m³/día de capacidad ───────
# Se calibra en USD por m³/día —la unidad de la literatura— y NO en montos CLP
# sueltos, para que la fuente quede trazable y el tipo de cambio sea explícito.
#
# FUENTE. Ghaffour, Missimer y Amy (2013), "Technical review and evaluation of
# the economics of water desalination", Desalination 309:197-207, §6.2:
# «The investment cost of a recent large scale SWRO desalination plant ranges
# between USD $900-1,200/m³/day capacity. A smaller plant can reach
# US$2,500/m³/day capacity.»
#
# Nuestras dos plantas son PEQUEÑAS en esa escala: 0.1 m³/s son 8.640 m³/día y
# 0.3 m³/s son 25.920, mientras que el "large scale" del paper son 100.000 o
# más. Por eso se toma 2.000 para la de 0.1 —bajo el techo de 2.500, porque no
# es la más chica posible— y 1.500 para la de 0.3, entre ese techo y el rango
# de gran escala.
#
# QUÉ INCLUYE (mismo §6.2): equipos de proceso y auxiliares, cañerías e
# instrumentación, obras civiles, CAPTACIÓN, descarga de salmuera, edificios,
# caminos y laboratorios. Los costos indirectos —intereses durante la
# construcción, capital de trabajo, fletes, seguros, contingencias, gestión e
# ingeniería— promedian 40 % de los directos. EXCLUYE la conducción hasta el
# centro de consumo, que en este modelo va por el OPEX de 2.300 CLP/m³.
#
# POR QUÉ SUBE RESPECTO DEL CATÁLOGO. Los 5e9 y 12e9 anteriores daban 591 y
# 472 USD por m³/día, entre 3 y 4 veces bajo esta referencia. Con la nueva
# calibración el CAPEX se multiplica por ~3.3, que cae dentro del rango de los
# proyectos chilenos (2.8 a 6.1 veces) y cerca de donde la decisión de
# construir deja de ser abrumadora.
#
# INCERTIDUMBRE. El propio paper advierte que los métodos de estimación tienen
# errores de ±10 a 50 %. Y el único dato chileno de planta pequeña que
# encontré —20 L/s por $2.200 millones, CNR 2021— da 1.299 USD por m³/día, la
# mitad de esta referencia. No se puede conciliar con lo que tengo: puede ser
# un equipo contenerizado, puede excluir captación y obras civiles, o los
# costos chilenos pueden ser menores. Por eso las dos cifras son variables de
# entorno: la sensibilidad cuesta una corrida, no un cambio de código.
CAPEX_ESP_CHICA = float(os.environ.get("DPS_CAPEX_ESP_CHICA", "2000"))
CAPEX_ESP_GRANDE = float(os.environ.get("DPS_CAPEX_ESP_GRANDE", "1500"))
SEGUNDOS_POR_DIA = 86400.0


def _capex_desde_especifico(q_m3s: float, usd_por_m3dia: float) -> float:
    """USD por m³/día de capacidad → CLP totales de esa planta."""
    return usd_por_m3dia * q_m3s * SEGUNDOS_POR_DIA * USD_CLP_RATE


CAPEX_REF_DESAL = _capex_desde_especifico(Q_REF_DESAL, CAPEX_ESP_CHICA)
_C2 = _capex_desde_especifico(_Q2, CAPEX_ESP_GRANDE)

# UNA SOLA FUENTE DE VERDAD. El catálogo de arriba conserva los 5e9 y 12e9 con
# que se corrió hasta el 2026-11-21, y la ruta de capacidad continua usa la
# calibración nueva. Si se dejaran distintos, una corrida del catálogo y una de
# capacidad continua no serían comparables y la diferencia se leería como
# efecto del diseño cuando sería solo el precio. Por eso el catálogo se
# reescribe con la misma calibración.
#
# DPS_CAPEX_LEGADO=1 devuelve los valores viejos, para REPRODUCIR las corridas
# anteriores a este cambio. No usarlo para resultados nuevos.
CAPEX_LEGADO = os.environ.get("DPS_CAPEX_LEGADO", "0") == "1"
CAPEX_CATALOGO_PREVIO = {"act_desalacion_costera": 5.0e9,
                         "act_desalacion_completa": 12.0e9}
if not CAPEX_LEGADO:
    ACTION_INFRA_PARAMS["act_desalacion_costera"]["capex_clp"] = CAPEX_REF_DESAL
    ACTION_INFRA_PARAMS["act_desalacion_completa"]["capex_clp"] = _C2
ESCALA_EXP_DESAL = float(os.environ.get(
    "DPS_ESCALA_EXP",
    str(math.log(_C2 / CAPEX_REF_DESAL) / math.log(_Q2 / Q_REF_DESAL))))
# F y v de la forma afín, despejados de los mismos dos puntos.
CAPEX_FIJO_DESAL = float(os.environ.get(
    "DPS_CAPEX_FIJO",
    str((CAPEX_REF_DESAL * _Q2 - _C2 * Q_REF_DESAL) / (_Q2 - Q_REF_DESAL))))
CAPEX_VAR_DESAL = float(os.environ.get(
    "DPS_CAPEX_VAR",
    str((_C2 - CAPEX_REF_DESAL) / (_Q2 - Q_REF_DESAL))))
LEAD_DESAL = ACTION_INFRA_PARAMS["act_desalacion_completa"]["construction_lead_years"]

# COSTO FIJO DE CADA AMPLIACION, como fraccion de F.
#
# El cobro por incrementos paga `F + v*q` en el primer escalon y solo `v*dq` en los
# siguientes, o sea trata la ampliacion como si fuera comprar mas membranas. No lo
# es: cada campania de obra tiene movilizacion, ingenieria de detalle, permisos
# sectoriales, empalme y puesta en marcha, y nada de eso escala con el caudal. Si se
# anula, escalonar sale gratis y el modelo prefiere diferir siempre.
#
# Lo que SI se paga una sola vez es el sitio: terreno, captacion, emisario y la
# servidumbre. De los 6.48 MUSD de F esa parte es la mayoritaria, de modo que la
# fraccion que se repite en cada ampliacion esta en el orden de un tercio. Es un
# juicio, no un dato, y por eso es un parametro: la sensibilidad cuesta una corrida.
FRAC_FIJO_AMPLIACION = float(os.environ.get("DPS_FRAC_FIJO_AMP", "0.30"))
CAPEX_FIJO_AMPLIACION = FRAC_FIJO_AMPLIACION * CAPEX_FIJO_DESAL

# PASO MINIMO de ampliacion. Version estructural del costo fijo de arriba: si cada
# campania de obra tiene un costo que no escala con el caudal, ampliar de a poco es
# irracional, y permitirlo solo deja que el ruido de la sigmoide haga trepar la
# capacidad por azar a lo largo de las 66 decisiones. 20 L/s es del orden de un
# modulo contenedorizado de osmosis inversa.
Q_PASO_MIN_DESAL = float(os.environ.get("DPS_Q_PASO_MIN", "0.020"))   # m3/s

# PASO MAXIMO de ampliacion. Lo contrario del anterior y por un motivo distinto:
# el minimo evita obras ridiculamente chicas, el maximo evita que la planta
# crezca de golpe. Es una restriccion de CALENDARIO DE OBRA, no de costo.
#
# Sin el, la red salta de 25 a 70 L/s en un solo compromiso y la espera minima
# entre campanias deja de significar nada: paga una sola vez el fijo, espera una
# sola vez los 5 anios y queda con la planta terminada. Con el fijado en 15 L/s
# la capacidad solo puede recorrer 10 -> 25 -> 40 -> 55 -> 70, y cada escalon
# cuesta su propia campania y su propia espera, que es lo que vuelve informativa
# la decision de CUANDO ampliar.
#
# Por omision no hay limite —None— para no alterar ninguna corrida anterior: el
# experimento del Acuerdo decretado y el de la planta chica corrieron sin esto.
_pm = os.environ.get("DPS_Q_PASO_MAX", "").strip()
Q_PASO_MAX_DESAL = float(_pm) if _pm else None
del _pm
if Q_PASO_MAX_DESAL is not None and Q_PASO_MAX_DESAL < Q_PASO_MIN_DESAL:
    raise SystemExit(
        f"DPS_Q_PASO_MAX ({Q_PASO_MAX_DESAL*1000:.0f} L/s) es menor que "
        f"DPS_Q_PASO_MIN ({Q_PASO_MIN_DESAL*1000:.0f} L/s): ninguna ampliacion "
        "seria posible y la planta quedaria congelada en su tamanio inicial "
        "sin que nada lo advierta durante la corrida.")

# TOPE DEL PRIMER COMPROMISO. La planta no puede nacer grande: el primer escalon
# se limita a este caudal y de ahi en adelante puede crecer hasta Q_MAX_DESAL
# pagando el fijo de campania mas el variable del tramo nuevo.
#
# Es la estructura escalonada que el diseno pedia desde el principio —la planta
# chica primero y despues la decision de cuando ampliar— impuesta como restriccion
# en vez de esperar que la busqueda la descubra. Sin el tope, la politica puede
# comprometer 300 L/s en 2027 y la pregunta de la ampliacion no se llega a
# plantear nunca.
Q_INICIAL_MAX_DESAL = float(os.environ.get("DPS_Q_INICIAL_MAX", "0.100"))  # m3/s

# ESPERA MINIMA entre campanias de obra, en anios. Sin ella la red compromete los
# primeros 100 L/s y amplia en la decision siguiente —medido: a los 6 meses—, lo
# que no es una secuencia de inversion sino una sola obra partida en dos.
#
# El reloj corre desde el COMPROMISO anterior, no desde la puesta en servicio. Con
# lead 3 y espera 5, un compromiso en 2027 entra en servicio en 2030 y el siguiente
# se puede comprometer en 2032, o sea con dos anios de operacion a la vista.
# Medirlo desde la puesta en servicio lo correria a 2035 y es un cambio de una
# linea si se prefiere esa lectura.
ESPERA_MIN_AMP_ANIOS = float(os.environ.get("DPS_ESPERA_MIN_AMP", "5.0"))

# PLANTA YA INSTALADA EN BASE_YEAR, en m3/s. Con 0 —la omision— el horizonte
# arranca sin obra, que es como se corrio todo hasta el experimento de la planta
# chica. Con 0.01 hay una desaladora operando desde la primera decision sin
# haber sido decidida: infraestructura dada, pero cuyo CAPEX se cobra igual,
# porque el modulo de costos integra el cummax de la capacidad disponible y el
# primer escalon aterriza en t = 0.
#
# No es un parametro de la politica sino del mundo, y por eso vive aca: la
# politica decide que hacer ENCIMA de esa planta, no si existe.
CAP_INICIAL_DESAL = float(os.environ.get("DPS_CAP_INICIAL", "0.0"))

# TOPE DE SPI12 PARA EL ACUERDO. Con un valor, el Acuerdo solo puede activarse
# cuando el SPI12 observado esta POR DEBAJO de el; la politica conserva la
# libertad de no activarlo estando seco, pero no la de activarlo estando humedo.
#
# Es una restriccion de ADMISIBILIDAD, no de optimalidad. La red libre de 42
# pesos redescubrio "el Acuerdo siempre encendido" —su salida no cruza 0.5 en
# ningun punto del rango de SPI—, que como instrumento no es condicional y no es
# lo que el decreto habilita. Con el tope en -1.04 la region de activacion queda
# contenida en la del decreto y la comparacion pasa a ser entre dos reglas que
# un regulador podria firmar.
#
# `None` (la omision) deja la red libre, que es la corrida de referencia.
_t = os.environ.get("DPS_ACUERDO_TOPE_SPI12", "").strip()
ACUERDO_TOPE_SPI12 = float(_t) if _t else None
del _t

# UN OBSERVABLE POR ACCION. Con 0 —la version por omision— la red es totalmente
# conectada y cada observable alimenta las dos decisiones; con 1 se separa en dos
# subredes disjuntas, el indice corto gobernando el Acuerdo y el largo la obra,
# que es la asignacion de la tabla de la minuta del 19/11 y la mas comparable con
# la norma vigente, donde un indice gatilla un instrumento.
DPS_ESTADO_SEPARADO = os.environ.get("DPS_ESTADO_SEPARADO", "0") == "1"

# ENVOLVENTE MONOTONA EN EL EJE DE SEQUIA.
#
# La red es libre de aprender una BANDA: comprar agua de riego entre SPI-12
# -2,3 y -0,8 y dejar de comprar POR DEBAJO de -2,3. Eso no tiene lectura
# fisica —si se compra con sequia moderada, con mas sequia hay que comprar
# igual o mas— y es un artefacto de dos unidades tanh que se saturan con
# signos opuestos.
#
# Con esta opcion la decision pasa por su envolvente monotona:
#
#     pi_mono(s) = max  pi(s')   sobre los estados s' MAS HUMEDOS que s
#
# o sea, lo que la regla hace con sequia moderada es un PISO para lo que hace
# con sequia extrema. Quita el borde de abajo y NO toca el de arriba, que es
# donde el optimizador ajusto el compromiso entre costo y empleo.
#
# Se aplica a la decision, no a los pesos. Anular pesos a posteriori
# (`reparar_monotona.py`) tambien sube el umbral superior y saca a la politica
# de su optimo; esto solo AGREGA accion en la cola seca, que en el ensamble es
# el 4,9 % de las decisiones y donde ninguna politica compraba.
#
# El eje de cada palanca es el observable que le corresponde: el indice corto
# para el acuerdo y el largo para la desaladora.
DPS_ENVOLVENTE_MONOTONA = os.environ.get("DPS_ENVOLVENTE_MONOTONA", "0") == "1"

# CAJA DE BUSQUEDA. `LIM_PESO` es la de siempre; `LIM_SESGO`, si se define,
# acota SOLO los sesgos b1 y b2. Ver la nota en `Prob.__init__`: con la caja
# unica los sesgos saturan las unidades ocultas y las vuelven constantes.
LIM_PESO = float(os.environ.get("DPS_LIM_PESO", "3.0"))
_ls = os.environ.get("DPS_LIM_SESGO", "")
LIM_SESGO = float(_ls) if _ls else None

# EPSILONS de eps-NSGA-II, en las unidades de CADA objetivo optimizado y en su
# mismo orden. Vacio -> NSGA-II simple, dominancia estricta.
#
# Con dominancia estricta el frente se llena de puntos que no son decisiones
# distintas: el filtro posterior sobre los frentes de planta acotada colapso
# 100 politicas a 23-32 con tolerancias de 10 mil m3, 0,5 MUSD y 50 jornadas.
# Darselas al buscador evita gastar presupuesto en poblarlas.
_eps = os.environ.get("DPS_EPSILONS", "").strip()
EPSILONS_DPS = [float(x) for x in _eps.split(",")] if _eps else None
ENVOLVENTE_EJE = {"act_acuerdo": "spi_12",
                  "act_desalacion_completa": "spi_48"}
# Hasta donde se mira en el lado humedo, y con cuantos puntos. El SPI del
# ensamble no pasa de +2,3; +4 deja margen sin costar nada apreciable.
ENVOLVENTE_TOPE, ENVOLVENTE_PUNTOS = 4.0, 25


def capex_desal(q_m3s: float) -> float:
    """CAPEX en CLP de una desaladora de `q_m3s`. Cero bajo Q_MIN_DESAL.

    OJO: no es lineal ni homogénea, de modo que el costo de AMPLIAR de q1 a q2
    es `capex_desal(q2) - capex_desal(q1)` y no `capex_desal(q2 - q1)`. Esa
    diferencia es justamente el ahorro de reutilizar las obras fijas, y quien
    cobra los incrementos (cost_calculator) ya la calcula así.
    """
    if q_m3s is None or q_m3s < Q_MIN_DESAL:
        return 0.0
    if CAPEX_FORMA_DESAL == "potencia":
        return CAPEX_REF_DESAL * (q_m3s / Q_REF_DESAL) ** ESCALA_EXP_DESAL
    return CAPEX_FIJO_DESAL + CAPEX_VAR_DESAL * q_m3s

# ─── Umbrales / criterios de objetivos ─────────────────────────────────────
J5_FAILURE_THRESHOLD_FRAC = 0.10   # semana en falla si Unmet/Demand > 10%

# J5 se separó en dos porque medían cosas distintas y ninguna discriminaba:
#   J51 = promedio ENTRE PUEBLOS de sus semanas en falla (cronicidad)
#   J52 = peor año, deficit/demanda de la cuenca (severidad del extremo)
# La version anterior sumaba el deficit de todos los pueblos y lo comparaba
# con un umbral ABSOLUTO de 100 m3/semana = 0.27% de la demanda: bastaba que
# UN pueblo fallara un poco para marcar la semana, y el conteo se saturaba.
J51_THRESHOLD_FRAC = 0.10          # pueblo en falla esa semana si unmet/dem > 10%

# ─── Ensamble climático del DPS ────────────────────────────────────────────
# Lista EXPLÍCITA de runs climáticos. Si está vacía, scenario_builder los elige
# solo, repartiendo por precipitación total acumulada.
#
# La selección automática tenía dos problemas:
#   1. Reparte sobre el ORDEN de precipitación, no sobre su distribución, y como
#      el extremo seco es un outlier el reparto queda torcido: los 5 climas
#      caían en los percentiles 0, 24, 47, 58 y 91 (dos casi pegados, y el 9%
#      más húmedo sin representar).
#   2. Mezcla proyecciones GCM con sequías SINTÉTICAS sin distinguirlas. El
#      ancla seca terminaba siendo una sequía de 30 años al 87% de severidad
#      (22.8 mm/año), que no es un clima sino un test de estrés — y como la
#      robustez es media + λ·std, ese escenario domina la desviación.
#
# Ensamble vigente: 9 climas, todos >= 110 mm/año.
#   5 series GCM puras cubriendo 127-248 mm/año (son las UNICAS disponibles:
#     5 modelos x 2 SSP, y solo 8 superan el piso)
#   4 con sequía impuesta de duración 10 años -> secuencias seco/húmedo con
#     recuperación, en vez de un desplazamiento permanente
#
# El run 555 (111 mm/año, racha de 21 años secos) queda FUERA a propósito: se
# reserva para el test de robustez posterior sobre el frente ya obtenido.
# Dos conjuntos, seleccionables con DPS_CLIMATE_SET.
#
#   "gcm"    (por omisión): las 8 proyecciones GCM SIN sequía impuesta. Optimizar
#            sobre futuros plausibles y dejar los severos para la verificación
#            separa dos preguntas que conviene no mezclar: si la política es buena
#            bajo lo esperable, y si además aguanta lo excepcional. Con sequías
#            dentro de la optimización, el frente se desplaza hacia políticas que
#            sobreconstruyen para un escenario que puede no ocurrir.
#   "mixto"  el conjunto anterior: 5 GCM + 4 sequías impuestas de 10 años.
#
# Precipitación media anual medida sobre 2014-2060 en las 6 subcuencas.
DPS_CLIMATE_RUNS_GCM = [
    0,    # 130.5 mm/año  CV 56%  NESM3/ssp585         - el más seco
    45,   # 158.4 mm/año  CV 39%  NESM3/ssp245         - seco y estable
    63,   # 184.5 mm/año  CV 47%  MPI-ESM1-2-LR/ssp245
    9,    # 184.8 mm/año  CV 58%  EC-Earth3-Veg/ssp585 - la mayor dispersión
    27,   # 201.0 mm/año  CV 41%  MPI-ESM1-2-LR/ssp585
    18,   # 202.0 mm/año  CV 53%  ACCESS-CM2/ssp585
    36,   # 216.3 mm/año  CV 47%  AWI-CM-1-1-MR/ssp585
    54,   # 234.1 mm/año  CV 46%  ACCESS-CM2/ssp245    - el más húmedo
]

DPS_CLIMATE_RUNS_MIXTO = [
    0,    # 130.5 mm/año  NESM3/ssp585
    45,   # 158.4 mm/año  NESM3/ssp245
    9,    # 184.8 mm/año  EC-Earth3-Veg/ssp585
    27,   # 201.0 mm/año  MPI-ESM1-2-LR/ssp585
    54,   # 234.1 mm/año  ACCESS-CM2/ssp245
    779,  # sequía sev 0.83 dur 10 desde 2040
    693,  # sequía sev 0.85 dur 10 desde 2040
    882,  # sequía sev 0.70 dur 10 desde 2035
    526,  # sequía sev 0.72 dur 10 desde 2025
]

# Las 8 GCM cubren el rango de MEDIAS (130.5 a 234.1 mm/año) pero ninguna trae una
# sequía sostenida severa: su peor década va del 60.6% al 84.9% de su propia media,
# mientras las cuatro sintéticas bajan al 17.9%-48.4%. Un índice de sequía no puede
# demostrar su valor en mundos donde no hay sequías graves que detectar, así que
# concluir "el SPI12 no aporta" sobre el conjunto GCM sería una conclusión sobre el
# ensamble y no sobre la cuenca. Este conjunto cubre las dos cosas: el rango de
# medias y el de persistencia.
DPS_CLIMATE_RUNS_GCM_SEQ = DPS_CLIMATE_RUNS_GCM + [526, 693, 779, 882]

# Conjunto REDUCIDO de 4 climas, para cruzar con el eje de demanda y mantener 12
# mundos sin encarecer cada evaluación (ver DPS_SOW_POP_SET más abajo). Los
# cuatro se eligen para cubrir las DOS dimensiones que importan —rango de medias
# y rango de persistencia— con el mínimo de mundos:
#
# Medias y peor década móvil MEDIDAS sobre el horizonte de decisión (2027-2060),
# no sobre la serie completa — por eso difieren de los comentarios de
# DPS_CLIMATE_RUNS_GCM, que son medias del registro entero:
#
#   run    mm/año    peor década    por qué está
#     0     126.7    1.59 mm/sem    la media más seca del catálogo
#     9     204.1    2.64 mm/sem    la mayor dispersión interanual (CV 58%)
#    54     247.5    4.21 mm/sem    la media más húmeda del catálogo
#   779       —      0.59 mm/sem    la peor persistencia (19% de su propia media)
#
# Sin el 779 el conjunto no tiene ninguna sequía sostenida y un índice de sequía
# no tendría nada que detectar; sin el 0 y el 54 no cubre el rango de medias.
#
# NO HAY MUNDOS MÁS HÚMEDOS QUE EL 54. El catálogo completo (RunIDs_Q_full.csv,
# 1036 runs) tiene sólo 8 runs climáticos limpios —sin acciones, sin sequía
# sintética, área y población base— y son exactamente los 8 de
# DPS_CLIMATE_RUNS_GCM: AWI-CM-1-1-MR/ssp245 y EC-Earth3-Veg/ssp245 nunca se
# simularon. El 54 con 247.5 mm/año ya está POR ENCIMA de la media histórica
# 1989-2020 (223.2) y empata con el período húmedo 1989-2009 (250.0), así que
# sirve como mundo húmedo de referencia. Un mundo más húmedo exigiría correr WEAP
# y además dejaría al MLP extrapolando fuera de su rango de entrenamiento, donde
# no hay medida de fidelidad.
#
# El cruce con las tasas de población da los dos extremos que hacen falta para
# que exista valor de opción: (54, 0.5%) es el mundo húmedo y de demanda baja,
# donde esperar y usar sólo el Acuerdo —que es reversible, CAPEX cero— debería
# ser óptimo; (0, 1.5%) es el seco y de demanda alta, donde hay que comprometer
# capacidad temprano.
DPS_CLIMATE_RUNS_GCM4 = [0, 9, 54, 779]

_SETS = {"gcm": DPS_CLIMATE_RUNS_GCM, "mixto": DPS_CLIMATE_RUNS_MIXTO,
         "gcm_seq": DPS_CLIMATE_RUNS_GCM_SEQ, "gcm4": DPS_CLIMATE_RUNS_GCM4}
_SET = os.environ.get("DPS_CLIMATE_SET", "gcm").lower()
if _SET not in _SETS:
    raise SystemExit(f"DPS_CLIMATE_SET='{_SET}' no válido: usa "
                     f"{', '.join(_SETS)}.")
DPS_CLIMATE_RUNS = _SETS[_SET]

# ─── Métrica de robustez sobre el ensamble ─────────────────────────────────
# `media + λ·desviación` castiga la dispersión en LOS DOS sentidos: una política
# que en algunos mundos resulta mucho MEJOR de lo esperado recibe el mismo castigo
# que una que resulta mucho peor. La variabilidad favorable no es un riesgo.
#
# `semidesv` cuenta solo los escenarios por encima de la media, o sea solo el lado
# malo:   sqrt( (1/N) · Σ max(0, x_i − μ)² ).
#
# No hace falta distinguir por objetivo: el cambio de signo de J1 y J3 ocurre ANTES
# de agregar, de modo que los siete llegan en convención de minimización y «malo»
# es siempre la cola superior.
#
# OJO con λ: para una distribución simétrica la semi-desviación vale ~σ/√2, así que
# λ=1 con `semidesv` penaliza bastante menos que λ=1 con `desv`. Para una fuerza
# comparable hay que usar λ≈1.4.
DPS_ROBUSTEZ = os.environ.get("DPS_ROBUSTEZ", "semidesv").lower()
if DPS_ROBUSTEZ not in ("semidesv", "desv"):
    raise SystemExit(f"DPS_ROBUSTEZ='{DPS_ROBUSTEZ}' no válido: 'semidesv' o 'desv'.")

# ─── Ensamble de UNA sola incertidumbre ────────────────────────────────────
# Con DPS_SOW_SOLO_CLIMA=1 el ensamble deja de cruzar clima x población x área y
# pasa a ser un escenario por clima, con población y área FIJAS. Sirve para
# atribuir todo lo que se mueve al clima, sin que los otros dos factores confundan
# la lectura.
#
# Va por variable de entorno y se resuelve DENTRO de build_scenarios a propósito:
# si cada módulo tuviera que pasar el corner, bastaría olvidarlo en uno para que
# ese experimento corriera sobre otro ensamble sin que nada fallara, y los
# objetivos no serían comparables entre experimentos.
DPS_SOW_SOLO_CLIMA = os.environ.get("DPS_SOW_SOLO_CLIMA", "0") not in ("0", "", "false")
SOW_SOLO_CLIMA_POP = float(os.environ.get("DPS_SOW_POP", "0.02"))
SOW_SOLO_CLIMA_AREA = float(os.environ.get("DPS_SOW_AREA", "0.85"))   # -15%

# ─── Crecimiento poblacional como EJE DE INCERTIDUMBRE ─────────────────────
# `DPS_SOW_SOLO_CLIMA=1` deja la población FIJA en SOW_SOLO_CLIMA_POP (2% anual)
# en todos los mundos, y eso ELIMINA la decisión que el DPS debería tomar. Medido
# sobre el caso base de no hacer nada con los 12 mundos de `gcm_seq`:
#
#   crecimiento   J2 déficit   CV entre mundos   J52 peor año   rango de J52
#        0.0%      0.38 Mm3         34%              0.03        0.02-0.07
#        0.5%      1.89 Mm3         20%              0.11        0.08-0.17
#        1.0%      5.36 Mm3         11%              0.23        0.21-0.25
#        1.5%      9.94 Mm3          7%              0.34        0.31-0.37
#        2.0%     15.47 Mm3          6%              0.45        0.41-0.52
#
# El umbral de falla es 10% de déficit sobre demanda (J5_FAILURE_THRESHOLD_FRAC).
# Solo al 0.5% el umbral cae DENTRO del rango del ensamble: hay mundos donde no
# construir cumple y otros donde no, que es la condición necesaria para que
# exista valor de opción. Al 1% o más TODOS los mundos fallan, y de ahí sale que
# la política óptima comprometa capacidad en 2027 en 71 de 72 trayectorias y que
# la prueba de adaptación diera resultado negativo en las tres semillas. El CV
# entre mundos cae de 34% a 6%: la demanda determinista ahoga la señal climática.
# (Explica también J6: su CV de 0.4% es SATURACIÓN por el bombeo que impone la
# demanda al 2%, no un defecto del indicador; a crecimiento cero tiene CV 2.4%.)
#
# Con `DPS_SOW_POP_SET` el crecimiento pasa a ser un eje: el ensamble es el
# PRODUCTO climas × tasas. Con el conjunto `gcm4` y tres tasas quedan 12 mundos,
# los mismos que antes, así que el costo por evaluación no cambia:
#
#   $env:DPS_CLIMATE_SET='gcm4'; $env:DPS_SOW_POP_SET='0.005,0.010,0.015'
#
# Vacío (por omisión) mantiene el comportamiento anterior de una tasa única, para
# que las corridas viejas sigan reproduciéndose.
_POP_SET = os.environ.get("DPS_SOW_POP_SET", "").strip()
SOW_POP_RATES = ([float(x) for x in _POP_SET.replace(";", ",").split(",") if x.strip()]
                 if _POP_SET else [])
if SOW_POP_RATES and not all(0.0 <= r <= 0.10 for r in SOW_POP_RATES):
    raise SystemExit(f"DPS_SOW_POP_SET='{_POP_SET}': las tasas van en fracción "
                     f"anual (0.005 = 0.5%), no en porcentaje.")

# ─── Diseño de estados del mundo (SOW) ─────────────────────────────────────
# Tres incertidumbres, las mismas del diseño experimental de WEAP:
#   clima (DPS_CLIMATE_RUNS), crecimiento poblacional y cambio de uso de suelo.
#
# Antes eran 3 "corners" (HIGH/MID/LOW) que CONFUNDÍAN población y área: LOW
# bajaba el crecimiento a 2% Y reducía el área a la mitad al mismo tiempo, así
# que no se podía atribuir un efecto a un factor. Además el área solo tomaba dos
# valores (1.00 y 0.50) de los seis que tiene el diseño de WEAP.
#
# Un factorial completo 9 climas x 3 poblaciones x 4 áreas son 108 escenarios
# (226 h con 4000 evaluaciones). En su lugar se usa un diseño BALANCEADO: cada
# clima se combina con demandas distintas, y cada nivel de cada factor aparece
# el mismo número de veces. Con 27 escenarios —el mismo costo que antes— se
# cubren las 12 combinaciones población x área.
POP_LEVELS = {"2%": 0.02, "3%": 0.03, "5%": 0.05}       # los 3 del diseño WEAP
AREA_LEVELS = {"-50%": 0.50, "-15%": 0.85, "0%": 1.00, "+20%": 1.20}
DPS_N_SOW = 27      # 27 -> 56 h con 4000 evals | 36 -> 75 h (balance perfecto)

# ─── Estado que observa la política del DPS ────────────────────────────────
# Fuente unica de verdad para N. Antes el 4 estaba repetido en tres archivos
# (pipe_problem, pipe_simulation) y desincronizarlos rompe el tamaño de P.
#
# NO incluye el calendario a proposito. Con year_idx como entrada, NSGA-II
# puede codificar cronogramas de lazo ABIERTO ("construir en el año 5") en vez
# de reglas de lazo cerrado ("construir si el acuífero baja de X"), que es
# justamente lo que un Direct Policy Search busca demostrar.
# ─── Estado observado por la política ──────────────────────────────────────
# CRITERIO: toda variable del estado debe ser MEDIBLE en la cuenca al momento de
# decidir. Una política de lazo cerrado que dependa de una cantidad que solo
# existe dentro del modelo no es implementable por un operador real.
#
# El estado anterior fallaba ese criterio en tres de sus nueve variables:
#   gw_storage_avg  el almacenamiento agregado de 9 acuíferos es una salida de
#                   MODFLOW, no una medición
#   gw_trend        derivada del anterior
#   agr_unmet_idx   el déficit agrícola agregado no se monitorea sistemáticamente
# y una cuarta, z_coastal, aunque medible con sondas de conductividad, varía solo
# 0.2% sobre el frente: no aporta información para decidir.
#
# El estado nuevo replica lo que un operador SÍ observa: niveles en pozos de
# monitoreo, índices de precipitación acumulada, y sus propios registros de
# servicio (déficit y uso de camiones).
# Red de monitoreo: cinco pozos en cinco acuíferos distintos, de cabecera a
# costa. Se eligieron por KGE del emulador entre los que tienen métrica medida,
# para que la señal del estado sea confiable y no ruido del surrogate.
# Red de monitoreo: TRES pozos, uno por tramo de la cuenca. Se partió de cinco
# y el diagnóstico del smoke test mostró que no aportaban cinco señales: los
# pozos de Q06, Q07 y Q09 correlacionaban entre 0.86 y 0.95 entre sí, de modo
# que tres de las entradas de la política repetían información y solo agregaban
# dimensiones al espacio de búsqueda de NSGA-II. Se conservan los tres menos
# redundantes (correlación cruzada 0.66-0.74), uno por zona hidrogeológica.
POZOS_OBSERVACION = [
    "WF_DepthToWater_m__APR_Q01_Fict_JuntaTilama__Pozo1_15m",     # Q01 cabecera, KGE 0.957
    "WF_DepthToWater_m__APR_Q05_Fict_LosCondores__Pozo1_7m",      # Q05 medio,    KGE 0.815
    "WF_DepthToWater_m__DemAGRO_SHAC_Q09_fict__p_68_35_id17",     # Q09 costa,    KGE 0.973
]

# Dotación de subsistencia, litros por persona y día. Referencia: Howard et al.
# (2020), "Domestic water quantity, service level and health", 2.ª ed., OMS.
#
# NO se usa para acotar el déficit del estado de la política. Se intentó y la
# premisa resultó falsa: en el modelo la población es plana a lo largo del año
# mientras la demanda se triplica en verano, es decir, la población flotante está
# representada como un multiplicador de demanda sobre población residente
# constante. El consumo por habitante real se mantiene en 143 L/día, bajo este
# umbral, de modo que el corte clasificaba como discrecional el agua de
# subsistencia de los visitantes. Se conserva la constante porque el umbral sigue
# siendo el criterio correcto: lo que falta es separar residentes de flotantes.
DOTACION_SUBSISTENCIA_LPD = 200.0

POLICY_STATE_FEATURES = [
    # Índice de nivel subterráneo estandarizado, uno por pozo de monitoreo.
    # Adimensional y con la misma escala que el SPI, de modo que los tres
    # pozos y los dos índices climáticos son directamente comparables entre sí.
    "sgi_1",                 # Q01, cabecera
    "sgi_2",                 # Q05, zona media
    "sgi_3",                 # Q09, costa
    "spi_12",                # precipitación acumulada 52 sem, estandarizada
    "spi_24",                # idem 104 sem: señal climática plurianual
    # J2: déficit de agua potable del último año, relativo a la demanda total.
    # Ver `DOTACION_SUBSISTENCIA_LPD` sobre por qué no se acota a subsistencia.
    "ap_unmet_frac",
    "truck_frac",            # J4: fraccion del suministro que viene en camiones
    "built_desalacion_costera",    # que obras YA existen (irreversibles)
    "built_desalacion_completa",
    "built_nuevo_pozo_a_5km",
]
N_STATE_FEATURES = len(POLICY_STATE_FEATURES)

# Estado anterior, para reproducir corridas previas con DPS_STATE=legacy.
POLICY_STATE_FEATURES_LEGACY = [
    "gw_storage_avg", "gw_trend", "ap_unmet_frac", "truck_frac",
    "agr_unmet_idx", "z_coastal", "built_desalacion_costera",
    "built_desalacion_completa", "built_nuevo_pozo_a_5km",
]
if os.environ.get("DPS_STATE", "").lower() == "legacy":
    POLICY_STATE_FEATURES = POLICY_STATE_FEATURES_LEGACY
    N_STATE_FEATURES = len(POLICY_STATE_FEATURES)

# ─── Qué objetivos OPTIMIZA NSGA-II ────────────────────────────────────────
# Orden en que compute_objectives los devuelve (ver cost_calculator).
OBJECTIVE_NAMES = ["J1_gw_storage", "J2_unmet_ap", "J3_agri_value",
                   "J4_supply_cost", "J51_mean_town_fail",
                   "J52_worst_year_frac", "J6_coastal_salinity",
                   # J7 al FINAL: hay código que indexa 0..6 por posición
                   # (la matriz M de main_robust_weap, los .dat ya escritos).
                   "J7_agri_labor"]

# J1, J6 y J7 salen del conjunto de optimización. J1 y J6 porque sobre el frente
# varían 2.4% y 0.2% respectivamente, o sea no representan un trade-off;
# mantenerlos solo sube la dimensión, y en dimensión alta casi todo queda no
# dominado por efecto geométrico (con 6 objetivos, 428 de 600 soluciones lo
# estaban). J7 (trabajo agrícola) porque mientras el precio del palto sea
# constante es proporcional al término de producción de J3: optimizarlo sería
# contar el mismo trade-off dos veces. Su papel es DISTRIBUTIVO —separar el
# Acuerdo de la desaladora por quién paga y no por cuánto— y para eso basta
# reportarlo sobre el frente.
# SE SIGUEN CALCULANDO: se reportan como diagnóstico sobre el frente final.
OBJECTIVES_OPTIMIZED = ["J2_unmet_ap", "J3_agri_value", "J4_supply_cost",
                        "J51_mean_town_fail", "J52_worst_year_frac"]
# ─── Override por entorno ──────────────────────────────────────────────────
# `DPS_OBJETIVOS` es una lista separada por comas con los nombres EXACTOS de
# OBJECTIVE_NAMES. Existe porque con cinco objetivos NSGA-II pierde presión de
# selección: casi nada domina a nada, y en la corrida del 01-12 las 50
# soluciones quedaron todas en rango 1 sin haber convergido. Bajar a tres
# objetivos REALMENTE en conflicto no abarata la evaluación —se simula igual y
# los ocho se calculan de todos modos— pero devuelve capacidad de ordenar.
#
# Con 'J2_unmet_ap,J4_supply_cost,J7_agri_labor' se cambia además QUE se
# optimiza: entra J7 y sale J3. Es lo correcto si se quiere el conflicto
# distributivo —cuánto empleo cuesta el agua potable— y no el productivo:
# mientras el precio del palto sea constante J3 y J7 miden casi lo mismo, pero
# J7 es el que se mueve (−14,7% contra −0,4% sobre el frente del Acuerdo).
# Optimizar los DOS sí sería contar el mismo trade-off dos veces.
_OBJ_ENV = os.environ.get("DPS_OBJETIVOS", "").strip()
if _OBJ_ENV:
    _pedidos = [o.strip() for o in _OBJ_ENV.split(",") if o.strip()]
    _malos = [o for o in _pedidos if o not in OBJECTIVE_NAMES]
    if _malos:
        raise SystemExit(
            f"DPS_OBJETIVOS: no existe(n) {_malos}. Validos: "
            f"{', '.join(OBJECTIVE_NAMES)}")
    if len(set(_pedidos)) != len(_pedidos):
        raise SystemExit(f"DPS_OBJETIVOS trae repetidos: {_pedidos}")
    if len(_pedidos) < 2:
        raise SystemExit("DPS_OBJETIVOS necesita al menos 2 objetivos")
    OBJECTIVES_OPTIMIZED = _pedidos
OBJECTIVES_DIAGNOSTIC = [o for o in OBJECTIVE_NAMES if o not in OBJECTIVES_OPTIMIZED]
OBJ_OPT_IDX = [OBJECTIVE_NAMES.index(o) for o in OBJECTIVES_OPTIMIZED]
N_OBJECTIVES = len(OBJ_OPT_IDX)

# ─── ε-dominancia (solo la usa main_eps_robust_weap.py) ────────────────────
# Cada ε es la MENOR DIFERENCIA QUE CAMBIARÍA UNA DECISIÓN en ese objetivo.
# Dos políticas que difieren en menos que ε caen en la misma casilla del
# archivo y el archivo conserva una sola: el frente reportado deja de
# distinguir lo indistinguible.
#
# Por qué importa aquí y no es un parámetro cosmético: con 5 objetivos el rango
# de Pareto pierde poder discriminante y la población entera queda no dominada
# —medido sobre iter02: las 5 semillas devolvieron frente de 100 sobre
# población de 100, o sea presión de selección nula—. El archivo ε NO restituye
# esa presión directamente: en platypus la selección sale de la población y el
# archivo solo recibe soluciones. Actúa sobre la búsqueda a través de los
# reinicios, y sobre el resultado dando un frente con resolución declarada.
#
# Calibrados sobre el RANGO REAL de la unión de los 5 frentes de iter02, de modo
# que cada eje quede con resolución comparable (44-71 casillas). Si un ε fuera
# mucho más fino que los otros, ese objetivo dominaría el tamaño del archivo.
#
#   objetivo             rango del frente iter02      ε          casillas
#   J2_unmet_ap          3.80e6 - 2.08e7 m3           2.5e5 m3      ~68
#   J3_agri_value        9.83e9 CLP (~10.0 MUSD)      2.0e8 CLP     ~49
#   J4_supply_cost       7.06e10 CLP (~72 MUSD)       1.0e9 CLP     ~71
#   J51_mean_town_fail   64 - 506 semanas             10 semanas    ~44
#   J52_worst_year_frac  0.116 - 0.683                0.01          ~57
#
# NOTA sobre J1 y J6: siguen fuera del conjunto optimizado. Con ε el argumento
# para excluirlos es más limpio —varían 1.8% y 0.2% sobre el frente, así que
# colapsarían a una o dos casillas y dejarían de generar no dominancia por
# accidente dimensional— pero reincorporarlos exigiría re-derivar sus ε y
# rehacer la comparación, así que se deja para una iteración posterior.
EPSILONS_BY_OBJECTIVE = {
    "J2_unmet_ap":         2.5e5,    # m3 acumulados en el horizonte
    "J3_agri_value":       2.0e8,    # CLP de VAN
    "J4_supply_cost":      1.0e9,    # CLP de VAN
    "J51_mean_town_fail":  10.0,     # semanas en falla por localidad
    "J52_worst_year_frac": 0.01,     # fracción de la demanda anual
    # J7 entra al diccionario porque `DPS_OBJETIVOS` permite optimizarlo. Su
    # rango sobre el frente del Acuerdo va de 4884 a 5860 jornadas/año, o sea
    # 976; con ε=20 son ~49 casillas, el mismo grano que los otros cinco.
    "J7_agri_labor":       20.0,     # jornadas/año
}
# Escala global, para barrer la resolución sin editar el diccionario:
#   DPS_EPS_SCALE=2 -> archivo la mitad de fino, converge antes
EPS_SCALE = float(os.environ.get("DPS_EPS_SCALE", "1.0"))
# J1 y J6 no tienen ε derivado, de modo que con `DPS_OBJETIVOS` se puede pedir
# un conjunto sin ε. Solo lo usa main_eps_robust_weap.py: en vez de impedir la
# importación de todo el config —y con ella cualquier corrida de NSGA-II
# normal—, la lista queda vacía y el que la use se encuentra con el motivo.
_sin_eps = [o for o in OBJECTIVES_OPTIMIZED if o not in EPSILONS_BY_OBJECTIVE]
if _sin_eps:
    EPSILONS = []
    EPSILONS_FALTAN = _sin_eps
else:
    EPSILONS = [EPSILONS_BY_OBJECTIVE[o] * EPS_SCALE
                for o in OBJECTIVES_OPTIMIZED]
    EPSILONS_FALTAN = []

# ─── Caja de referencia del hipervolumen ───────────────────────────────────
# FIJA A PROPÓSITO. El hipervolumen solo es comparable entre checkpoints,
# semillas y algoritmos si la caja de normalización no cambia; si se derivara
# del frente de cada corrida, cada corrida se mediría contra su propia vara y
# los números no se podrían poner en la misma figura.
#
# Convención de MINIMIZACIÓN (J3 ya viene negado desde simulation()).
# HV_MINIMUM es el ideal y HV_MAXIMUM el nadir de referencia. Se fijaron ~30%
# más allá del peor valor observado en la unión de los frentes de iter02, para
# dejar margen a políticas peores que el algoritmo nuevo pueda encontrar.
#
# ADVERTENCIA: platypus DESCARTA (no recorta) las soluciones que caen fuera del
# nadir al calcular HV. Por eso main_eps_robust_weap.py registra cuántas se
# descartan en cada checkpoint: si ese contador deja de ser cero, la caja quedó
# chica y los HV de esa corrida no son comparables con los demás.
HV_MINIMUM = [3.5e6, -4.25e10, 6.7e10,  60.0, 0.10]
HV_MAXIMUM = [2.8e7, -2.90e10, 1.65e11, 700.0, 0.90]

# ─── Calibración de J4 (costo) ─────────────────────────────────────────────
# factor = E[costo_obs] / E[costo_pred] sobre las fuentes de RESPALDO (aducción,
# pozo costero, desal, acuerdo, camiones). Los pozos propios se excluyen: su
# costo es eléctrico y se cancela en el cociente.
#
# El surrogate SUBESTIMA el volumen de respaldo, y el sesgo NO es constante:
# crece con el número de acciones activas (medido en los 113 runs de test del
# modelo iter1_clean_h128):
#
#     acciones activas   n     factor
#            0          14      1.168
#            1          56      1.429
#            2          23      1.535
#           3+          20      2.067
#
# Por eso un ESCALAR único no es neutral al ranking: corregiría bien las
# políticas sin acciones y dejaría subestimadas las de muchas acciones (las
# caras), sesgando al optimizador hacia políticas agresivas. La calibración
# condicional quita ese sesgo diferencial (error mediano de J4: 32% sin
# calibrar -> 20% con escalar -> 16% condicional).
#
# El ORDEN sí lo preserva bien el surrogate: Spearman(costo_obs, costo_pred)
# = 0.83 sobre los 113 runs de test.
#
# Tabla RESIDUAL: se aplica DESPUÉS de la corrección de balance (DPS_BALANCE),
# que ya elimina la mayor parte del sesgo restaurando S + U = k·D. Aplicar la
# tabla antigua encima sería corregir dos veces.
#
# Medido sobre el emulador iter1_fix2050 (época 57), 113 runs de test:
#
#   sin corrección de balance        : sesgo 0.913 -> error 8.9%
#   con corrección de balance        : sesgo 1.005 -> error 4.4%
#
# La tabla residual quedó PLANA. En el emulador anterior el factor crecía
# monótonamente con el número de acciones —{0:1.008, 1:1.081, 2:1.063, 3:1.193},
# hasta 19% de subestimación con tres o más— y esa deriva era el corte en 2050:
# a más acciones activas, más semanas en que X decía "activa" mientras Y no
# entregaba agua. Corregido el dato, los cuatro factores caen dentro del ±2.7%
# de la unidad y la calibración empírica deja de hacer trabajo.
#
# Se conserva la tabla, con los valores nuevos, para no cambiar la interfaz;
# aplicar la ANTIGUA sobre este emulador introduciría un sesgo artificial de
# hasta +19% en el costo de las políticas con más obras, es decir, penalizaría
# construir — justo la decisión central del problema.
#
# Las tarifas usadas son las de UNIT_COST_BY_SOURCE; si esas cambian hay que
# recalcular (la mezcla de fuentes difiere entre observado y predicho, así que
# las tarifas NO se cancelan en el cociente).
# ── Recalibrado para el emulador de iter02 ────────────────────────────────
# Medido sobre los 123 runs de test de _v4_iter02, que cubren el ensamble
# completo (14 / 56 / 25 / 28 runs por grupo):
#
#     grupo   n   mediana   sd
#       0    14    1.039   0.048
#       1    56    1.021   0.077
#       2    25    1.032   0.083
#      3+    28    1.032   0.133
#
# La tabla sigue PLANA y cerca de la unidad: los cuatro grupos difieren en menos
# del 2% entre sí y ninguno se aparta más del 4% de 1.0, muy por debajo de su
# propia dispersión. La calibración empírica apenas hace trabajo —el error
# mediano de J4 pasa de 5.07% a 4.70%— y se conserva por interfaz.
#
# ADVERTENCIA sobre dónde se mide. Sobre las 49 corridas del FRENTE el factor da
# 1.13, no 1.03, porque allí el emulador subestima el costo un 12%. Ese sesgo es
# un efecto de estar FUERA DE DISTRIBUCIÓN, no una propiedad global del modelo:
# aplicar 1.13 a toda la búsqueda sobrecorregiría el ensamble base en ~10% y
# penalizaría artificialmente las carteras que el optimizador recorre para llegar
# al frente. La tabla se ajusta por tanto sobre el test, no sobre el frente.
J4_CAL_BY_NACTIONS = {0: 1.039, 1: 1.021, 2: 1.032, 3: 1.032}   # 3 = "3 o más"

# Compat / override manual: si DPS_J4_CAL está seteado se usa ESE escalar para
# todos los casos (ignora la tabla). Útil para reproducir corridas antiguas.
J4_COST_CALIBRATION = float(os.environ["DPS_J4_CAL"]) if os.environ.get("DPS_J4_CAL") else None


def j4_calibration_factor(n_actions: int) -> float:
    """Factor de calibración de J4 según cuántas acciones están activas.

    `n_actions` = número de acciones ON en la política (0..4). Se agrupa 3+
    porque con 4 acciones hay pocos runs de test para estimar por separado.
    """
    if J4_COST_CALIBRATION is not None:      # override por entorno
        return J4_COST_CALIBRATION
    return J4_CAL_BY_NACTIONS[min(int(n_actions), 3)]

# J6 (salinidad costera) ELIMINADO del problema multiobjetivo: sin zeta (interfaz
# SWI2) la salinidad solo es discriminable de forma gruesa (régimen salino vs
# fresco, con sesgo en escenarios frescos). El riesgo de intrusión queda capturado
# indirectamente por J1 (storage bajo) y J4 (costo de desal/camiones).

# ─── Población y áreas: valores base (escalable con multiplicador) ─────────
POP_GROWTH_RATES = (0.02, 0.05)              # 2% y 5% anual
AREA_MULTIPLIERS = (1.00, 0.85, 0.50)        # sin cambio / -15% / -50%

# ─── Climate (GCMs disponibles) ────────────────────────────────────────────
GCM_LIST = [
    ("MPI-ESM1-2-LR", "ssp585"),
    ("ACCESS-CM2",    "ssp585"),
    ("CanESM5",       "ssp585"),
    ("GFDL-ESM4",     "ssp585"),
]

# ─── Optimizador (Platypus) ────────────────────────────────────────────────
OPTIMIZER_CONFIG = {
    "algorithm":    "NSGAII",        # alternativa: "EpsMOEA"
    "population":   100,
    "evaluations":  20_000,           # exploración inicial; subir para producción
    "n_climate_scenarios": 5,         # escenarios climáticos por evaluación
    "seed":         42,
}

# ─── Sanity / logging ──────────────────────────────────────────────────────
LOG_LEVEL = "INFO"
