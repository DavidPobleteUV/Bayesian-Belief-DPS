# Resumen del ejercicio Quilimarí: emulador + DPS robusto

Documento de re-ingreso. Reúne supuestos, el modelo entrenado con sus resultados de
ajuste, y qué se probó con el DPS con sus supuestos y resultados. Fecha: noviembre 2026.

---

## 1. La cadena de tres eslabones

```
WEAP_2_ZARR                WEAP_HydroMLP_RecursiveGW         Bayesian-Belief-DPS
simulación física    →     emulador (MLP recursivo)     →    búsqueda de política
WEAP–MODFLOW–SWI2            entrena sobre los runs            NSGA-II sobre una
–MaBIA, 900+ runs            normalizados                      policy NN
weap_weekly.zarr             best_model.ckpt                   frente de Pareto
```

El motivo de la cadena es el costo: una corrida WEAP–MODFLOW de 46 años semanales toma
minutos a horas; el DPS necesita decenas de miles de evaluaciones. El emulador sustituye
la física por una red que corre el mismo horizonte en ~0,4 ms por paso.

### Supuestos del modelo de referencia (WMS2Ma)

- Paso **semanal**, horizonte **2014-04 a 2060-03** = **2.392 semanas**.
- Calendario WEAP con **semanas de 8 días** (la semana 39 siempre, y la 48 en bisiestos);
  no se puede usar 604.800 s fijos.
- Pérdidas de agua potable: `Loss Rate` 30 % (Pichidangui 50 %) más `Loss from System`
  30-50 % en los enlaces de pozo propio.
- **Cierre determinista** impuesto sobre el emulador:
  `D/(1 − LossRate) = fuentes + déficit`. Sin esto el balance del emulador no cuadra y
  los costos quedan mal atribuidos.
- Factores de pozo (PumpFactor, SalinityFactor, Z_value, costo de bombeo) se calculan en
  **Python con flopy**, no en WEAP.
- El coeficiente `k` de conversión es **por localidad** (1,51 a 2,10), no la constante
  1,7083 del sistema.

### Catálogo de acciones (K = 4)

| acción | q canónico | CAPEX | lead | vida |
|---|---|---|---|---|
| desaladora costera | 0,10 m³/s | 5.000 MM CLP | 2 años | 25 años |
| desaladora completa | 0,30 m³/s | 12.000 MM CLP | 3 años | 25 años |
| nuevo pozo a 5 km (= pozo costero DOH) | 0,12 m³/s | 1.500 MM CLP | 1 año | 30 años |
| acuerdo de reasignación | 0,025 m³/s por localidad | 0 (administrativo) | 0 | 25 años |

Reglas: la **completa subsume a la costera**; `built` es `cummax`, o sea la construcción
es **irreversible** pero la operación es reversible; el acuerdo no tiene CAPEX, su costo
es el valor agrícola que cede. Las dos acciones de *prorrateo* se eliminaron del catálogo
por no generar mejoras.

### Objetivos: 7 calculados, 5 optimizados, 3 graficados

`compute_objectives()` devuelve siempre los siete, en este orden
(`OBJECTIVE_NAMES`). Todos se evalúan sobre el **horizonte de decisión**, o sea desde
`decision_start_week` en adelante; las 104 semanas de calentamiento quedan fuera.

| J | nombre | qué mide exactamente | unidad | sentido |
|---|---|---|---|---|
| **J1** | `J1_gw_storage` | suma de `SHAC_storage_Acuifero_Q01..Q09_MF_m3`, agregada como el **mínimo** de la serie en el horizonte | m³ | maximizar |
| **J2** | `J2_unmet_ap` | suma acumulada del déficit de agua potable de los pueblos (`AP_UnmetDemand`, clipeado a ≥ 0) | m³ | minimizar |
| **J3** | `J3_agri_value` | **VAN al 10 %** de producción × precio del palto (2.200 CLP/kg, Poblete et al. 2025), año base 2027 | CLP | maximizar |
| **J4** | `J4_supply_cost` | **VAN al 10 %** del costo de abastecer a los pueblos: OPEX de todos los enlaces de transmisión que terminan en un pueblo, más el CAPEX de las obras que la política construye | CLP | minimizar |
| **J51** | `J51_mean_town_fail` | promedio **entre pueblos** del número de semanas en que *ese* pueblo falla (`unmet/demanda > 10 %`) | semanas | minimizar |
| **J52** | `J52_worst_year_frac` | **peor año**: máximo sobre años del déficit anual de la cuenca / demanda anual | fracción | minimizar |
| **J6** | `J6_coastal_salinity` | salinidad media de los 8 pozos costeros AP del acuífero Q09 (Pichidangui 4, ElEsfuerzo 3, Pozo_Costero_DOH 1), derivada del `Z_value` + `z_bot` | adim. | minimizar |

**NSGA-II optimiza cinco** (`OBJECTIVES_OPTIMIZED`): J2, J3, J4, J51, J52. **J1 y J6
salieron del conjunto de optimización** y se reportan como diagnóstico: sobre el frente
varían 2,4 % y 0,2 % respectivamente, o sea no representan un trade-off, y mantenerlos
solo subía la dimensión — con 6 objetivos, 428 de 600 soluciones quedaban no dominadas
por efecto geométrico.

**Las figuras finales usan tres**: J2 déficit, J4 costo, J3 producción agrícola. Fue una
decisión explícita para que las curvas de Pareto sean legibles.

Notas sobre las definiciones que conviene recordar:

- **J5 se partió en dos.** El J5 original contaba las semanas en que la suma del déficit
  de los 8 pueblos pasaba de 100 m³/semana = 0,27 % de la demanda. Bastaba que un pueblo
  fallara un poco para marcar la semana, y el conteo se saturaba en el 93-96 % del
  horizonte, así que no distinguía políticas. J51 mide **cronicidad** sin que la domine
  el pueblo peor servido; J52 mide la **severidad del extremo**, que es por lo que decide
  una sanitaria.
- J51 y J52 **necesitan la demanda**, que en este modelo es *input* y no *target*: hay
  que pasarla desde `X` ya desnormalizada.
- J1 se agrega como **mínimo** y no como media: castiga el peor momento del acuífero, no
  el promedio.
- J4 cobra el CAPEX en el año de primera activación, con `construction_lead_years` y
  `lifetime_years` por obra, y el OPEX por tipo de fuente: pozos regulares a costo
  eléctrico de bombeo (`ρ·g·(profundidad + 10)/η`), nodos de extracción a costo fijo por
  m³ (Aducción 500, Camiones 8.000, Desal 1.500, PozoCostero 1.200 CLP/m³) y el acuerdo
  a 3.500 CLP/m³.
- **Inconsistencia conocida**: `cost_calculator.py` convierte m³/s a m³/semana con
  `SECONDS_PER_WEEK = 604800` fijo, mientras el calendario WEAP tiene semanas de 8 días.
  Son 52 × 7 = 364 días, así que J2 subestima los volúmenes anuales en 0,3-0,5 %. En J51
  y J52 el factor se cancela porque son razones.

---

## 2. El emulador entrenado

### Arquitectura y datos

- **MLP recursivo en cascada**, h = 512, **1.799.091 parámetros entrenables**.
- Entradas `n_x = 523` (incluye precipitación y los *lags* de agua subterránea);
  salidas `n_gw = 318` + `n_surface = 117`.
- La cascada separa **etapa 1 = 6 drivers** y **etapa 2 = 111 variables de asignación**.
- Los *lags* de GW se realimentan: 380 mapeos columna→columna.
- Split por `run_id`: **826 runs de entrenamiento, 123 de test**, estrategia temporal
  alternada. 5.782 muestras de train, 826 de validación.
- Checkpoint vigente: **`iter02` h512**, `val_loss ≈ 0,0347` (época 49; la curva quedó
  plana entre la 42 y la 68). El `h256` de `iter01` quedó archivado en
  `data_weap/iter01_h256/`.

El `WF_SalinityFactor` se **sacó del entrenamiento** porque es función determinista del
`Z_value` y de la geometría del pozo; `J6` se deriva después con `salinity_from_zvalue`.

### Resultados de ajuste a nivel de variable (KGE, mediana por familia)

Lo bueno:

| familia | n | KGE mediana |
|---|---|---|
| almacenamiento por acuífero | 9 | **0,967** |
| evapotranspiración potencial | 6 | 0,965 |
| profundidad al nivel freático | 222 | 0,946 |
| recarga lateral | 9 | 0,943 |
| drenes | 9 | 0,939 |
| flujo inter-acuífero | 13 | 0,918 |
| ET real | 6 | 0,891 |
| enlaces de transmisión | 7 | 0,856 |
| producción agrícola anual | 12 | 0,821 |
| déficit de agua potable | 5 | 0,723 |

Lo malo, y hay que declararlo:

| familia | n | KGE mediana | pbias |
|---|---|---|---|
| riego diario | 12 | **−0,444** | −94,9 % |
| APR_SD_Q05_LosCondores | 3 | −0,338 | +1,0 % |
| APR_SD_Q06_Guanguali | 3 | −0,025 | −2,5 % |
| caudales del río | 9 | 0,360 | −22,8 % |
| APR_SD_Q09_ElEsfuerzo | 4 | 0,406 | −15,8 % |
| déficit agrícola | 6 | 0,601 | +6,0 % |
| recarga areal | 9 | 0,701 | −17,5 % |

El patrón es claro: **el emulador reproduce bien los estados acumulativos**
(almacenamiento, niveles, flujos subterráneos) y **mal las variables intermitentes de
superficie** (riego diario, caudales de río, abastecimiento de localidades pequeñas).

### Resultados de ajuste a nivel de objetivo

Esta es la validación que importa para el DPS, porque el DPS no ve las 435 variables
sino los 7 objetivos. Se re-simularon **49 runs en WEAP** y se comparó contra el emulador:

| objetivo | métrica | error mediano | p90 | máx | % dentro de tolerancia |
|---|---|---|---|---|---|
| J1 almacenamiento | relativo | 1,7 % | 2,8 % | 3,5 % | **100 %** |
| J2 déficit AP | p.p. de demanda | 1,3 % | 2,1 % | 3,8 % | **100 %** |
| J3 valor agrícola | relativo | 2,8 % | 5,4 % | 5,8 % | 86 % |
| **J4 costo** | relativo | **8,9 %** | 11,8 % | 14,6 % | **18 %** |
| J51 semanas de falla | p.p. horizonte | 2,2 % | 4,1 % | 11,7 % | 92 % |
| J52 peor año | p.p. | 2,7 % | 5,1 % | 9,2 % | 86 % |
| J6 salinidad costera | relativo | 0,2 % | 0,3 % | 0,3 % | **100 %** |

**J4 es el eslabón débil**: 8,9 % de error mediano y solo 18 % de los runs dentro de
tolerancia. Se mitigó con una calibración residual por número de acciones activas,
`J4_CAL_BY_NACTIONS = {0: 1.039, 1: 1.021, 2: 1.032, 3: 1.032}`. Lo importante es que
**esa tabla ya es casi plana**: en la versión anterior crecía hasta 1,193 con tres o más
acciones, y ese sesgo penalizaba construir hasta en un 19 %. La planitud actual significa
que el error de costo ya no depende de cuántas obras tenga la política.

### Supuesto de modelación grande: la cascada de despacho

WEAP reparte el agua entre fuentes por **preferencias fijas**, no por costo. El emulador
heredaba eso. Con `DPS_WATERFALL=1` (por omisión) se sustituye por un despacho por
**orden de mérito derivado de las tarifas**, las mismas con que factura
`cost_calculator`. Es un supuesto, no una corrección: representa a un operador que
despacha por costo. Cualquier política del frente que se re-simule en WEAP debe
configurarse con esas mismas tarifas y ese orden de preferencia, o los números no
coinciden.

---

## 3. El DPS: qué es y cómo está montado

### Dos redes distintas, que conviene no confundir

1. El **emulador** (h512, 1,8 M pesos): entrenado, congelado. Predice la respuesta del
   sistema.
2. La **red de política**: una red pequeña cuyos **pesos son el espacio de búsqueda de
   NSGA-II**. No se entrena con gradiente; la evoluciona el optimizador.

### Cómo se construye el vector de acciones

El rollout avanza **paso a paso**. En cada ventana de decisión se arma el vector de
estado, se pasa por la red de política, sus salidas sigmoides se umbralizan en 0,5, se
aplica `cummax` para la irreversibilidad de la construcción, el vector binario resultante
se inyecta en las columnas `act_*` de `X`, y el emulador avanza hasta la ventana
siguiente. Es decir: **la política no se evalúa sobre una serie ya corrida**, se
intercala con la simulación.

- Primera decisión: semana **676 = 2027-04** (`BASE_YEAR = 2027`).
- Ventana de decisión: 33 años (2027-2060), `DECISION_YEARS = 33`.
- La cadencia es configurable (`periodo_decision`): anual en el DPS completo, cada
  **26 semanas** en los experimentos del decreto.

### Tamaños de red usados

| variante | estado → oculta → levers | pesos |
|---|---|---|
| DPS completo | 10 → 14 → 4 | 214 |
| restringido, 1 lever | 1 → 8 → 1 | 25 |
| restringido, 2 levers | 2 → 8 → 2 | 42 |
| cuatro levers | 4 → 8 → 4 | 76 |

### Incertidumbre: el ensamble de mundos (SOW)

Hubo **dos configuraciones** y conviene no mezclarlas al leer resultados viejos:

- **Antigua, 27 SOW**: clima × población × área agrícola.
- **Vigente, 12 SOW solo clima**: población **fija en 2 %**, área agrícola **−15 %**, y
  todo el presupuesto de incertidumbre gastado en clima. Los 12 climas son
  `DPS_CLIMATE_RUNS_GCM_SEQ` = las **8 GCM** (130,5 a 234,1 mm/año de media, CV 39-58 %)
  más **4 sequías sintéticas** (severidad 0,70-0,85, duración 10 años, inicio 2025-2040).

El motivo de las 4 sintéticas está escrito en el propio `config_weap.py` y es una
justificación metodológica que vale conservar: **ninguna de las 8 GCM trae una sequía
sostenida severa** —su peor década va del 60,6 % al 84,9 % de su propia media, mientras
las sintéticas bajan al 17,9-48,4 %—. Un índice de sequía no puede demostrar su valor en
mundos donde no hay sequías graves que detectar, así que concluir «el SPI12 no aporta»
sobre el conjunto GCM sería una conclusión sobre el ensamble, no sobre la cuenca.

### Métrica de robustez

También cambió, y también conviene no mezclar:

- **Antigua**: `media + λ·desviación`, λ = 1. Penaliza la dispersión en ambos sentidos,
  lo que castiga también a las políticas que a veces salen *mejor* de lo esperado.
- **Vigente**: `media + λ·semidesviación`, **λ = 1,4**, con
  `semidesv = sqrt(mean(max(0, x − μ)²))`. El cambio de signo de `J1`/`J3` ocurre **antes**
  de agregar, de modo que la cola superior es siempre el lado malo.

Cada política se simula en los 12 mundos y esos 12 resultados se colapsan en uno por
objetivo. **La incertidumbre climática vive dentro del punto**, y por eso un caso de
umbral fijo aparece como un punto único en las figuras.

### Índice de sequía

SPI12 y SPI24: gamma ajustada a acumulaciones móviles de 52 y 104 semanas con `floc=0`.
Registro de referencia 1989-04-02 a 2020-03-26 = 1.612 semanas, 31 años-agua,
223,2 mm/año. En el modo **móvil** la gamma se re-ajusta cada 10 años usando los 30 años
anteriores; el umbral en unidades de SPI no cambia, lo que cambia es a qué milímetros
corresponde ese umbral.

---

## 4. Qué se probó con el DPS

### 4.1 Frente completo (línea base del método)

5 semillas × 4.000 evaluaciones, 30,8 h, CV entre semillas **0,3 %**, **290 políticas no
dominadas**. Hipervolumen por Monte Carlo con error propio ~1 %.

Dos hallazgos:

- El frente es **efectivamente bidimensional**: `J1` y `J6` quedan planos.
- Los gatillos de la red responden a **falla de servicio, no a hidrología**. Es decir, la
  política aprendida reacciona al déficit ya ocurrido, no al indicador climático que lo
  anticipa. Ese es justamente el hueco que los experimentos del decreto vinieron a
  interrogar.

### 4.2 El decreto de escasez como regla enumerable

En lugar de optimizar, se **enumeró** la regla del decreto chileno: gatillar «el Acuerdo»
cuando `SPI12 < −1,04`, vigencia 26 semanas, revisión cada 26 semanas (no antes),
renovación si el índice sigue bajo el umbral. Cortes de análisis en 2030/2040/2050.

Cuatro casos, que son **celdas de dos barridos**, no corridas aparte:

| caso | referencia del SPI | umbral |
|---|---|---|
| 1 | histórica fija | fijo en −1,04 (el decreto) |
| 2 | re-estandarizada cada 10 años | fijo en −1,04 |
| 3 | histórica fija | optimizado (curva de 52 celdas, −2,50 a 0,00) |
| 4 | móvil | optimizado |

Después se extendió a los casos 5-8 con la **duración `D` también libre**, donde `D` es a
la vez la vigencia y el período de revisión.

**Resultados del barrido (12 SOW, semidesviación, λ = 1,4):**

| caso | umbral | déficit | costo | agro |
|---|---|---|---|---|
| decreto, ref. fija | −1,04 | 14,15 hm³ | 79,4 e9 CLP | 47,0 e9 CLP |
| mejor costo, ref. fija | ~0,00 | 11,45 hm³ | 66,9 e9 CLP | 44,0 e9 CLP |
| decreto, ref. móvil | −1,04 | 14,70 hm³ | 81,4 e9 CLP | 47,7 e9 CLP |
| mejor costo, ref. móvil | ~0,00 | 12,29 hm³ | 69,4 e9 CLP | 44,9 e9 CLP |

Dos lecturas:

- **El umbral del decreto no es el óptimo de su propia familia.** Aflojarlo hasta ~0
  —o sea, gatillar el acuerdo casi siempre— baja el déficit en 2,7 hm³ y el costo en
  12,5 mil millones, a cambio de 3 mil millones de valor agrícola.
- **La referencia móvil es peor en todo**: más déficit, más costo, y además **más
  dispersa** (18 % de rango entre mundos en déficit, contra 11 % de la fija).

Sobre el ensamble antiguo de 27 SOW, **el umbral, la duración y la cadencia resultaron
inertes**: las curvas en `D` no eran monótonas sino ruido, y los rangos grandes de año de
construcción a umbrales estrictos eran **colapso de cobertura** (solo 5 a 16 de los 27
escenarios llegaban a construir), no adaptación.

### 4.3 DPS restringido: la red que ve solo el SPI12

Misma información que la regla —el SPI12 y las banderas de obra construida—, pero con la
forma funcional libre en vez de un umbral. 5 semillas por variante.

| variante | levers | semillas | políticas ND (3 obj.) | celdas de la regla | regla dominada | red dominada | mejor déficit | mejor costo |
|---|---|---|---|---|---|---|---|---|
| `acuerdo` | acuerdo | 5 | 174 | 93 | **93** | **0** | 8,65 hm³ | 56,8 e9 |
| `acu_costera` | + desal. costera | 5 | 143 | 29 | **29** | **0** | 0,03 hm³ | 36,3 e9 |
| `acu_completa` | + desal. completa | 5 | 175 | 18 | **18** | **0** | 0,00 hm³ | 42,6 e9 |
| `acu_pozo3k` | + pozo 5 km | 5 | 105 | 47 | **47** | **0** | 1,65 hm³ | 52,1 e9 |
| `cuatro` | las cuatro | 5 | 78 | 93 | **93** | **0** | 0,00 hm³ | 35,4 e9 |

**La red domina a la regla en el 100 % de las celdas, en las cinco variantes, sin una
sola dominación inversa.** Con la misma información y el mismo ensamble. Ese es el
resultado central del ejercicio: lo que gana no es más datos, es **forma funcional**.

Tres resultados secundarios:

- **Las opciones forman una escalera perfectamente anidada**: agregar un lever nunca
  empeora el frente.
- **El pozo es dominado como obra única** pero no es inútil: en la variante de cuatro
  levers la red construye **costera + pozo** y **nunca la completa**, llegando a 35,4 e9
  de costo, más barato que cualquier obra sola. El valor del pozo es como complemento.
- Las políticas legibles muestran gatillos del acuerdo **invertidos**
  (contra-cíclicos) respecto de lo que uno esperaría. Con ≤ 4 entradas el umbral se lee
  **exacto**, sin estimación: se evalúa la red sobre una grilla fina de SPI y se lee
  dónde cruza 0,5. La columna de frecuencia marca como degeneradas las reglas que
  activan < 2 % o > 98 % de las decisiones, porque un corte en «SPI > −2,31» parece una
  condición y en la práctica es «siempre».

### 4.4 La variabilidad dentro de cada punto

Con la matriz por escenario guardada (`por_escenario`, forma `(52, 12, 7)`):

- En el umbral del decreto, los 12 mundos van de **12,84 a 14,40 hm³** de déficit (11 %
  de la media) y de **71,62 a 81,56 e9 CLP** (13 %) con referencia fija; de 12,82 a
  15,37 hm³ (18 %) y 72,52 a 83,62 e9 (14 %) con la móvil.
- La banda entre el mejor y el peor mundo **no se estrecha al aflojar el umbral**: las
  dos curvas bajan en paralelo. Aflojar mejora el nivel, no la incertidumbre.
- **El término de riesgo aporta solo 2 a 7 % del valor optimizado** y *cae* al aflojar el
  umbral. Con λ = 1,4 sobre semidesviación, el componente de robustez es casi
  decorativo: manda la media. Si se quiere que la robustez pese en la decisión, hay que
  subir λ bastante o pasar a CVaR del peor cuarto. Evaluar políticas ya existentes con
  otra métrica **no requiere re-correr nada**; re-correr la búsqueda sí, porque la
  métrica es la que guía a NSGA-II.

---

## 5. Limitaciones que hay que declarar en el paper

1. **J4 (costo) es el objetivo peor emulado**: 8,9 % de error mediano, 18 % de runs en
   tolerancia. Mitigado con calibración residual ya plana, pero sigue siendo el número
   más frágil, y es uno de los tres ejes de las figuras finales.
2. **La cascada de despacho es un supuesto**, no una propiedad del modelo de referencia:
   WEAP despacha por preferencias, el DPS por orden de mérito de costos.
3. **Riego diario y caudales de río están mal emulados** (KGE −0,44 y 0,36). No entran a
   los objetivos directamente, pero sí a la cadena que los produce.
4. **El ensamble son 12 mundos, no una distribución**: 8 GCM más 4 sequías sintéticas
   construidas a mano. La elección se justifica (persistencia ausente en las GCM) pero no
   es un muestreo.
5. **La métrica de robustez pesa poco** (2-7 % del agregado). Decir «DPS robusto» con
   λ = 1,4 sobre semidesviación es defendible solo si se reporta esa fracción.
6. El horizonte de decisión depende del checkpoint: con `iter0_900` llega a 2060;
   con el modelo anterior se truncaba en 2050. `TOTAL_WEEKS_MLP`, `DECISION_YEARS` y
   `ANALYSIS_HORIZON_Y` deben moverse juntos.

---

## 6. Dónde está cada cosa

**Código del DPS** (`weap_dps/`):

- `mlp_surrogate.py` — wrapper del checkpoint; `rollout_with_policy(..., periodo_decision)`.
- `main_robust_weap.py` — `RobustPipeWEAP`, la métrica robusta, `objetivos_robustos()`.
- `scenario_builder.py` — arma el ensamble; modo solo-clima.
- `config_weap.py` — constantes, catálogo de acciones, climas, flags de entorno.
- `cost_calculator.py` — J1..J6 desde las salidas denormalizadas.
- `decreto_sequia.py` — **enumeración** de la regla del decreto (`--modo historica|movil`,
  `--indice spi_12|spi_24`, `--rejilla`, `--levers`).
- `dps_restringido.py` — el DPS con estado restringido al SPI12 + banderas.
- `politica_legible.py` — traduce los pesos a reglas en palabras.
- `figura_decreto.py`, `figura_opciones.py`, `figura_casos_acuerdo.py`,
  `figura_variabilidad.py` — las figuras.

**Lanzadores** (raíz): `lanzar_frente.ps1`, `lanzar_restringido.ps1`,
`lanzar_pozo3k.ps1`, `lanzar_cuatro.ps1`, `lanzar_acuerdo_solo.ps1`, `lanzar_sow12.ps1`,
`lanzar_barridos_pe.ps1`. Se lanzan por el **Programador de tareas** (`schtasks`): el
teardown de la aplicación mata el árbol de procesos.

**Resultados**: `runs_weap/restringido/*.dat` (fronts de la red),
`results/decreto_sow12_*.npz` y `results/decreto2_sow12_*.npz` (barridos de la regla),
`results/fig_*.png` (figuras).

**Figuras vigentes**: `fig_casos_acuerdo_sow12.png`, `fig_opciones_comparacion.png`,
`fig_variabilidad_sow12.png`, `fig_decreto_curvas_sow12.png`,
`fig_decreto_frente_sow12.png`.

### Trampas conocidas

- `Tee-Object` y `*>` en PowerShell 5.1 escriben **UTF-16**, lo que rompe los `grep` en
  silencio.
- No re-guardar `Characterization_Q.xlsx` con openpyxl: borra las fórmulas cacheadas y
  rompe el catálogo de acciones.
- Los índices del zarr hay que **remapear por nombre**: solo 73 de 126
  `target_names_surf` coinciden de posición.
- `normalize_zarr` carga todo en memoria (15,5 GB con 900 runs).
- `progreso_nsga.py` da ETA inválido tras un resume: su «transcurrido» viene de un
  *timestamp* de archivo que se reescribe.

---

## 7. Lo que quedó pendiente

- El DPS restringido con **referencia móvil** sobre el ensamble de 12 SOW: preparado en
  `lanzar_restringido.ps1 -modo movil`, pero su tarea encadenada se borró durante el
  cambio de ensamble y nunca se volvió a correr.
- La figura de **curvas de decisión** de la política de cuatro levers: ocho curvas, una
  por combinación de obras construidas. Mostraría gráficamente las reglas que hoy solo
  están en texto.
- Recalcular **CVaR o peor caso** desde las matrices `por_escenario` ya guardadas, para
  reportar la sensibilidad del resultado a la métrica de robustez.
