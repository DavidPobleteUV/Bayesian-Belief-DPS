# Cierre determinista y PumpFactor — estado al 30-09-2026

Medido sobre los DOS zarr de entrenamiento completos, no sobre el frente:
`_v3_900_fix2050` (iter01, 900 corridas) y `_v4_iter02` (iter02, 949 corridas).

## 1. La desaladora no llegaba a Pichidangui

El gate de desalación reservaba la planta **costera** para las localidades de Q09 y
decidía eso con `"Q09" in town`. Las claves de localidad son nombres cortos
—`Pichidangui`, `ElEsfuerzo`—, así que daba `False` en las cuatro y la planta costera
no habilitaba a nadie. En toda política que construyera **solo** la costera,
Pichidangui recibía cero desalación y el faltante íntegro salía por camiones.

La restricción además no existe en WEAP: los ocho enlaces de desalación tienen el mismo
`Maximum Flow Volume`, `If(Max(desalacion_costera, desalacion_completa) > 0, 1, 1e-9)`,
o sea que cualquiera de las dos plantas habilita a cualquier pueblo con 1 m³/s de tubo.

Medido en Pichidangui, 9 corridas dispersas del frente, Mm³ 2027-2060:

| run | costera | completa | desal WEAP | desal cierre antes | después | camiones antes | después |
|-----|---------|----------|-----------|--------------------|---------|----------------|---------|
| 2218 | 0.100 | 0.000 | 27.29 | 0.00 | 28.73 | 24.55 | 0.61 |
| 2230 | 0.100 | 0.000 | 11.90 | 0.00 | 13.85 | 11.79 | 0.16 |
| 2236 | 0.100 | 0.000 | 14.90 | 0.00 | 16.46 | 15.99 | 2.18 |
| 2248 | 0.100 | 0.000 | 12.34 | 0.00 | 14.26 | 12.16 | 0.16 |

Efecto sobre J4, misma muestra de 20 corridas contiguas antes y después:

| | antes | después |
|---|---|---|
| error mediano | 5.8 % | 5.9 % |
| error p90 | **81.2 %** | **8.3 %** |
| sesgo mediano | 1.013 | 0.941 |
| MAD del reparto | 0.750 | 0.278 |

La mediana no se mueve porque la cola de camiones caros inflaba J4 en unas corridas y
compensaba el déficit de suministro en otras.

## 2. J4 sobre los zarr completos

`determ` es la mejor variante en cola, por bastante, en los dos zarr:

| variante | iter01 (900) mediana / p90 | iter02 (949) mediana / p90 |
|---|---|---|
| crudo | 8.9 % / 20.7 % | 9.4 % / 23.5 % |
| escalado | **4.5 %** / 12.0 % | 4.8 % / 13.0 % |
| respaldo | 6.7 % / 20.5 % | 6.3 % / 20.2 % |
| mérito | 9.4 % / 38.9 % | 10.3 % / 38.5 % |
| cierre | 5.4 % / 15.5 % | 5.7 % / 17.9 % |
| pérdidas | 5.3 % / 12.8 % | 5.5 % / 13.8 % |
| **determ** | 4.9 % / **7.9 %** | **5.0 %** / **8.0 %** |

`escalado` gana la mediana por 0.4 puntos pero tiene p90 de 12-13 % contra 8 %, y es un
factor multiplicativo sin contenido físico. `determ` cierra el balance por construcción.

## 3. PumpFactor de los zarr de entrenamiento: corregidos SOLO los potables

Aplicado con `corregir_pumpfactor_zarr.py --solo-potables --escribir` a los dos zarr.
17 pozos potables más el del DOH; 8 bajan de capacidad; cambio medio absoluto 0.2293.
Los que más cambian son los tres de Quilimarí y las dos norias de Pichidangui, que
pasaban de 1.000 plano a 0.37.

Reversible: `--restaurar` con `weap_weekly_merged.zarr.pumpfactor_original.npz`
(7 MB, formato por corrida) junto a cada zarr. Verificado que el respaldo se lee.

### Los 223 pozos agrícolas quedaron INTACTOS, y es una decisión pendiente

Aplicar la corrección a todos bajaba el factor en **153 de 233** pozos y apagaba por
completo 31 agrícolas. La causa es geométrica, no hidrológica: la `Cota del pozo` de
WEAP está sobre el TOP del raster, mediana **+13.3 m** en los agrícolas y **+8.0 m** en
los potables, y esos 31 tienen profundidades de 4.5 a 10.5 m. Su fondo, `Cota − Prof`,
cae *sobre* el terreno del raster, de modo que la fórmula los apaga aunque la napa esté
en la superficie.

Los 17 potables se salvan por tener 20 a 54 m de profundidad, y por eso la validación de
425 pares —que cubrió solo los potables— no lo detectó.

**Lo que falta:** validar el factor agrícola contra WEAP, con
`validar_pumpfactor.py` extendido a una muestra de agrícolas. Requiere el área con
resultados cargados y supervisión, porque consultar `ResultValue` puede disparar un
recálculo. Afecta directo al cupo del acuerdo, que es lo que acaba de quedar funcionando.

## 4. El KGE del PumpFactor era un artefacto del diagnóstico

`diag_reparto.py` reconstruía el factor con `(D − dtw)/(D·U)`, que supone que el TOP del
raster es la cota del pozo. Alineado a la fórmula de WEAP con los parámetros del árbol:

| | antes | después |
|---|---|---|
| KGE mediano | −3.85 | **+0.131** |
| KGE p90 | −0.031 | **+0.550** |
| bajo 0.5 | 97 % | 88 % |

El KGE fuertemente negativo era la fórmula, no el emulador. La razón de medias queda en
0.581 porque la reconstrucción usa los parámetros de WEAP en los 232 pozos mientras la
referencia de los 215 agrícolas sigue siendo la guardada: es el mismo desfase del punto
3 y desaparece cuando se resuelva.

## 5. La corrección del PumpFactor NO exige reentrenar el MLP

Comprobado: el PumpFactor no es ni entrada ni salida del emulador. 0 de las 519
variables de entrada y 0 de los 444 targets (318 GW + 126 superficie) lo contienen; en
`variables_mlp_weekly_filtered.csv` sus 209 filas están como `role=target, Use?=no`. El
modelo predice `WF_DepthToWater_m` (234 columnas) y `WF_Zvalue` (8), y el factor se
reconstruye siempre a partir de la profundidad a la napa.

Por lo tanto la corrección de las columnas `WF_PumpFactor` no cambia ningún dato que el
MLP vea, y tampoco entra en los scalers, que excluyen lo marcado `Use?=no`. El
checkpoint vigente sigue siendo válido: no hay «sesgo heredado de los factores
inflados» que reentrenar. Esto invalida dos pendientes que estaban anotados aquí.

## 6. Evaluación MLP + cierre determinista contra WEAP

Reparto por fuente CONDICIONADO a que la fuente exista en la corrida (la mediana sobre
todas las corridas deja el acuerdo y el pozo costero en cero, porque la mayoría no los
construye). Mm³ acumulados 2027-2060.

**iter01 — `_v3_900_fix2050`, 900 corridas**

| fuente | corridas | WEAP | determ | razón | err med | err p90 |
|---|---|---|---|---|---|---|
| PozosPropios | 900 | 32.62 | 32.03 | 0.981 | 2.3 % | 6.6 % |
| Camiones | 900 | 33.95 | 32.26 | 0.963 | 3.7 % | 7.3 % |
| Desal | 602 | 19.98 | 18.85 | 0.959 | 4.7 % | 10.3 % |
| PozoCostero | 361 | 5.82 | 5.93 | 0.962 | 16.2 % | 100.0 % |
| Acuerdo | 392 | 7.27 | 6.21 | 0.840 | 16.0 % | 26.4 % |
| Déficit | 900 | 20.47 | 19.24 | 0.946 | 5.4 % | 9.0 % |
| **TOTAL servido** | 900 | 81.59 | 78.19 | **0.962** | **3.8 %** | **5.4 %** |

**iter02 — `_v4_iter02`, 949 corridas**

| fuente | corridas | WEAP | determ | razón | err med | err p90 |
|---|---|---|---|---|---|---|
| PozosPropios | 949 | 32.44 | 31.81 | 0.979 | 2.5 % | 6.5 % |
| Camiones | 938 | 33.33 | 31.68 | 0.962 | 3.8 % | 7.7 % |
| Desal | 651 | 21.39 | 19.90 | 0.956 | 5.0 % | 12.3 % |
| PozoCostero | 408 | 6.27 | 6.31 | 1.004 | 15.9 % | 100.0 % |
| Acuerdo | 422 | 7.86 | 6.81 | 0.852 | 14.8 % | 26.0 % |
| Déficit | 935 | 18.97 | 18.04 | 0.945 | 5.5 % | 9.6 % |
| **TOTAL servido** | 949 | 81.95 | 78.82 | **0.962** | **3.9 %** | **5.4 %** |

Detalle por corrida en `eval_determ_vs_weap.csv` junto a cada zarr.

### Condicionar a la ACCION, no a que WEAP entregue

Las tablas de arriba filtran por `volumen de WEAP > 0.01`, y eso mezcla «la obra no
existe» con «existe y una de las dos partes no la despacha», ademas de borrar el caso
peor: el cierre entregando de una obra que WEAP dejo en cero. Condicionando a la bandera
de accion en X y midiendo SOLO las semanas con la compuerta abierta (iter01, 900
corridas):

| fuente | acción ON | ambos >0 | solo WEAP | solo det | ambos 0 | razón | err med | err p90 |
|---|---|---|---|---|---|---|---|---|
| PozosPropios | 900 | 900 | 0 | 0 | 0 | 0.981 | 2.3 % | 6.6 % |
| Camiones | 900 | 900 | 0 | 0 | 0 | 0.963 | 3.7 % | 7.3 % |
| Desal | 616 | 602 | 0 | **14** | 0 | 0.959 | 4.7 % | 10.3 % |
| PozoCostero | 417 | 330 | **31** | **6** | 50 | **0.998** | 15.1 % | 96.5 % |
| Acuerdo | 392 | 392 | 0 | 0 | 0 | 0.840 | 16.0 % | 26.4 % |

Tres cosas que el filtro anterior tapaba:

- El pozo costero pasa de 0.962 a **0.998**: en volumen esta centrado. Su problema es de
  casos —31 corridas donde el cierre da cero y WEAP usa la obra, 6 al revés— y las 50
  corridas donde la obra existe y ninguno la usa NO son error.
- La desalación tiene 14 corridas donde el cierre entrega y WEAP no, un bloque contiguo
  (runs 400-414) que aparece también en el «solo det» del pozo costero: es una familia
  concreta de corridas, no el despacho.
- **El año de operación NO es el problema**: el volumen que WEAP entrega con la
  compuerta del cierre cerrada es cero en 417 de 417 corridas del pozo costero y en 614
  de 616 de la desalación. La compuerta abre cuando debe.

### El pozo costero es la fuente compensadora

El p90 de 96.5 % es SOBRE-entrega: razón p90 1.965 y máximo 4.98. Y correlacionando el
error del pozo costero contra la suma de los errores de las otras fuentes, por corrida:

| | iter01 (330 corridas) | iter02 (377) |
|---|---|---|
| corr con la suma de los otros errores | **−0.611** | **−0.694** |
| corr con el error de desalación | −0.606 | −0.669 |
| error medio del pozo costero | +0.60 Mm³ | +0.94 Mm³ |
| suma de los otros | −3.45 Mm³ | −3.99 Mm³ |

Para El Esfuerzo y Quilimarí el pozo costero está en preferencia 1, antes del acuerdo y
la desalación: si su disponibilidad `q × PF × (1 − SF)` supera la que WEAP realiza, se
lleva agua que en el modelo sale de la desaladora. Con un volumen mediano de 6.23 Mm³
contra 32.6 de los pozos propios, el mismo error absoluto se ve enorme en relativo.

Las corridas 9001/9002/9003 del experimento de despacho son la referencia para acotar
esa disponibilidad: ahí se midió que el pozo costero tiene un techo duro cerca de
21.5 Mm³ y que apenas se mueve cuando entra la desaladora.

### El requerimiento está bien planteado

`k = (neto + unmet)/D` realizado por WEAP, contra el teórico `1/(1 - LossRate)`, sobre
120 corridas:

| localidad | k teórico | k WEAP | unmet WEAP | déficit cierre |
|---|---|---|---|---|
| Guanguali | 1.429 | **1.429** | 0.28 | 0.10 |
| Pichidangui | 2.000 | **2.000** | 3.89 | 7.43 |
| ElEsfuerzo | 1.429 | 1.511 | 6.34 | 4.32 |
| Quilimari | 1.429 | 1.523 | 8.91 | 5.57 |

Coincidencia exacta en las dos localidades sin pérdidas de enlace adicionales, y 6 % por
encima en El Esfuerzo y Quilimarí, que es el gross-up de enlace que `perdidas_weap.csv`
no registra para ellas. El déficit del cierre no está inventado: lo SUBESTIMA un 5 %.

### Aviso de indexación, que costó dos mediciones falsas

Solo **73 de los 126** targets de superficie del emulador están en la misma posición que
en el zarr. Indexar `Z["Y"]` con índices de `target_names_surf` lee la columna equivocada
en 53 de ellos, entre ellas las de `AP_UnmetDemand` —las de enlace sí coinciden—. Eso
produjo un déficit de WEAP falso de 0.48 Mm³ (40x bajo el real), un `k` de 1.107 en
Quilimarí y 144 corridas aparentemente corruptas que no lo están. `diag_reparto.py`
remapea por nombre y nunca estuvo afectado, de ahí que J4 se mantenga.

Siempre: `Y = np.stack([Yz[:, ti[n]] for n in ns], axis=1)`.

## 7. El tope del cupo del acuerdo era un error, y corregirlo mejora el reparto

El cierre acotaba el cupo del SHAC a 25 L/s, pero los 25 L/s son el `Maximum Flow
Volume` de CADA enlace y Q09 tiene cuatro, de modo que WEAP admite hasta 100 L/s desde
ese nodo. Medido sobre las corridas con el acuerdo activo: WEAP entrega desde Q09 hasta
**40.73 L/s**, con p90 de 24.89, y supera los 25 en el **9.7 %** de las semanas. Como
Q09 aporta 6.23 de los 6.6 Mm³ de todo el acuerdo, ahí se perdía el volumen.

Quitado el tope del cupo (el del enlace se mantiene):

| | antes | después |
|---|---|---|
| Acuerdo, razón | 0.840 | **0.921** |
| Acuerdo, error mediano | 16.0 % | **8.0 %** |
| Acuerdo, error p90 | 26.4 % | **12.7 %** |
| J4 determ, error mediano | 4.9 % | 5.2 % |
| J4 determ, sesgo | 0.951 | 0.948 |

El reparto físico se acerca y J4 se aleja 0.3 puntos: el acuerdo es la fuente barata y el
cierre ya costeaba por debajo de WEAP. Se mantiene el cambio porque es una corrección de
la restricción, no un parámetro de ajuste.

Y la capacidad de los pozos NO es la restricción activa: con solo los 189 pozos
agrícolas de geometría sana el cupo de Q09 es de 28.3 Mm³ contra los 6.2 que WEAP cede,
un factor de 4.5. En Q01, Q05 y Q06 el factor va de 22 a 290.

## 8. El techo del pozo costero, medido contra la corrida 9002

9002 es el caso limpio: la única obra es el pozo costero, 120 L/s, sin desaladora ni
acuerdo. Desde 2027:

| | Mm³ | L/s medio | L/s máx |
|---|---|---|---|
| entrega WEAP | 24.47 | 22.77 | 102.00 |
| disponibilidad del cierre | 53.70 | 50.09 | 120.00 |

La disponibilidad es 2.2x la entrega y **nunca se viola** —el máximo de WEAP, 102 L/s,
queda bajo los 120 del techo—, de modo que la fórmula es correcta como cota superior.
WEAP entrega cero el 44.2 % de las semanas y toca el techo solo el 9.4 %.

El problema del pozo costero es entonces de ASIGNACIÓN, no de techo: está primero entre
las fuentes de respaldo de El Esfuerzo y Quilimarí, absorbe todo el residuo del
requerimiento, y con 2.2x de margen nada lo frena cuando el residuo del cierre supera el
de WEAP. De ahí la correlación de −0.61 con el error de la desaladora.

La censura de la cabeza no afecta a este pozo: con `HEAD` real y con
`TOP − DepthToWater` el factor da lo mismo, 0.417, pese a un 59 % de censura.

## 9. El PumpFactor agrícola, validado contra los favoritos de WEAP

Los favoritos `Modflow\Factor de reduccion de bombeo - Agro` y `- APR/APU` publican el
factor que el MODELO usa, pozo a pozo y semana a semana. Exportables con
`src/tools/export_favorito.py` sin re-simular. Validación sobre la corrida 9002:

| grupo | pozos | \|err\| recalculado | \|err\| cabeza censurada | \|err\| guardado | coincide |
|---|---|---|---|---|---|
| potables | 15 | **0.0077** | 0.0217 | 0.2162 | 85 % |
| agrícolas | 222 | **0.0592** | 0.0633 | **0.3531** | 78 % |

**WEAP SÍ apaga los pozos degenerados**: de los 31 con margen geométrico negativo, da
exactamente cero en el 100 % de las semanas en 24, y ninguno tiene factor positivo
siempre. Factor medio de WEAP en ese grupo 0.015, recalculado 0.031, guardado 0.632. El
apagado es real y el dato guardado es el equivocado.

**La cabeza censurada casi no pierde precisión** (0.0633 contra 0.0592 en los agrícolas),
así que el zarr nuevo con `HEAD` mejora el margen pero NO es requisito para corregir los
agrícolas.

### Validación definitiva sobre los 46 años, y corrección aplicada

Repetida con la corrida 9002 re-simulada, su `WF_long` regenerado (`modflow_runner
--scenario_tag S37`) y los favoritos reconfigurados al horizonte completo. El control de
política da diferencia máxima 0.000000 contra la exportación previa, de modo que el
factor y la cabeza son de la misma corrida:

| grupo | pozos | \|err\| recalculado | \|err\| cabeza censurada | \|err\| guardado | coincide |
|---|---|---|---|---|---|
| agrícolas | 222 | **0.0157** | 0.0263 | **0.3229** | 81 % |
| potables | 15 | **0.0077** | 0.0217 | 0.2162 | 85 % |

En los 31 pozos degenerados: WEAP 0.014, recalculado 0.016, guardado 0.631. El peor
error del recálculo en toda la muestra es 0.126 en un pozo; en nueve de los diez peores
el valor guardado es peor, hasta 0.55 contra 0.048.

**Corrección aplicada a los 237 pozos** en los dos zarr de entrenamiento: media del
PumpFactor 0.5819 → 0.3223 en iter01 y 0.5605 → 0.3111 en iter02, con 157 de 237 bajando
de capacidad. Respaldo completo en
`weap_weekly_merged.zarr.pumpfactor_original.npz` (294 y 310 MB); el respaldo anterior de
solo potables quedó como `.pumpfactor_original.solo_potables.npz`.

Los últimos 4 pozos no estaban sin parámetros: tienen columna de PumpFactor pero NO de
`DepthToWater`, porque su napa está en el terreno todas las semanas —entre 0.000 y 0.212
en el WF_long— y el manifiesto descarta las series constantes. Su cabeza es conocida sin
leer nada, `HEAD = TOP`, de modo que se recalculan con `dtw = 0`. Contraste con el
favorito de WEAP: los dos de Q05 pasan de 0.999 a 0.000, que es lo que WEAP publica, y
los dos de Q07 a 0.273 y 0.403. Simétricamente hay 2 pozos con `DepthToWater` y sin
`PumpFactor`, cuyo factor es constante en 0.

Alcance real del cambio: corrige el DATO guardado, no el emulador ni el cierre. El MLP no
usa el PumpFactor (punto 5) y el cierre lo recalcula en vuelo, de modo que esto beneficia
a los diagnósticos y a cualquier análisis que lea `WF_PumpFactor` del zarr.

Detalle por pozo en `results/valida_pumpfactor_favorito.csv`.

### Un error del pipeline que apareció en el camino

`set_weap_action_from_file.py` escribía las cinco entradas de `BRANCH_MAP` sin comprobar
si la columna existe en el archivo de política. Como el set de acciones se redujo a
cuatro al eliminar el prorrateo, dejaba en `Key\RDM\Factor_Prorrateo` un `ReadFromFile`
de `prorrateo_shac`, columna que no existe en ningún archivo —ni el master, ni los 900 de
entrenamiento, ni los del experimento—, y WEAP abortaba el cálculo con un diálogo de
error. Corregido: ahora lee la cabecera `$Columns`, escribe solo las columnas presentes y
avisa de las que salta. El valor neutro de ese branch es 1 (0.85 es el prorrateo activo).

## 10. El cierre cubre 4 de los 8 pueblos, y eso NO explica el residuo

Comprobado: en 150 de 150 corridas la salida del cierre en los pueblos no cubiertos es
IDÉNTICA a la del emulador. Las tablas de los puntos 6 y 7 suman los ocho, de modo que
mezclan cierre con predicción cruda. Separando (iter01, 150 corridas, Mm³ medianos):

| | WEAP | determ | razón | err med | err p90 |
|---|---|---|---|---|---|
| 4 cubiertos | 75.88 | 73.12 | **0.965** | 3.6 % | 5.2 % |
| 4 no cubiertos | 6.09 | 5.72 | 0.930 | 7.3 % | 16.5 % |
| los ocho | 81.90 | 78.72 | 0.963 | 3.7 % | 5.2 % |

Los no cubiertos son el **7.4 %** del volumen: arreglarlos movería la razón global de
0.963 a 0.965. El residuo está dentro del cierre y es transversal —desal 0.957, camiones
0.967, pozo costero 0.968, acuerdo 0.945, pozos propios 0.979—, no una fuente rota.

**Donde sí importa es en los objetivos por localidad**: en los cuatro no cubiertos el
acuerdo sale en 0.512 y los camiones en 0.495, con errores medianos del 49 % y 51 %.
Cualquier métrica de equidad entre pueblos o de déficit pueblo por pueblo hereda eso en
la mitad del sistema.

### Por qué quedan fuera, que son tres causas distintas

| localidad | demanda como input del MLP | déficit como target | en el cierre |
|---|---|---|---|
| ElEsfuerzo, Quilimarí, Pichidangui, Guanguali | sí | sí | sí |
| LosMaquis | no | sí | no |
| JuntaTilama, LosCondores | no | no | no |
| ElManzanoLoClaudio | no | no | no, y además por un bug |

Las columnas no están marcadas `Use?=no`: **no están en el manifiesto**. Los datos sí
existen en el zarr para los ocho, con 115 a 820 valores distintos, así que es cobertura
del manifiesto y no un hueco de datos.

1. **Bug en `_build_registry`** (3 líneas): el arreglo del truncamiento reasigna `dem` al
   nombre completo ANTES de recolectar los enlaces, y entonces el enlace de pozo propio
   de El Manzano —que usa el destino truncado `APR_Q06_Dem_ElManzanoL`— deja de
   coincidir, la localidad queda sin pozo y el filtro `if "well" not in names` la
   descarta. Hay que recolectar los enlaces con el nombre ORIGINAL y la demanda con el
   resuelto. Los dos nombres NO son duplicados: el truncado tiene el pozo propio
   (0.781 Mm³) y el completo el acuerdo, desal y camiones (0.153 Mm³).
2. **El cierre lee la demanda de `X_used`**, el vector de entrada del modelo, y para tres
   pueblos esa columna no está. La demanda es dato conocido, no predicción: basta
   pasársela aparte. No exige reentrenar, sí cambiar por dónde la recibe.
3. **No existe la columna de déficit** entre los targets para tres pueblos. El cierre lo
   CALCULA, así que podría devolverlo fuera del arreglo de superficie; si se quiere que
   el emulador también lo prediga, eso sí toca manifiesto y reentrenamiento.

## 11. El emulador vigente pasó a ser el h512 de iter02

No hacía falta reentrenar: el modelo mejor ya estaba entrenado y sin usar en
`runs/iter02_h512` (val_loss 0.0344 contra 0.0407 del h256 de iter01).

Comparación **fuera de muestra**, sobre las 123 corridas del split de test de iter02
—ninguna estuvo en el entrenamiento de iter01—, mismo código y mismo zarr:

| | h256 (iter01) | h512 (iter02) |
|---|---|---|
| J4 `determ`, mediana | 5.7 % | **3.9 %** |
| J4 `determ`, p75 | 7.6 % | **5.1 %** |
| J4 `determ`, p90 | 8.8 % | **6.4 %** |
| sesgo | 0.943 | 0.961 |
| dentro de 5 % | 42 % | **72 %** |
| KGE de la napa, mediana | 0.915 | **0.943** |
| KGE de la napa, p10 | 0.557 | **0.613** |

La mejora está en la variable que el cierre CONSUME —la profundidad a la napa— y por eso
se traduce directo en J4. Y el manifiesto de iter02 incluye las 4 columnas de demanda y
los 3 déficit que faltaban, de modo que el cierre cubre las 8 localidades sin recibir la
demanda por fuera: `resolver(..., demanda=...)` queda como mecanismo de respaldo.

Los cinco artefactos están en `data_weap/` (vigentes), con copias en
`data_weap/iter02_h512/` y el juego anterior en `data_weap/iter01_h256/`. Van SIEMPRE
juntos: mezclarlos desalinea columnas en silencio.

Costo aceptado: el h512 no predice los 12 `AGR_DailyIrrigation_m3`. El usuario confirmó
que el riego diario no es de interés.

## 12. El cierre conectado al DPS

Hasta ahora el cierre vivía solo en el banco de pruebas: el DPS construía
`WaterfallAllocator` con los argumentos POR DEFECTO, o sea la cascada de mérito pura,
que en el split de test mide 10.9 % de error mediano y 38.1 % de p90 contra 3.9 % y
6.4 % del cierre.

Cambios, con `DPS_CIERRE` (ON por defecto; 0 vuelve a la cascada):

- `config_weap.py`: flag `DPS_CIERRE` y las rutas que estaban escritas a mano
  (`SUPPLY_PREFS_CSV`, `WELL_PARAMS_CSV`, `TOP_RASTER_NPY`, `PERDIDAS_CSV`), todas con
  override por entorno.
- `pipe_simulation_weap.py`: el asignador se arma con la configuración validada —orden
  de WEAP, pérdidas, topes de cuenca, objetivo por pérdidas— y se construye el
  `CierreDeterminista` encima. El reparto se extrajo a `repartir()` y la calibración a
  `factor_j4()`.
- `main_robust_weap.py`: usa los dos métodos compartidos.

### Dos problemas que esto destapó

**Había DOS implementaciones de `simulation`**, y la que el DPS usa es la de
`main_robust_weap`, no la de `pipe_simulation_weap`. Conectar el cierre solo en la
primera no falló: J4 se movía un poco —el asignador se construía distinto— pero J2, J51
y J52 seguían intactos. De ahí que el reparto viva ahora en un método compartido.

**J2 nunca dependió del reparto.** La cascada NO escribe las columnas de déficit, de
modo que J2, J51 y J52 salían crudas del emulador, que es la familia peor predicha. El
cierre las calcula. Efecto sobre tres políticas al azar:

| política | J2 | J51 | J52 | J4 |
|---|---|---|---|---|
| 0 | 8.83e5 → **1.15e5** | 19.9 → **5.1** | 0.082 → **0.047** | 4.30e10 → 5.34e10 |
| 1 | 1.18e6 → **4.13e4** | 43.0 → **0.4** | 0.044 → **0.010** | 3.71e10 → 3.94e10 |
| 2 | 9.38e6 → **7.90e6** | 321 → **186** | 0.551 → **0.518** | 6.05e10 → 6.16e10 |

J3 no se mueve: el cierre no toca el sector agrícola. El costo por política queda en
~1.8 s, igual que antes.

**El factor de calibración de J4 se desactiva con el cierre.** Va de 1.17 con cero obras
a 2.07 con tres o más y existe para compensar el sesgo de la CASCADA; el cierre tiene
sesgo 0.961, de modo que aplicarlo inflaba J4 y penalizaba justo a las políticas con más
obras, que es el trade-off que el frente debe resolver.

## 13. Elección de emulador: el 2x2 de tamaño × set de variables

Cuatro celdas entrenadas sobre `_v4_iter02`, todas evaluadas en las 123 corridas del
split de TEST con recursión real (`forward_sequence`, warmup 104) y el cierre
determinista encima. Error absoluto relativo mediano contra WMS2Ma:

| objetivo | h512 compl. 0.5/0.5 | h512 compl. 0.7/0.3 | h256 compl. 0.7/0.3 | h256 reduc. 0.7/0.3 |
|---|---|---|---|---|
| J1 almacenamiento | 0.6 % | **0.5 %** | 0.9 % | 1.0 % |
| J2 déficit AP | **5.4 %** | 5.7 % | 6.1 % | 6.6 % |
| J3 valor agrícola | 2.6 % | **2.2 %** | 2.7 % | 2.7 % |
| J4 costo suministro | **3.9 %** | 4.2 % | 4.1 % | 4.9 % |
| J51 semanas en falla | **9.3 %** | 10.1 % | 10.3 % | 10.1 % |
| J52 peor año | 5.8 % | **5.6 %** | 6.3 % | 6.5 % |
| J6 salinidad | 0.4 % | 0.4 % | 0.5 % | 0.7 % |
| rollout | 1.59 s | 1.50 s | **1.24 s** | 0.95 s |
| KGE napa (mediana / p10) | 0.943 / 0.613 | **0.945 / 0.631** | 0.907 / 0.514 | 0.891 / 0.466 |

1. **Recortar el set de targets perjudica**, demostrado a igual tamaño, peso y datos:
   J4 de 4.1 % a 4.9 %, KGE de la napa de 0.907 a 0.891, y pierde en los SIETE
   objetivos. Solo compra un 23 % de velocidad. Las variables descartadas —flujos por
   SHAC, ET, caudales, suministro entregado— regularizaban el aprendizaje del estado
   subterráneo. Hipótesis descartada.
2. **El peso 0.7/0.3 no aporta nada medible en h512**: empate 3-3-1 contra 0.5/0.5, con
   diferencias de décimas que a 123 corridas son ruido. Mejora el p10 de la napa
   (0.631 vs 0.613) pero no se traduce en los objetivos.
3. **Los objetivos de déficit son los peores con cualquier modelo**: J51 con 10 % de
   error mediano, 23 % de p90 y sesgo 0.90 en las cuatro celdas. No es el emulador: es
   el cierre, que subestima el déficit (punto 6). Afecta a todas las políticas por
   igual, de modo que no invalida la búsqueda, pero sí los valores absolutos del frente.

Detalle por corrida en `results/comparacion_objetivos_modelos.csv`.

## 14. Frente lanzado

12-10-2026, 5 semillas (42-46) en paralelo con el **h512 completo 0.5/0.5** —el modelo
por defecto en `data_weap/`— y `DPS_CIERRE=1`. 4000 evaluaciones, población 100,
checkpoint cada 200. Salida en `runs_weap/robust/pareto_h512_cierre_seed*.dat`.

Lanzado como **tarea programada de Windows** (`frente_h512_cierre`) y no como proceso
hijo de la sesión: dos entrenamientos murieron antes porque el cierre de la aplicación
mata el árbol de procesos. Cadena de padres verificada: `python -> powershell ->
svchost (Programador de tareas)`.

Tiempo medido: ~6 s por rollout con las cinco en paralelo, o sea **~7.5 días**. El
ensamble es de 27 escenarios y lo fija `DPS_N_SOW`, NO `--n_climate`, que solo elige
cuáles son los runs climáticos.

Avance en cualquier momento con `python weap_dps/progreso_nsga.py`.

## 15. Pendientes

- Ver el punto 11: la cobertura de 4 de 8 pueblos NO explica el residuo, pero sí
  distorsiona cualquier objetivo por localidad.
- El sector agrícola no lo toca el cierre, y las unidades de `AGR_SD_*` siguen sin
  cuadrar: daban decenas de m³ en todo el horizonte contra capacidades de decenas de
  Mm³.
- **La disponibilidad del pozo costero**, que el cierre sobre-estima y que arrastra a la
  desalación (correlación −0.61/−0.69). No es un problema del pozo costero en sí: es la
  fuente marginal y absorbe el error de las demás.
- Revisar las corridas 400-414, que son el bloque donde el cierre entrega desalación y
  pozo costero que WEAP deja en cero.
- **Re-correr el frente de Pareto** (~61 h). Cambian J2, J4, J51 y J52, así que el
  frente actual no es comparable. Conviene pagarlo una sola vez, ya con el h512 y el
  cierre activos.
- `robustness_test.py:163` llama a `correct_balance` por su cuenta: revisar si debe usar
  `repartir()` como las otras dos.
