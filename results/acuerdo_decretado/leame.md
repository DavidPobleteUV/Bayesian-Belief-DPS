# Experimento del Acuerdo decretado

Documento autocontenido del experimento corrido el **30 de noviembre de 2026**.

Los `.npz` viven en `results/experimento_decreto/`; los `.dat` del DPS en
`runs_weap/dps_decretado/`. Este documento solo los describe.

---

# 1. Metodologia

## 1.1 El instrumento: el Acuerdo del decreto

### Que es

El **Acuerdo** es un traspaso condicionado de agua del agro al agua potable. No es
una obra ni un precio: es una **regla de activacion** con cuatro piezas, que es la
forma que tiene en el decreto chileno de escasez:

| pieza | en el decreto |
|---|---|
| **observable** | SPI12, precipitacion acumulada de 52 semanas, estandarizada |
| **umbral** | se activa cuando SPI12 < **-1.04** (percentil 15 del registro) |
| **vigencia** | **26 semanas** desde la activacion |
| **revision** | cada **26 semanas**, no antes; se renueva si el indice sigue bajo el umbral |

Mientras esta activo, el agricultor cede caudal al sistema de agua potable y
recibe una compensacion por m3. El traspaso **lo decreta la autoridad**: no se
negocia.

Esa estructura —observable, umbral, vigencia, revision— es la que el experimento
trata como **parametrizable**. La familia 1 la enumera completa; las familias 2 a
4 la mantienen y le agregan una segunda accion; la familia 5 reemplaza la forma
«umbral» por una funcion aprendida.

### Sus parametros fisicos y economicos

| parametro | valor | comentario |
|---|---|---|
| tarifa al agricultor | **1000 CLP/m3** | fijada por decreto |
| costo de transaccion | **200 CLP/m3** | |
| lo que factura J4 | **1200 CLP/m3** | tarifa + transaccion |
| tope por enlace | **25 L/s** | convencion nominal; el maximo fisico real es 24.6 L/s (ver 3.2) |
| caudal maximo del instrumento | **0.025 m3/s** | restriccion activa: el cupo del acuifero de Q09 |
| correccion de produccion `k` | **0** | construida y verificada, en reposo (ver 3.2) |

Al decretarse, la tarifa **no tiene que superar el costo de oportunidad del
palto** (~1040 CLP/m3 segun el propio modelo): no es un precio que deba
convencer al agricultor, es una compensacion fijada. Con 1200 la curva de J3
contra el umbral tiene rango 2.75% y es monotona, de modo que J3 es interpretable.

### La segunda accion: la desaladora

Las familias 2 a 5 agregan una **desaladora costera**, que a diferencia del
Acuerdo es **irreversible**: una vez construida no se desmantela.

| parametro | valor |
|---|---|
| capacidad del catalogo | 0.30 m3/s |
| CAPEX | afin: 6.35e9 CLP fijos + 105.8e9 CLP por m3/s |
| desfase de construccion | 3 anios entre comprometer y recibir agua |

El Acuerdo entrega 0.025 m3/s y la planta del catalogo 0.30: **la planta es doce
veces el Acuerdo**. Ese desbalance explica buena parte de los resultados.

## 1.2 La cadena de modelos

```
WMS2Ma (WEAP + MODFLOW + SWI2 + MaBIA)     modelo de referencia, paso semanal
        |                                   2014-04 a 2060-03 = 2392 semanas
        v
HydroMLP (checkpoint h512)                  emulador: sustituye la corrida de
        |                                   WEAP para poder evaluar miles de
        v                                   politicas
decreto_sequia.py   /  dps_restringido.py   regla enumerada / politica aprendida
```

El emulador es lo que hace posible el experimento: una celda de rejilla cuesta
~30 s en vez de una corrida completa de WEAP. Horizonte de decision desde
**2027** (`BASE_YEAR`), tras 104 semanas de calentamiento, con **periodo de
decision de 26 semanas** = 66 decisiones. Descuento **10% anual**, presentacion a
980 CLP/USD.

## 1.3 El ensamble: 12 mundos

La robustez se evalua sobre **12 escenarios** (SOW, *states of the world*), todos
climaticos:

```
DPS_CLIMATE_RUNS_GCM_SEQ = DPS_CLIMATE_RUNS_GCM + [526, 693, 779, 882]
                           # 8 GCM         +      4 sequias sinteticas  = 12
```

Los 8 GCM cubren el **rango de medias** de precipitacion; las 4 sequias
sinteticas de 10 anios cubren el de **persistencia**, que es lo que un GCM no da.
Las otras dos dimensiones quedan fijas en todos los mundos: **poblacion +0.5%/anio**
y **area agricola al 85%**.

### Los 8 mundos GCM

Precipitacion media anual medida sobre 2014-2060 en las 6 subcuencas, con su
coeficiente de variacion interanual. **La referencia es la media historica
1989-2020: 223.2 mm/anio.**

| run | mm/anio | CV | modelo / escenario | que aporta al ensamble |
|---|---|---|---|---|
| 0 | 130.5 | 56% | NESM3/ssp585 | **el mas seco** del catalogo |
| 45 | 158.4 | 39% | NESM3/ssp245 | seco y estable |
| 63 | 184.5 | 47% | MPI-ESM1-2-LR/ssp245 | |
| 9 | 184.8 | 58% | EC-Earth3-Veg/ssp585 | **la mayor dispersion interanual** |
| 27 | 201.0 | 41% | MPI-ESM1-2-LR/ssp585 | |
| 18 | 202.0 | 53% | ACCESS-CM2/ssp585 | |
| 36 | 216.3 | 47% | AWI-CM-1-1-MR/ssp585 | |
| 54 | 234.1 | 46% | ACCESS-CM2/ssp245 | **el mas humedo**: el unico sobre la media historica |

**Si, hay un mundo mas humedo que la media historica, y es uno solo: el 54.** Sus
234.1 mm/anio superan los 223.2 de 1989-2020, y medido solo sobre el horizonte de
decision (2027-2060, que es lo que la politica ve) sube a **247.5 mm/anio**, lo que
empata con el periodo humedo 1989-2009 (250.0). El segundo mas humedo, el 36 con
216.3, ya queda por debajo de la media historica. Asi que el ensamble es
**asimetrico hacia lo seco**: diez de los doce mundos son mas secos que el
registro, uno lo empata y uno lo supera.

Esa asimetria no es una decision de diseno sino el catalogo disponible: de los
1036 runs de `RunIDs_Q_full.csv` hay **solo 8 runs climaticos limpios** —sin
acciones, sin sequia sintetica, area y poblacion base— y son exactamente estos
ocho. Las dos combinaciones que faltarian (AWI-CM-1-1-MR/ssp245 y
EC-Earth3-Veg/ssp245) nunca se simularon. **Un mundo mas humedo exigiria correr
WEAP de nuevo**, y ademas dejaria al emulador extrapolando fuera de su rango de
entrenamiento, donde no hay medida de fidelidad.

Para que importa tener el 54: es el mundo donde **esperar deberia ser optimo**. Con
clima humedo y demanda baja, el Acuerdo —reversible y con CAPEX cero— deberia
bastar, y construir la planta seria capital inmovilizado. Sin ese mundo en el
ensamble no existe el contraste que le da sentido al valor de opcion: toda politica
que construye temprano pareceria buena.

### Las 4 sequias sinteticas

| run | severidad | duracion | empieza |
|---|---|---|---|
| 526 | 0.72 | 10 anios | 2025 |
| 882 | 0.70 | 10 anios | 2035 |
| 779 | 0.83 | 10 anios | 2040 |
| 693 | 0.85 | 10 anios | 2040 |

Estan porque **ninguno de los 8 GCM trae una sequia sostenida severa**: la peor
decada movil de cada GCM va del 60.6% al 84.9% de su propia media, mientras que
las cuatro sinteticas bajan al **17.9%-48.4%**. Un indice de sequia no puede
demostrar su valor en mundos donde no hay sequias graves que detectar, de modo que
concluir «el SPI12 no aporta» sobre el conjunto GCM solo seria una conclusion sobre
el ensamble, no sobre la cuenca.

**Son 12 mundos en todas las familias**, confirmado por dos vias: las etiquetas de
los `.dat` del DPS traen doce `clim*`, y el `por_escenario` de los `.npz` de reglas
tiene 12 columnas. `lanzar_dps_decretado.ps1` lo comprueba con
`weap_dps/verifica_entorno.py` antes de correr y aborta si no son 12.

## 1.4 La metrica de robustez

Un objetivo robusto no es el promedio sobre los 12 mundos, sino

```
media + 1.0 x semidesviacion            (DPS_ROBUSTEZ = semidesv, lambda = 1.0)
```

**El lambda es 1.0**, verificado por dos vias: los `.dat` del DPS traen `lam: 1.0`
en sus metadatos, y recalcular la robustez desde el `por_escenario` de los `.npz`
de reglas reproduce la columna `tabla` al sexto digito con lambda 1.0 y no con
ningun otro valor. `lanzar_dps_decretado.ps1:174` pasa `--lam 1.0` explicitamente.

donde la **semidesviacion** cuenta solo los escenarios **por encima** de la media,
o sea solo la cola mala. La alternativa (`media + lambda x desviacion`) castiga la
dispersion en los dos sentidos: una politica que en algunos mundos resulta mucho
MEJOR de lo esperado recibiria el mismo castigo que una que resulta mucho peor, y
la variabilidad favorable no es un riesgo.

## 1.5 Los objetivos

Se reportan cuatro:

| | que mide | unidad | direccion |
|---|---|---|---|
| **J2** | deficit de agua potable acumulado en los 33 anios | Mm3 | minimizar |
| **J4** | costo de suministro, VAN al 10% | MUSD | minimizar |
| **J3** | valor de la produccion agricola, VAN al 10% | MUSD | **maximizar** |
| **J7** | trabajo agricola | jornadas/anio | **maximizar** |

NSGA-II optimiza **cinco** (J2, J3, J4, J51 falla media por localidad, J52 peor
anio), de modo que dominancia en 4D no implica dominancia en 5D ni al reves, y hay
que decir en que espacio se afirma cada cosa.

**Orientacion, que es una trampa recurrente.** Platypus minimiza, asi que J1, J3 y
J7 van guardados **negados** tanto en los `.dat` del DPS como en las columnas J de
`tabla`. Comparar sin corregir el signo invierte dos de los cuatro objetivos. J3 y
J4 estan en CLP acumulados; se muestran como `x / 980 / 1e6` MUSD.

**Escala de J2**, para poder juzgar las cifras. Con la politica nula:

```
J2 robusto, sin acciones: 2.1808 Mm3
por mundo:  1.440  1.446  1.470  1.733  1.756  1.757
            1.848  1.879  1.995  2.417  2.456  2.518
```

## 1.6 Como se configura: las variables de entorno

El modelo no se configura con archivos ni con argumentos de linea de comandos,
sino con **variables de entorno** que `config_weap.py` lee al importarse
(`os.environ.get`). Son el mecanismo por el que un lanzador fija el experimento:
el script de PowerShell las define, y cualquier proceso hijo —cada worker de la
rejilla, cada semilla del DPS— las hereda y construye el mismo mundo.

Esto trae una fragilidad que obliga a la disciplina del punto siguiente: **una
variable mal puesta no produce ningun error**. El modelo corre horas y devuelve
numeros validos de otro experimento. Por eso cada lanzador las fija TODAS en
forma explicita, incluso las que coincidirian con el valor por omision, y borra
las que no debe usar en vez de confiar en que no esten puestas.

**Las catorce comunes a todas las familias:**

```
DPS_CIERRE          = 1          cierre determinista sobre 8 localidades
DPS_SOW_SOLO_CLIMA  = 1          sin esta, DPS_CLIMATE_SET no hace nada
DPS_CLIMATE_SET     = gcm_seq    los 12 mundos del punto 1.3
DPS_SOW_POP_SET     = 0.005      crecimiento de poblacion 0.5%/anio
DPS_ROBUSTEZ        = semidesv   la metrica del punto 1.4
DPS_BSAT            = 1          habilita el observable de acuifero
DPS_TORCH_THREADS   = 1          un hilo por proceso: el paralelismo va por celda
DPS_CAP_CONTINUA    = 1          la planta se dimensiona, no se elige del catalogo
DPS_CAPEX_FORMA     = afin       6.35e9 CLP fijos + 105.8e9 por m3/s
DPS_ESTADO_SEPARADO = 0
DPS_ACUERDO_TARIFA      = 1000
DPS_ACUERDO_TRANSACCION = 200
DPS_ACUERDO_CAP_LPS     = 25
DPS_ACUERDO_K           = 0      la correccion de produccion, APAGADA (ver 3.2)
```

**Mas las especificas:**

| lanzador | total | agrega |
|---|---|---|
| `lanzar_dps_decretado.ps1` | 15 | `DPS_DATA_DIR=''` (el checkpoint h512 vigente) |
| reglas con `bsat` o `sgi` | 16 | `DPS_BSAT_REF` y `DPS_SGI_W_REF`, las referencias de 208 semanas |
| reglas solo con `spi_48` | 14 | — |

**Y las que se borran:** `DPS_CAPEX_LEGADO` y `DPS_SOW_AREA`. El area agricola
tiene que quedar en su valor por omision, **0.85** (`SOW_SOLO_CLIMA_AREA`,
`config_weap.py:817`), que es el que usan todas las familias.

**Las familias comparten mundo**, verificado por dos vias: las etiquetas de los 12
mundos de los `.dat` del DPS dicen `clim*_pop0.5%_area-15%`, y los lanzadores de
reglas borran `DPS_SOW_AREA`, de modo que heredan el 0.85.

`lanzar_decreto_casos.ps1` —el de 2.1f/m y 2.2f/m— era el unico que no borraba
`DPS_SOW_AREA`. No altero sus resultados, porque no hay ninguna variable `DPS_*`
definida de forma persistente ni a nivel de usuario ni de maquina (verificado) y
las tareas del Programador arrancan con el entorno limpio, de modo que heredo el
0.85 igual. Se le agrego el `Remove-Item` para que no dependa de eso.

## 1.7 La numeracion de los casos

El primer digito es **que puede hacer** la politica; el segundo, **que observa**
la obra. Separar los dos niveles es lo que permite que el segundo digito
signifique lo mismo en todas las familias y que las comparaciones en columna
tengan sentido.

**Primer digito: el conjunto de acciones.**

| | que | la capacidad de la planta es... |
|---|---|---|
| **0** | ninguna accion | — |
| **1** | Acuerdo solo | — |
| **2** | Acuerdo + desaladora | un dato del catalogo, 0.3 m3/s |
| **3** | Acuerdo + desaladora | una decision, elegida una vez |
| **4** | Acuerdo + desaladora | una trayectoria: crece por etapas |
| **5** | DPS, sin restriccion de forma | una funcion de la red |

**Segundo digito: el observable de la obra.**

| | observable | naturaleza |
|---|---|---|
| **.1** | `spi_48` | lluvia |
| **.2** | `bsat` | pozos, razon fisica |
| **.3** | `sgi` | pozos, en escala de SPI |
| **.4** | `min(spi_48, sgi)` | lluvia **o** pozos |

Sufijo **f** referencia fija, **m** referencia movil. La familia 1 no lleva
segundo digito porque no hay obra que gatillar: sus ocho subcasos son el factorial
2^3 y van como **1.1 a 1.8**.

**El observable del Acuerdo es siempre `spi_12`**, el del decreto. El sufijo f/m
no cambia que mira sino **contra que se estandariza**, y se aplica a las dos
acciones: `historica` calcula la referencia una vez sobre el registro observado y
la congela; `movil` la recalcula en cada corte con la ventana corrediza.

### La escalera del estado construido

El **estado construido** es cuanta planta desaladora hay en pie en un momento dado:
cero antes de construir, y despues la capacidad instalada en m3/s. Es una variable
de estado, igual que el SPI12 o el nivel del acuifero, con una particularidad: **la
politica misma la produce**, porque sube solo cuando la politica decide construir,
y nunca baja, porque la obra es irreversible.

La «escalera» es el orden en que las familias le dan **mas peso en la decision**, un
peldanio por familia. Es la variable experimental de todo el ejercicio:

| familia | el estado construido es... | que significa en la practica |
|---|---|---|
| 1, 2, 3 | **consecuencia** | la regla lo produce y despues lo ignora. Lo usa solo como trinquete —«si ya construi, no vuelvo a construir»— y su umbral es la misma constante los 33 anios |
| 4 | **condicion** | la regla lo lee para decidir la ampliacion: cuanta capacidad tiene, cuanto tiempo pasó desde la ultima campania y si ya llego al techo |
| 5 | **insumo** | entra como variable de estado de la red, escalada a [0,1], al mismo nivel que el SPI12. La decision es una funcion continua de ambos |

Ejemplo concreto de la diferencia. Supongamos que estamos en 2040, el SPI12 marca
−1.5 y ya hay 0.10 m3/s construidos. Una regla de la familia 3 responde «no
construyo, porque ya construi» y no puede hacer nada mas. Una de la familia 4
responde «ya pasaron 5 anios desde la ultima campania y todavia no llego al techo,
asi que amplio 0.05 m3/s». El DPS responde con un numero que depende de los dos
valores a la vez, sin que nadie haya escrito esa condicion.

Generalizando: la escalera prueba si **saber cuanta infraestructura hay ya en pie
mejora la decision**, y cuanto. Los resultados de la seccion 2 dicen que el
peldanio 3→4 (pasar a condicion) **empeora** las cosas en 14.68 MUSD, y que el
peldanio 4→5 (pasar a insumo) vale 0.30 MUSD.

## 1.8 Criterios de lectura, y por que son dos

Cada familia produce cientos o miles de **celdas**: una celda es una combinacion
concreta de parametros de la politica —por ejemplo «umbral del Acuerdo −1.04,
umbral de la obra −0.8, capacidad 0.15 m3/s»— ya evaluada en los 12 mundos, con sus
cuatro objetivos robustos calculados. El problema es que esas celdas **no se
ordenan solas**: una es mas barata y otra deja menos deficit, de modo que hay que
declarar una regla para decir cual «gana». Esa regla tiene dos pasos.

**Paso 1, factible: que celdas se consideran.** Una celda es **factible** si cumple
el requisito de servicio —deja poco deficit de agua potable— y **se descarta** si no
lo cumple, por barata que sea. El requisito es el techo:

```
FACTIBLE   J2 <= 0.10 Mm3 en LOS 12 MUNDOS
```

«En los doce mundos» importa: se exige sobre el J2 **robusto** (media + 1.0 x
semidesviacion, el de 1.4), no sobre el promedio. Una celda que deja 0.02 Mm3 en once
mundos y 0.8 en uno **no es factible**, aunque su promedio pase el techo: si falla
en un mundo plausible, falla.

Es un requisito exigente. El deficit sin hacer nada es 2.1808 Mm3, asi que pedir
≤ 0.10 es exigir que la politica **elimine el 95.4% del problema**.

**Paso 2, gana: cual se elige entre las factibles.**

```
GANA       entre las factibles, la de menor J4 (costo)
```

O sea: primero se filtra por servicio, y despues se compite por precio. Dicho en
una frase: **el ganador es la politica mas barata entre las que garantizan el
servicio en los doce mundos.** Es el criterio de un regulador que trata el servicio
como requisito y el costo como lo que se minimiza; no es el unico posible, y la
seccion 2.8 muestra que **tiene un costo distributivo que no ve**: al elegir siempre
la mas barata, elige siempre la que mas empleo agricola destruye.

**El valor 0.10 es una convencion, y hay que declararlo.** Esta escrito como
constante desnuda en `figura_experimento_decreto.py:49`:

```python
TECHO = 0.10                              # Mm3 por mundo, para fig4
```

y ese comentario es toda su justificacion: no hay derivacion, norma citada ni
calculo detras. Con techo 0.05 o 0.20 varios ganadores cambiarian, y esa
sensibilidad **no esta probada**. Ver 3.3.

**Por que la familia 1 usa otro criterio.** El techo da **cero celdas factibles de
820** en la familia 1, porque sale de corridas que incluyen la desaladora y la
familia 1 tiene un solo lever. El Acuerdo solo baja J2 hasta **0.195 Mm3**
robusto: **no cierra el deficit**. Eso es el resultado, y el criterio que
corresponde es el menor J2 robusto. Al reves, usar el menor J2 en las familias 2 a
4 elegiria siempre la planta mas grande, que es lo mismo que no optimizar. Por eso
el criterio **se declara y no se hereda**. Se lee con `weap_dps/leer_casos.py`.

---

# 2. Resultados

## 2.1 Las seis familias en una tabla

La factible mas barata de cada familia, y la celda que corresponde al decreto tal
como esta escrito (umbral del Acuerdo en -1.04, D=26):

| familia | acciones | J4 MUSD | J2 Mm3 | J3 MUSD | J7 jorn | alcanza J2 = 0 | celda del decreto |
|---|---|---|---|---|---|---|---|
| 0 | ninguna | — | 2.181 | — | — | no | — |
| 1 | Acuerdo solo | *(27.12)* | 0.195 | 53.09 | 4871 | no | 54.20 |
| 2 | + planta 0.3 fija | 42.83 | 0.076 | 52.82 | 4827 | si, a 52.05 | **56.50** |
| 3 | + planta dimensionable | **29.36** | 0.073 | 52.62 | 4829 | si, a 30.80 (170/605 celdas) | **34.89** |
| 4 | + planta creciente | 29.88 | 0.094 | 53.16 | 4865 | **no** (piso 0.00505) | **49.57** |
| 5 | DPS | **28.29** | 0.000 | 52.91 | 4844 | si, a 28.29 | — |

Las familias 0 y 1 **no tienen ninguna celda factible**: su J2 esta sobre el techo
en todos los casos. El 27.12 de la familia 1 va entre parentesis porque es su
menor J4, no una opcion factible — no compra servicio, compra ausencia de obra. La
familia 5 no tiene celda del decreto porque no tiene umbral.

## 2.2 Cuanto vale cada eje de diseno

Lo mismo visto por ejes, ordenado por magnitud. Es el resumen del experimento:

| eje de diseno | efecto sobre J4 | medido en |
|---|---|---|
| **umbral del Acuerdo** (-1.04 → saturado) | **-25.91 MUSD** | familia 1, efecto principal |
| **poder dimensionar** (planta fija → elegible) | **-21.61 MUSD** | celda del decreto, familias 2 vs 3 |
| **escalonar la obra** (una vez → por etapas) | **+14.68 MUSD** | celda del decreto, familias 3 vs 4 |
| **tamanio de la planta** (0.10 → 0.30 m3/s) | **+14.51 MUSD** | familia 3, caso 3.1f |
| tipo de referencia (fija → movil) | +0.40 MUSD | celda del decreto, familias 2 y 3 |
| **forma funcional** (regla → red neuronal) | **-0.30 MUSD** | a J2 = 0, caso 3.1f vs DPS |
| vigencia D (26 semanas → libre) | -0.20 MUSD | familia 1, efecto principal |
| **observable** (lluvia / pozos / sgi / O logica) | **0.00 MUSD** | celda del decreto, familias 2 y 3 |

Signo negativo = mejora. Tres lecturas inmediatas:

1. Los dos ejes que mandan —el umbral y poder dimensionar— son **decisiones de
   diseno de la politica**, no de informacion. Juntos valen 47.5 MUSD.
2. Los dos que el decreto legisla explicitamente —la vigencia D y el indice de
   gatillo— valen **0.20 y 0.00 MUSD**. Son los dos ultimos de la lista.
3. La forma funcional de la regla, que es la pregunta clasica del DPS, vale **0.30
   MUSD**: dos ordenes de magnitud menos que dimensionar la obra.

## 2.3 Familia 0: la politica nula

Control. `caso_cero.py` (politica nula) contra `decreto_sequia.py` con umbral -5
(nunca dispara): dos caminos de codigo distintos coinciden en los 12 mundos y los
8 objetivos, con diferencia relativa maxima **4.16e-06**, que es el limite de
precision del CSV (6 cifras significativas). J2 = 2.1808 Mm3.

## 2.4 Familia 1: el Acuerdo solo

### Que son los ocho escenarios

La familia 1 pregunta: **cuanto de la perdida del Acuerdo es culpa de la norma y
cuanto de la cuenca.** Para eso toma las tres piezas del decreto que podrian
haberse escrito de otro modo y, en cada una, compara **lo que el decreto manda**
contra **lo que el modelo elegiria si pudiera elegir**.

Los tres factores, cada uno con dos niveles:

| factor | nivel «como el decreto» | nivel «libre» |
|---|---|---|
| **referencia** | `historica`: el SPI12 se estandariza una vez contra el registro observado y queda congelado | `movil`: se recalcula en cada revision con ventana corrediza, de modo que el clima reciente redefine que es «seco» |
| **umbral** | **fijo en −1.04**, el percentil 15 que el decreto establece | **libre**: el modelo elige el mejor de los 82 valores de la grilla |
| **vigencia D** | **fija en 26 semanas**, como manda el decreto | **libre**: el modelo elige entre 13, 26, 52, 78 y 104 semanas |

Las ocho combinaciones de esos tres factores son los ocho subcasos. **La referencia
no tiene nivel «libre»** porque no es una eleccion del modelo sino una convencion de
medicion: las dos ramas se corren por separado y se comparan.

| caso | referencia | umbral | vigencia D | que pregunta responde |
|---|---|---|---|---|
| **1.1** | historica | −1.04 | 26 | **el decreto tal como esta escrito.** Es la linea base contra la que se miden las otras siete |
| 1.2 | movil | −1.04 | 26 | el decreto, pero reestandarizando: cuanto cuesta solo cambiar la referencia |
| 1.3 | historica | libre | 26 | cuanto se gana corrigiendo **solo el umbral**, dejando todo lo demas como esta |
| 1.4 | movil | libre | 26 | umbral libre sobre referencia movil |
| 1.5 | historica | −1.04 | libre | cuanto se gana corrigiendo **solo la vigencia** |
| 1.6 | movil | −1.04 | libre | vigencia libre sobre referencia movil |
| **1.7** | historica | libre | libre | **el mejor Acuerdo posible** con referencia historica: el techo de lo que el instrumento puede dar |
| 1.8 | movil | libre | libre | el mejor Acuerdo posible con referencia movil |

Comparar 1.1 contra 1.3 aisla el umbral; 1.1 contra 1.5 aisla la vigencia; 1.1
contra 1.2 aisla la referencia; y 1.1 contra 1.7 da **la perdida total atribuible a
como esta escrita la norma**.

Los ocho **no son ocho corridas**: son ocho lecturas de las mismas 820 celdas, de
modo que las comparaciones son exactas por construccion y no arrastran ruido de
optimizacion. La grilla es 82 umbrales de −2.5 a 1.5 (con −1.04 exacto) x 5
duraciones (13, 26, 52, 78, 104) = 410 celdas por referencia, y un solo lever,
`act_acuerdo`. «Fijo» significa leer una fila o una columna de esa superficie;
«libre», buscar el minimo en toda ella.

### Los resultados de los ocho

`u*` y `D*` son el umbral y la vigencia que el caso termina eligiendo; donde el
factor esta fijo, repiten el valor del decreto.

| caso | ref | umbral | D | u* | D* | J2 Mm3 | J4 MUSD | J3 MUSD | J7 jorn |
|---|---|---|---|---|---|---|---|---|---|
| 1.1 | historica | fija | 26 | -1.040 | 26 | 1.505 | 54.20 | 54.92 | 5535 |
| 1.2 | movil | fija | 26 | -1.040 | 26 | 1.609 | 55.19 | 55.01 | 5610 |
| 1.3 | historica | libre | 26 | **+1.500** | 26 | 0.207 | 27.90 | 53.19 | 4884 |
| 1.4 | movil | libre | 26 | +1.500 | 26 | 0.280 | 30.06 | 53.35 | 4938 |
| 1.5 | historica | fija | libre | -1.040 | 104 | 1.496 | 54.23 | 54.89 | 5494 |
| 1.6 | movil | fija | libre | -1.040 | 104 | 1.563 | 55.16 | 54.97 | 5592 |
| 1.7 | historica | libre | libre | **+1.500** | 78 | **0.195** | **27.12** | 53.09 | 4871 |
| 1.8 | movil | libre | libre | +1.500 | 26 | 0.280 | 30.06 | 53.35 | 4938 |

Efectos principales sobre J4:

```
umbral libre vs -1.04         -25.91 MUSD   (rango -27.11 a -25.09, n=4)
referencia movil vs historica  +1.76 MUSD   (rango  +0.92 a  +2.94, n=4)
D libre vs 26                  -0.20 MUSD   (rango  -0.78 a  +0.03, n=4)
```

El eje del umbral domina por **dos ordenes de magnitud** sobre el de la vigencia.
**D casi no importa**: las 26 semanas del decreto valen 0.20 MUSD contra la mejor
vigencia posible, dentro del ruido. Vale decirlo porque el decreto legisla D
explicitamente. El rango entre el mejor y el peor de los ocho es 27.12 a 55.19
MUSD, **103.5%**.

**El hallazgo: el Acuerdo deberia ser permanente, no condicional.** El umbral
optimo es +1.500 en los cuatro casos de umbral libre, y es **saturacion, no borde
de grilla**. Verificado: con u=+1.5 y D=26 los disparos son **771, el maximo
posible** para esa vigencia —el Acuerdo encendido en el 100% de las decisiones de
los 12 mundos— contra 190 del -1.04 del decreto, 24.6% de ese maximo. Cualquier
umbral sobre el SPI12 maximo da lo mismo, de modo que ensanchar la grilla no
cambiaria nada.

Asi que la regla del decreto **no esta mal calibrada: esta dominada.** Pasar de
-1.04 a siempre encendido mejora las dos cosas a la vez, 86.2% menos deficit y
48.5% menos costo. Y tiene un precio, que es para lo que J7 existe: las jornadas
caen de 5535 a 4884, **-11.8%**, y J3 cae 3.1%. Ese es el argumento
distributivo: el instrumento funciona, y lo paga el agro en empleo.

## 2.5 Familias 2 y 3: simetricas por construccion

Dos levers, D=26 fijo, rejilla = producto cartesiano de las dos grillas de 11
umbrales. Seis configuraciones cada una, la misma en cada fila, de modo que la
diferencia entre familias es exactamente el valor de poder dimensionar:

| caso | observable | familia 2, tamanio fijo | familia 3, dimensionable |
|---|---|---|---|
| .1f / .1m | `spi_48` | `obra_spi48_fija` / `_movil` | `cap_obra_spi48_fija` / `_movil` |
| .2f / .2m | `bsat` | `obra_bsat_fija` / `_movil` | `cap_obra_bsat_fija` / `_movil` |
| .3f | `sgi` | `obra_sgi` | `cap_obra_sgi` |
| .4f | `min(spi_48, sgi)` | `obra_spi48_o_sgi` | `cap_obra_spi48_o_sgi` |

121 celdas por configuracion en la familia 2 (88 en el `.3f`, porque la grilla del
SGI colapsa a 8 valores, ver 3.1); la familia 3 multiplica por las cinco
capacidades barridas, 0.10 a 0.30 m3/s: 605 celdas, 440 en el `.3f`.

**Los tres observables.**

| | que es | grilla | problema |
|---|---|---|---|
| `spi_48` | SPI acumulado a 4 anios: la lluvia | -4.753 a 1.394, con -1.04 exacto | ninguno conocido |
| `bsat` | espesor saturado sobre su media historica | 0.8636 a 1.0182 | **no es un SPI**: 1.0 es el acuifero en su promedio, asi que un umbral de 0.9365 no significa nada en otra cuenca |
| `sgi` | el mismo acuifero en escala de SPI | -4.753 a 0.632, **8 valores** | **satura** (ver 3.1) |

Se usa `spi_48` y no `spi_24` porque la desaladora es irreversible, con 3 anios de
desfase y 33 de horizonte: debe responder a un REGIMEN seco, no a un anio malo.

La ventana de `bsat` y `sgi` va en **208 semanas**, no 104, para igualar la de
`spi_48`: sin eso la comparacion mezclaria el efecto del OBSERVABLE con el de la
VENTANA. Se usa una referencia entera reconstruida (`DPS_BSAT_REF`,
`DPS_SGI_W_REF`), porque el `denom` de cada pozo es el promedio historico de esa
misma media movil.

**Familia 2, completa:**

| caso | gatillo | celdas | factibles | J2 Mm3 | J4 MUSD | J3 MUSD | J7 jorn |
|---|---|---|---|---|---|---|---|
| 2.1f | lluvia | 121 | 69 | 0.073 | 43.87 | 52.30 | 4795 |
| 2.1m | lluvia | 121 | 57 | 0.000 | 52.68 | 52.10 | 4824 |
| 2.2f | pozos | 121 | 51 | 0.076 | **42.83** | 52.82 | 4827 |
| 2.2m | pozos | 121 | 47 | 0.081 | 50.53 | 52.23 | 4841 |
| 2.3f | pozos en SPI | 88 | 56 | 0.061 | 45.62 | 52.27 | 4794 |
| 2.4f | lluvia O pozos | 121 | 73 | 0.061 | 45.66 | 52.26 | 4791 |

**Familia 3, completa:**

| caso | gatillo | celdas | factibles | J2 Mm3 | J4 MUSD | J3 MUSD | J7 jorn |
|---|---|---|---|---|---|---|---|
| 3.1f | lluvia | 605 | 345 | 0.073 | **29.36** | 52.62 | 4829 |
| 3.1m | lluvia | 605 | 285 | 0.000 | 31.25 | 52.60 | 4875 |
| 3.2f | pozos | 605 | 255 | 0.058 | 30.20 | 52.54 | 4829 |
| 3.2m | pozos | 605 | 235 | 0.000 | 31.13 | 52.60 | 4875 |
| 3.3f | pozos en SPI | 440 | 280 | 0.061 | 30.03 | 52.61 | 4829 |
| 3.4f | lluvia O pozos | 605 | 365 | 0.061 | 29.86 | 52.52 | 4824 |

### Dimensionar vale 21.6 MUSD

Por los mejores de cada familia, 13.47 MUSD (31%): 42.83 contra 29.36. Pero la
comparacion limpia es la de la celda del decreto, que fija el umbral del Acuerdo
en -1.04 y aisla el efecto del tamanio:

```
                      familia 2      familia 3     diferencia
referencia fija          56.50          34.89      -21.61 MUSD
referencia movil         56.90          35.29      -21.61 MUSD
```

La diferencia es **la misma a dos decimales en las dos referencias**, lo que
refuerza que es el tamanio y no una interaccion con el gatillo.

### El eje de capacidad es monotono, y el 0.10 es un borde activo

Mejor J4 factible para cada capacidad, en las seis configuraciones:

```
cap (m3/s)     0.10    0.15    0.20    0.25    0.30    rango
3.1f          29.36   32.97   36.60   40.24   43.87    14.51
3.2f          30.20   33.82   36.81   39.82   42.83    12.63
3.3f          30.03   33.91   37.81   41.71   45.62    15.59
3.4f          29.86   33.87   37.83   41.74   45.66    15.80
3.1m          31.25   36.66   42.03   47.35   52.68    21.43
3.2m          31.13   35.71   40.60   45.56   50.53    19.40
```

**Las cinco capacidades son factibles en las seis configuraciones y la mas chica
gana siempre.** No hay intercambio: cada incremento solo agrega CAPEX sin comprar
servicio. Las 69 celdas factibles del 3.1f a 0.10 son **las mismas 69** que a
0.30.

Dos lecturas:

1. **El 0.10 es un borde ACTIVO de la grilla**, no una restriccion del problema:
   el optimo esta pegado al limite elegido, de modo que el CAPEX minimo
   defendible del paper es hoy un borde de grilla y no un resultado. **El codo del
   deficit esta por debajo de 0.10 m3/s.**
2. **Sobredimensionar cuesta ~48% mas con referencia movil** (rango 21.43 contra
   14.51 en el `.1`): la planta grande pasa mas tiempo apagada esperando un
   disparo que llega tarde.

Cuanto sobra la planta, en numeros: el deficit sin acciones es 2.1808 Mm3 en 33
anios, unos **0.066 Mm3/anio**, y una planta de 0.10 m3/s continua produce **3.15
Mm3/anio**, ~48 veces el deficit promedio anual. Aun concentrando 20% del deficit
del horizonte en un solo anio bastarian **0.014 m3/s**.

### El observable no informa nada

Dentro de la familia 3 las seis configuraciones caben en **1.89 MUSD** (29.36 a
31.25), y de esos 1.89 la mayor parte es el tipo de referencia. En la celda del
decreto es tajante, y en las dos familias:

```
familia 2    2.1f  2.2f  2.3f  2.4f  ->  56.50 MUSD las cuatro
             2.1m  2.2m              ->  56.90 MUSD las dos
familia 3    3.1f  3.2f  3.3f  3.4f  ->  34.89 MUSD las cuatro
             3.1m  3.2m              ->  35.29 MUSD las dos
```

Cuatro observables distintos —lluvia, pozos fisicos, pozos en escala de SPI, y la
O logica— con el **mismo numero a dos decimales**. Lo unico que mueve la aguja es
el tipo de referencia, y mueve **0.40 MUSD**, identico en las dos familias.

Es evidencia directa a favor de la conclusion fuerte, e **independiente del
DPS**: con el umbral del Acuerdo fijado por el decreto, el indice de gatillo no
lleva informacion accionable en esta cuenca.

## 2.6 Familia 4: crecer por etapas no compra nada y pierde la garantia

Agrega el crecimiento con tres parametros legibles —`c1` tope del primer
compromiso, `paso` cuanto sube cada ampliacion, `espera` anios minimos entre
campanias— en 12 combinaciones: 11 x 11 x 12 = **1452 celdas**. Corrido solo el
**4.2f** (gatillo de pozos), 137 min.

| caso | gatillo | celdas | factibles | J2 Mm3 | J4 MUSD | J3 MUSD | J7 jorn |
|---|---|---|---|---|---|---|---|
| 4.2f | pozos | 1452 | 504 | 0.094 | 29.88 | 53.16 | 4865 |

Mejor J4 factible para cada valor de los ejes de crecimiento:

```
c1     (m3/s)   0.05 -> 29.88   0.10 -> 31.92   0.15 -> 34.09
paso   (m3/s)   0.05 -> 29.88   0.10 -> 31.05
espera (anios)  3    -> 31.44   5    -> 29.88
```

**Resultado 1: en costo empata, y es levemente peor.** 29.88 contra los 29.36 de
la familia 3. En la celda del decreto es mucho peor: **49.57 contra 34.89, 14.68
MUSD de penalizacion**.

**Resultado 2, el decisivo: la familia 4 nunca alcanza deficit cero.** Su piso es
**0.00505 Mm3, en 0 de sus 1452 celdas**, y llegar a ese piso cuesta 47-53 MUSD.
La familia 3 toca cero exacto en **170 de 605 celdas**, la mas barata a 30.95. El
mecanismo: con 3 anios de desfase de construccion mas la espera minima entre
campanias, en los mundos peores siempre queda una ventana en que la capacidad
instalada va por detras de la demanda.

Dicho de otro modo: **escalonar la obra convierte una politica que puede
garantizar el servicio en una que no, sin ahorrar a cambio.**

**Resultado 3: los tres ejes optimos estan en el borde de la grilla** —el primer
compromiso mas chico, el paso mas chico, la espera mas larga—. Los dos primeros
son bordes activos, en la misma direccion que el eje de capacidad de la familia 3.

## 2.7 Familia 5: el DPS

`decreto_sequia.py` enumera una FORMA de regla fijada de antemano y optimiza un
parametro dentro de ella; un DPS optimiza una FUNCION de decision. La diferencia
acota lo que se puede concluir:

```
pierde la regla  ->  "la regla del decreto es demasiado rigida"
pierde la red    ->  "el indice no tiene informacion accionable aqui"
```

Corrido: 2 semillas (42, 43), 1000 evaluaciones, poblacion 50, **405 min cada
una**, frente de 50 politicas, 42 parametros. Estado
`['spi_12', 'built_desalacion_completa']`, levers `act_acuerdo` y
`act_desalacion_completa`.

**El DPS si observa el estado construido**, y con capacidad continua no como
bandera sino como capacidad instalada escalada a [0,1]. La regla usa el estado
construido solo como **trinquete de irreversibilidad**
(`on = float(lever in self._built)`): es consecuencia de la decision, no insumo de
ella, y su umbral es una constante del horizonte.

Capacidad por etapas, que **ninguna regla de las familias 2 y 3 tiene**: primer
compromiso topado en 100 L/s, puede crecer a 300; paso minimo 20 L/s; espera de 5
anios entre campanias; cada campania posterior paga 30% del CAPEX fijo (1.94
MUSD); 3 anios de desfase entre pagar y recibir. La familia 4 existe para darle
esa capacidad a una regla.

**Las dos ramas estan corridas**, con dos semillas cada una y los metadatos de los
cuatro `.dat` verificados: `historica` el 30-11 (405 min cada semilla) y `movil` el
01-12 (393 y 394 min). La serie `historica` se compara con las reglas `f` y la
`movil` con las `m`; el resultado esta en 2.8.

**La asimetria que abarata la prueba.** Para REFUTAR que el indice es inutil
basta UNA semilla que supere a la regla: es una prueba de existencia. Para
SOSTENER un resultado negativo hacen falta varias. Las dos semillas cumplen el
primer caso, asi que **no hacen falta las semillas 44-46** salvo que el resultado
se dé vuelta.

## 2.8 Los frentes en dos objetivos

Complementa lo anterior: ahi se compara el ganador de cada familia bajo un
criterio fijo; aqui se compara **todo el frente**, que es lo que muestra donde
esta el compromiso y donde no lo hay.

### J2 contra J4

Frente agregado de cada familia, como envolvente de sus subcasos, separando el
tipo de referencia. Puntos (J2 Mm3, J4 MUSD), los dos minimizando:

```
1f   (0.195, 27.12)
1m   (0.280, 30.06)  (0.280, 29.81)  (0.293, 28.31)
2f   (0.000, 52.05) ... (0.076, 42.83) ... (0.163, 28.38)        15 puntos
2m   (0.000, 52.47) ... (0.145, 45.06) ... (0.265, 30.38)        10 puntos
3f   (0.000, 30.80) ... (0.073, 29.36) ... (0.163, 28.00)         8 puntos
3m   (0.000, 31.13) ... (0.225, 30.81)  (0.233, 30.43)            4 puntos
4f   piso en J2 = 0.005;  NO ALCANZA J2 = 0
5    (0.000, 28.29)  (0.132, 27.82)  (0.183, 26.88)               3 puntos
```

Costo minimo para no pasar de cada nivel de deficit, `—` = no lo alcanza:

| caso | 0 | 0.025 | 0.05 | **0.10** | 0.15 | 0.20 | 0.30 |
|---|---|---|---|---|---|---|---|
| 1 historica | — | — | — | — | — | 27.12 | 27.12 |
| 2.2f | 52.05 | 52.05 | 52.05 | **42.83** | 36.85 | 28.38 | 28.38 |
| 3.1f | 30.95 | 30.95 | 30.95 | **29.36** | 28.59 | 28.59 | 28.59 |
| 5 DPS | 28.29 | 28.29 | 28.29 | **28.29** | 27.82 | 26.88 | 26.88 |

**El salto 2 -> 3 esta en el extremo de deficit cero, no en el de costo.** Con
planta fija el cero cuesta 52.05; dimensionandola, 30.80. En el otro extremo los
dos convergen (28.38 contra 28.00): cuando la politica acepta 0.163 Mm3 la planta
casi no opera y da igual de que tamanio se construyo. **El valor de dimensionar
esta donde se exige servicio.**

**El frente de la familia 3 es casi plano: 30.80 a 28.00, un rango de 2.80
MUSD**, contra 23.67 de la familia 2. Con planta fija el decisor enfrenta un
compromiso real entre deficit y costo; dimensionandola, el compromiso
practicamente desaparece. **La tension entre los dos objetivos era un artefacto
de la restriccion de tamanio**, no del sistema.

### J4 contra J7: el compromiso distributivo

J7 se maximiza. Frente minimizando J4 y maximizando J7:

```
2f   (28.38, 4878) ... (45.24, 5283) ... (64.99, 5824)
3f   (28.00, 4882) ... (34.89, 5383) ... (64.86, 5828)
4f   (27.98, 4885) ...                   (64.9,  5831)
5    (26.88, 4863) ... (42.32, 5423) ... (65.21, 5881)
```

**Las cuatro familias caen sobre una sola curva.** De ~4860 jornadas a 28 MUSD
hasta ~5820 a 65 MUSD, con los frentes casi superpuestos. El compromiso entre
costo y trabajo agricola **no depende del mecanismo**: ni del tamanio de la
planta, ni del indice de gatillo, ni de que sea regla o red neuronal. Depende de
cuanta agua se traspasa, y eso es la misma fisica en todas las familias. Es lo
contrario de lo que pasa con el deficit, donde dimensionar vale 21.6 MUSD.

**Y la celda elegida esta siempre en el piso del rango de trabajo.** La factible
mas barata entrega 4790-4880 jornadas cuando dentro de sus propias celdas
factibles hay opciones de 5660-5830:

| caso | J7 elegida | J7 max factible | J7 min factible |
|---|---|---|---|
| 2.2f | 4827 | 5666 | 4773 |
| 3.1f | 4829 | 5722 | 4773 |
| 3.4f | 4824 | 5722 | 4773 |
| 4.2f | 4865 | 5831 | — |
| 5 DPS | 4844 | 5423 | 4844 |

El criterio —cumple el techo, y de esas la mas barata— **selecciona
sistematicamente las politicas que mas empleo agricola destruyen**, porque
minimizar J4 es maximizar el traspaso. La diferencia es de ~880 jornadas, **18%**,
y esta disponible: son celdas que ya cumplen el techo de agua potable. Es un costo
distributivo que el criterio no ve y que el frente completo si muestra.

### La referencia movil pierde en un plano y no en el otro

En J2 contra J4 pierde de forma sistematica: familia 2 a deficit cero, 52.05 fija
contra 52.47 movil; familia 3, 30.80 contra 31.13. Pero en J4 contra J7 **no
queda dominada**: la familia 2 movil alcanza 30.38 MUSD con 4934 jornadas, y la
fija no tiene ningun punto con J4 <= 30.38 y J7 >= 4934 a la vez (su punto vecino
es 28.38 con 4878).

El mecanismo es coherente: reestandarizar con ventana corrediza va **normalizando
la sequia**, el gatillo se atrasa, se traspasa menos agua y **queda mas trabajo
agricola en pie**, al precio de mas deficit y mas costo. La movil no es una
politica mal calibrada: es **mas conservadora con el agricultor**. En los dos
objetivos de agua potable pierde, en el distributivo gana.

**El DPS tambien distingue las dos referencias, y tambien pierde la movil.**
Corrido el 01-12-2026, semillas 42 y 43, 393 y 394 min, `modo: movil` verificado en
los metadatos de los dos `.dat`:

```
                        J4 a J2 = 0     politicas a J2 = 0     J7 ahi
DPS historica             28.29 MUSD           4 de 100          4844
DPS movil                 28.85 MUSD           3 de 100          4836
                          +0.56 MUSD
```

Importa porque **la forma funcional no rescata la referencia movil**: una red
neuronal con el estado continuo a su disposicion pierde 0.56 MUSD por
reestandarizar, el mismo signo y el mismo orden de magnitud que el +0.40 de las
reglas de las familias 2 y 3. La penalizacion no viene de que la regla sea rigida:
**viene de la informacion**. Reestandarizar borra la tendencia, y lo que se borra
no se recupera con mas flexibilidad de decision.

Con esto la comparacion fija/movil queda cerrada en **tres de los cuatro
peldanios** (familias 2, 3 y 5). Falta solo el 4.2m, que no esta lanzado.

### El DPS contra la regla: la ventaja es dimensionamiento

Contra la familia 3, con la regla eligiendo tamanio igual que el DPS:

```
regla 3.1f, cap 0.10   J2 0.000 Mm3   J4 28.59 MUSD
DPS                    J2 0.000 Mm3   J4 28.29 MUSD
```

**0.30 MUSD, un 1.1%.** Contra la familia 2, con la planta fija en 0.3 m3/s, la
misma comparacion da 58.55 contra 28.29, un factor 2.07: la regla construia el
doble de lo necesario y pagaba su CAPEX. **Casi toda la ventaja del DPS es
dimensionamiento, no condicionalidad del indice.**

Dominancia contra la familia 2 (693 celdas de las seis `obra_*`):

| | 5D (optimizado) | 4D (reportado) |
|---|---|---|
| reglas dominadas por alguna politica | 651/693 = **93.9%** | 418/693 = 60.3% |
| politicas dominadas por alguna regla | 2/100 = 2.0% | 3/100 = 3.0% |
| epsilon aditivo DPS->reglas | **0.031** | 0.050 |
| epsilon aditivo reglas->DPS | 0.351 | 0.326 |

Falta el mismo calculo contra `cap_*` y `crec_*`. Y como el 0.10 es un borde
activo, el 1.1% es provisional: si el barrido bajo 0.10 sigue bajando el costo de
la regla, la brecha puede invertirse.

### Por que el frente del DPS tiene solo 3 puntos en el plano J2-J4

No es falta de muestreo: son 100 soluciones con **99 combinaciones (J2, J4)
distintas**. NSGA-II optimiza cinco objetivos, y al proyectar sobre dos un punto
no dominado en 5D puede quedar dominado — pierde por J4 contra otro que es peor
en J51 o J52, que la proyeccion no muestra. **97 de los 100 quedan dominados** en
ese plano.

La familia 1 tiene 1 punto por otra razon, y esa si es un resultado: la
correlacion de Pearson entre J2 y J4 sobre sus 410 celdas es **+0.991**. Deficit y
costo se mueven juntos, los seis puntos de menor J4 son los mismos seis de menor
J2, y una sola celda domina a las otras 409. En la familia 2 esa correlacion cae a
+0.31/+0.50 y en la 3 a +0.55/+0.66: ahi si hay frente, porque la desaladora
introduce costo que no compra proporcionalmente mas servicio.

## 2.9 El Acuerdo esta saturado en todas las reglas corridas

### Que se midio, exactamente

Umbral del Acuerdo de la celda ganadora en **las trece configuraciones de regla
corridas** —las seis de la familia 2, las seis de la familia 3 y el 4.2f—:

```
u_acuerdo* = +1.4570  en las 13, y +1.4570 es el MAXIMO de la grilla del SPI12
```

Y dentro de la familia 3, tambien en **cada una de las cinco capacidades** por
separado:

```
cap (m3/s)      0.10    0.15    0.20    0.25    0.30
u_acuerdo*     +1.457  +1.457  +1.457  +1.457  +1.457
```

Esta **saturado**: el mismo fenomeno verificado directamente en la familia 1, donde
a umbral +1.5 los disparos son 771 de 771 posibles. El Acuerdo esta encendido
siempre, y achicar la planta no lo mueve porque **no le queda margen que mover**.

La razon de fondo es fisica y esta medida: el Acuerdo entrega **como maximo 0.025
m3/s**, y la restriccion activa es el cupo del acuifero de Q09 (3.2). Con la
planta en 0.10 la planta es **cuatro veces el Acuerdo**: la planta cubre todo y el
Acuerdo es un complemento marginal que conviene dejar encendido porque es barato.

J7 ademas va **al reves** de lo que haria una sustitucion: con la planta mas chica
queda *mas* trabajo agricola (4829 contra 4795). Son 0.7%, que no basta para
afirmar un mecanismo, pero el signo descarta que achicar la planta exprima al
agricultor.

### Y sigue saturado donde la planta es mas chica que el Acuerdo

La objecion natural al parrafo anterior es que a 0.10 m3/s la planta es cuatro veces
el Acuerdo, de modo que no competir no prueba nada: nadie sustituye lo grande por
lo chico. La prueba limpia exige una planta **del mismo orden** que el Acuerdo o
menor, y eso recien pasa bajo 0.05 m3/s.

Corrido el 01-12-2026 con **capacidad 0.01 m3/s**, que es **2.5 veces mas chica**
que el maximo del Acuerdo (0.025):

```
                      J4 MUSD   J2 Mm3    u_acuerdo*
capmin_obra_spi48      29.27    0.0814    +1.4570   SATURADO
capmin_obra_bsat       29.62    0.0718    +1.4570   SATURADO
```

**Sigue saturado.** En el unico regimen donde las dos acciones del decreto son
comparables en tamanio —y de hecho con el Acuerdo siendo la mas grande de las dos—
el optimo sigue siendo tener el Acuerdo encendido siempre. La hipotesis de
sustitucion queda refutada tambien ahi, que es donde era comprobable.

Lo que si cambia con la planta chica es **la garantia de servicio**:

```
                           cap 0.01       cap 0.10
J2 minimo alcanzable       0.0408 Mm3     0.000 Mm3 (exacto, 170/605 celdas)
celdas factibles           15 de 121      69 de 121
celda del decreto          NO factible    factible, 34.89 MUSD
mejor J4 factible          29.27 MUSD     29.36 MUSD
```

O sea: bajar de 0.10 a 0.01 ahorra **0.09 MUSD** —el eje de capacidad es
practicamente plano por debajo de 0.10, contra +14.51 MUSD entre 0.10 y 0.30— pero
**el 0.01 ya no puede llevar el deficit a cero** ni cumplir el techo con el umbral
del decreto. **El codo esta entre 0.01 y 0.10**, y las cuatro capacidades
intermedias (0.02 a 0.05) lo ubican. Corriendo (3.5).

### Hasta donde alcanza la afirmacion

No es «en ningun experimento». El alcance exacto:

| | |
|---|---|
| **cubierto** | las 13 configuraciones de regla de las familias 2, 3 y 4, con capacidades de 0.10 a 0.30 m3/s y primer compromiso de 0.05 a 0.15, **mas las dos configuraciones a 0.01 m3/s** |
| **en curso** | las capacidades intermedias, 0.02 a 0.05 m3/s |
| **no aplica** | la familia 5: el DPS no tiene umbral, su decision es una funcion continua, asi que la pregunta «donde queda el umbral optimo» no tiene forma ahi |

## 2.10 Lo verificado

- **Familia 0 == regla que nunca dispara**: diferencia relativa maxima 4.16e-06,
  el limite de precision del CSV (6 cifras significativas).
- **El eje de capacidad no altera el camino sin capacidad**: una celda corrida sin
  `--capacidades` reproduce la ya calculada con diferencia absoluta **0.0** y
  `por_escenario` identico. Repetido despues de agregar el eje de crecimiento.
- **La tarifa mueve precios, no volumenes**: J2 y J7 bit a bit identicos
  (diferencia relativa maxima 0.000e+00) en 121 celdas x 12 mundos al cambiar
  1500 por 1200. J4 -1.56%, J3 -1.02%.
- **Las familias comparten mundo**: ver 1.6.
- **12 mundos en todas las familias**: ver 1.3.

---

# 3. Discusion y propuestas

## 3.1 El SGI no extrapola, y para que sirve entonces

La transformacion es un `interp` contra la CDF empirica del registro observado, y
`interp` **satura** fuera del rango: cuando la profundidad simulada pasa la mayor
jamas medida, el indice se queda pegado en el piso de **-4.7534** = Phi^-1(1e-6).
Sobre este ensamble pasa el **19.1% de las revisiones**.

Consecuencias:

- los cuantiles 1, 5, 10 y 15% del SGI son todos -4.753, asi que la grilla
  emparejada colapsa de 11 valores a 8;
- `bsat` si extrapola, porque es una razon fisica y no un cuantil: donde el SGI se
  satura, `bsat` sigue bajando;
- fuera de la zona saturada el SGI es una transformacion **monotona** del `bsat`
  (Spearman +0.9886, Pearson +0.9260): mismo ordenamiento, otra escala.

**La ventaja de transferibilidad del SGI se paga quedando ciego justamente en las
sequias peores**, que son las que deciden la obra.

**Entonces para que sirve.** Tres cosas, en orden de solidez:

1. **Como resultado negativo, que es su mayor valor aqui.** El SGI se propuso
   porque `bsat` no es transferible: un umbral de 0.9365 no significa nada en otra
   cuenca, mientras que -1.04 es el percentil 15 en cualquier parte. Medirlo
   mostro que esa transferibilidad es **nominal**: se transfiere el nombre del
   umbral, no su capacidad de discriminar, porque en una de cada cinco revisiones
   el indice ya no distingue. Eso contradice la premisa con que se propuso la
   corrida, y es en si mismo un hallazgo publicable sobre el diseno de reglas de
   sequia basadas en agua subterranea.
2. **Es el unico que permite la O logica.** El 2.4f/3.4f gatilla con
   `min(spi_48, sgi)`, y eso solo es legitimo porque los dos estan en la misma
   escala estandarizada. Con `bsat`, centrado en 1.0, el minimo nunca lo pondria
   el acuifero y la O quedaria inoperante.
3. **Es reparable.** El defecto no es del indice sino de la cola de su CDF
   empirica. Ajustarle una cola parametrica —una Weibull o una GEV sobre el 10%
   inferior del registro— devolveria discriminacion en la zona saturada
   conservando la escala transferible. **Propuesta pendiente** (3.6, E8).

Que el 3.3f y el 3.2f den **exactamente lo mismo** en la celda del decreto (34.89
MUSD) es consistente con el punto 3: fuera de la saturacion son el mismo
ordenamiento.

## 3.2 El tope del Acuerdo no tiene holgura, y la correccion `k` esta apagada

Liberar el tope por enlace **no entrega ni un m3**: sin tope, el caudal maximo que
alcanza cualquier enlace es **24.6 L/s** (Pichidangui; Quilimari 11.4, ElEsfuerzo
5.8, el resto <1) contra una convencion de 25. La convencion esta justo sobre el
techo fisico. La restriccion activa es el cupo del acuifero de Q09 —la entrega
iguala el cupo en **31.9%** de las semanas, 23.7 a 46.6 segun el mundo— y en lo
demas la demanda residual. **El tope no es una palanca usable.**

La correccion de produccion por exceso de cesion
(`ACUERDO_K_SHORT_TON_POR_MM3`) esta construida y verificada pero **en reposo, con
k=0**. Medida en 1023 short ton/Mm3 = 2320 jornadas/Mm3, de las zonas Q05 y Q06.
Se rechaza el k global de cuenca (1188) porque cuatro zonas ganan agua 0.4-1.8% y
pierden produccion 0.3-7.5% de forma consistente 12/12, que es confusion de
entrenamiento y no causalidad. Limite de validez: Q05 y Q06 pasan de 64.9%/60.2% a
88%/81% de agua retirada, donde una recta es cualitativamente erronea para un
cultivo perenne; el sesgo **subestima** la perdida.

## 3.3 El techo de 0.10 Mm3 es una convencion sin respaldo

Ver 1.8. Es la limitacion mas importante del documento porque **todas las tablas
de «la factible mas barata» la heredan**, incluida la tabla maestra de 2.1. La
sensibilidad (0.05 y 0.20) no necesita computo nuevo, solo re-leer los `.npz` con
otro `TECHO` (3.6, E4).

## 3.4 Lo que el experimento sugiere revisar del decreto

Tres cosas, en el orden en que los resultados las sostienen:

1. **El umbral condicional es lo que cuesta, no el instrumento.** El Acuerdo con
   umbral -1.04 deja J4 en 54.20 MUSD; permanentemente encendido, en 27.12, y con
   menos deficit. La condicionalidad del decreto es lo que domina la perdida, y lo
   paga el agro en empleo (-11.8% de jornadas). La pregunta de politica no es
   «cuando activar» sino **si tiene sentido activar y desactivar**.
2. **El indice de gatillo de la obra es irrelevante en esta cuenca.** Cuatro
   observables distintos dan el mismo J4 a dos decimales. El esfuerzo de
   monitoreo y de reglamentacion que exigiria elegir un indice **no tiene
   contraparte medible** aqui.
3. **Dimensionar la obra es lo unico comparable al umbral en magnitud** (21.6
   MUSD), y escalonarla cuesta 14.68 MUSD ademas de perder la garantia de
   servicio. Si hay una decision tecnica que merece discusion reglamentaria, es el
   tamanio, no el gatillo.

## 3.5 Costos medidos y cola en curso

```
celda de rejilla        ~30 s de CPU
familia 1, 2 superf.    2 h 49 min   820 celdas con 2 workers
familia 2, 6 configs    2 h 00 min   693 celdas con 5 workers
familia 3, 6 configs    3 h 13 min   3465 celdas con 5 workers
  por config            47 a 86 min  (las moviles tardan mas: re-ajustan las
                                      gammas en cada corte)
familia 4, 1 config     2 h 17 min   1452 celdas con 5 workers
DPS, por semilla        405 min      1000 evaluaciones, 12 mundos
```

Las semillas del DPS van una por nucleo, asi que N en paralelo cuestan ~6.8 h de
reloj y no 6.8N. El emulador evalua los 12 mundos **por lote**, de modo que el
costo por evaluacion crece mucho menos que linealmente con el numero de mundos:
no se estima escalando por mundo.

**Nada de esto se lanza desde la sesion de Claude**: el teardown de la aplicacion
mata el arbol de procesos. Va por tarea del Programador, y al desconectar el RDP
se usa `tscon`.

**En curso ahora:**

| tarea del Programador | que corre | termina |
|---|---|---|
| `Capacidad_chica` | 3.1f y 3.2f con las seis capacidades, 0.01 a 0.10 m3/s, 1452 celdas | ~12:35 del 01-12 |

Lo de la noche del 30-11 ya termino: `Cola_DPS_movil` entrego los dos `.dat` a la
01:38 (393 y 394 min) y `Cola_capacidad_chica` entrego sus dos `.npz` a las 02:04.

**Por que el barrido se esta corriendo de nuevo.** El `.npz` de la noche salio con
**121 celdas y una sola capacidad, el 0.01**, en vez de las 726 y seis que pedia el
experimento. La causa es el entrecomillado de `Start-Process -ArgumentList` en la
cola: une los elementos con espacios sin comillarlos, de modo que el string
`'0.01 0.02 0.03 0.04 0.05 0.10'` se partio en seis y al lanzador solo le llego la
primera capacidad; las otras cinco quedaron como argumentos posicionales sueltos,
que PowerShell descarta sin avisar. Es el mismo tipo de falla silenciosa que las
variables de entorno de 1.6: corrio 25 min y devolvio numeros validos de un
experimento mas chico. Corregido en `encolar_capacidad_chica.ps1`, con el caso
anotado en el codigo. Los dos `.npz` del 0.01 estan respaldados en
`results/experimento_decreto/respaldo_cap001/`, y el 0.01 va repetido en la corrida
nueva, de modo que sirve de control.

---

## 3.6 Experimentos faltantes

Ocho, en orden de prioridad. «Cola» = ya encolado y corriendo; el resto no esta
lanzado. El costo es de reloj, no de CPU.

| # | experimento | para que | costo | estado |
|---|---|---|---|---|
| **E1** | **DPS `modo movil`**, semillas 42 y 43 | peldanio que faltaba para comparar movil contra fija en los cuatro niveles (2.8) | 6.6 h | **LISTO** 01-12 01:38. Movil pierde 0.56 MUSD |
| **E2** | **Capacidades 0.01-0.10 m3/s** en 3.1f y 3.2f | el 0.10 es borde activo (2.5) y es la unica region donde planta y Acuerdo son comparables en tamanio (2.9) | 2.4 h | **parcial**: el 0.01 esta (Acuerdo sigue saturado, J2 no llega a cero). Las cuatro intermedias corriendo, ~12:35 del 01-12 |
| **E3** | **Comparacion formal de frentes** en los cuatro niveles: dominancia y epsilon del DPS contra `cap_*` y `crec_*` | **es la conclusion del paper**; hoy solo esta hecho contra la familia 2 (2.8) | sin computo nuevo, solo lectura de `.npz` y `.dat` | falta |
| **E4** | **Sensibilidad del techo**: releer todo con `TECHO` = 0.05 y 0.20 Mm3 | la convencion de 0.10 no tiene respaldo y todas las tablas la heredan (3.3) | sin computo nuevo | falta |
| **E5** | **Simetria de la familia 4**: 4.1f, 4.2m, 4.3f, 4.4f | el **4.2m** cierra el argumento de la referencia movil; los otros tres dan la fila completa de la tabla de 2.5 | ~9 h (2.3 h cada uno) | falta |
| **E6** | **Efectos principales de las familias 2 a 4**, como los de 2.4 para la familia 1 | `leer_casos.py` da las tablas y los ejes, no los efectos cruzados | sin computo nuevo | falta |
| **E7** | **Barrido mas fino bajo 0.01 m3/s**, solo si E2 no encuentra el codo | a 0.01 la planta todavia produce 4.8 veces el deficit promedio anual, de modo que el borde puede seguir activo | ~2 h | condicionado a E2 |
| **E8** | **Cola parametrica para el SGI** (Weibull o GEV sobre el 10% inferior) y re-correr 2.3f/3.3f/2.4f/3.4f | devolveria discriminacion en el 19.1% de revisiones saturadas conservando la escala transferible (3.1) | ~1 h de codigo + 2 h de corrida | falta |

**Descartado a proposito:** las semillas 44-46 del DPS. Por la asimetria de 2.7,
refutar basta con una semilla que supere a la regla, y las dos corridas ya la
dan; solo harian falta si el resultado se diera vuelta.

### Figuras que faltan

Hay **0 PNG**. Las tres llevan los resultados mas limpios y no necesitan computo:

- **F1, la familia 1**: los ocho subcasos con los tres efectos principales y la
  saturacion en +1.500.
- **F2, la escalera de familias**: J4 de la mejor configuracion de cada familia,
  donde se ve que dimensionar vale 21.6 MUSD, que el gatillo vale 0.00 y que la
  familia 4 no llega al cero. Es graficar la tabla de 2.2.
- **F3, los dos planos de 2.8** (J2-J4 y J4-J7), con fija y movil separadas.

### Texto que falta

- **T1**: `PRESENTATION_OUTLINE.md` es del 19-11 y sus laminas 13-14 describen mal
  el decreto.
- **T2**: la salvedad de la derogacion de la Res. 1331/2022 — Res. 2673 EXENTA del
  08-AGO-2025, con el Resuelvo 5 modificado por Res. 3977 EXENTA, D.O. 10-01-2024.
