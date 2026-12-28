# Bitacora de corridas

Cabecera de configuracion y bloque de cierre de cada log de corrida. Los logs crudos suman unos 515 MB de salida de consola y quedan fuera del control de versiones, pero estas dos partes son la trazabilidad de los experimentos: con que entorno arranco cada corrida y como termino. Se regenera con `python -I -X utf8 weap_dps/bitacora_logs.py .` desde la raiz del repo.

## Series de lanzamiento

Las escribe el propio lanzador, una linea por hito. Son el registro mas fiable de que se lanzo, cuando y con que presupuesto, porque traen la fecha completa y no solo la hora. Van enteras.

### `results/experimento_decreto/logs/serie_8_casos.txt`

```
2026-11-30 00:57:46  ================================================================
2026-11-30 00:57:46  LOS 8 CASOS, factorial 2^3, Acuerdo DECRETADO (1000 + 200 = 1200)
2026-11-30 00:57:46  umbrales   : 82 de -2.5 a 1.5, con -1.04 exacto
2026-11-30 00:57:46  duraciones : 13, 26, 52, 78, 104 semanas (D=26 es el decreto)
2026-11-30 00:57:46  celdas     : 410 por referencia
2026-11-30 00:57:46  costo      : 4.08x lo que costaria solo D=26
2026-11-30 00:57:46  referencias: historica, movil
2026-11-30 00:57:46  ================================================================
2026-11-30 00:57:46  lanzando referencia historica  ->  superficie_spi12_historica.npz
2026-11-30 02:21:55     OK superficie_spi12_historica.npz
2026-11-30 02:21:55  lanzando referencia movil  ->  superficie_spi12_movil.npz
2026-11-30 03:46:48     OK superficie_spi12_movil.npz
2026-11-30 03:46:48  COMPLETO: 2 de 2 superficies
2026-11-30 03:46:48  Ahora los 8 casos se leen de las dos superficies con:
2026-11-30 03:46:48    python weap_dps\figura_experimento_decreto.py
2026-12-03 20:20:12  ================================================================
2026-12-03 20:20:12  LOS 8 CASOS, factorial 2^3, Acuerdo DECRETADO (1000 + 200 = 1200)
2026-12-03 20:20:12  umbrales   : 82 de -2.5 a 1.5, con -1.04 exacto
2026-12-03 20:20:12  duraciones : 13, 26, 52, 78, 104 semanas (D=26 es el decreto)
2026-12-03 20:20:12  celdas     : 410 por referencia
2026-12-03 20:20:12  costo      : 4.08x lo que costaria solo D=26
2026-12-03 20:20:12  referencias: movil
2026-12-03 20:20:12  ================================================================
2026-12-03 20:20:12  lanzando referencia movil  ->  superficie_spi12_movil.npz
2026-12-03 21:56:43     OK superficie_spi12_movil.npz
2026-12-03 21:56:44  COMPLETO: 1 de 2 superficies
```

### `results/experimento_decreto/logs/serie_acuerdo_decretado.txt`

```
2026-11-29 23:36:50  ACUERDO DECRETADO: 1000 + 200 = 1200 CLP/m3 (vigente 1200 + 300 = 1500)
2026-11-29 23:36:50  -> obra_spi48_fija_decretado.npz
2026-11-30 00:06:09     OK
2026-11-30 00:06:09  COMPLETO
```

### `results/experimento_decreto/logs/serie_capacidad_chica.txt`

```
2026-11-30 20:43:36  ================================================================
2026-11-30 20:43:36  FAMILIA 3, CAPACIDADES CHICAS   workers: 5
2026-11-30 20:43:36  capacidades : 0.01, 0.02, 0.03, 0.04, 0.05, 0.10 m3/s
2026-11-30 20:43:36  referencia  : el Acuerdo entrega 0.025 m3/s como maximo (cupo de Q09)
2026-11-30 20:43:36    3.1f-min  capmin_obra_spi48_fija       726 celdas
2026-11-30 20:43:36    3.2f-min  capmin_obra_bsat_fija        726 celdas
2026-11-30 20:43:36  celdas      : 1452 por correr
2026-11-30 20:43:36  costo       : ~145 min a 5 workers (30 s/celda medidos)
2026-11-30 20:43:36  ================================================================
2026-11-30 20:43:36  solo listado, no se lanza nada
2026-12-01 01:39:21  ================================================================
2026-12-01 01:39:21  FAMILIA 3, CAPACIDADES CHICAS   workers: 5
2026-12-01 01:39:21  capacidades : 0.01 m3/s
2026-12-01 01:39:21  referencia  : el Acuerdo entrega 0.025 m3/s como maximo (cupo de Q09)
2026-12-01 01:39:21    3.1f-min  capmin_obra_spi48_fija       121 celdas
2026-12-01 01:39:21    3.2f-min  capmin_obra_bsat_fija        121 celdas
2026-12-01 01:39:21  celdas      : 242 por correr
2026-12-01 01:39:21  costo       : ~24 min a 5 workers (30 s/celda medidos)
2026-12-01 01:39:21  ================================================================
2026-12-01 01:39:21  lanzando caso 3.1f-min  capmin_obra_spi48_fija  ->  capmin_obra_spi48_fija.npz
2026-12-01 01:39:21     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=spi_48:historica
2026-12-01 01:39:21     caps: 0.01
2026-12-01 01:50:09     OK capmin_obra_spi48_fija en 10.8 min
2026-12-01 01:50:09  lanzando caso 3.2f-min  capmin_obra_bsat_fija  ->  capmin_obra_bsat_fija.npz
2026-12-01 01:50:09     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=bsat:historica
2026-12-01 01:50:09     caps: 0.01
2026-12-01 02:04:29     OK capmin_obra_bsat_fija en 14.3 min
2026-12-01 02:04:29  COMPLETO: 2 de 2
2026-12-01 10:06:52  ================================================================
2026-12-01 10:06:52  FAMILIA 3, CAPACIDADES CHICAS   workers: 5
2026-12-01 10:06:52  capacidades : 0.01, 0.02, 0.03, 0.04, 0.05, 0.10 m3/s
2026-12-01 10:06:52  referencia  : el Acuerdo entrega 0.025 m3/s como maximo (cupo de Q09)
2026-12-01 10:06:52    3.1f-min  capmin_obra_spi48_fija       726 celdas   (ya existe)
2026-12-01 10:06:52    3.2f-min  capmin_obra_bsat_fija        726 celdas   (ya existe)
2026-12-01 10:06:52  celdas      : 1452 por correr
2026-12-01 10:06:52  costo       : ~145 min a 5 workers (30 s/celda medidos)
2026-12-01 10:06:52  ================================================================
2026-12-01 10:06:53  tarea 'Capacidad_chica' registrada. Para arrancarla:
2026-12-01 10:06:53     Start-ScheduledTask -TaskName 'Capacidad_chica'
2026-12-01 10:07:05  ================================================================
2026-12-01 10:07:05  FAMILIA 3, CAPACIDADES CHICAS   workers: 5
2026-12-01 10:07:05  capacidades : 0.01, 0.02, 0.03, 0.04, 0.05, 0.10 m3/s
2026-12-01 10:07:05  referencia  : el Acuerdo entrega 0.025 m3/s como maximo (cupo de Q09)
2026-12-01 10:07:05    3.1f-min  capmin_obra_spi48_fija       726 celdas   (ya existe)
2026-12-01 10:07:05    3.2f-min  capmin_obra_bsat_fija        726 celdas   (ya existe)
2026-12-01 10:07:05  celdas      : 1452 por correr
2026-12-01 10:07:05  costo       : ~145 min a 5 workers (30 s/celda medidos)
2026-12-01 10:07:05  ================================================================
2026-12-01 10:07:05  lanzando caso 3.1f-min  capmin_obra_spi48_fija  ->  capmin_obra_spi48_fija.npz
2026-12-01 10:07:05     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=spi_48:historica
2026-12-01 10:07:05     caps: 0.01,0.02,0.03,0.04,0.05,0.10
2026-12-01 11:42:31     OK capmin_obra_spi48_fija en 95.4 min
2026-12-01 11:42:31  lanzando caso 3.2f-min  capmin_obra_bsat_fija  ->  capmin_obra_bsat_fija.npz
2026-12-01 11:42:31     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=bsat:historica
2026-12-01 11:42:31     caps: 0.01,0.02,0.03,0.04,0.05,0.10
2026-12-01 13:17:06     OK capmin_obra_bsat_fija en 94.6 min
2026-12-01 13:17:06  COMPLETO: 2 de 2
```

### `results/experimento_decreto/logs/serie_capex_caro.txt`

```
2026-11-27 14:34:49  CAPEX 2500/1875 USD/(m3/dia), +25% sobre lo vigente
2026-11-27 14:34:49  capexalto_caso2 -> capexalto_caso2.npz   obs: act_desalacion_completa=spi_48:historica
2026-11-27 15:08:31     OK capexalto_caso2.npz
2026-11-27 15:08:31  capexalto_caso6 -> capexalto_caso6.npz   obs: act_desalacion_completa=spi_48+sgi:historica
2026-11-27 15:36:09     OK capexalto_caso6.npz
2026-11-27 15:36:09  CAPEX CARO COMPLETO
2026-11-30 08:59:35  CAPEX 2500/1875 USD/(m3/dia), +25% sobre lo vigente
2026-11-30 08:59:35  sens_capex2500_spi48 -> sens_capex2500_spi48.npz   obs: act_desalacion_completa=spi_48:historica
2026-11-30 09:15:07     OK sens_capex2500_spi48.npz
2026-11-30 09:15:07  sens_capex2500_spi48_o_sgi -> sens_capex2500_spi48_o_sgi.npz   obs: act_desalacion_completa=spi_48+sgi:historica
2026-11-30 09:30:55     OK sens_capex2500_spi48_o_sgi.npz
2026-11-30 09:30:55  CAPEX CARO COMPLETO
```

### `results/experimento_decreto/logs/serie_cola_3_4.txt`

```
2026-11-30 13:11:09  ================================================================
2026-11-30 13:11:09  COLA familias 3 y 4   workers: 5
2026-11-30 13:11:09    familia 3 (capacidad elegible)   2 de 6 ya estan
2026-11-30 13:11:09    familia 4 (obra creciente)       0 de 1 ya estan
2026-11-30 13:11:09  ================================================================
2026-11-30 13:11:09  solo listado, no se lanza nada
2026-11-30 13:11:09  ================================================================
2026-11-30 13:11:09  COLA familias 3 y 4   workers: 5
2026-11-30 13:11:09    familia 3 (capacidad elegible)   2 de 6 ya estan
2026-11-30 13:11:09    familia 4 (obra creciente)       0 de 1 ya estan
2026-11-30 13:11:09  ================================================================
2026-11-30 13:11:10  tarea 'Cola_familias_3_4' registrada.
2026-11-30 13:11:11  ================================================================
2026-11-30 13:11:11  COLA familias 3 y 4   workers: 5
2026-11-30 13:11:11    familia 3 (capacidad elegible)   2 de 6 ya estan
2026-11-30 13:11:11    familia 4 (obra creciente)       0 de 1 ya estan
2026-11-30 13:11:11  ================================================================
2026-11-30 13:11:12  esperando: hay 12 procesos de decreto_sequia en curso
2026-11-30 13:33:24  libre tras 22.2 min de espera
2026-11-30 13:33:24  ---- familia 3 (capacidad elegible) ----
2026-11-30 16:46:43  familia 3 (capacidad elegible) OK en 193.3 min (6/6)
2026-11-30 16:46:43  ---- familia 4 (obra creciente) ----
2026-11-30 19:03:37  familia 4 (obra creciente) OK en 136.9 min (1/1)
2026-11-30 19:03:37  COLA COMPLETA: 2 de 2 pasos
```

### `results/experimento_decreto/logs/serie_cola_cap_chica.txt`

```
2026-11-30 20:43:36  ================================================================
2026-11-30 20:43:36  COLA capacidades chicas   workers: 5
2026-11-30 20:43:36    capacidades: 0.01 0.02 0.03 0.04 0.05 0.10
2026-11-30 20:43:37    procesos dps_restringido en curso: 4
2026-11-30 20:43:37    acu_completa_movil_seed42.dat: falta
2026-11-30 20:43:37    acu_completa_movil_seed43.dat: falta
2026-11-30 20:43:37  ================================================================
2026-11-30 20:43:37  solo listado, no se lanza nada
2026-11-30 20:43:59  ================================================================
2026-11-30 20:43:59  COLA capacidades chicas   workers: 5
2026-11-30 20:43:59    capacidades: 0.01 0.02 0.03 0.04 0.05 0.10
2026-11-30 20:43:59    procesos dps_restringido en curso: 4
2026-11-30 20:43:59    acu_completa_movil_seed42.dat: falta
2026-11-30 20:43:59    acu_completa_movil_seed43.dat: falta
2026-11-30 20:43:59  ================================================================
2026-11-30 20:44:00  tarea 'Cola_capacidad_chica' registrada. Para arrancarla:
2026-11-30 20:44:00     Start-ScheduledTask -TaskName 'Cola_capacidad_chica'
2026-11-30 20:44:01  ================================================================
2026-11-30 20:44:01  COLA capacidades chicas   workers: 5
2026-11-30 20:44:01    capacidades: 0.01 0.02 0.03 0.04 0.05 0.10
2026-11-30 20:44:02    procesos dps_restringido en curso: 4
2026-11-30 20:44:02    acu_completa_movil_seed42.dat: falta
2026-11-30 20:44:02    acu_completa_movil_seed43.dat: falta
2026-11-30 20:44:02  ================================================================
2026-11-30 20:44:02  esperando el DPS movil; revisa cada 5 min
2026-12-01 01:39:20  DPS movil completo (2/2 .dat) tras
2026-12-01 01:39:20  ---- lanzando lanzar_capacidad_chica.ps1 ----
2026-12-01 02:04:29  COLA COMPLETA en 25.2 min (2/2)
2026-12-01 02:04:29  Leer con:  python weap_dps\leer_casos.py --familia 3
2026-12-01 02:04:29     (hay que agregar los dos capmin_* a FAMILIAS[3] en leer_casos.py)
```

### `results/experimento_decreto/logs/serie_cola_dps_movil.txt`

```
2026-11-30 15:49:45  ================================================================
2026-11-30 15:49:45  COLA DPS movil   evaluaciones: 1000   todas: False
2026-11-30 15:49:45    centinela familia 4: falta
2026-11-30 15:49:45    procesos decreto_sequia en curso: 12
2026-11-30 15:49:45  ================================================================
2026-11-30 15:49:45  solo listado, no se lanza nada
2026-11-30 15:50:17  ================================================================
2026-11-30 15:50:17  COLA DPS movil   evaluaciones: 1000   todas: False
2026-11-30 15:50:17    centinela familia 4: falta
2026-11-30 15:50:18    procesos decreto_sequia en curso: 12
2026-11-30 15:50:18  ================================================================
2026-11-30 15:50:19  tarea 'Cola_DPS_movil' registrada. Para arrancarla:
2026-11-30 15:50:19     Start-ScheduledTask -TaskName 'Cola_DPS_movil'
2026-11-30 15:50:20  ================================================================
2026-11-30 15:50:20  COLA DPS movil   evaluaciones: 1000   todas: False
2026-11-30 15:50:20    centinela familia 4: falta
2026-11-30 15:50:20    procesos decreto_sequia en curso: 12
2026-11-30 15:50:20  ================================================================
2026-11-30 15:50:20  esperando la familia 4 (centinela + maquina libre); revisa cada 2 min
2026-11-30 19:04:22  familia 4 lista y maquina libre tras 194 min de espera
2026-11-30 19:04:22  lanzando: lanzar_dps_decretado.ps1 -Modo movil -Evaluaciones 1000
2026-12-01 01:38:35  semillas del DPS movil lanzadas. Seguirlas con:
2026-12-01 01:38:35     Get-Content 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\dps_decretado\acu_completa_movil_seed42.log' -Tail 5 -Wait
2026-12-01 01:38:35  Salida esperada: acu_completa_movil_seed42.dat y _seed43.dat, ~6.8 h.
2026-12-03 23:22:33  ================================================================
2026-12-03 23:22:33  COLA DPS movil   evaluaciones: 1000   todas: False
2026-12-03 23:22:34    centinela familia 4: ya existe
2026-12-03 23:22:34    procesos decreto_sequia en curso: 0
2026-12-03 23:22:34  ================================================================
2026-12-03 23:22:35  familia 4 lista y maquina libre tras 0 min de espera
2026-12-03 23:22:35  lanzando: lanzar_dps_decretado.ps1 -Modo movil -Evaluaciones 1000
2026-12-04 10:27:33  semillas del DPS movil lanzadas. Seguirlas con:
2026-12-04 10:27:33     Get-Content 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\dps_decretado\acu_completa_movil_seed42.log' -Tail 5 -Wait
2026-12-04 10:27:34  Salida esperada: acu_completa_movil_seed42.dat y _seed43.dat, ~6.8 h.
```

### `results/experimento_decreto/logs/serie_decreto_casos.txt`

```
2026-11-26 16:39:06  VERIFICACION: umbral -5 (nunca dispara) debe reproducir el Caso 0
2026-11-26 16:39:40  VERIFICACION escrita en verif_nunca_dispara.npz
2026-11-26 16:39:40  solo verificacion, listo
2026-11-26 16:41:08  lanzando caso2_spi48 / referencia fija  ->  caso2_spi48_fija.npz
2026-11-26 16:41:08     obs: act_acuerdo=spi_12:historica act_desalacion_completa=spi_48:historica
2026-11-26 17:18:10  lanzando caso2_spi48 / referencia fija  ->  caso2_spi48_fija.npz
2026-11-26 17:18:10     obs: act_acuerdo=spi_12:historica act_desalacion_completa=spi_48:historica
2026-11-26 17:54:36     OK caso2_spi48_fija.npz
2026-11-26 17:54:36  lanzando caso2_spi48 / referencia movil  ->  caso2_spi48_movil.npz
2026-11-26 17:54:36     obs: act_acuerdo=spi_12:movil act_desalacion_completa=spi_48:movil
2026-11-26 18:29:02     OK caso2_spi48_movil.npz
2026-11-26 18:29:02  caso 3: bsat con ventana de 208 semanas (bsat_ratio_w208.json)
2026-11-26 18:29:02  lanzando caso3_bsat / referencia fija  ->  caso3_bsat_fija.npz
2026-11-26 18:29:02     obs: act_acuerdo=spi_12:historica act_desalacion_completa=bsat:historica
2026-11-26 18:32:15  caso 3: bsat con ventana de 208 semanas (bsat_ratio_w208.json)
2026-11-26 18:32:15  lanzando caso3_bsat / referencia fija  ->  caso3_bsat_fija.npz
2026-11-26 18:32:15     obs: act_acuerdo=spi_12:historica act_desalacion_completa=bsat:historica
2026-11-26 18:50:36     OK caso3_bsat_fija.npz
2026-11-26 18:50:36  lanzando caso3_bsat / referencia movil  ->  caso3_bsat_movil.npz
2026-11-26 18:50:36     obs: act_acuerdo=spi_12:movil act_desalacion_completa=bsat:movil
2026-11-26 19:06:19     OK caso3_bsat_movil.npz
2026-11-26 19:06:19  lanzando caso2_spi48 / referencia fija  ->  caso2_spi48_fija.npz
2026-11-26 19:06:19     obs: act_acuerdo=spi_12:historica act_desalacion_completa=spi_48:historica
2026-11-26 19:21:26     OK caso2_spi48_fija.npz
2026-11-26 19:21:26  lanzando caso2_spi48 / referencia movil  ->  caso2_spi48_movil.npz
2026-11-26 19:21:26     obs: act_acuerdo=spi_12:movil act_desalacion_completa=spi_48:movil
2026-11-26 19:37:16     OK caso2_spi48_movil.npz
2026-11-26 19:37:16  CASOS 2 Y 3 COMPLETOS
 2026-11-26 22:07:21  caso 3 con bsat MOVIL real -> caso3_bsat_movil.npz
2026-11-26 22:24:08  OK caso3_bsat_movil.npz
2026-11-30 07:16:42  VERIFICACION: umbral -5 (nunca dispara) debe reproducir el Caso 0
2026-11-30 07:17:36  VERIFICACION escrita en verif_nunca_dispara.npz
2026-11-30 07:17:36  solo verificacion, listo
2026-11-30 07:47:21  obra_bsat: ventana de 208 semanas (bsat_ratio_w208.json)
2026-11-30 07:47:21  lanzando obra_bsat / referencia fija  ->  obra_bsat_fija.npz
2026-11-30 07:47:21     obs: act_acuerdo=spi_12:historica act_desalacion_completa=bsat:historica
2026-11-30 08:01:00     OK obra_bsat_fija.npz
2026-11-30 08:01:00  lanzando obra_bsat / referencia movil  ->  obra_bsat_movil.npz
2026-11-30 08:01:00     obs: act_acuerdo=spi_12:movil act_desalacion_completa=bsat:movil
2026-11-30 08:15:56     OK obra_bsat_movil.npz
2026-11-30 08:15:56  SALTA obra_spi48_fija.npz: ya existe (30-11 00:06). -Rehacer lo recalcula.
2026-11-30 08:15:56  lanzando obra_spi48 / referencia movil  ->  obra_spi48_movil.npz
2026-11-30 08:15:56     obs: act_acuerdo=spi_12:movil act_desalacion_completa=spi_48:movil
2026-11-30 08:30:34     OK obra_spi48_movil.npz
2026-11-30 08:30:34  CASOS 2 Y 3 COMPLETOS
2026-12-03 23:00:29  caso 3 con bsat MOVIL real -> obra_bsat_movil.npz
2026-12-03 23:22:32  OK obra_bsat_movil.npz
2026-12-04 10:15:36  VERIFICACION: umbral -5 (nunca dispara) debe reproducir el Caso 0
2026-12-04 10:17:54  VERIFICACION escrita en verif_nunca_dispara.npz
2026-12-04 10:17:54  obra_bsat: ventana de 208 semanas (bsat_ratio_w208.json)
2026-12-04 10:17:54  SALTA obra_bsat_fija.npz: ya existe (30-11 08:01). -Rehacer lo recalcula.
2026-12-04 10:17:54  SALTA obra_bsat_movil.npz: ya existe (03-12 23:22). -Rehacer lo recalcula.
2026-12-04 10:17:54  SALTA obra_spi48_fija.npz: ya existe (30-11 00:06). -Rehacer lo recalcula.
2026-12-04 10:17:54  lanzando obra_spi48 / referencia movil  ->  obra_spi48_movil.npz
2026-12-04 10:17:54     obs: act_acuerdo=spi_12:movil act_desalacion_completa=spi_48:movil
2026-12-04 11:01:09     OK obra_spi48_movil.npz
2026-12-04 11:01:09  CASOS 2 Y 3 COMPLETOS
```

### `results/experimento_decreto/logs/serie_obra_creciente.txt`

```
2026-11-30 13:00:16  ================================================================
2026-11-30 13:00:16  FAMILIA 4: la desaladora que CRECE por etapas
2026-11-30 13:00:16  crecimiento : 12 combinaciones de c1:paso:espera
2026-11-30 13:00:16                0.05:0.05:3  0.05:0.05:5  0.05:0.10:3  0.05:0.10:5  0.10:0.05:3  0.10:0.05:5  0.10:0.10:3  0.10:0.10:5  0.15:0.05:3  0.15:0.05:5  0.15:0.10:3  0.15:0.10:5
2026-11-30 13:00:16  celdas      : 1452 por configuracion
2026-11-30 13:00:16  configs     : 4.2f crec_obra_bsat_fija
2026-11-30 13:00:16  ================================================================
2026-11-30 13:00:16  solo listado, no se lanza nada
2026-11-30 16:46:43  ================================================================
2026-11-30 16:46:43  FAMILIA 4: la desaladora que CRECE por etapas
2026-11-30 16:46:43  crecimiento : 12 combinaciones de c1:paso:espera
2026-11-30 16:46:43                0.05:0.05:3  0.05:0.05:5  0.05:0.10:3  0.05:0.10:5  0.10:0.05:3  0.10:0.05:5  0.10:0.10:3  0.10:0.10:5  0.15:0.05:3  0.15:0.05:5  0.15:0.10:3  0.15:0.10:5
2026-11-30 16:46:43  celdas      : 1452 por configuracion
2026-11-30 16:46:44  configs     : 4.2f crec_obra_bsat_fija
2026-11-30 16:46:44  ================================================================
2026-11-30 16:46:44  lanzando caso 4.2f  crec_obra_bsat_fija
2026-11-30 16:46:44     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=bsat:historica
2026-11-30 19:03:37     OK 4.2f en 136.9 min
2026-11-30 19:03:37  COMPLETO: 1 de 1
```

### `results/experimento_decreto/logs/serie_regla_con_capacidad.txt`

```
2026-11-30 10:24:32  ================================================================
2026-11-30 10:24:32  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 10:24:32  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 10:24:32  celdas      : 605 por configuracion, 1815 en total
2026-11-30 10:24:32  configs     : cap_obra_spi48_fija, cap_obra_spi48_o_sgi, cap_obra_bsat_fija
2026-11-30 10:24:32  ================================================================
2026-11-30 10:24:32  solo listado, no se lanza nada
2026-11-30 10:24:40  ================================================================
2026-11-30 10:24:40  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 10:24:40  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 10:24:40  celdas      : 605 por configuracion, 1815 en total
2026-11-30 10:24:40  configs     : cap_obra_spi48_fija, cap_obra_spi48_o_sgi, cap_obra_bsat_fija
2026-11-30 10:24:40  ================================================================
2026-11-30 10:24:41  tarea 'Regla_con_capacidad' registrada. Para arrancarla:
2026-11-30 10:24:41     Start-ScheduledTask -TaskName 'Regla_con_capacidad'
2026-11-30 10:24:42  ================================================================
2026-11-30 10:24:42  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 10:24:42  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 10:24:42  celdas      : 605 por configuracion, 1815 en total
2026-11-30 10:24:42  configs     : cap_obra_spi48_fija, cap_obra_spi48_o_sgi, cap_obra_bsat_fija
2026-11-30 10:24:42  ================================================================
2026-11-30 10:24:42  lanzando cap_obra_spi48_fija  ->  cap_obra_spi48_fija.npz
2026-11-30 10:24:42     obs: act_desalacion_completa=spi_48:historica   caps: 0.10,0.15,0.20,0.25,0.30
2026-11-30 11:21:16     OK cap_obra_spi48_fija en 56.6 min
2026-11-30 11:21:16  lanzando cap_obra_spi48_o_sgi  ->  cap_obra_spi48_o_sgi.npz
2026-11-30 11:21:16     obs: act_desalacion_completa=spi_48+sgi:historica   caps: 0.10,0.15,0.20,0.25,0.30
2026-11-30 12:21:22     OK cap_obra_spi48_o_sgi en 60.1 min
2026-11-30 12:21:22  lanzando cap_obra_bsat_fija  ->  cap_obra_bsat_fija.npz
2026-11-30 12:21:22     obs: act_desalacion_completa=bsat:historica   caps: 0.10,0.15,0.20,0.25,0.30
 2026-11-30 13:00:16  ================================================================
2026-11-30 13:00:16  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 13:00:16  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 13:00:16  celdas      : 605 por configuracion, 1815 en total
2026-11-30 13:00:16  configs     : cap_obra_spi48_fija, cap_obra_spi48_movil, cap_obra_bsat_fija, cap_obra_bsat_movil, cap_obra_sgi, cap_obra_spi48_o_sgi
2026-11-30 13:00:16  ================================================================
2026-11-30 13:00:16  solo listado, no se lanza nada
2026-11-30 13:07:45  ================================================================
2026-11-30 13:07:45  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 13:07:45  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 13:07:45    3.1f  cap_obra_spi48_fija        605 celdas   (ya existe)
2026-11-30 13:07:45    3.1m  cap_obra_spi48_movil       605 celdas
2026-11-30 13:07:45    3.2f  cap_obra_bsat_fija         605 celdas
2026-11-30 13:07:45    3.2m  cap_obra_bsat_movil        605 celdas
2026-11-30 13:07:45    3.3f  cap_obra_sgi               440 celdas
2026-11-30 13:07:45    3.4f  cap_obra_spi48_o_sgi       605 celdas   (ya existe)
2026-11-30 13:07:45  celdas      : 3465 en total, 2255 por correr
2026-11-30 13:07:45  costo       : ~92 min a 5 workers
2026-11-30 13:07:45  ================================================================
2026-11-30 13:07:45  solo listado, no se lanza nada
2026-11-30 13:33:06     OK cap_obra_bsat_fija en 71.7 min
2026-11-30 13:33:06  COMPLETO: 3 de 3
2026-11-30 13:33:24  ================================================================
2026-11-30 13:33:24  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-11-30 13:33:24  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-11-30 13:33:24    3.1f  cap_obra_spi48_fija        605 celdas   (ya existe)
2026-11-30 13:33:24    3.1m  cap_obra_spi48_movil       605 celdas
2026-11-30 13:33:24    3.2f  cap_obra_bsat_fija         605 celdas   (ya existe)
2026-11-30 13:33:24    3.2m  cap_obra_bsat_movil        605 celdas
2026-11-30 13:33:24    3.3f  cap_obra_sgi               440 celdas
2026-11-30 13:33:24    3.4f  cap_obra_spi48_o_sgi       605 celdas   (ya existe)
2026-11-30 13:33:24  celdas      : 3465 en total, 1650 por correr
2026-11-30 13:33:24  costo       : ~68 min a 5 workers
2026-11-30 13:33:24  ================================================================
2026-11-30 13:33:24  SALTA 3.1f cap_obra_spi48_fija: ya existe
2026-11-30 13:33:24  lanzando caso 3.1m  cap_obra_spi48_movil  ->  cap_obra_spi48_movil.npz
2026-11-30 13:33:24     modo: movil   obs: act_acuerdo=spi_12:movil  act_desalacion_completa=spi_48:movil
2026-11-30 13:33:24     caps: 0.10,0.15,0.20,0.25,0.30
2026-11-30 14:59:22     OK cap_obra_spi48_movil en 86 min
2026-11-30 14:59:22  SALTA 3.2f cap_obra_bsat_fija: ya existe
2026-11-30 14:59:22  lanzando caso 3.2m  cap_obra_bsat_movil  ->  cap_obra_bsat_movil.npz
2026-11-30 14:59:22     modo: movil   obs: act_acuerdo=spi_12:movil  act_desalacion_completa=bsat:movil
2026-11-30 14:59:22     caps: 0.10,0.15,0.20,0.25,0.30
2026-11-30 15:59:36     OK cap_obra_bsat_movil en 60.2 min
2026-11-30 15:59:36  lanzando caso 3.3f  cap_obra_sgi  ->  cap_obra_sgi.npz
2026-11-30 15:59:36     modo: historica   obs: act_acuerdo=spi_12:historica  act_desalacion_completa=sgi:historica
2026-11-30 15:59:36     caps: 0.10,0.15,0.20,0.25,0.30
2026-11-30 16:46:42     OK cap_obra_sgi en 47.1 min
2026-11-30 16:46:42  SALTA 3.4f cap_obra_spi48_o_sgi: ya existe
2026-11-30 16:46:42  COMPLETO: 6 de 6
2026-12-04 11:01:10  ================================================================
2026-12-04 11:01:10  LA REGLA CON CAPACIDAD LIBRE, mismo espacio de accion que el DPS
2026-12-04 11:01:10  capacidades : 0.10, 0.15, 0.20, 0.25, 0.30 m3/s
2026-12-04 11:01:10    3.1f  cap_obra_spi48_fija        605 celdas   (ya existe)
2026-12-04 11:01:10    3.1m  cap_obra_spi48_movil       605 celdas
2026-12-04 11:01:10    3.2f  cap_obra_bsat_fija         605 celdas   (ya existe)
2026-12-04 11:01:10    3.2m  cap_obra_bsat_movil        605 celdas
2026-12-04 11:01:10    3.3f  cap_obra_sgi               440 celdas   (ya existe)
2026-12-04 11:01:10    3.4f  cap_obra_spi48_o_sgi       605 celdas   (ya existe)
2026-12-04 11:01:10  celdas      : 3465 en total, 1210 por correr
2026-12-04 11:01:10  costo       : ~101 min a 6 workers (30 s/celda medidos)
2026-12-04 11:01:10  ================================================================
2026-12-04 11:01:10  solo listado, no se lanza nada
```

### `results/experimento_decreto/logs/serie_sensibilidades.txt`

```
2026-11-27 12:15:13  sens_area100: area=1.0  capex=2000/1500 USD/(m3/dia)
2026-11-27 12:30:40     OK sens_area100.npz
2026-11-27 12:30:40  SENSIBILIDADES COMPLETAS
2026-11-30 09:30:56  sens_area100: area=1.0  capex=2000/1500 USD/(m3/dia)
2026-11-30 09:45:58     OK sens_area100.npz
2026-11-30 09:45:58  SENSIBILIDADES COMPLETAS
```

### `results/experimento_decreto/logs/serie_sgi_combinado.txt`

```
2026-11-27 13:20:17  caso5_sgi -> caso5_sgi.npz   obs: act_desalacion_completa=sgi:historica
2026-11-27 13:43:36     OK caso5_sgi.npz
2026-11-27 13:43:36  caso6_combinado -> caso6_combinado.npz   obs: act_desalacion_completa=spi_48+sgi:historica
2026-11-27 14:07:43     OK caso6_combinado.npz
2026-11-27 14:07:43  CASOS 5 Y 6 COMPLETOS
2026-11-30 08:30:34  obra_sgi -> obra_sgi.npz   obs: act_desalacion_completa=sgi:historica
2026-11-30 08:42:49     OK obra_sgi.npz
2026-11-30 08:42:49  obra_spi48_o_sgi -> obra_spi48_o_sgi.npz   obs: act_desalacion_completa=spi_48+sgi:historica
2026-11-30 08:59:34     OK obra_spi48_o_sgi.npz
2026-11-30 08:59:34  CASOS 5 Y 6 COMPLETOS
```

### `results/experimento_decreto/logs/serie_variantes_obra.txt`

```
2026-11-30 07:46:56  ================================================================
2026-11-30 07:46:56  VARIANTES DE OBRA Y SENSIBILIDADES   workers: 5
2026-11-30 07:46:56  decreto_casos: 3 por correr, 1 ya hecho(s): obra_spi48_fija
2026-11-30 07:46:56  sgi_combinado: 2 por correr
2026-11-30 07:46:56  capex_caro: 2 por correr
2026-11-30 07:46:56  sensibilidades: 1 por correr
2026-11-30 07:46:56  total: 8 corridas, ~40 min estimados a 5 workers
2026-11-30 07:46:56  ================================================================
2026-11-30 07:46:56  solo listado, no se lanza nada
2026-11-30 07:47:19  ================================================================
2026-11-30 07:47:19  VARIANTES DE OBRA Y SENSIBILIDADES   workers: 5
2026-11-30 07:47:20  decreto_casos: 3 por correr, 1 ya hecho(s): obra_spi48_fija
2026-11-30 07:47:20  sgi_combinado: 2 por correr
2026-11-30 07:47:20  capex_caro: 2 por correr
2026-11-30 07:47:20  sensibilidades: 1 por correr
2026-11-30 07:47:20  total: 8 corridas, ~40 min estimados a 5 workers
2026-11-30 07:47:20  ================================================================
2026-11-30 07:47:20  tarea 'Variantes_obra' registrada. Para arrancarla:
2026-11-30 07:47:20     Start-ScheduledTask -TaskName 'Variantes_obra'
2026-11-30 07:47:20  Para seguirla:  Get-Content 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\logs\serie_variantes_obra.txt' -Tail 5 -Wait
2026-11-30 07:47:21  ================================================================
2026-11-30 07:47:21  VARIANTES DE OBRA Y SENSIBILIDADES   workers: 5
2026-11-30 07:47:21  decreto_casos: 3 por correr, 1 ya hecho(s): obra_spi48_fija
2026-11-30 07:47:21  sgi_combinado: 2 por correr
2026-11-30 07:47:21  capex_caro: 2 por correr
2026-11-30 07:47:21  sensibilidades: 1 por correr
2026-11-30 07:47:21  total: 8 corridas, ~40 min estimados a 5 workers
2026-11-30 07:47:21  ================================================================
2026-11-30 07:47:21  ---- decreto_casos ----
2026-11-30 08:30:34  decreto_casos OK en 43.2 min (4/4 npz)
2026-11-30 08:30:34  ---- sgi_combinado ----
2026-11-30 08:59:35  sgi_combinado OK en 29 min (2/2 npz)
2026-11-30 08:59:35  ---- capex_caro ----
2026-11-30 09:30:56  capex_caro OK en 31.4 min (2/2 npz)
2026-11-30 09:30:56  ---- sensibilidades ----
2026-11-30 09:45:58  sensibilidades OK en 15 min (1/1 npz)
2026-11-30 09:45:58  COMPLETO: 4 de 4 pasos
2026-11-30 09:45:58  Ahora las figuras:  python weap_dps\figura_experimento_decreto.py
```

### `results/experimento_planta_acotada/logs/serie_acotada.txt`

```
2026-12-03 11:23:33  PLANTA ACOTADA  workers: 5  celdas/rama: 363
2026-12-03 11:23:34    inicial 10 L/s | primer escalon 25 | paso 15 | techo 70 L/s
2026-12-03 11:23:34  -> planta_acotada_acuerdo_fija.npz   (Acuerdo historica, obra fija)
2026-12-03 17:26:23  PLANTA ACOTADA  workers: 5  celdas/rama: 363
2026-12-03 17:26:23    redes: NFE 8500  poblacion 100  M 4  (~14 h las 4 juntas)
2026-12-03 17:26:23    inicial 10 L/s | primer escalon 25 | paso 15 | techo 70 L/s
2026-12-03 17:26:23  -> planta_acotada_acuerdo_fija.npz: ya existe, se salta
2026-12-03 17:26:23  -> planta_acotada_acuerdo_movil.npz   (Acuerdo movil, obra fija)
2026-12-03 18:56:03     python exit: 0   stdout: stdout_acuerdo_movil.txt
2026-12-03 18:56:03     stderr no vacio: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_planta_acotada\logs\stderr_acuerdo_movil.txt
2026-12-03 18:56:04       | NPV=0.3 MUSD)
2026-12-03 18:56:04       | 18:56:01 [ROBUST] INFO     NPV CAPEX                10.31 MUSD
2026-12-03 18:56:04       | 18:56:01 [ROBUST] INFO
2026-12-03 18:56:04       | 18:56:01 [ROBUST] INFO     NPV TOTAL                30.98 MUSD
2026-12-03 18:56:04       | 18:56:01 [ROBUST] INFO     EAC                       3.24 MUSD/a±o
2026-12-03 18:56:04       | 18:56:01 [ROBUST] INFO J7 ù Trabajo agricola: 5154 jornadas/ano (promedio del horizonte)
2026-12-03 18:56:04     OK en 89.7 min
2026-12-03 18:56:04  -> red_libre_seed42.dat   (tope: ninguno)
2026-12-03 18:56:05  -> red_libre_seed7.dat   (tope: ninguno)
2026-12-03 18:56:05  -> red_admisible_seed42.dat   (tope: -1.04)
2026-12-03 18:56:05  -> red_admisible_seed7.dat   (tope: -1.04)
2026-12-03 18:56:05  4 corridas de red en paralelo, un nucleo cada una
2026-12-03 21:56:45  PLANTA ACOTADA  workers: 5  celdas/rama: 363
2026-12-03 21:56:45    objetivos NSGA: J2_unmet_ap,J4_supply_cost,J7_agri_labor
2026-12-03 21:56:46    redes: NFE 8500  poblacion 100  M 4  (~14 h las 4 juntas)
2026-12-03 21:56:46    inicial 10 L/s | primer escalon 25 | paso 15 | techo 70 L/s
2026-12-03 21:56:46  -> planta_acotada_acuerdo_fija.npz: ya existe, se salta
2026-12-03 21:56:46  -> planta_acotada_acuerdo_movil.npz   (Acuerdo movil, obra fija)
2026-12-03 23:00:27     python exit: 0   stdout: stdout_acuerdo_movil.txt
2026-12-03 23:00:27     stderr no vacio: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_planta_acotada\logs\stderr_acuerdo_movil.txt
2026-12-03 23:00:27       | NPV=0.3 MUSD)
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     NPV CAPEX                10.31 MUSD
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     NPV TOTAL                28.09 MUSD
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     EAC                       2.94 MUSD/a±o
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO J7 ù Trabajo agricola: 5096 jornadas/ano (promedio del horizonte)
2026-12-03 23:00:27     OK en 63.7 min
2026-12-03 23:00:27  COMPLETO (solo rejilla)
2026-12-03 23:50:01  PLANTA ACOTADA  workers: 5  celdas/rama: 363
2026-12-03 23:50:01    objetivos NSGA: J2_unmet_ap,J4_supply_cost,J7_agri_labor
2026-12-03 23:50:01    redes: NFE 8500  poblacion 100  M 4  (~14 h las 4 juntas)
2026-12-03 23:50:01    inicial 10 L/s | primer escalon 25 | paso 15 | techo 70 L/s
2026-12-03 23:50:01  -> planta_acotada_acuerdo_fija.npz: ya existe, se salta
2026-12-03 23:50:01  -> planta_acotada_acuerdo_movil.npz: ya existe, se salta
2026-12-03 23:50:01  -> red_libre_seed42_3obj.dat   (tope: ninguno)
2026-12-03 23:50:02  -> red_libre_seed7_3obj.dat   (tope: ninguno)
2026-12-03 23:50:03  -> red_admisible_seed42_3obj.dat   (tope: -1.04)
2026-12-03 23:50:03  -> red_admisible_seed7_3obj.dat   (tope: -1.04)
2026-12-03 23:50:04  4 corridas de red en paralelo, un nucleo cada una
2026-12-06 17:21:28  redes: 4 .dat en C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada
2026-12-06 17:21:28  redes COMPLETAS en 65.5 h
2026-12-06 17:21:28  COMPLETO
```

### `results/experimento_planta_acotada/logs/serie_acotada_spi48.txt`

```
2026-12-07 12:47:21  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-07 12:47:21  hidden 4, poblacion 100, 8500 evaluaciones, techo 0.070 m3/s
2026-12-07 12:47:21  -> red_libre_seed42_3obj_spi48.dat   (tope: ninguno)
2026-12-07 12:47:22  -> red_libre_seed7_3obj_spi48.dat   (tope: ninguno)
2026-12-07 12:47:22  -> red_admisible_seed42_3obj_spi48.dat   (tope: -1.04)
2026-12-07 12:47:23  -> red_admisible_seed7_3obj_spi48.dat   (tope: -1.04)
2026-12-07 12:47:23  4 corridas de red en paralelo, un nucleo cada una
2026-12-07 13:03:39  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-07 13:03:39  hidden 4, poblacion 100, 8500 evaluaciones, techo 0.070 m3/s
2026-12-07 13:03:39  -> variante libre: no pedida, se salta
2026-12-07 13:03:39  -> red_admisible_seed42_3obj_spi48.dat   (tope: -1.04)
2026-12-07 13:03:40  -> red_admisible_seed7_3obj_spi48.dat   (tope: -1.04)
2026-12-07 13:03:41  2 corridas de red en paralelo, un nucleo cada una
2026-12-09 10:13:55  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-09 10:13:55  hidden 4, poblacion 100, 8500 evaluaciones, techo 0.070 m3/s
2026-12-09 10:13:55  -> variante libre: no pedida, se salta
2026-12-09 10:13:55  -> red_admisible_seed42_3obj_spi48.dat   (tope: -1.04)
2026-12-09 10:13:58  -> red_admisible_seed7_3obj_spi48.dat   (tope: -1.04)
2026-12-09 10:13:58  2 corridas de red en paralelo, un nucleo cada una
2026-12-09 10:15:12  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-09 10:15:12  hidden 4, poblacion 100, 8500 evaluaciones, techo 0.070 m3/s
2026-12-09 10:15:12  -> red_libre_seed42_3obj_spi48.dat   (tope: ninguno)
2026-12-09 10:15:13  -> red_libre_seed7_3obj_spi48.dat   (tope: ninguno)
2026-12-09 10:15:13  -> variante admisible: no pedida, se salta
2026-12-09 10:15:13  2 corridas de red en paralelo, un nucleo cada una
2026-12-10 05:51:02  redes: 2 .dat con etiqueta 3obj_spi48 en C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada
2026-12-10 05:51:02  redes COMPLETAS en 19.6 h
2026-12-10 05:51:02  COMPLETO
2026-12-10 05:52:27  redes: 4 .dat con etiqueta 3obj_spi48 en C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada
2026-12-10 05:52:27  redes COMPLETAS en 19.6 h
2026-12-10 05:52:27  COMPLETO
```

### `results/experimento_planta_acotada/logs/serie_acotada_v2.txt`

```
2026-12-18 13:21:42  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-18 13:21:42  hidden 4, poblacion 8, 24 evaluaciones, techo 0.070 m3/s
2026-12-18 13:21:42  -> red_libre_seed42_smoke.dat   (tope: ninguno)
2026-12-18 13:21:43  -> red_libre_seed7_smoke.dat   (tope: ninguno)
2026-12-18 13:21:44  -> variante admisible: no pedida, se salta
2026-12-18 13:21:44  2 corridas de red en paralelo, un nucleo cada una
2026-12-18 13:35:48  redes: 2 .dat con etiqueta smoke en C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada
2026-12-18 13:35:48  redes COMPLETAS en 0.2 h
2026-12-18 13:35:48  COMPLETO
2026-12-21 11:36:02  ESTADO SEPARADO  acuerdo <- spi_12   planta <- spi_48 + capacidad comprometida
2026-12-21 11:36:02  hidden 4, poblacion 100, 8500 evaluaciones, techo 0.070 m3/s
2026-12-21 11:36:02  -> red_libre_seed42_3obj_v2.dat   (tope: ninguno)
2026-12-21 11:36:02  -> red_libre_seed7_3obj_v2.dat   (tope: ninguno)
2026-12-21 11:36:02  -> red_admisible_seed42_3obj_v2.dat   (tope: -1.04)
2026-12-21 11:36:02  -> red_admisible_seed7_3obj_v2.dat   (tope: -1.04)
2026-12-21 11:36:03  4 corridas de red en paralelo, un nucleo cada una
2026-12-24 00:45:31  redes: 4 .dat con etiqueta 3obj_v2 en C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada
2026-12-24 00:45:31  redes COMPLETAS en 61.2 h
2026-12-24 00:45:31  COMPLETO
```

### `results/experimento_planta_acotada/logs/test_rep3.txt`

```
2026-12-17 13:06:02  === REPLICAS test anidado: 1460 evaluaciones sobre 8500 -> 9960
2026-12-17 13:06:03  -> red_libre_seed2024_3obj_rep3_nomask.dat   separado=0   desde red_libre_seed7_3obj_spi48_cero.dat
2026-12-17 13:06:06  -> red_libre_seed123_3obj_rep3_nomask.dat   separado=0   desde red_libre_seed42_3obj_spi48_cero.dat
2026-12-17 13:06:06  -> red_libre_seed2024_3obj_rep3_ctrl.dat   separado=1   desde red_libre_seed7_3obj_spi48.dat
2026-12-17 13:06:07  -> red_libre_seed123_3obj_rep3_ctrl.dat   separado=1   desde red_libre_seed42_3obj_spi48.dat
2026-12-17 13:06:07  4 corridas en paralelo, un nucleo cada una
2026-12-18 00:54:51  COMPLETO: 4 .dat con etiqueta rep3
```

### `results/experimento_planta_acotada/logs/test_sin_mascara.txt`

```
2026-12-16 11:16:05  === TEST ANIDADO sin mascara: 260 evaluaciones extra sobre 8500
2026-12-16 11:16:05  -> red_libre_seed42_3obj_sinmask_nomask.dat   separado=0   desde red_libre_seed42_3obj_spi48_cero.dat
2026-12-16 11:16:05  -> red_libre_seed7_3obj_sinmask_nomask.dat   separado=0   desde red_libre_seed7_3obj_spi48_cero.dat
2026-12-16 11:16:05  -> red_libre_seed42_3obj_sinmask_ctrl.dat   separado=1   desde red_libre_seed42_3obj_spi48.dat
2026-12-16 11:16:05  -> red_libre_seed7_3obj_sinmask_ctrl.dat   separado=1   desde red_libre_seed7_3obj_spi48.dat
2026-12-16 11:16:06  4 corridas en paralelo, un nucleo cada una
2026-12-16 14:55:14  COMPLETO: 4 .dat con etiqueta sinmask
```

### `results/experimento_planta_acotada/logs/test_sinmask2.txt`

```
2026-12-16 16:37:01  === TEST ANIDADO sin mascara: 1200 evaluaciones extra sobre 8760 -> 9960
2026-12-16 16:37:01  -> red_libre_seed42_3obj_sinmask2_nomask.dat   separado=0   desde red_libre_seed42_3obj_sinmask_nomask.dat
2026-12-16 16:37:02  -> red_libre_seed7_3obj_sinmask2_nomask.dat   separado=0   desde red_libre_seed7_3obj_sinmask_nomask.dat
2026-12-16 16:37:02  -> red_libre_seed42_3obj_sinmask2_ctrl.dat   separado=1   desde red_libre_seed42_3obj_sinmask_ctrl.dat
2026-12-16 16:37:02  -> red_libre_seed7_3obj_sinmask2_ctrl.dat   separado=1   desde red_libre_seed7_3obj_sinmask_ctrl.dat
2026-12-16 16:37:02  4 corridas en paralelo, un nucleo cada una
2026-12-17 00:56:02  COMPLETO: 4 .dat con etiqueta sinmask2
```

### `results/experimento_planta_chica/logs/serie_planta_chica.txt`

```
2026-12-01 23:42:48  PLANTA CHICA  workers: 5  tuplas: 9  celdas/rama: 1089
2026-12-01 23:42:48    paso minimo 0.010 m3/s   fijo de campania 2000 MCLP
2026-12-01 23:42:49  -> planta_chica_acuerdo_fija.npz   (Acuerdo historica, obra fija)
2026-12-02 07:14:36  PLANTA CHICA  workers: 5  tuplas: 9  celdas/rama: 1089
2026-12-02 07:14:36    paso minimo 0.010 m3/s   fijo de campania 2000 MCLP
2026-12-02 07:14:36  -> planta_chica_acuerdo_fija.npz: ya existe, se salta
2026-12-02 07:14:36  -> planta_chica_acuerdo_movil.npz   (Acuerdo movil, obra fija)
```

### `results/experimento_planta_chica/logs/serie_redes.txt`

```
2026-12-02 10:40:37  rejilla completa, tomo los nucleos
2026-12-02 10:40:37  -> red_libre_seed42.dat   (tope: ninguno)
2026-12-02 10:40:38  -> red_libre_seed7.dat   (tope: ninguno)
2026-12-02 10:40:38  -> red_admisible_seed42.dat   (tope: -1.04)
2026-12-02 10:40:38  -> red_admisible_seed7.dat   (tope: -1.04)
2026-12-02 10:40:38  4 corridas en paralelo, un nucleo cada una
2026-12-02 19:27:50  COMPLETO en 8.8 h
```

### `results/logs_trinquete/8casos_movil.txt`

```
2026-12-03 20:20:12  ================================================================
2026-12-03 20:20:12  LOS 8 CASOS, factorial 2^3, Acuerdo DECRETADO (1000 + 200 = 1200)
2026-12-03 20:20:12  umbrales   : 82 de -2.5 a 1.5, con -1.04 exacto
2026-12-03 20:20:12  duraciones : 13, 26, 52, 78, 104 semanas (D=26 es el decreto)
2026-12-03 20:20:12  celdas     : 410 por referencia
2026-12-03 20:20:12  costo      : 4.08x lo que costaria solo D=26
2026-12-03 20:20:12  referencias: movil
2026-12-03 20:20:12  ================================================================
2026-12-03 20:20:12  lanzando referencia movil  ->  superficie_spi12_movil.npz
[w3] 82 celdas de 410 | levers: act_acuerdo
[w2] 82 celdas de 410 | levers: act_acuerdo
[w1] 82 celdas de 410 | levers: act_acuerdo
[w4] 82 celdas de 410 | levers: act_acuerdo
[w0] 82 celdas de 410 | levers: act_acuerdo
[w0] 5/82 | 169 s/celda | faltan 216 min
[w4] 5/82 | 169 s/celda | faltan 216 min
[w2] 5/82 | 169 s/celda | faltan 217 min
[w3] 5/82 | 170 s/celda | faltan 218 min
[w1] 5/82 | 170 s/celda | faltan 218 min
[w0] 10/82 | 164 s/celda | faltan 197 min
[w2] 10/82 | 164 s/celda | faltan 197 min
[w4] 10/82 | 164 s/celda | faltan 197 min
[w1] 10/82 | 165 s/celda | faltan 198 min
[w3] 10/82 | 165 s/celda | faltan 198 min
[w0] 15/82 | 135 s/celda | faltan 151 min
[w2] 15/82 | 135 s/celda | faltan 151 min
[w4] 15/82 | 135 s/celda | faltan 151 min
[w1] 15/82 | 135 s/celda | faltan 151 min
[w3] 15/82 | 136 s/celda | faltan 151 min
[w4] 20/82 | 115 s/celda | faltan 119 min
[w2] 20/82 | 115 s/celda | faltan 119 min
[w3] 20/82 | 115 s/celda | faltan 119 min
[w0] 20/82 | 115 s/celda | faltan 119 min
[w1] 20/82 | 115 s/celda | faltan 119 min
[w4] 25/82 | 104 s/celda | faltan 99 min
[w2] 25/82 | 104 s/celda | faltan 99 min
[w3] 25/82 | 104 s/celda | faltan 99 min
[w0] 25/82 | 104 s/celda | faltan 99 min
[w1] 25/82 | 105 s/celda | faltan 99 min
[w4] 30/82 | 98 s/celda | faltan 85 min
[w2] 30/82 | 98 s/celda | faltan 85 min
[w0] 30/82 | 98 s/celda | faltan 85 min
[w3] 30/82 | 98 s/celda | faltan 85 min
[w1] 30/82 | 98 s/celda | faltan 85 min
[w4] 35/82 | 93 s/celda | faltan 73 min
[w0] 35/82 | 93 s/celda | faltan 73 min
[w2] 35/82 | 93 s/celda | faltan 73 min
[w3] 35/82 | 93 s/celda | faltan 73 min
[w1] 35/82 | 93 s/celda | faltan 73 min
[w4] 40/82 | 88 s/celda | faltan 62 min
[w0] 40/82 | 88 s/celda | faltan 62 min
[w2] 40/82 | 88 s/celda | faltan 62 min
[w3] 40/82 | 88 s/celda | faltan 62 min
[w1] 40/82 | 88 s/celda | faltan 62 min
[w4] 45/82 | 87 s/celda | faltan 54 min
[w0] 45/82 | 87 s/celda | faltan 54 min
[w2] 45/82 | 87 s/celda | faltan 54 min
[w3] 45/82 | 87 s/celda | faltan 54 min
[w1] 45/82 | 88 s/celda | faltan 54 min
[w0] 50/82 | 84 s/celda | faltan 45 min
[w4] 50/82 | 84 s/celda | faltan 45 min
[w2] 50/82 | 85 s/celda | faltan 45 min
[w3] 50/82 | 85 s/celda | faltan 45 min
[w1] 50/82 | 85 s/celda | faltan 45 min
[w4] 55/82 | 83 s/celda | faltan 37 min
[w0] 55/82 | 83 s/celda | faltan 37 min
[w2] 55/82 | 83 s/celda | faltan 37 min
[w3] 55/82 | 83 s/celda | faltan 37 min
[w1] 55/82 | 83 s/celda | faltan 37 min
[w4] 60/82 | 79 s/celda | faltan 29 min
[w0] 60/82 | 79 s/celda | faltan 29 min
[w2] 60/82 | 80 s/celda | faltan 29 min
[w3] 60/82 | 80 s/celda | faltan 29 min
[w1] 60/82 | 80 s/celda | faltan 29 min
[w0] 65/82 | 77 s/celda | faltan 22 min
[w4] 65/82 | 77 s/celda | faltan 22 min
[w2] 65/82 | 77 s/celda | faltan 22 min
[w3] 65/82 | 77 s/celda | faltan 22 min
[w1] 65/82 | 77 s/celda | faltan 22 min
[w0] 70/82 | 74 s/celda | faltan 15 min
[w4] 70/82 | 74 s/celda | faltan 15 min
[w2] 70/82 | 75 s/celda | faltan 15 min
[w3] 70/82 | 75 s/celda | faltan 15 min
[w1] 70/82 | 75 s/celda | faltan 15 min
[w0] 75/82 | 72 s/celda | faltan 8 min
[w4] 75/82 | 72 s/celda | faltan 8 min
[w2] 75/82 | 73 s/celda | faltan 8 min
[w3] 75/82 | 73 s/celda | faltan 8 min
[w1] 75/82 | 73 s/celda | faltan 8 min
[w0] 80/82 | 71 s/celda | faltan 2 min
[w4] 80/82 | 71 s/celda | faltan 2 min
[w2] 80/82 | 71 s/celda | faltan 2 min
[w3] 80/82 | 71 s/celda | faltan 2 min
[w1] 80/82 | 71 s/celda | faltan 2 min
[w4] 82/82 | 70 s/celda | faltan 0 min
[w0] 82/82 | 70 s/celda | faltan 0 min
[w4] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.part4.npz
[w0] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.part0.npz
[w2] 82/82 | 70 s/celda | faltan 0 min
[w2] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.part2.npz
[w3] 82/82 | 70 s/celda | faltan 0 min
[w3] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.part3.npz
[w1] 82/82 | 70 s/celda | faltan 0 min
[w1] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.part1.npz
guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\superficie_spi12_movil.npz: 410
celdas | 96.5 min
2026-12-03 21:56:43     OK superficie_spi12_movil.npz
2026-12-03 21:56:44  COMPLETO: 1 de 2 superficies
```

### `results/logs_trinquete/acotada_movil.txt`

```
2026-12-03 21:56:45  PLANTA ACOTADA  workers: 5  celdas/rama: 363
2026-12-03 21:56:45    objetivos NSGA: J2_unmet_ap,J4_supply_cost,J7_agri_labor
2026-12-03 21:56:46    redes: NFE 8500  poblacion 100  M 4  (~14 h las 4 juntas)
2026-12-03 21:56:46    inicial 10 L/s | primer escalon 25 | paso 15 | techo 70 L/s
2026-12-03 21:56:46  -> planta_acotada_acuerdo_fija.npz: ya existe, se salta
2026-12-03 21:56:46  -> planta_acotada_acuerdo_movil.npz   (Acuerdo movil, obra fija)
2026-12-03 23:00:27     python exit: 0   stdout: stdout_acuerdo_movil.txt
2026-12-03 23:00:27     stderr no vacio: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_planta_acotada\logs\stderr_acuerdo_movil.txt
2026-12-03 23:00:27       | NPV=0.3 MUSD)
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     NPV CAPEX                10.31 MUSD
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     NPV TOTAL                28.09 MUSD
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO     EAC                       2.94 MUSD/a±o
2026-12-03 23:00:27       | 23:00:21 [ROBUST] INFO J7 ù Trabajo agricola: 5096 jornadas/ano (promedio del horizonte)
2026-12-03 23:00:27     OK en 63.7 min
2026-12-03 23:00:27  COMPLETO (solo rejilla)
```

### `results/logs_trinquete/dps_movil.txt`

```
2026-12-03 23:22:33  ================================================================
2026-12-03 23:22:33  COLA DPS movil   evaluaciones: 1000   todas: False
2026-12-03 23:22:34    centinela familia 4: ya existe
2026-12-03 23:22:34    procesos decreto_sequia en curso: 0
2026-12-03 23:22:34  ================================================================
2026-12-03 23:22:35  familia 4 lista y maquina libre tras 0 min de espera
2026-12-03 23:22:35  lanzando: lanzar_dps_decretado.ps1 -Modo movil -Evaluaciones 1000
2026-12-03 23:22:35  verificando la configuracion que verian las semillas...
2026-12-03 23:22:36     MUNDOS 12
2026-12-03 23:22:36     CLIMASET -
2026-12-03 23:22:36     TARIFA 1000
2026-12-03 23:22:36     TRANSAC 200
2026-12-03 23:22:36     J4ACU 1200
2026-12-03 23:22:36     CAPACU 25.0
2026-12-03 23:22:36     KACU 0
2026-12-03 23:22:36     CAPCONT True
2026-12-03 23:22:36     CAPEX afin
2026-12-03 23:22:36     ROBUST semidesv
2026-12-03 23:22:36     ESTSEP False
2026-12-03 23:22:36  configuracion OK: 12 mundos, Acuerdo decretado 1000+200, capacidad continua.
2026-12-03 23:22:36  semillas: 42, 43   evaluaciones: 1000
2026-12-03 23:22:36  costo estimado: ~6.8 h de reloj (las semillas van en paralelo, una por nucleo)
2026-12-03 23:22:36  lanzada semilla 42 (pid 142976)
2026-12-03 23:22:41  lanzada semilla 43 (pid 74300)
2026-12-03 23:22:46  2 semillas corriendo. Checkpoint cada 100 evaluaciones, asi que
2026-12-03 23:22:46  una interrupcion pierde a lo mas 100 (~40 min a 24.3 s/eval) y se reanuda sola.
2026-12-04 10:27:33  semillas del DPS movil lanzadas. Seguirlas con:
2026-12-04 10:27:33     Get-Content 'C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\dps_decretado\acu_completa_movil_seed42.log' -Tail 5 -Wait
2026-12-04 10:27:34  Salida esperada: acu_completa_movil_seed42.dat y _seed43.dat, ~6.8 h.
```

### `results/logs_trinquete/obra_movil.txt`

```
2026-12-03 23:00:29  caso 3 con bsat MOVIL real -> obra_bsat_movil.npz
[w1] 24 celdas de 121 | levers: act_acuerdo, act_desalacion_completa
[w4] 24 celdas de 121 | levers: act_acuerdo, act_desalacion_completa
[w0] 25 celdas de 121 | levers: act_acuerdo, act_desalacion_completa
[w2] 24 celdas de 121 | levers: act_acuerdo, act_desalacion_completa
[w3] 24 celdas de 121 | levers: act_acuerdo, act_desalacion_completa
[w4] 5/24 | 85 s/celda | faltan 27 min
[w0] 5/25 | 85 s/celda | faltan 28 min
[w2] 5/24 | 85 s/celda | faltan 27 min
[w1] 5/24 | 85 s/celda | faltan 27 min
[w3] 5/24 | 85 s/celda | faltan 27 min
[w2] 10/24 | 65 s/celda | faltan 15 min
[w0] 10/25 | 65 s/celda | faltan 16 min
[w4] 10/24 | 65 s/celda | faltan 15 min
[w1] 10/24 | 65 s/celda | faltan 15 min
[w3] 10/24 | 65 s/celda | faltan 15 min
[w0] 15/25 | 58 s/celda | faltan 10 min
[w2] 15/24 | 58 s/celda | faltan 9 min
[w4] 15/24 | 58 s/celda | faltan 9 min
[w3] 15/24 | 58 s/celda | faltan 9 min
[w1] 15/24 | 58 s/celda | faltan 9 min
[w0] 20/25 | 55 s/celda | faltan 5 min
[w2] 20/24 | 55 s/celda | faltan 4 min
[w4] 20/24 | 55 s/celda | faltan 4 min
[w3] 20/24 | 55 s/celda | faltan 4 min
[w1] 20/24 | 55 s/celda | faltan 4 min
[w2] 24/24 | 53 s/celda | faltan 0 min
[w2] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.part2.npz
[w4] 24/24 | 53 s/celda | faltan 0 min
[w4] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.part4.npz
[w3] 24/24 | 53 s/celda | faltan 0 min
[w3] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.part3.npz
[w1] 24/24 | 53 s/celda | faltan 0 min
[w1] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.part1.npz
[w0] 25/25 | 52 s/celda | faltan 0 min
[w0] guardado
C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.part0.npz
guardado C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\results\experimento_decreto\obra_bsat_movil.npz: 121
celdas | 22.1 min
2026-12-03 23:22:32  OK obra_bsat_movil.npz
```

### `results/logs_trinquete/serie.txt`

```
2026-12-03 20:20:08  tarea 'MovilTrinquete' registrada. Arrancarla con:
2026-12-03 20:20:08     Start-ScheduledTask -TaskName 'MovilTrinquete'
2026-12-03 20:20:10  ================================================================
2026-12-03 20:20:10  RECALCULO DE LA REFERENCIA MOVIL CON TRINQUETE   workers: 5
2026-12-03 20:20:10    apartado -> superficie_spi12_movil_sin_trinquete.npz
2026-12-03 20:20:10    apartado -> obra_spi48_movil_sin_trinquete.npz
2026-12-03 20:20:10    apartado -> obra_bsat_movil_sin_trinquete.npz
2026-12-03 20:20:10    apartado -> cap_obra_spi48_movil_sin_trinquete.npz
2026-12-03 20:20:10    apartado -> cap_obra_bsat_movil_sin_trinquete.npz
2026-12-03 20:20:10    apartado -> planta_acotada_acuerdo_movil_sin_trinquete.npz
2026-12-03 20:20:10  ================================================================
2026-12-03 20:20:10  [1/4] superficie_spi12_movil  (~1,6 h)
2026-12-03 21:56:44     exit 0 en 96.6 min
2026-12-03 21:56:44  [2/4] planta_acotada_acuerdo_movil  (~45 min)
2026-12-03 23:00:27     exit 0 en 63.7 min
2026-12-03 23:00:27  [3/4] obra_*_movil
2026-12-03 23:22:33     exit 0 en 22.1 min
2026-12-03 23:22:33     obra_spi48_movil : FALTA
2026-12-03 23:22:33     obra_bsat_movil : OK
2026-12-03 23:22:33     cap_obra_spi48_movil : FALTA
2026-12-03 23:22:33     cap_obra_bsat_movil : FALTA
2026-12-03 23:22:33  [4/4] DPS movil, semillas 42 y 43  (~6,8 h)
2026-12-03 23:22:33     apartado -> acu_completa_movil_seed42_sin_trinquete.dat
2026-12-03 23:22:33     apartado -> acu_completa_movil_seed43_sin_trinquete.dat
2026-12-04 10:27:34     exit 0 en 11.1 h
2026-12-04 10:27:34  COMPLETO
```

## Logs de corrida

| log | tamano | inicio | fin |
|---|---:|---|---|
| `results/test_h256/seed42.log.err` | 98 MB | 20:14:16 | 07:44:30 |
| `results/experimento_planta_acotada/logs/red_spi48_3.txt` | 64 MB | 10:16:04 | 05:52:16 |
| `results/experimento_planta_acotada/logs/red_spi48_1.txt` | 63 MB | 10:16:04 | 05:51:52 |
| `results/experimento_planta_acotada/logs/test_rep3.txt.job3` | 33 MB | 13:06:44 | 00:54:31 |
| `results/experimento_planta_acotada/logs/test_rep3.txt.job7` | 33 MB | 13:06:44 | 00:54:32 |
| `results/experimento_planta_acotada/logs/test_rep3.txt.job5` | 33 MB | 13:06:44 | 00:54:42 |
| `results/experimento_planta_acotada/logs/test_rep3.txt.job1` | 33 MB | 13:06:44 | 00:54:18 |
| `results/experimento_planta_acotada/logs/test_sinmask2.txt.job1` | 26 MB | 16:37:36 | 00:55:26 |
| `results/experimento_planta_acotada/logs/test_sinmask2.txt.job3` | 26 MB | 16:37:36 | 00:55:26 |
| `results/experimento_planta_acotada/logs/test_sinmask2.txt.job5` | 26 MB | 16:37:36 | 00:55:02 |
| `results/experimento_planta_acotada/logs/test_sinmask2.txt.job7` | 26 MB | 16:37:36 | 00:55:54 |
| `results/experimento_planta_acotada/logs/stderr_acuerdo_movil.txt` | 17 MB | 21:57:02 | 23:00:21 |
| `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job1` | 7 MB | 11:16:14 | 14:54:46 |
| `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job5` | 7 MB | 11:16:15 | 14:55:09 |
| `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job3` | 7 MB | 11:16:14 | 14:49:55 |
| `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job7` | 7 MB | 11:16:15 | 14:51:02 |
| `results/experimento_planta_acotada/logs/envolvente.log` | 4 MB | 11:32:08 | 12:11:56 |
| `results/experimento_planta_acotada/logs/reparar.log` | 4 MB | 23:59:14 | 00:49:44 |
| `results/experimento_planta_acotada/logs/red_v2_3.txt` | 1 MB | 13:21:52 | 13:35:41 |
| `results/experimento_planta_acotada/logs/red_v2_1.txt` | 1 MB | 13:21:52 | 13:35:47 |

---

## `results/test_h256/seed42.log.err`

Log crudo de 98.2 MB. Arranque 20:14:16, ultima linea 07:44:30.

### Configuracion del entorno

```
20:14:16 [ROBUST] INFO Loading checkpoint: C:\Users\Administrador\Documents\GitHub\Bayesian-Belief-DPS\data_weap\best_model.ckpt
20:14:16 [ROBUST] INFO Índices GW/Surface tomados del template (n_gw=318, n_surface=126)
20:14:16 [ROBUST] INFO Loaded MLP: n_x=519  n_gw=318  n_surface=126  device=cpu
20:14:16 [ROBUST] INFO   target_names: GW=318  Surface=126
20:14:16 [ROBUST] INFO Escaladores de X alineados al modelo: 527 → 519 columnas
20:14:17 [ROBUST] INFO Ensamble robusto: 15 escenarios (clima×demanda)  λ=1.00
20:14:17 [ROBUST] INFO    - clim750_HIGH(pop5%,area1.00)
20:14:17 [ROBUST] INFO    - clim750_MID(pop2%,area1.00)
20:14:17 [ROBUST] INFO    - clim750_LOW(pop2%,area0.50)
20:14:17 [ROBUST] INFO    - clim563_HIGH(pop5%,area1.00)
20:14:17 [ROBUST] INFO    - clim563_MID(pop2%,area1.00)
20:14:17 [ROBUST] INFO    - clim563_LOW(pop2%,area0.50)
20:14:17 [ROBUST] INFO    - clim2017_HIGH(pop5%,area1.00)
20:14:17 [ROBUST] INFO    - clim2017_MID(pop2%,area1.00)
20:14:17 [ROBUST] INFO    - clim2017_LOW(pop2%,area0.50)
20:14:17 [ROBUST] INFO    - clim164_HIGH(pop5%,area1.00)
20:14:17 [ROBUST] INFO    - clim164_MID(pop2%,area1.00)
20:14:17 [ROBUST] INFO    - clim164_LOW(pop2%,area0.50)
20:14:17 [ROBUST] INFO    - clim187_HIGH(pop5%,area1.00)
20:14:17 [ROBUST] INFO    - clim187_MID(pop2%,area1.00)
20:14:17 [ROBUST] INFO    - clim187_LOW(pop2%,area0.50)
20:14:17 [ROBUST] INFO NSGAII starting
```

### Cierre

```
07:44:30 [ROBUST] INFO NSGAII running; NFE Complete: 4000, Elapsed Time: 1 day, 11:30:12.646303
07:44:30 [ROBUST] INFO NSGAII finished; Total NFE: 4000, Elapsed Time: 1 day, 11:30:12.651645
07:44:30 [ROBUST] INFO Listo en 2130.2 min  | frente=100
```

---

## `results/experimento_planta_acotada/logs/red_spi48_3.txt`

Log crudo de 64.5 MB. Arranque 10:16:04, ultima linea 05:52:16.

### Configuracion del entorno

```
10:16:04 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (10:16:04 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
10:16:04 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
10:16:04 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
10:16:04 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
10:16:04 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
10:16:04 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
10:16:04 [ROBUST] INFO TOPE DEL ACUERDO: solo puede activarse con SPI12 < -1.040; por encima la accion se enmascara a 0
10:16:04 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
10:16:04 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
10:16:05 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
10:16:05 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
10:16:05 [ROBUST] INFO   target_names: GW=318  Surface=117
10:16:05 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
10:16:05 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
10:16:05 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
10:16:05 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
10:16:05 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
10:16:05 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
10:16:05 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
10:16:05 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
10:16:05 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
10:16:05 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
10:16:05 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
10:16:05 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
10:16:05 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
10:16:05 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
10:16:05 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
10:16:05 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
10:16:05 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
10:16:05 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
10:16:05 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
10:16:05 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
10:16:05 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
10:16:06 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
10:16:06 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
10:16:06 [ROBUST] INFO Lag triples cacheadas: 380 entradas
10:16:09 [ROBUST] INFO Estado verificado: las 3 entradas existen.
10:16:12 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
10:16:12 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
10:16:12 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
10:16:12 [ROBUST] INFO Arrancando con 5600 evaluaciones ya hechas
10:16:12 [ROBUST] INFO NSGAII starting
```

### Cierre

```
05:52:15 [ROBUST] INFO NSGAII running; NFE Complete: 3000, Elapsed Time: 1:11:26.329005
05:52:15 [ROBUST] INFO NSGAII finished; Total NFE: 3000, Elapsed Time: 1:11:26.329213
05:52:16 [ROBUST] INFO checkpoint: 8500/8500 (1176.1 min)
05:52:16 [ROBUST] INFO Listo en 1176.1 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_admisible_seed7_3obj_spi48.dat
```

---

## `results/experimento_planta_acotada/logs/red_spi48_1.txt`

Log crudo de 63.4 MB. Arranque 10:16:04, ultima linea 05:51:52.

### Configuracion del entorno

```
10:16:04 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (10:16:04 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
10:16:04 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
10:16:04 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
10:16:04 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
10:16:04 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
10:16:04 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
10:16:04 [ROBUST] INFO TOPE DEL ACUERDO: solo puede activarse con SPI12 < -1.040; por encima la accion se enmascara a 0
10:16:04 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
10:16:04 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
10:16:05 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
10:16:05 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
10:16:05 [ROBUST] INFO   target_names: GW=318  Surface=117
10:16:05 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
10:16:05 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
10:16:05 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
10:16:05 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
10:16:05 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
10:16:05 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
10:16:05 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
10:16:05 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
10:16:05 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
10:16:05 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
10:16:05 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
10:16:05 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
10:16:05 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
10:16:05 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
10:16:05 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
10:16:05 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
10:16:05 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
10:16:05 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
10:16:05 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
10:16:05 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
10:16:05 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
10:16:06 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
10:16:06 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
10:16:06 [ROBUST] INFO Lag triples cacheadas: 380 entradas
10:16:09 [ROBUST] INFO Estado verificado: las 3 entradas existen.
10:16:12 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
10:16:12 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
10:16:12 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
10:16:12 [ROBUST] INFO Arrancando con 5600 evaluaciones ya hechas
10:16:12 [ROBUST] INFO NSGAII starting
```

### Cierre

```
05:51:51 [ROBUST] INFO NSGAII running; NFE Complete: 3000, Elapsed Time: 1:11:39.504627
05:51:51 [ROBUST] INFO NSGAII finished; Total NFE: 3000, Elapsed Time: 1:11:39.505563
05:51:52 [ROBUST] INFO checkpoint: 8500/8500 (1175.7 min)
05:51:52 [ROBUST] INFO Listo en 1175.7 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_admisible_seed42_3obj_spi48.dat
```

---

## `results/experimento_planta_acotada/logs/test_rep3.txt.job3`

Log crudo de 32.9 MB. Arranque 13:06:44, ultima linea 00:54:31.

### Configuracion del entorno

```
13:06:44 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:06:44 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:06:44 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:06:44 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:06:44 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:06:44 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
13:06:44 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:06:44 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:06:44 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:06:44 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:06:45 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:06:45 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:06:45 [ROBUST] INFO   target_names: GW=318  Surface=117
13:06:45 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
13:06:45 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:06:45 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:06:45 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:06:45 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:06:45 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:06:45 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:06:45 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:06:45 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:06:45 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:06:45 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:06:45 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:06:45 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:06:45 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:06:45 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:06:45 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:06:45 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:06:45 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:06:45 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:06:45 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:06:47 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:06:47 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:06:47 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:06:54 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:07:02 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:07:02 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:07:02 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:07:02 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_spi48_cero.dat: 100 politicas inyectadas, 8500 evaluaciones previas
13:07:02 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
13:07:02 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:54:31 [ROBUST] INFO NSGAII running; NFE Complete: 1600, Elapsed Time: 0:46:01.142295
00:54:31 [ROBUST] INFO NSGAII finished; Total NFE: 1600, Elapsed Time: 0:46:01.142625
00:54:31 [ROBUST] INFO checkpoint: 10000/9960 (707.5 min)
00:54:31 [ROBUST] INFO Listo en 707.5 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed123_3obj_rep3_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_rep3.txt.job7`

Log crudo de 32.8 MB. Arranque 13:06:44, ultima linea 00:54:32.

### Configuracion del entorno

```
13:06:44 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:06:44 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:06:44 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:06:44 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:06:44 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:06:44 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
13:06:44 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:06:44 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:06:44 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:06:44 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:06:45 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:06:45 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:06:45 [ROBUST] INFO   target_names: GW=318  Surface=117
13:06:45 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
13:06:45 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:06:45 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:06:45 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:06:45 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:06:45 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:06:45 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:06:45 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:06:45 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:06:45 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:06:45 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:06:45 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:06:45 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:06:45 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:06:45 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:06:45 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:06:45 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:06:45 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:06:45 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:06:45 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:06:45 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
13:06:47 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:06:47 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:06:47 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:06:55 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:07:02 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:07:02 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:07:02 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:07:02 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_spi48.dat: 100 politicas inyectadas, 8500 evaluaciones previas
13:07:02 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
13:07:02 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:54:32 [ROBUST] INFO NSGAII running; NFE Complete: 1600, Elapsed Time: 0:45:58.219451
00:54:32 [ROBUST] INFO NSGAII finished; Total NFE: 1600, Elapsed Time: 0:45:58.219771
00:54:32 [ROBUST] INFO checkpoint: 10000/9960 (707.5 min)
00:54:32 [ROBUST] INFO Listo en 707.5 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed123_3obj_rep3_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/test_rep3.txt.job5`

Log crudo de 32.7 MB. Arranque 13:06:44, ultima linea 00:54:42.

### Configuracion del entorno

```
13:06:44 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:06:44 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:06:44 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:06:44 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:06:44 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:06:44 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
13:06:44 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:06:44 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:06:44 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:06:44 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:06:45 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:06:45 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:06:45 [ROBUST] INFO   target_names: GW=318  Surface=117
13:06:45 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
13:06:45 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:06:45 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:06:45 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:06:45 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:06:45 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:06:45 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:06:45 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:06:45 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:06:45 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:06:45 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:06:45 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:06:45 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:06:45 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:06:45 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:06:45 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:06:45 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:06:45 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:06:45 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:06:45 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:06:45 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
13:06:47 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:06:47 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:06:47 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:06:54 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:07:02 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:07:02 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:07:02 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:07:02 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_spi48.dat: 100 politicas inyectadas, 8500 evaluaciones previas
13:07:02 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
13:07:02 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:54:42 [ROBUST] INFO NSGAII running; NFE Complete: 1600, Elapsed Time: 0:45:49.138945
00:54:42 [ROBUST] INFO NSGAII finished; Total NFE: 1600, Elapsed Time: 0:45:49.139221
00:54:42 [ROBUST] INFO checkpoint: 10000/9960 (707.7 min)
00:54:42 [ROBUST] INFO Listo en 707.7 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed2024_3obj_rep3_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/test_rep3.txt.job1`

Log crudo de 32.7 MB. Arranque 13:06:44, ultima linea 00:54:18.

### Configuracion del entorno

```
13:06:44 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:06:44 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:06:44 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:06:44 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:06:44 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:06:44 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
13:06:44 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:06:44 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:06:44 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:06:44 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:06:45 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:06:45 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:06:45 [ROBUST] INFO   target_names: GW=318  Surface=117
13:06:45 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
13:06:45 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:06:45 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:06:45 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:06:45 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:06:45 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:06:45 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:06:45 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:06:45 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:06:45 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:06:45 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:06:45 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:06:45 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:06:45 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:06:45 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:06:45 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:06:45 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:06:45 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:06:45 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:06:45 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:06:47 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:06:47 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:06:47 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:06:54 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:07:02 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:07:02 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:07:02 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:07:02 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_spi48_cero.dat: 100 politicas inyectadas, 8500 evaluaciones previas
13:07:02 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
13:07:02 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:54:18 [ROBUST] INFO NSGAII running; NFE Complete: 1600, Elapsed Time: 0:46:03.064192
00:54:18 [ROBUST] INFO NSGAII finished; Total NFE: 1600, Elapsed Time: 0:46:03.064372
00:54:18 [ROBUST] INFO checkpoint: 10000/9960 (707.3 min)
00:54:18 [ROBUST] INFO Listo en 707.3 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed2024_3obj_rep3_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_sinmask2.txt.job1`

Log crudo de 26.3 MB. Arranque 16:37:36, ultima linea 00:55:26.

### Configuracion del entorno

```
16:37:36 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (16:37:36 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
16:37:36 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
16:37:36 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
16:37:36 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
16:37:36 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
16:37:36 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
16:37:36 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
16:37:36 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
16:37:36 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
16:37:36 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
16:37:36 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
16:37:36 [ROBUST] INFO   target_names: GW=318  Surface=117
16:37:36 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
16:37:36 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
16:37:36 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
16:37:36 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
16:37:36 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
16:37:36 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
16:37:37 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
16:37:37 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
16:37:37 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
16:37:37 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
16:37:37 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
16:37:37 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
16:37:37 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
16:37:37 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
16:37:37 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
16:37:37 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
16:37:37 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
16:37:37 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
16:37:37 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
16:37:37 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
16:37:38 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
16:37:38 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
16:37:38 [ROBUST] INFO Lag triples cacheadas: 380 entradas
16:37:44 [ROBUST] INFO Estado verificado: las 3 entradas existen.
16:37:49 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
16:37:49 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
16:37:49 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
16:37:49 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_sinmask_nomask.dat: 100 politicas inyectadas, 8760 evaluaciones previas
16:37:49 [ROBUST] INFO Arrancando con 8760 evaluaciones ya hechas
16:37:49 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:55:25 [ROBUST] INFO NSGAII running; NFE Complete: 1300, Elapsed Time: 0:38:26.047964
00:55:25 [ROBUST] INFO NSGAII finished; Total NFE: 1300, Elapsed Time: 0:38:26.048244
00:55:26 [ROBUST] INFO checkpoint: 9960/9960 (497.6 min)
00:55:26 [ROBUST] INFO Listo en 497.6 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed42_3obj_sinmask2_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_sinmask2.txt.job3`

Log crudo de 26.3 MB. Arranque 16:37:36, ultima linea 00:55:26.

### Configuracion del entorno

```
16:37:36 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (16:37:36 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
16:37:36 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
16:37:36 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
16:37:36 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
16:37:36 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
16:37:36 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
16:37:36 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
16:37:36 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
16:37:36 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
16:37:36 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
16:37:36 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
16:37:36 [ROBUST] INFO   target_names: GW=318  Surface=117
16:37:36 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
16:37:36 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
16:37:36 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
16:37:36 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
16:37:36 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
16:37:36 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
16:37:37 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
16:37:37 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
16:37:37 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
16:37:37 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
16:37:37 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
16:37:37 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
16:37:37 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
16:37:37 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
16:37:37 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
16:37:37 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
16:37:37 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
16:37:37 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
16:37:37 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
16:37:37 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
16:37:38 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
16:37:38 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
16:37:38 [ROBUST] INFO Lag triples cacheadas: 380 entradas
16:37:44 [ROBUST] INFO Estado verificado: las 3 entradas existen.
16:37:49 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
16:37:49 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
16:37:49 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
16:37:49 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_sinmask_nomask.dat: 100 politicas inyectadas, 8760 evaluaciones previas
16:37:49 [ROBUST] INFO Arrancando con 8760 evaluaciones ya hechas
16:37:49 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:55:26 [ROBUST] INFO NSGAII running; NFE Complete: 1300, Elapsed Time: 0:38:22.126107
00:55:26 [ROBUST] INFO NSGAII finished; Total NFE: 1300, Elapsed Time: 0:38:22.126469
00:55:26 [ROBUST] INFO checkpoint: 9960/9960 (497.6 min)
00:55:26 [ROBUST] INFO Listo en 497.6 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed7_3obj_sinmask2_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_sinmask2.txt.job5`

Log crudo de 26.2 MB. Arranque 16:37:36, ultima linea 00:55:02.

### Configuracion del entorno

```
16:37:36 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (16:37:36 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
16:37:36 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
16:37:36 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
16:37:36 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
16:37:36 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
16:37:36 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
16:37:36 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
16:37:36 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
16:37:36 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
16:37:36 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
16:37:36 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
16:37:36 [ROBUST] INFO   target_names: GW=318  Surface=117
16:37:36 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
16:37:36 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
16:37:36 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
16:37:36 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
16:37:36 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
16:37:36 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
16:37:37 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
16:37:37 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
16:37:37 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
16:37:37 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
16:37:37 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
16:37:37 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
16:37:37 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
16:37:37 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
16:37:37 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
16:37:37 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
16:37:37 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
16:37:37 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
16:37:37 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
16:37:37 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
16:37:37 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
16:37:38 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
16:37:38 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
16:37:38 [ROBUST] INFO Lag triples cacheadas: 380 entradas
16:37:44 [ROBUST] INFO Estado verificado: las 3 entradas existen.
16:37:49 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
16:37:49 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
16:37:49 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
16:37:49 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_sinmask_ctrl.dat: 100 politicas inyectadas, 8760 evaluaciones previas
16:37:49 [ROBUST] INFO Arrancando con 8760 evaluaciones ya hechas
16:37:49 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:55:02 [ROBUST] INFO NSGAII running; NFE Complete: 1300, Elapsed Time: 0:38:19.798287
00:55:02 [ROBUST] INFO NSGAII finished; Total NFE: 1300, Elapsed Time: 0:38:19.798548
00:55:02 [ROBUST] INFO checkpoint: 9960/9960 (497.2 min)
00:55:02 [ROBUST] INFO Listo en 497.2 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed42_3obj_sinmask2_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/test_sinmask2.txt.job7`

Log crudo de 26.1 MB. Arranque 16:37:36, ultima linea 00:55:54.

### Configuracion del entorno

```
16:37:36 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (16:37:36 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
16:37:36 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
16:37:36 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
16:37:36 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
16:37:36 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
16:37:36 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
16:37:36 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
16:37:36 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
16:37:36 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
16:37:36 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
16:37:36 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
16:37:36 [ROBUST] INFO   target_names: GW=318  Surface=117
16:37:36 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
16:37:36 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
16:37:36 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
16:37:36 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
16:37:36 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
16:37:36 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
16:37:37 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
16:37:37 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
16:37:37 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
16:37:37 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
16:37:37 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
16:37:37 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
16:37:37 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
16:37:37 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
16:37:37 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
16:37:37 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
16:37:37 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
16:37:37 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
16:37:37 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
16:37:37 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
16:37:37 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
16:37:38 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
16:37:38 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
16:37:38 [ROBUST] INFO Lag triples cacheadas: 380 entradas
16:37:44 [ROBUST] INFO Estado verificado: las 3 entradas existen.
16:37:49 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
16:37:49 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
16:37:49 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
16:37:49 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_sinmask_ctrl.dat: 100 politicas inyectadas, 8760 evaluaciones previas
16:37:49 [ROBUST] INFO Arrancando con 8760 evaluaciones ya hechas
16:37:49 [ROBUST] INFO NSGAII starting
```

### Cierre

```
00:55:54 [ROBUST] INFO NSGAII running; NFE Complete: 1300, Elapsed Time: 0:38:26.920126
00:55:54 [ROBUST] INFO NSGAII finished; Total NFE: 1300, Elapsed Time: 0:38:26.920393
00:55:54 [ROBUST] INFO checkpoint: 9960/9960 (498.1 min)
00:55:54 [ROBUST] INFO Listo en 498.1 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed7_3obj_sinmask2_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/stderr_acuerdo_movil.txt`

Log crudo de 16.7 MB. Arranque 21:57:02, ultima linea 23:00:21.

### Configuracion del entorno

```
21:57:02 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀ En C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\lanzar_planta_acotada.ps1: 159 Carácter: 9਀ +         ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~਀ + CategoryInfo          : NotSpecified: (21:57:02 [ROBUS...best_model.ckpt:String) [], RemoteException਀ + FullyQualifiedErrorId : NativeCommandError਀ ਀
21:57:02 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀
21:57:02 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀
21:57:02 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀
21:57:02 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀
21:57:02 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
21:57:02 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
21:57:02 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
21:57:02 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
21:57:02 [ROBUST] INFO   target_names: GW=318  Surface=117਀
21:57:02 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
21:57:02 [ROBUST] INFO   target_names: GW=318  Surface=117਀
21:57:02 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
21:57:02 [ROBUST] INFO   target_names: GW=318  Surface=117਀
21:57:02 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
21:57:02 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
21:57:02 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
21:57:02 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
21:57:02 [ROBUST] INFO   target_names: GW=318  Surface=117਀
21:57:02 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
21:57:02 [ROBUST] INFO   target_names: GW=318  Surface=117਀
21:57:02 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
21:57:02 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
21:57:02 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
21:57:02 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
21:57:02 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
21:57:02 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
21:57:02 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
21:57:02 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
21:57:02 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
21:57:02 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
21:57:02 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
21:57:02 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
21:57:02 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
21:57:02 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
21:57:02 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
21:57:02 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
21:57:02 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
21:57:02 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
21:57:02 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
21:57:02 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ਀ ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}਀
21:57:02 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', ਀ 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']਀
21:57:02 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos਀
21:57:02 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = ਀ 50 L/s਀
21:57:02 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ਀ ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}਀
21:57:02 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', ਀ 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']਀
21:57:02 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos਀
21:57:02 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = ਀ 50 L/s਀
21:57:02 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
21:57:02 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
21:57:02 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
21:57:02 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
21:57:02 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
21:57:02 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
21:57:02 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
21:57:02 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
21:57:02 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
21:57:02 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
21:57:02 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', ਀ 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces ਀ con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': ਀ '30%', 'Pichidangui/well': '50%'}਀
21:57:02 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', ਀ 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces ਀ con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': ਀ '30%', 'Pichidangui/well': '50%'}਀
```

---

## `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job1`

Log crudo de 6.6 MB. Arranque 11:16:14, ultima linea 14:54:46.

### Configuracion del entorno

```
11:16:14 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (11:16:14 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
11:16:14 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
11:16:14 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
11:16:14 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
11:16:14 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
11:16:14 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
11:16:14 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
11:16:14 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
11:16:14 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
11:16:14 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
11:16:14 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
11:16:14 [ROBUST] INFO   target_names: GW=318  Surface=117
11:16:14 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
11:16:14 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
11:16:14 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
11:16:14 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
11:16:14 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
11:16:14 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
11:16:14 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
11:16:14 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
11:16:14 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
11:16:14 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
11:16:14 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
11:16:14 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
11:16:14 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
11:16:14 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
11:16:14 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
11:16:14 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
11:16:14 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
11:16:14 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
11:16:14 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
11:16:14 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
11:16:15 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
11:16:15 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
11:16:15 [ROBUST] INFO Lag triples cacheadas: 380 entradas
11:16:20 [ROBUST] INFO Estado verificado: las 3 entradas existen.
11:16:25 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
11:16:25 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
11:16:25 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
11:16:25 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_spi48_cero.dat: 100 politicas inyectadas, 8500 evaluaciones previas
11:16:25 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
11:16:25 [ROBUST] INFO NSGAII starting
```

### Cierre

```
14:54:46 [ROBUST] INFO NSGAII running; NFE Complete: 400, Elapsed Time: 0:50:52.353683
14:54:46 [ROBUST] INFO NSGAII finished; Total NFE: 400, Elapsed Time: 0:50:52.353982
14:54:46 [ROBUST] INFO checkpoint: 8800/8760 (218.3 min)
14:54:46 [ROBUST] INFO Listo en 218.3 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed42_3obj_sinmask_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job5`

Log crudo de 6.6 MB. Arranque 11:16:15, ultima linea 14:55:09.

### Configuracion del entorno

```
11:16:15 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (11:16:15 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
11:16:15 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
11:16:15 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
11:16:15 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
11:16:15 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
11:16:15 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
11:16:15 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
11:16:15 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
11:16:15 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
11:16:15 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
11:16:15 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
11:16:15 [ROBUST] INFO   target_names: GW=318  Surface=117
11:16:15 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
11:16:15 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
11:16:15 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
11:16:15 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
11:16:15 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
11:16:15 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
11:16:15 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
11:16:15 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
11:16:15 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
11:16:15 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
11:16:15 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
11:16:15 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
11:16:15 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
11:16:15 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
11:16:15 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
11:16:15 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
11:16:15 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
11:16:15 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
11:16:15 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
11:16:15 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
11:16:15 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
11:16:15 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
11:16:15 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
11:16:15 [ROBUST] INFO Lag triples cacheadas: 380 entradas
11:16:21 [ROBUST] INFO Estado verificado: las 3 entradas existen.
11:16:26 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
11:16:26 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
11:16:26 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
11:16:26 [ROBUST] INFO CONTINUANDO desde red_libre_seed42_3obj_spi48.dat: 100 politicas inyectadas, 8500 evaluaciones previas
11:16:26 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
11:16:26 [ROBUST] INFO NSGAII starting
```

### Cierre

```
14:55:09 [ROBUST] INFO NSGAII running; NFE Complete: 400, Elapsed Time: 0:50:42.390790
14:55:09 [ROBUST] INFO NSGAII finished; Total NFE: 400, Elapsed Time: 0:50:42.391118
14:55:09 [ROBUST] INFO checkpoint: 8800/8760 (218.7 min)
14:55:09 [ROBUST] INFO Listo en 218.7 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed42_3obj_sinmask_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job3`

Log crudo de 6.5 MB. Arranque 11:16:14, ultima linea 14:49:55.

### Configuracion del entorno

```
11:16:14 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (11:16:14 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
11:16:14 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
11:16:14 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
11:16:14 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
11:16:14 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
11:16:14 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
11:16:14 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
11:16:14 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
11:16:14 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
11:16:14 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
11:16:15 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
11:16:15 [ROBUST] INFO   target_names: GW=318  Surface=117
11:16:15 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
11:16:15 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
11:16:15 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
11:16:15 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
11:16:15 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
11:16:15 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
11:16:15 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
11:16:15 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
11:16:15 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
11:16:15 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
11:16:15 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
11:16:15 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
11:16:15 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
11:16:15 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
11:16:15 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
11:16:15 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
11:16:15 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
11:16:15 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
11:16:15 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
11:16:15 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
11:16:15 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
11:16:15 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
11:16:15 [ROBUST] INFO Lag triples cacheadas: 380 entradas
11:16:21 [ROBUST] INFO Estado verificado: las 3 entradas existen.
11:16:25 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
11:16:25 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
11:16:25 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
11:16:25 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_spi48_cero.dat: 100 politicas inyectadas, 8500 evaluaciones previas
11:16:26 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
11:16:26 [ROBUST] INFO NSGAII starting
```

### Cierre

```
14:49:55 [ROBUST] INFO NSGAII running; NFE Complete: 400, Elapsed Time: 0:49:49.913136
14:49:55 [ROBUST] INFO NSGAII finished; Total NFE: 400, Elapsed Time: 0:49:49.913428
14:49:55 [ROBUST] INFO checkpoint: 8800/8760 (213.5 min)
14:49:55 [ROBUST] INFO Listo en 213.5 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_ weap\planta_acotada\red_libre_seed7_3obj_sinmask_nomask.dat
```

---

## `results/experimento_planta_acotada/logs/test_sin_mascara.txt.job7`

Log crudo de 6.5 MB. Arranque 11:16:15, ultima linea 14:51:02.

### Configuracion del entorno

```
11:16:15 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (11:16:15 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
11:16:15 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
11:16:15 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
11:16:15 [ROBUST] INFO AMPLIACION: paso minimo 15 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
11:16:15 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s; con el paso minimo en 15 L/s los escalones son EXACTOS
11:16:15 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
11:16:15 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
11:16:15 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
11:16:15 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
11:16:15 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)
11:16:15 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
11:16:15 [ROBUST] INFO   target_names: GW=318  Surface=117
11:16:15 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas
11:16:15 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
11:16:15 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
11:16:15 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
11:16:15 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
11:16:15 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
11:16:15 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
11:16:15 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
11:16:15 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
11:16:15 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
11:16:15 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
11:16:15 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
11:16:15 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
11:16:15 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
11:16:15 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
11:16:15 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
11:16:15 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
11:16:15 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
11:16:15 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
11:16:15 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
11:16:15 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
11:16:16 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
11:16:16 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
11:16:16 [ROBUST] INFO Lag triples cacheadas: 380 entradas
11:16:21 [ROBUST] INFO Estado verificado: las 3 entradas existen.
11:16:26 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
11:16:26 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
11:16:26 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
11:16:26 [ROBUST] INFO CONTINUANDO desde red_libre_seed7_3obj_spi48.dat: 100 politicas inyectadas, 8500 evaluaciones previas
11:16:27 [ROBUST] INFO Arrancando con 8500 evaluaciones ya hechas
11:16:27 [ROBUST] INFO NSGAII starting
```

### Cierre

```
14:51:02 [ROBUST] INFO NSGAII running; NFE Complete: 400, Elapsed Time: 0:50:15.306175
14:51:02 [ROBUST] INFO NSGAII finished; Total NFE: 400, Elapsed Time: 0:50:15.310900
14:51:02 [ROBUST] INFO checkpoint: 8800/8760 (214.6 min)
14:51:02 [ROBUST] INFO Listo en 214.6 min | frente=100 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed7_3obj_sinmask_ctrl.dat
```

---

## `results/experimento_planta_acotada/logs/envolvente.log`

Log crudo de 4.4 MB. Arranque 11:32:08, ultima linea 12:11:56.

### Configuracion del entorno

```
11:32:08 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀ En C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\envolvente_monotona.ps1: 4 Carácter: 1਀ + ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~਀ + CategoryInfo          : NotSpecified: (11:32:08 [ROBUS...best_model.ckpt:String) [], RemoteException਀ + FullyQualifiedErrorId : NativeCommandError਀ ਀
11:32:08 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
11:32:08 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
11:32:08 [ROBUST] INFO   target_names: GW=318  Surface=117਀
11:32:08 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
11:32:08 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
11:32:08 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
11:32:08 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
11:32:08 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
11:32:08 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
11:32:08 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ਀ ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}਀
11:32:08 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', ਀ 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']਀
11:32:08 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos਀
11:32:08 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = ਀ 50 L/s਀
11:32:08 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', ਀ 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces ਀ con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': ਀ '30%', 'Pichidangui/well': '50%'}਀
11:32:08 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)਀
11:32:08 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata਀
11:32:08 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos਀
11:32:08 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': ਀ 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': ਀ 6, 'DemAGRO_SHAC_Q09': 36}਀
11:32:08 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto਀
11:32:08 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ਀ ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', ਀ 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', ਀ 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', ਀ 'Camiones']}਀
11:32:08 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo ਀ del MLP (8 localidades)਀
11:32:08 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa਀
11:32:08 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros਀
11:32:08 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020਀
11:32:08 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)਀
11:32:08 [ROBUST] INFO Lag triples cacheadas: 380 entradas਀
11:32:31 [ROBUST] INFO J3 ù Valor agrÝcola NPV (r=10%): 53.36 MUSD   (EAC = 5.58 MUSD/a±o)਀
11:32:31 [ROBUST] INFO     Fallback depth APR_Q09_Fict_LosMaquis (sin pozos directos) \u2192 promedio SHAC Q09 (47 ਀ pozos)਀
11:32:31 [ROBUST] INFO J4 ù Costo anualizado (descuento r=10%, base year=2027, N=33 a±os):਀
11:32:31 [ROBUST] INFO ਀
11:32:31 [ROBUST] INFO     OPEX desglose por fuente (NPV, millones de USD a 980 CLP/USD):਀
11:32:31 [ROBUST] INFO     Fuente            NPV MUSD        % OPEX     n_links਀
11:32:31 [ROBUST] INFO     ------------------------------------------------------------਀
11:32:31 [ROBUST] INFO     Camiones                 45.39      85.2%     8਀
11:32:31 [ROBUST] INFO     Desal                     7.80      14.6%     8਀
11:32:31 [ROBUST] INFO     PozosRegulares            0.11       0.2%     8਀
11:32:31 [ROBUST] INFO     Aduccion                  0.00       0.0%     0਀
11:32:31 [ROBUST] INFO     PozoCostero               0.00       0.0%     2਀
11:32:31 [ROBUST] INFO     Acuerdo                   0.00       0.0%     8਀
11:32:31 [ROBUST] INFO     ------------------------------------------------------------਀
11:32:31 [ROBUST] INFO     NPV OPEX                 53.30 MUSD਀
11:32:31 [ROBUST] INFO ਀
11:32:31 [ROBUST] INFO     CAPEX events (cada acci¾n activada):਀
11:32:31 [ROBUST] INFO       act_desalacion_completa  \u2192  activa en 2027, CAPEX pagado en 2027 (raw=7.6 MUSD, ਀ NPV=7.6 MUSD)਀
11:32:31 [ROBUST] INFO     NPV CAPEX                 7.56 MUSD਀
11:32:31 [ROBUST] INFO ਀
11:32:31 [ROBUST] INFO     NPV TOTAL                60.86 MUSD਀
11:32:31 [ROBUST] INFO     EAC                       6.36 MUSD/a±o਀
11:32:31 [ROBUST] INFO J7 ù Trabajo agricola: 5730 jornadas/ano (promedio del horizonte)਀
11:32:31 [ROBUST] INFO J3 ù Valor agrÝcola NPV (r=10%): 56.24 MUSD   (EAC = 5.88 MUSD/a±o)਀
11:32:31 [ROBUST] INFO     Fallback depth APR_Q09_Fict_LosMaquis (sin pozos directos) \u2192 promedio SHAC Q09 (47 ਀ pozos)਀
11:32:31 [ROBUST] INFO J4 ù Costo anualizado (descuento r=10%, base year=2027, N=33 a±os):਀
11:32:31 [ROBUST] INFO ਀
11:32:31 [ROBUST] INFO     OPEX desglose por fuente (NPV, millones de USD a 980 CLP/USD):਀
11:32:31 [ROBUST] INFO     Fuente            NPV MUSD        % OPEX     n_links਀
11:32:31 [ROBUST] INFO     ------------------------------------------------------------਀
11:32:31 [ROBUST] INFO     Camiones                 40.42      83.6%     8਀
11:32:31 [ROBUST] INFO     Desal                     7.80      16.1%     8਀
11:32:31 [ROBUST] INFO     PozosRegulares            0.12       0.2%     8਀
```

---

## `results/experimento_planta_acotada/logs/reparar.log`

Log crudo de 4.4 MB. Arranque 23:59:14, ultima linea 00:49:44.

### Configuracion del entorno

```
23:59:14 [ROBUST] INFO Loading checkpoint: ਀ C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt਀ En C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\reparar_monotona.ps1: 5 Carácter: 1਀ + ~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~਀ + CategoryInfo          : NotSpecified: (23:59:14 [ROBUS...best_model.ckpt:String) [], RemoteException਀ + FullyQualifiedErrorId : NativeCommandError਀ ਀
23:59:15 [ROBUST] INFO ═ndices GW/Surface tomados del template (n_gw=318, n_surface=117)਀
23:59:15 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu਀
23:59:15 [ROBUST] INFO   target_names: GW=318  Surface=117਀
23:59:15 [ROBUST] INFO Escaladores de X alineados al modelo: 531 \u2192 523 columnas਀
23:59:15 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)਀
23:59:15 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el ਀ estado de la politica: serian una entrada muerta.਀
23:59:15 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de ਀ precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020਀
23:59:15 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, ਀ APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, ਀ APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro਀
23:59:15 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)਀
23:59:15 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ਀ ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}਀
23:59:15 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', ਀ 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']਀
23:59:15 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos਀
23:59:15 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = ਀ 50 L/s਀
23:59:15 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', ਀ 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces ਀ con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': ਀ '30%', 'Pichidangui/well': '50%'}਀
23:59:15 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)਀
23:59:15 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata਀
23:59:15 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos਀
23:59:15 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': ਀ 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': ਀ 6, 'DemAGRO_SHAC_Q09': 36}਀
23:59:15 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto਀
23:59:15 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ਀ ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', ਀ 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', ਀ 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', ਀ 'Camiones']}਀
23:59:15 [ROBUST] INFO CIERRE DETERMINISTA activo ù J4 usa el reparto derivado de la demanda y del estado subterraneo ਀ del MLP (8 localidades)਀
23:59:15 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa਀
23:59:15 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros਀
23:59:15 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020਀
23:59:15 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)਀
23:59:15 [ROBUST] INFO Lag triples cacheadas: 380 entradas਀
00:00:10 [ROBUST] INFO J3 ù Valor agrÝcola NPV (r=10%): 53.36 MUSD   (EAC = 5.58 MUSD/a±o)਀
00:00:10 [ROBUST] INFO     Fallback depth APR_Q09_Fict_LosMaquis (sin pozos directos) \u2192 promedio SHAC Q09 (47 ਀ pozos)਀
00:00:10 [ROBUST] INFO J4 ù Costo anualizado (descuento r=10%, base year=2027, N=33 a±os):਀
00:00:10 [ROBUST] INFO ਀
00:00:10 [ROBUST] INFO     OPEX desglose por fuente (NPV, millones de USD a 980 CLP/USD):਀
00:00:10 [ROBUST] INFO     Fuente            NPV MUSD        % OPEX     n_links਀
00:00:10 [ROBUST] INFO     ------------------------------------------------------------਀
00:00:10 [ROBUST] INFO     Camiones                 45.39      85.2%     8਀
00:00:10 [ROBUST] INFO     Desal                     7.80      14.6%     8਀
00:00:10 [ROBUST] INFO     PozosRegulares            0.11       0.2%     8਀
00:00:10 [ROBUST] INFO     Aduccion                  0.00       0.0%     0਀
00:00:10 [ROBUST] INFO     PozoCostero               0.00       0.0%     2਀
00:00:10 [ROBUST] INFO     Acuerdo                   0.00       0.0%     8਀
00:00:10 [ROBUST] INFO     ------------------------------------------------------------਀
00:00:10 [ROBUST] INFO     NPV OPEX                 53.30 MUSD਀
00:00:10 [ROBUST] INFO ਀
00:00:10 [ROBUST] INFO     CAPEX events (cada acci¾n activada):਀
00:00:10 [ROBUST] INFO       act_desalacion_completa  \u2192  activa en 2027, CAPEX pagado en 2027 (raw=7.6 MUSD, ਀ NPV=7.6 MUSD)਀
00:00:10 [ROBUST] INFO     NPV CAPEX                 7.56 MUSD਀
00:00:10 [ROBUST] INFO ਀
00:00:10 [ROBUST] INFO     NPV TOTAL                60.86 MUSD਀
00:00:10 [ROBUST] INFO     EAC                       6.36 MUSD/a±o਀
00:00:10 [ROBUST] INFO J7 ù Trabajo agricola: 5730 jornadas/ano (promedio del horizonte)਀
00:00:10 [ROBUST] INFO J3 ù Valor agrÝcola NPV (r=10%): 56.24 MUSD   (EAC = 5.88 MUSD/a±o)਀
00:00:10 [ROBUST] INFO     Fallback depth APR_Q09_Fict_LosMaquis (sin pozos directos) \u2192 promedio SHAC Q09 (47 ਀ pozos)਀
00:00:10 [ROBUST] INFO J4 ù Costo anualizado (descuento r=10%, base year=2027, N=33 a±os):਀
00:00:10 [ROBUST] INFO ਀
00:00:10 [ROBUST] INFO     OPEX desglose por fuente (NPV, millones de USD a 980 CLP/USD):਀
00:00:10 [ROBUST] INFO     Fuente            NPV MUSD        % OPEX     n_links਀
00:00:10 [ROBUST] INFO     ------------------------------------------------------------਀
00:00:10 [ROBUST] INFO     Camiones                 40.42      83.6%     8਀
00:00:10 [ROBUST] INFO     Desal                     7.80      16.1%     8਀
00:00:10 [ROBUST] INFO     PozosRegulares            0.12       0.2%     8਀
```

---

## `results/experimento_planta_acotada/logs/red_v2_3.txt`

Log crudo de 0.6 MB. Arranque 13:21:52, ultima linea 13:35:41.

### Configuracion del entorno

```
13:21:52 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:21:52 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:21:52 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:21:52 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:21:52 [ROBUST] INFO AMPLIACION: paso minimo 5 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:21:52 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s
13:21:52 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:21:52 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:21:52 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:21:52 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:21:53 [ROBUST] INFO ├ìndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:21:53 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:21:53 [ROBUST] INFO   target_names: GW=318  Surface=117
13:21:53 [ROBUST] INFO Escaladores de X alineados al modelo: 531 ÔåÆ 523 columnas
13:21:53 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:21:53 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:21:53 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:21:53 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:21:53 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:21:53 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:21:53 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:21:53 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:21:53 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:21:53 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:21:53 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:21:53 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:21:53 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:21:53 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:21:53 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:21:53 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:21:53 [ROBUST] INFO CIERRE DETERMINISTA activo ÔÇö J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:21:53 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:21:53 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:21:53 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
13:21:54 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:21:54 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:21:54 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:21:57 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:22:00 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:22:00 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:22:00 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:22:00 [ROBUST] INFO eps-NSGA-II  epsilons = 1e+04, 4.75e+08, 50
13:22:00 [ROBUST] INFO EpsNSGAII starting
```

### Cierre

```
13:35:41 [ROBUST] INFO EpsNSGAII running; NFE Complete: 24, Elapsed Time: 0:13:40.861757
13:35:41 [ROBUST] INFO EpsNSGAII finished; Total NFE: 24, Elapsed Time: 0:13:40.861876
13:35:41 [ROBUST] INFO checkpoint: 24/24 (13.7 min)
13:35:41 [ROBUST] INFO Listo en 13.7 min | frente=4 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed7_smoke.dat
```

---

## `results/experimento_planta_acotada/logs/red_v2_1.txt`

Log crudo de 0.6 MB. Arranque 13:21:52, ultima linea 13:35:47.

### Configuracion del entorno

```
13:21:52 [ROBUST] INFO CAPACIDAD CONTINUA: act_desalacion_completa dimensiona de 0 a 0.07 m3/s (min 0.005) | forma afin, CAPEX = 6.35e9 fijos + 105.8e9 por m3/s | 2000 y 1500 USD/(m3/dia) en 0.10 y 0.30 m3/s | el estado built_desalacion_completa trae la capacidad instalada escalada a [0,1] + CategoryInfo          : NotSpecified: (13:21:52 [ROBUS...scalada a [0,1]:String) [], RemoteException + FullyQualifiedErrorId : NativeCommandError
13:21:52 [ROBUST] INFO TOPE INICIAL: el primer compromiso se recorta a 25 L/s; de ahi puede crecer hasta 70 L/s
13:21:52 [ROBUST] INFO ESPERA ENTRE CAMPANIAS: 5.0 anios = 10 decisiones desde el compromiso anterior; las peticiones mas tempranas se ignoran
13:21:52 [ROBUST] INFO AMPLIACION: paso minimo 5 L/s | cada campania posterior a la primera paga 31% de los 6.35e9 fijos = 2.00e9 CLP (2.04 MUSD) | se escribe la capacidad DISPONIBLE, el despacho lo decide el cierre por orden de merito
13:21:52 [ROBUST] INFO PASO MAXIMO: cada campania agrega a lo sumo 15 L/s
13:21:52 [ROBUST] INFO PLANTA INICIAL: 10 L/s operando desde 2027 sin haber sido decidida, con su CAPEX cobrado en t=0 | primer incremento libre en 2029, en servicio en 2032
13:21:52 [ROBUST] INFO TOPE DEL ACUERDO: sin tope, la red decide en todo el rango de SPI12
13:21:52 [ROBUST] INFO DESFASE DE CONSTRUCCION: lead 3 anios = 6 decisiones de 26 semanas | lo comprometido en k entrega agua en k+6 y se PAGA en k | el estado trae la capacidad COMPROMETIDA, para que la red no pida de nuevo una planta ya en obra
13:21:52 [ROBUST] INFO Loading checkpoint: C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\data_weap\best_model.ckpt
13:21:53 [ROBUST] INFO ├ìndices GW/Surface tomados del template (n_gw=318, n_surface=117)
13:21:53 [ROBUST] INFO Loaded MLP: n_x=523  n_gw=318  n_surface=117  device=cpu
13:21:53 [ROBUST] INFO   target_names: GW=318  Surface=117
13:21:53 [ROBUST] INFO Escaladores de X alineados al modelo: 531 ÔåÆ 523 columnas
13:21:53 [ROBUST] INFO SGI con ventana propia: 208 semanas, 2 pozos (sgi_1, sgi_3)
13:21:53 [ROBUST] WARNING SGI sin registro observado y por tanto INACTIVOS (quedan en 0): sgi_2. No los pongas en el estado de la politica: serian una entrada muerta.
13:21:53 [ROBUST] INFO Estado observable: 3/3 pozos de monitoreo (2 con referencia historica), 6 subcuencas de precipitacion, SPI gamma 1989-2019, SGI registro 1989-2020
13:21:53 [ROBUST] INFO Estado de politica: 8 pueblos con unmet+demanda (APR_Q01_Dem_JuntaTilama, APR_Q05_Dem_LosCondores, APR_Q06_Dem_ElManzanoLoClaudio, APR_Q06_Dem_Guanguali, APR_Q09_Dem_ElEsfuerzo, APR_Q09_Dem_LosMaquis, APR_Q09_Dem_Quilimari, APU_Q09_Dem_Pichidangui), 8 pozos costeros, 34 links de suministro
13:21:53 [ROBUST] INFO Correccion de balance: ON  (k=1.7083, 34 links, 8 unmet)
13:21:53 [ROBUST] INFO Tope compartido del acuerdo: 4 SHAC -> {'Q01': ['JuntaTilama'], 'Q05': ['LosCondores'], 'Q06': ['ElManzanoLoClaudio', 'Guanguali'], 'Q09': ['ElEsfuerzo', 'LosMaquis', 'Pichidangui', 'Quilimari']}
13:21:53 [ROBUST] INFO Tope compartido por obra: PozoCostero, Camiones -> ['ElEsfuerzo', 'ElManzanoLoClaudio', 'Guanguali', 'JuntaTilama', 'LosCondores', 'LosMaquis', 'Pichidangui', 'Quilimari']
13:21:53 [ROBUST] INFO Tope de flota de camiones: 50 L/s compartidos
13:21:53 [ROBUST] INFO Topes de cuenca desde X: Desal = q_costera + q_completa, PozoCostero = q_nuevo_pozo, Camiones = 50 L/s
13:21:53 [ROBUST] INFO Perdidas: nodo {'ElEsfuerzo': '30%', 'ElManzanoLoClaudio': '30%', 'Guanguali': '30%', 'JuntaTilama': '30%', 'LosCondores': '30%', 'LosMaquis': '30%', 'Pichidangui': '50%', 'Quilimari': '30%'} | enlaces con perdida {'ElManzanoLoClaudio/well': '30%', 'Guanguali/Aduccion': '30%', 'Guanguali/well': '30%', 'LosMaquis/well': '30%', 'Pichidangui/well': '50%'}
13:21:53 [ROBUST] INFO Guanguali: Aduccion cerrado de hecho (tope 1.00e-04 m3/s)
13:21:53 [ROBUST] INFO Pichidangui: empate en preferencia 1 entre PozoPropio, Acuerdo -> prorrata
13:21:53 [ROBUST] INFO Orden de despacho leido de WEAP: 8 pueblos
13:21:53 [ROBUST] INFO Pozos agricolas por SHAC: {'DemAGRO_SHAC_Q01': 51, 'DemAGRO_SHAC_Q02': 8, 'DemAGRO_SHAC_Q03': 4, 'DemAGRO_SHAC_Q04': 9, 'DemAGRO_SHAC_Q05': 25, 'DemAGRO_SHAC_Q06': 62, 'DemAGRO_SHAC_Q07': 16, 'DemAGRO_SHAC_Q08': 6, 'DemAGRO_SHAC_Q09': 36}
13:21:53 [ROBUST] INFO Cierre determinista: 8 nodos con pozos, pozo del DOH resuelto
13:21:53 [ROBUST] INFO Orden interno por localidad: {'JuntaTilama': ['Acuerdo', 'Desal', 'Camiones'], 'LosCondores': ['Acuerdo', 'Desal', 'Camiones'], 'ElManzanoLoClaudio': ['Acuerdo', 'Desal', 'Camiones'], 'Guanguali': ['Acuerdo', 'Desal', 'Camiones'], 'ElEsfuerzo': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'LosMaquis': ['Acuerdo', 'Desal', 'Camiones'], 'Quilimari': ['PozoCostero', 'Acuerdo', 'Desal', 'Camiones'], 'Pichidangui': ['Acuerdo', 'Desal', 'Camiones']}
13:21:53 [ROBUST] INFO CIERRE DETERMINISTA activo ÔÇö J4 usa el reparto derivado de la demanda y del estado subterraneo del MLP (8 localidades)
13:21:53 [ROBUST] INFO Estado restringido (3): spi_12, spi_48, built_desalacion_completa
13:21:53 [ROBUST] INFO Levers (2): act_acuerdo, act_desalacion_completa  | 26 parametros
13:21:53 [ROBUST] INFO ESTADO SEPARADO: act_acuerdo <- spi_12 | act_desalacion_completa <- spi_48, built_desalacion_completa | 16 de 26 parametros activos (el resto queda inerte por la mascara)
13:21:53 [ROBUST] INFO Referencia FIJA: gamma del registro 1989-2020
13:21:53 [ROBUST] INFO Indices propios del pipe: spi_12 (52 sem), spi_48 (208 sem)
13:21:53 [ROBUST] INFO Lag triples cacheadas: 380 entradas
13:21:57 [ROBUST] INFO Estado verificado: las 3 entradas existen.
13:22:00 [ROBUST] INFO SPI propio contra el del estado: discrepancia maxima 0.00e+00
13:22:00 [ROBUST] INFO 12 escenarios | cadencia 26 semanas | 66 decisiones por rollout
13:22:00 [ROBUST] INFO Robustez: media + 1.00 * semidesv  | 12 escenarios: clim0_pop0.5%_area-15%, clim45_pop0.5%_area-15%, clim63_pop0.5%_area-15%, clim9_pop0.5%_area-15%, clim27_pop0.5%_area-15%, clim18_pop0.5%_area-15%, clim36_pop0.5%_area-15%, clim54_pop0.5%_area-15%, clim526_pop0.5%_area-15%, clim693_pop0.5%_area-15%, clim779_pop0.5%_area-15%, clim882_pop0.5%_area-15%
13:22:00 [ROBUST] INFO eps-NSGA-II  epsilons = 1e+04, 4.75e+08, 50
13:22:00 [ROBUST] INFO EpsNSGAII starting
```

### Cierre

```
13:35:47 [ROBUST] INFO EpsNSGAII running; NFE Complete: 24, Elapsed Time: 0:13:46.840396
13:35:47 [ROBUST] INFO EpsNSGAII finished; Total NFE: 24, Elapsed Time: 0:13:46.840477
13:35:47 [ROBUST] INFO checkpoint: 24/24 (13.8 min)
13:35:47 [ROBUST] INFO Listo en 13.8 min | frente=10 -> C:\Users\David\Documents\GitHub_DPL\Bayesian-Belief-DPS\runs_weap\planta_acotada\red_libre_seed42_smoke.dat
```

