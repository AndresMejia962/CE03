# Análisis actualizado del experimento CE03

## Contexto de esta actualización

Este informe reemplaza el análisis previo con base en lo nuevo observado en el folder:

- `resultados_experimento.txt` fue actualizado con una nueva corrida completa.
- Se agregó `metricas_sistema.log` con muestreo del sistema durante la ejecución.
- Se detectó además `analizar_graficar.py`, que genera gráficas de tiempos y speedup para esta misma data.

El objetivo de este documento es reflejar el estado actual del experimento, no el histórico anterior.

## 1) Diseño experimental ejecutado

Según `run_experiments.sh`, se ejecutó:

- Tamaños de matriz: `N = 400, 600, 800, 1600, 3000, 3200`
- Trials por tamaño: `10`
- Comparación en cada trial:
  - Serial: `mm_serial` (1 proceso)
  - Distribuido: `mm_mpi` con `-np 4`
- Salida consolidada: `resultados_experimento.txt`

Cantidad total de registros:

- `120` filas (`60` serial + `60` MPI)

## 2) Resultados agregados actuales (promedios y medianas)

### 2.1 Tiempos y speedup por tamaño

- `N=400`: serial `0.013990 s`, MPI `0.015845 s`, speedup medio `1.10x` (mediana `1.06x`)
- `N=600`: serial `0.048084 s`, MPI `0.028952 s`, speedup medio `1.72x` (mediana `1.67x`)
- `N=800`: serial `0.104802 s`, MPI `0.056559 s`, speedup medio `1.92x` (mediana `1.88x`)
- `N=1600`: serial `0.839612 s`, MPI `0.303255 s`, speedup medio `2.79x` (mediana `2.85x`)
- `N=3000`: serial `5.710328 s`, MPI `3.479503 s`, speedup medio `2.44x` (mediana `3.06x`)
- `N=3200`: serial `6.650635 s`, MPI `2.037041 s`, speedup medio `3.30x` (mediana `3.33x`)

Lectura principal:

- El punto de cruce se mantiene en tamaños pequeños-medios (cerca de `N=400..600`).
- Desde `N>=600`, MPI es consistentemente más rápido.
- El mejor beneficio de esta corrida se observa en `N=3200` (alrededor de `3.3x`).

### 2.2 Eficiencia paralela con 4 procesos

Eficiencia media (`speedup/4`):

- `N=400`: `0.276`
- `N=600`: `0.430`
- `N=800`: `0.480`
- `N=1600`: `0.698`
- `N=3000`: `0.611`
- `N=3200`: `0.825`

Interpretación:

- La eficiencia crece con el tamaño del problema porque el cómputo amortiza mejor el costo de comunicación.
- La caída en `N=3000` frente a `N=3200` sugiere variabilidad de red/sincronización en ese tamaño.

## 3) Descomposición temporal MPI por fases

Porcentaje promedio de cada fase sobre `t_total` MPI:

- `N=400`: Bcast `52.8%`, Scatter `9.5%`, Cómputo `25.6%`, Gather `12.0%`
- `N=600`: Bcast `37.5%`, Scatter `8.6%`, Cómputo `42.6%`, Gather `11.3%`
- `N=800`: Bcast `31.5%`, Scatter `6.9%`, Cómputo `52.1%`, Gather `9.5%`
- `N=1600`: Bcast `17.3%`, Scatter `4.3%`, Cómputo `70.3%`, Gather `8.2%`
- `N=3000`: Bcast `8.9%`, Scatter `8.1%`, Cómputo `61.3%`, Gather `21.8%`
- `N=3200`: Bcast `9.5%`, Scatter `3.5%`, Cómputo `82.9%`, Gather `4.1%`

Por qué importa:

- Confirma el comportamiento esperado: al subir `N`, la fase de cómputo domina.
- El caso `N=3000` muestra Gather inusualmente alto, indicador de desbalance temporal o jitter de comunicación.

## 4) Variabilidad y outliers de esta corrida

Outliers detectados en `t_mpi` usando IQR:

- `N=400`: `0.016 s` y `0.051 s`
- `N=800`: `0.092 s`
- `N=1600`: `0.372 s`
- `N=3200`: `2.719 s`
- `N=600` y `N=3000`: sin outliers por este criterio

Métrica robusta (sin outliers MPI) para comparar:

- `N=400`: speedup sube de `1.10x` a `1.22x`
- `N=800`: sube de `1.92x` a `2.01x`
- `N=1600`: sube de `2.79x` a `2.85x`
- `N=3200`: sube de `3.30x` a `3.39x`

Conclusión:

- La tendencia de mejora de MPI se sostiene aun limpiando valores anómalos.
- Conviene reportar media + mediana + IQR, no solo media.

## 5) Lo nuevo: análisis de `metricas_sistema.log`

Se analizaron ~170 muestras de `top` durante la corrida.

Resumen:

- CPU usada total del sistema: min `13.1%`, media `30.8%`, max `73.6%`
- Load average (1 min): min `0.99`, media `3.92`, max `6.38`
- Memoria usada: min `3052 MiB`, media `3330 MiB`, max `3818 MiB`
- Swap usada: min `5.5 MiB`, media `8.6 MiB`, max `10.1 MiB`

Procesos del experimento:

- `mm_serial`: CPU media `81.9%`, picos `100%`
- `mm_mpi`: CPU media `70.6%`, picos `108%` (consistente con actividad concurrente en hilos/procesos remotos reflejados por muestreo)

Interpretación:

- No hay presión severa de memoria ni swap; el cuello no parece ser RAM.
- La variabilidad observada en algunos tamaños es más compatible con sincronización/comunicación que con saturación de memoria local.

## 6) Comparación cualitativa frente al análisis anterior

Respecto al análisis previo del repo:

- Ahora los tiempos seriales de tamaños grandes son menores que antes (entorno más favorable o distinta condición de corrida).
- MPI sigue ganando para matrices medianas/grandes, pero el speedup global quedó más moderado y estable (en torno a `~1.7x` a `~3.3x`).
- La nueva telemetría del sistema permite sostener mejor el diagnóstico de jitter de comunicación en puntos específicos.

## 7) Conclusiones actualizadas

1. El experimento actualizado confirma ventaja de MPI desde `N>=600`.
2. Para tamaños pequeños, la comunicación (sobre todo `Bcast`) limita la ganancia.
3. En tamaños grandes, domina cómputo y la eficiencia mejora de forma clara.
4. Persisten fluctuaciones puntuales por sincronización/comunicación; por eso deben reportarse métricas robustas.
5. `metricas_sistema.log` sugiere que la memoria no fue el factor limitante principal durante esta corrida.

## 8) Recomendaciones concretas para la siguiente iteración

- Agregar 1 trial de warm-up no registrado antes de medir.
- Fijar afinidad de procesos (`--bind-to core --map-by socket`) para reducir jitter.
- Repetir con 15-20 trials en `N=3000` y `N=3200` para acotar incertidumbre.
- Incluir en el reporte final media, mediana, IQR y gráficos de caja por tamaño.
- Mantener captura de métricas del sistema en paralelo, porque ya aporta evidencia de diagnóstico.

---

Fuentes utilizadas: `resultados_experimento.txt`, `metricas_sistema.log`, `run_experiments.sh`, `src/mm_serial.c`, `src/mm_mpi.c`, `analizar_graficar.py`.
