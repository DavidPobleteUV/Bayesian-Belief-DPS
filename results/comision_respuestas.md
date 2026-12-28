# Respuestas a los comentarios de la comisión — borrador de trabajo

Plazo real: **segunda semana de enero**. Sarah prefiere un documento completo
y legible antes que algo rápido. Ofrece revisión de literatura (Mofan) sobre
emuladores en DPS y revisión de código del emulador: **aceptar las dos**.

Estado de cada ítem: **(R)** respondible hoy con lo medido · **(V)** requiere
verificación · **(N)** requiere trabajo nuevo.

---

## A. Emulador

### A1 — «Los resultados de validación son demasiado buenos» (R, con una reserva)

**La respuesta no es defender ni conceder: es desagregar.** Las métricas
agregadas no se pueden defender, pero las de agua subterránea sí, y la
diferencia entre unas y otras es la respuesta.

**Lo que está bien y hay que mostrar.** El split es **por corrida**, no por
paso de tiempo: no hay fuga de información. Y está estratificado a propósito
para dejar combinaciones LHS retenidas, porque el DPS opera en el espacio
combinatorio; `make_split_900.py` declara ese razonamiento en su encabezado.
El emulador de acuífero es sólido **y estable con la desaladora encendida y
apagada**:

| grupo evaluado | KGE | NSE | PBIAS |
|---|---|---|---|
| GW, sin acciones | 0,851 | 0,899 | −3,7 % |
| **GW, desalación completa** | **0,828** | **0,881** | −4,1 % |
| GW, desalación costera | 0,864 | 0,912 | −3,1 % |
| GW, prorrateo SHAC | 0,848 | 0,880 | −2,8 % |

**Lo que no está bien y conviene declarar nosotros.** La producción agrícola
es la salida **menos** confiable: KGE 0,73–0,89, NSE hasta **0,26**, PBIAS
hasta **−8,3 %**. En el superficial agregado el NSE medio carece de sentido,
inflado por variables de media casi nula. Nada de eso es «demasiado bueno».

**Gradiente incoherente, medido.** Barriendo la capacidad de planta de 10 a
70 L/s con el Acuerdo forzado apagado, la producción cae **1,74 %** de forma
monótona en los 12 mundos, mientras el agua va en sentido contrario: la
extracción agrícola sube 0,87 %, la entrega al agro sube 0,61 % y el déficit
agrícola **baja** 2,28 %. La ET real, que es el motor con que MABIA calcula la
producción, se mueve 0,44 % y sin monotonía. La producción se mueve en contra
del agua.

**Por qué NO se propone un factor de corrección.** El gradiente vale ~103
jornadas; el error propio de esa cabeza vale ~475. Corregir el 1,7 % encima de
un 8,3 % no mejora la precisión y agrega un parámetro que habría que defender.
Lo correcto es declarar la banda de error y **no leer el frente por debajo de
ella**.

**Defectos de ingeniería ya corregidos**, que conviene mencionar como
evidencia de protocolo:

| defecto | estado |
|---|---|
| Solo 73 de 126 nombres de salida coinciden por posición | corregido: remapeo por nombre |
| PumpFactor relleno con ceros en un zarr fusionado obsoleto | corregido; los cuatro zarr validados |

**Acciones propuestas:**
1. Documento de validación **por grupo de variables**, nunca agregada, con la
   banda de error de la cabeza agrícola declarada.
2. Aceptar la revisión de código de Mofan y entregarle el repositorio.
3. Re-simular en WEAP completo un subconjunto del frente —ella lo endosa—.
   Candidatos: los dos extremos y el codo.
4. **Cerrar el hueco real:** la evaluación estratificada por acción tiene
   **n = 1 corrida** para «desalación completa» en variables de superficie.
   Esa es la laguna que explica el gradiente incoherente, y hay que decirla
   antes de que la encuentre ella.

### A2 — ¿Hay comportamiento de umbral en el modelo de agua subterránea? (R parcial + N)

Parte ya está respondida: el error de GW **no se degrada** al encender la
desaladora ni el prorrateo (tabla de arriba), así que el emulador no se rompe
al cambiar de régimen de acción. Lo que falta es el régimen **climático**
extremo, que es lo que ella pregunta.

Dos mecanismos candidatos: descenso del nivel que limite el bombeo, e
intrusión salina en el pozo costero (SWI2), que es un proceso de umbral.

**Acción:** validación **condicional en la cola seca**. Tomar las corridas
retenidas con mayor descenso y reportar el error restringido a ese régimen
contra el error global.

---

## B. Diapositiva de resultados, etapa 2

### B1 — «¿Cómo se lee? ¿Solo cambian los umbrales? ¿Por qué continuo?» (R)

Respuesta corta: **cada punto del frente es un conjunto distinto de 26
parámetros, no un umbral distinto.** La política es una red pequeña cuya salida
es continua; lo que se optimiza son los pesos, y por eso el frente se ve
continuo aunque las acciones sean discretas.

Qué cambia de izquierda a derecha, medido: la **frecuencia de compra** de agua
de riego. Correlación con el costo **r = −0,95**, con el empleo **r = +0,98**.
Las que nunca compran cuestan 54,8 MUSD; las que compran siempre, 30,6.

Dato que conviene ofrecer proactivamente: el encendido del instrumento se
decide en márgenes de **0,004** en la sigmoide. Eso significa que muchos puntos
del frente no son decisiones distintas. Ya implementamos dominancia-ε para
evitarlo (tolerancias de 10 mil m³, 0,5 MUSD y 50 jornadas), y el filtro
aplicado al frente anterior lo colapsó de 100 a 23-32 políticas.

### B2 — «¿El empleo es proporcional a la producción? Quizá no graficar ambos» (R)

**Tiene razón, y hay que decirlo sin rodeos.** En el código,
`j7_agricultural_labor` es la producción física multiplicada por un factor
constante de 2,268 jornadas por tonelada corta (Poblete et al. 2025). Es
estrictamente proporcional: graficar los dos es graficar lo mismo dos veces.

**Pero hay un par que sí es informativo y conviene proponerlo en su lugar:**
J3 (valor agrícola) **no** es proporcional a J7, porque J3 acredita el pago que
el agricultor recibe por el Acuerdo y J7 no. Esa diferencia es precisamente el
punto del instrumento: **el propietario cobra y el trabajador no**. Medido, el
Acuerdo cuesta −14,7 % de jornadas contra −0,4 % de valor agrícola.

---

## C. Diapositiva de resultados, etapa 3

### C1 — «¿Por qué esta forma de L tan extrema?» (R)

No es un artefacto: **es el agotamiento de la palanca barata**, y está medido.
La pendiente del frente se quiebra por un **factor 18** en 48 MUSD:

| tramo (MUSD) | jornadas por MUSD |
|---|---|
| 40 – 45 | 53,3 |
| 45 – 48 | 57,5 |
| 48 – 52 | **11,8** |
| 52 – 58 | **3,2** |

Y el quiebre coincide exactamente con dónde deja de comprarse agua de riego:

| tramo (MUSD) | compra media | nunca compran |
|---|---|---|
| 30 – 40 | 69,8 % | 0 de 34 |
| 40 – 48 | 25,2 % | 0 de 26 |
| 48 – 52 | 2,9 % | 3 de 9 |
| 52 – 58 | 0,4 % | **30 de 31** |

Pasado el codo solo queda comprar capacidad de planta, que es mucho más cara
por jornada protegida.

**Hasta dónde se puede leer esta figura.** El codo es robusto: un factor 18
está muy por encima de cualquier error del emulador. **La pendiente del brazo
plano no lo es**: de 52 a 58 MUSD el frente sube 19 jornadas en total, y solo
el gradiente espurio de A1 varía ~32 jornadas en ese mismo tramo. Hay que
mostrar el codo y abstenerse de interpretar la inclinación del brazo. Decirlo
nosotros es más fuerte que que lo pregunte ella.

**Acción (N):** hacer la matriz de dispersión de todos los pares de objetivos y
el gráfico de ejes paralelos, tal como pide. Dos de los pares ya están hechos.

### C2 — Balance hídrico para políticas alternativas y dinámica subterránea (R + N)

Ya está hecho para tres políticas (#53, #58, #92): figura de cuatro paneles con
entrega semanal por fuente, precipitación, los dos índices de sequía y el
calendario de obra de la planta. **Lo que falta es la dinámica subterránea**,
que ella pide explícitamente y que tenemos disponible en la salida del rollout
sin haberla graficado.

**Acción:** agregar un panel de almacenamiento o espesor saturado a esas
figuras, y extenderlas a una política por arquetipo del frente.

---

## D. Qué es la política

### D1 — «No entiendo cómo se ve la política. ¿Cuántas acciones hay?» (R)

Esto se responde completo hoy. Hay **dos palancas**, y la respuesta a su
pregunta específica es **no**: no hay un solo indicador de sequía, hay dos, uno
por palanca.

| | corto plazo | largo plazo |
|---|---|---|
| acción | compra de agua de riego (Acuerdo) | ampliación de la desaladora |
| observable | **SPI-12** | **SPI-48** + capacidad ya comprometida |
| reversible | sí, cada semestre | **no**, irreversible |
| cadencia | 26 semanas, 66 decisiones | la misma, pero filtrada |
| restricciones | tope de 25 L/s | plazo de obra 3 años, paso mínimo y máximo, espera de 5 años entre campañas |

La entrega se cierra después por **orden de mérito** entre cuatro fuentes
reales: pozos propios, desaladora, Acuerdo y camiones aljibe.

Conviene mostrarle la lectura de una política concreta, que ya tenemos: la
regla del Acuerdo es un umbral sobre el SPI-12, y la de la planta pide un
tamaño que se compara contra lo ya construido.

### D2 / E2 — Interacción corto-largo plazo (R, y es la pregunta de investigación)

**Este es el material más fuerte que tenemos y debería ser el centro del
artículo.** Está medido de tres formas independientes:

1. **El valor del instrumento de corto plazo depende del tamaño de la obra.**
   Ahorro por m³ comprado: **3735–3915 CLP** con planta de 10 L/s, **2151–2297**
   con 25 L/s, **1829** con 40 L/s. Construir la planta reduce a la mitad lo
   que vale el Acuerdo.
2. **Sustitución directa.** La política #42, que amplía a 55 L/s, compra agua de
   riego el **10,6 %** de las decisiones; la #58, que se queda en 40 L/s,
   compra el **19,1 %**.
3. **La regla misma condiciona lo corto a lo largo**, porque la capacidad ya
   construida es una de las tres entradas del estado.

**Acción:** una figura dedicada a la interacción. Es lo que ella pide en dos
ítems distintos y lo que define la contribución.

---

## E. Contribución

### E1 — «Para una contribución metodológica hace falta la literatura y una validación convincente» (N, decisión)

Tres opciones, no excluyentes:

**(a) Contribución metodológica sobre emuladores en DPS.** Requiere la revisión
de Mofan y una validación impecable. Con un acoplamiento espurio ya detectado,
es la apuesta más expuesta. Esperar la revisión de literatura antes de
comprometerse.

**(b) Contribución sustantiva: la interacción corto-largo plazo.** Es lo que
ella dice explícitamente que le gusta, es la pregunta de investigación
declarada, y está medida. **Recomendación: que sea la principal.**

**(c) Contribución de protocolo: cómo auditar una política de DPS.** Sale
directamente de nuestro trabajo y no depende de que el emulador sea novedoso:
lectura del comportamiento de la regla y no solo de su punto en el frente,
detección de acoplamientos espurios, restricciones físicas de forma impuestas
sobre la decisión en vez de sobre los parámetros, y dominancia-ε para no
reportar puntos indistinguibles. Tenemos resultados concretos en los cuatro.

---

## Orden propuesto para escribir los informes

1. **D1 + D2** (qué es la política e interacción corto-largo). Es lo más
   sólido, responde tres ítems suyos y define la contribución.
2. **B2 y C1**. Se responden con lo medido y cierran dos dudas de lectura.
3. **A1**. El más largo y el que más importa; empezar por verificar la
   partición.
4. **A2**. Requiere una medición nueva pero acotada.
5. **C2 y E1**. Dependen de figuras nuevas y de la revisión de literatura.
