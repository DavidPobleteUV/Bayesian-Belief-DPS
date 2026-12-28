# Los siete casos: sin adaptacion y las seis configuraciones del decreto

Resumen cerrado de **la politica nula mas seis configuraciones**, con las dos
figuras del experimento. Es un documento aparte y autocontenido: el `leame.md`
cubre las seis familias completas (incluidas la planta grande, el crecimiento por
etapas y el DPS), y este se queda solo con el nucleo comparable.

Figuras generadas con `python weap_dps/figuras_casos_decreto.py`.

---

## 1. Que se compara

Tres conjuntos de accion por dos tipos de ventana, mas el control sin acciones:

| | que puede hacer la politica |
|---|---|
| **sin adaptacion** | nada. Es el control: cuanto cuesta el problema si no se interviene |
| **Acuerdo solo** | traspaso de agua del agro al agua potable, condicionado al SPI12 |
| **+ Desal 0.10, SPI** | lo anterior mas una desaladora de 0.10 m3/s, gatillada por `spi_48` (lluvia) |
| **+ Desal 0.10, pozos** | lo mismo, pero gatillada por `bsat` (nivel del acuifero) |

Cada uno de los tres con accion corre con las **dos ventanas**:

| ventana | que hace |
|---|---|
| **fija** (`historica`) | el indice se estandariza una vez contra el registro observado y queda congelado los 33 anios |
| **movil** | se reestandariza en cada revision con ventana corrediza, de modo que el clima reciente redefine que cuenta como «seco» |

**Por que la desaladora va fija en 0.10 m3/s.** Es la capacidad mas chica del
catalogo barrido (0.10 a 0.30) y **gana en las seis configuraciones**: el eje de
capacidad es monotono y cada incremento solo agrega CAPEX sin comprar servicio.
Fijarla en 0.10 no descarta ningun optimo y deja el umbral del Acuerdo como unico
eje del grafico; mezclar las cinco capacidades haria que cada punto viniera de una
planta distinta.

**Por que no esta el SGI.** El tercer observable de pozos, el SGI, se corrio y da
30.03 MUSD —entre el SPI (29.36) y el `bsat` (30.20)— y en la celda del decreto da
exactamente lo mismo que los otros tres. O sea **dejarlo fuera no cuesta nada en
resultados**, y ademas esta defectuoso: satura en −4.7534 en el **19.1% de las
revisiones**, justo en las sequias peores, y fuera de esa zona es una
transformacion monotona del `bsat` (Spearman +0.9886). Su valor es de resultado
negativo, no de observable operativo.

### Como se lee cada caso

Cada configuracion es una rejilla de **celdas**: una celda es una combinacion
concreta de umbrales ya evaluada en **12 mundos climaticos** (8 proyecciones GCM y
4 sequias sinteticas de 10 anios). Los objetivos son **robustos**: `media + 1.0 x
semidesviacion` sobre esos 12 mundos, contando solo la cola mala.

Para elegir «el mejor» de cada caso hacen falta dos pasos:

```
FACTIBLE   J2 <= 0.10 Mm3, exigido sobre el valor robusto de los 12 mundos
GANA       entre las factibles, la de menor J4
```

El techo de 0.10 Mm3 equivale a eliminar el **95.4%** del deficit que habria sin
hacer nada. Es una convencion, no una norma citada.

### Los cuatro objetivos

| | que mide | direccion |
|---|---|---|
| **J2** | deficit de agua potable acumulado, Mm3 | minimizar |
| **J4** | costo de suministro, VAN al 10%, MUSD | minimizar |
| **J3** | valor de la produccion agricola, VAN al 10%, MUSD | **maximizar** |
| **J7** | trabajo agricola, jornadas/anio | **maximizar** |

---

## 2. La tabla

Linea base, robusta sobre los 12 mundos:

| | J2 deficit | J4 costo | J3 produccion | J7 trabajo |
|---|---|---|---|---|
| **sin adaptacion** | 2.1808 Mm3 | 65.15 MUSD | 55.36 MUSD | 5865 jornadas |

Los seis casos con su umbral optimizado, o sea lo mejor que cada configuracion
puede dar. Entre parentesis, la variacion contra no hacer nada:

| caso | ventana | J2 Mm3 | J4 MUSD | J3 MUSD | J7 jorn | cumple el techo |
|---|---|---|---|---|---|---|
| **Acuerdo solo** | fija | 0.195 (−91%) | **27.12** (−58%) | 53.09 (−4.1%) | 4871 (−17.0%) | **no** |
| **Acuerdo solo** | movil | 0.280 (−87%) | 30.06 (−54%) | 53.35 (−3.6%) | 4938 (−15.8%) | **no** |
| **+ Desal, SPI** | fija | 0.073 (−97%) | **29.36** (−55%) | 52.62 (−4.9%) | 4829 (−17.7%) | si |
| **+ Desal, SPI** | movil | **0.000** (−100%) | 31.25 (−52%) | 52.60 (−5.0%) | 4875 (−16.9%) | si |
| **+ Desal, pozos** | fija | 0.058 (−97%) | 30.20 (−54%) | 52.54 (−5.1%) | 4829 (−17.7%) | si |
| **+ Desal, pozos** | movil | **0.000** (−100%) | 31.13 (−52%) | 52.60 (−5.0%) | 4875 (−16.9%) | si |

Y los mismos seis con **el umbral que fija el decreto**, −1.04, para separar lo que
el instrumento puede dar de lo que la norma actual obtiene:

| caso | ventana | J2 Mm3 | J4 MUSD | J7 jorn |
|---|---|---|---|---|
| Acuerdo solo | fija | 1.505 | 54.20 | 5535 |
| Acuerdo solo | movil | 1.609 | 55.19 | 5610 |
| + Desal, SPI | fija | 0.000 | 34.89 | 5383 |
| + Desal, SPI | movil | 0.000 | 35.29 | 5460 |
| + Desal, pozos | fija | 0.000 | 34.89 | 5383 |
| + Desal, pozos | movil | 0.000 | 35.29 | 5460 |

---

## 3. Figura 1: los objetivos contra el umbral del Acuerdo

![objetivos contra el umbral](figuras/fig1_objetivos_vs_umbral_rel.png)

**Que hay en los ejes.** En X, el umbral del Acuerdo sobre el SPI12: el instrumento
se activa **por debajo** de ese valor, asi que moverse hacia la derecha es
**activarlo mas seguido**. El extremo izquierdo es «casi nunca» y el derecho es
«siempre encendido». La linea naranja marca el −1.04 del decreto.

**Que es cada punto.** La celda mas barata que cumple el techo con ese umbral del
Acuerdo, dejando que el resto de la politica —el umbral de la obra— se acomode. Es
una curva de **mejor respuesta**: fija lo que el decreto legisla y deja libre lo
demas. En las curvas de Acuerdo solo, que nunca cumplen el techo, el punto es
simplemente la celda mas barata.

**Trazo continuo = ventana fija; cortado = movil.** Las curvas de SPI van gruesas y
translucidas por debajo, las de pozos finas por encima: **se superponen casi
exactamente**, y eso es uno de los resultados.

**La cruz negra es la politica nula, y esta en el extremo izquierdo por una razon
sustantiva**, no de maquetacion: no hacer nada es exactamente la regla que nunca
dispara, que es el limite del eje hacia la izquierda. Esa equivalencia esta
verificada celda a celda —`caso_cero.py` contra una regla con umbral −5 coinciden
en los 12 mundos y los 8 objetivos con diferencia relativa maxima 4.16e-06—, asi que
la cruz cae sobre la prolongacion de las curvas y no al lado de ellas. La linea
punteada gris lleva su valor a todo lo ancho del panel para poder comparar de un
vistazo.

### Lo que muestra

**1. Las dos curvas de observable son la misma curva.** En los cuatro paneles el
SPI y los pozos quedan indistinguibles en casi todo el rango. El observable con que
se gatilla la obra **no lleva informacion accionable** en esta cuenca: la diferencia
maxima es 0.84 MUSD y en la celda del decreto es cero a dos decimales.

**2. El umbral manda, y su efecto es monotono.** J4 cae de 65 a 27-30 MUSD de
izquierda a derecha, sin optimo interior: **conviene tener el Acuerdo encendido
siempre**. En el extremo derecho la curva se satura —con umbral +1.457 el Acuerdo
dispara en el 100% de las decisiones de los 12 mundos— asi que ensanchar la grilla
no cambiaria nada. No es un borde de grilla: es un techo del problema.

**3. La desaladora aplana la curva del umbral.** Sin obra (azul), J4 va de 65 a 27:
el umbral del Acuerdo vale **38 MUSD**. Con obra (rojo y verde), va de 37 a 29: vale
**8 MUSD**. La obra absorbe casi todo lo que el umbral tenia que resolver, y por eso
la discusion reglamentaria sobre cuando activar el Acuerdo **pierde importancia
apenas existe la planta**.

**4. El deficit (panel J2) separa los casos de forma tajante.** Las curvas con
desaladora estan en **cero exacto** —no redondeado— en todo el rango salvo el ultimo
punto; las de Acuerdo solo nunca bajan del techo. Es la diferencia entre una
politica que puede garantizar el servicio y una que no.

   El repunte del ultimo punto **no es un empeoramiento**: es efecto de seleccion.
   Con el Acuerdo saturado aparecen celdas mas baratas que cumplen el techo con J2
   de 0.073 en vez de 0, y el criterio «la mas barata entre las factibles» las
   elige. El cero sigue disponible, cuesta 30.80 MUSD en vez de 29.36.

**5. La ventana movil esta por encima en J4 y por debajo en J7, en todo el rango.**
Reestandarizar va **normalizando la sequia**: el gatillo se atrasa, se traspasa menos
agua, queda mas trabajo agricola en pie y el sistema paga mas. No es una
calibracion mala, es una postura distinta — mas conservadora con el agricultor.

**6. Los dos paneles de abajo son el precio.** J3 y J7 caen monotonamente hacia la
derecha, o sea en la misma direccion en que mejora el agua potable. **No hay un
umbral que mejore las cuatro cosas**: el instrumento funciona, y lo paga el agro.

---

## 4. Figura 2: los frentes en dos objetivos

![frentes de Pareto](figuras/fig2_frentes_pareto_rel.png)

La figura anterior fija un criterio y muestra un punto por umbral. Esta muestra
**todas las celdas** (puntos tenues) y su **frente de Pareto** (linea), que es donde
se ve si hay compromiso real entre dos objetivos o no lo hay.

**La estrella marca la norma actual**: la celda de cada caso con el umbral del
Acuerdo clavado en −1.04 y D = 26 semanas, elegida con el mismo criterio que el
resto —la mas barata entre las que cumplen el techo—. Lo que separa a la estrella
del extremo bueno de su propia curva es **lo que cuesta la norma tal como esta
escrita**, dentro de esa misma configuracion. Cuando con ese umbral ninguna celda
cumple el techo, que es lo que pasa con el Acuerdo solo, se toma la mas barata
igual y la estrella puede quedar del lado infactible; en el panel derecho, que
grafica solo factibles, esos casos no llevan estrella.

**El DPS si esta en esta figura**, en morado y con sus dos ramas. En la figura 1
no puede estar: ese eje es el umbral del Acuerdo y **el DPS no tiene umbral**, su
decision es una funcion continua de la red, de modo que no hay valor que ponerle
en X. Un frente de Pareto, en cambio, no necesita umbral.

**Salvedad al compararlo:** el DPS **elige su propia capacidad de planta** dentro
de [0.10, 0.30] m3/s, asi que no esta fijado al tamanio del resto de la figura. Su
frente es identico en la version de 0.10 y en la de 0.01, y en esta ultima la
comparacion ya no es a igual tamanio de obra: ahi el DPS entra como referencia de
«lo mejor alcanzable sin restriccion de forma», no como una fila mas de la tabla.

### Panel izquierdo: deficit contra costo

Los dos se minimizan, de modo que **el optimo esta abajo a la izquierda** y la X
negra —sin adaptacion, arriba a la derecha— es el peor punto posible en los dos a
la vez. El eje X es `symlog` porque J2 cubre de cero exacto a 2.18 Mm3.

- **Los tres casos ocupan regiones distintas y no se cruzan.** El Acuerdo solo
  (azul) no alcanza el techo: toda su nube esta a la derecha de la linea morada.
  Los casos con desaladora llegan hasta **cero exacto**, pegados al eje.
- **El frente con desaladora es casi plano.** Con pozos va de 30.80 MUSD a deficit
  cero hasta 28.00 con 0.163 Mm3; con SPI, de 30.95 hasta 28.59 con 0.119. El rango
  completo del frente es de **2.4 a 2.8 MUSD**. Con la planta en 0.10, el compromiso
  entre deficit y costo **practicamente no existe**: exigir servicio completo cuesta
  menos de 3 MUSD sobre la politica mas barata del mismo caso.
- **La ventana movil queda por encima de la fija** en casi todo el frente, lo que
  confirma en el frente completo lo que la tabla muestra en un punto.

### Panel derecho: costo contra trabajo agricola

Aqui J7 se **maximiza**, asi que **el optimo esta arriba a la izquierda**. Solo se
grafican las celdas **factibles**: sin ese filtro el frente lo ocuparian politicas
baratas que no dan servicio, y la pregunta «cuanto empleo cuesta cumplir el techo»
no se podria leer. Por eso el Acuerdo solo no tiene frente en este panel: ninguna
de sus 410 celdas cumple el techo.

La politica nula si aparece, arriba a la derecha y lejos de todo lo demas. Esa
distancia **es el resultado**: conserva 5865 jornadas, mas que cualquier politica
factible, pero al precio de 65.15 MUSD y de no dar el servicio. Sin ella en el
grafico no se ve contra que se esta midiendo la mejora.

- **Los cuatro frentes caen sobre una sola curva.** De ~4825 jornadas a 28-29 MUSD
  hasta ~5700 a ~37 MUSD. El compromiso entre costo y empleo agricola **no depende
  del mecanismo**: ni del observable, ni de la ventana. Depende de cuanta agua se
  traspasa, y eso es la misma fisica en los cuatro casos.
- **Es un compromiso real, y es el unico de los dos.** A diferencia del panel
  izquierdo, aqui la pendiente es pronunciada en todo el rango: cada MUSD ahorrado
  cuesta jornadas.
- **La celda que el criterio elige esta en el extremo inferior izquierdo**, con
  4829 jornadas, cuando dentro del mismo conjunto factible hay opciones de **5700**.
  Son **~870 jornadas, un 18%**, disponibles al precio de ~7 MUSD. El criterio
  «la mas barata entre las factibles» **no puede ver esa diferencia**; el frente si.
- **El DPS gana en costo y pierde en empleo.** Su mejor factible baja a 43.4%
  (fija) y 43.1% (movil) del costo sin adaptacion, por debajo del 45-46% de
  cualquier regla. Pero su frente corre **por debajo** del de las reglas en este
  panel: a igual costo entrega menos jornadas, y su techo de empleo es 92.5%
  contra 97.5% de las reglas. El mecanismo es coherente con todo lo anterior —el
  optimizador compra ahorro traspasando mas agua—, y deja la lectura de politica:
  **la flexibilidad de la red se paga en empleo agricola**, no solo se gana en
  costo. Ademas solo 15 de sus 100 politicas cumplen el techo, contra 69 de 121
  celdas de la regla 3.1f.

---

## 5. Las mismas dos figuras, en por ciento del caso sin adaptacion

Cada objetivo dividido por su valor sin adaptacion. La politica nula queda en
**100% en todos los paneles**, de modo que la cruz negra deja de ser un punto
lejano y pasa a ser el origen de la comparacion.

**Para que sirve esta version.** Los cuatro objetivos estan en unidades distintas
—Mm3, MUSD y jornadas— y en la version absoluta no se pueden comparar entre si:
no hay forma de saber si 25 MUSD «es mas» que 700 jornadas. En por ciento si, y
ahi aparece la asimetria central del experimento.

**Y para que no sirve.** Pierde la magnitud, que es lo que permite juzgar si una
diferencia importa. Un 0.5% de J4 son 0.33 MUSD y un 0.5% de J3 son 0.28 MUSD: el
mismo porcentaje, pesos distintos. Por eso las dos versiones se leen juntas, y
por eso las tablas de la seccion 2 estan en unidades fisicas.

**El 100% no es un optimo**, es el punto de partida. En J2 y J4 bajar es mejorar;
en J3 y J7 bajar es empeorar.

![objetivos contra el umbral, en %](figuras/fig1_objetivos_vs_umbral_rel.png)

![frentes de Pareto, en %](figuras/fig2_frentes_pareto_rel.png)

### Lo que la version relativa deja ver y la absoluta no

**1. La asimetria entre lo que se gana y lo que se paga.** En el mejor punto de
cada caso:

| | respecto del caso sin adaptacion |
|---|---|
| **J2 deficit** | cae a **0%**: se elimina por completo |
| **J4 costo** | cae a **42-48%**: se ahorra mas de la mitad |
| **J3 produccion** | cae a **95-96%**: pierde 4-5% |
| **J7 trabajo** | cae a **82-83%**: pierde 17-18% |

Los dos objetivos de agua potable se mueven **decenas de puntos**; los dos
agricolas, pocos puntos. El instrumento es muy eficaz en lo que viene a resolver
y su costo agricola es comparativamente chico — **salvo en empleo**, que es el
unico de los cuatro que se mueve en un orden intermedio.

**2. El empleo cae cuatro veces mas que la produccion.** 17-18% contra 4-5%, y se
ve de un vistazo porque los dos paneles de abajo comparten escala porcentual. En
la version absoluta esa diferencia esta —52.6 MUSD contra 55.4, y 4829 jornadas
contra 5865— pero hay que calcularla. El traspaso de agua **destruye empleo mucho
mas rapido de lo que destruye valor**: el agricultor que cede agua pierde una
fraccion de su ingreso y el jornalero pierde el trabajo entero.

**3. El techo de servicio es el 4.6% del deficit original.** En el panel de J2
aparece escrito asi, lo que hace evidente lo exigente que es el criterio: se pide
eliminar el 95.4% del problema. En unidades fisicas el 0.10 Mm3 no dice nada por
si solo.

   El eje de J2 va **lineal de 0 a 100%** en esta version, no logaritmico: el
   porcentaje ya normaliza, y obligar a leer potencias de diez encima de eso es
   justo lo que la version relativa viene a evitar. El limite inferior baja algo
   por debajo de cero para que la linea de las politicas con obra —que valen 0%
   exacto— y sus marcadores se vean enteros y no cortados por el borde. El costo
   de la escala lineal es que las curvas con obra quedan pegadas al eje y no se
   distinguen entre si; para eso esta la version absoluta, donde J2 va en symlog.

**4. El panel derecho de la figura 2 se vuelve legible como intercambio.** Va de
(46%, 82%) a (70%, 97.5%): **24 puntos de costo compran 15 puntos de empleo**.
Esa pendiente —aproximadamente 0.6 puntos de empleo por punto de costo— es la
unica forma compacta de enunciar el compromiso distributivo, y no se puede
escribir con ejes en MUSD y jornadas.

---

## 6. Lo que se concluye de los siete

1. **El Acuerdo solo es el mas barato y es el unico que no sirve.** 27.12 MUSD
   contra 29.36, pero deja 0.195 Mm3 de deficit y no cumple el techo en ninguna de
   sus 410 celdas. No compra servicio: compra ausencia de obra. Los **2.24 MUSD** de
   diferencia son el precio de poder garantizar el suministro, y equivalen al 3.4%
   del costo de no hacer nada.

2. **El observable no informa.** SPI y pozos difieren en 0.84 MUSD con ventana fija
   y 0.12 con movil, y con el umbral del decreto dan **34.89 MUSD los dos, identico
   a dos decimales**. El esfuerzo de monitoreo y de reglamentacion que exigiria
   elegir un indice no tiene contraparte medible aqui.

3. **La ventana si informa, y de forma consistente.** La movil pierde en costo en
   los tres pares —+2.94, +1.89 y +0.93 MUSD— y gana en deficit: es la unica que
   llega a cero exacto en los dos casos con obra. Reestandarizar atrasa el gatillo.

4. **El umbral del decreto es lo que mas cuesta.** Con −1.04 el Acuerdo solo queda
   en 54.20 MUSD y deja el 69% del deficit en pie; con umbral libre baja a 27.12.
   **El decreto duplica el costo del instrumento.** Y el optimo esta saturado, de
   modo que el hallazgo no es «hay que recalibrar el umbral» sino **la
   condicionalidad misma es lo que cuesta**.

5. **Todas las configuraciones le cobran al agro entre 16 y 18% del empleo**, en un
   rango estrecho de 4829 a 4938 jornadas. El costo distributivo no depende del
   mecanismo elegido sino del volumen traspasado, y el criterio de seleccion lo
   agrava: al minimizar costo, maximiza el traspaso.

---

## 7. Reproducir

```powershell
python weap_dps\figuras_casos_decreto.py
```

Lee `results/experimento_decreto/*.npz` y escribe **las cuatro figuras** en esta
carpeta —las dos en unidades fisicas y las dos en por ciento, con sufijo `_rel`—.
No recalcula nada: las rejillas ya estan evaluadas.

Las tablas se obtienen con:

```powershell
python weap_dps\leer_casos.py --familia 3
```

La familia 1 —el Acuerdo solo— se lee con su propio criterio, el de menor J2,
porque no cierra el deficit; esta en la tabla 2.4 del `leame.md`.
