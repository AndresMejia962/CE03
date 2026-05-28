# Análisis completo del experimento CE03 (Multiplicación de matrices con MPI)

## 1) Objetivo del experimento

Evaluar el comportamiento de una implementación distribuida de multiplicación de matrices densas (`C=A*B`) usando MPI frente a una versión serial, midiendo:

- Tiempo total de ejecución.
- Descomposición por fases de comunicación y cómputo (`Bcast`, `Scatterv`, cómputo local, `Gatherv`).
- Speedup y eficiencia con `p=4` procesos.
- Punto de cruce donde MPI empieza a superar a serial.

## 2) Qué se ejecutó exactamente

De acuerdo con `run_experiments.sh`:

- Tamaños de matriz evaluados: `N = 400, 600, 800, 1600, 3000, 3200`.
- Repeticiones por tamaño: `10` trials.
- Comparación por trial:
  - `./bin/mm_serial -n N -t trial -o resultados_experimento.txt`
  - `mpirun -np 4 --hostfile hostfile.docker --allow-run-as-root ./bin/mm_mpi -n N -t trial -o resultados_experimento.txt`

El archivo analizado fue `resultados_experimento.txt` (120 filas: 60 serial + 60 MPI).

## 3) Metodología e implementación

### Implementación serial (`src/mm_serial.c`)

- Multiplicación con orden de bucles `i-k-j` (mejor localidad que `i-j-k` para `B`).
- Tiempo medido como una sola fase (`t_comp` = `t_total`).

### Implementación MPI (`src/mm_mpi.c`)

Esquema **row-block 1D**:

1. Rank 0 genera `A`, `B`.
2. `MPI_Bcast` distribuye `B` completa.
3. `MPI_Scatterv` reparte filas de `A` (con soporte para `N % p != 0`).
4. Cada proceso computa su bloque local con tiling (`BLOCK=64`).
5. `MPI_Gatherv` recolecta `C`.

Decisión importante: se reporta cada fase usando el **máximo entre ranks** (`MPI_Reduce` con `MPI_MAX`).  
Esto es correcto para rendimiento paralelo porque el tiempo observable lo determina el proceso más lento en cada etapa.

## 4) Resultados agregados (10 trials por tamaño)

## 4.1 Promedios por tamaño

- `N=400`: serial `0.009285 s`, MPI `0.013884 s`, speedup `0.79x`, eficiencia `0.20`.
- `N=600`: serial `0.036180 s`, MPI `0.029573 s`, speedup `1.23x`, eficiencia `0.31`.
- `N=800`: serial `0.070498 s`, MPI `0.052871 s`, speedup `1.37x`, eficiencia `0.34`.
- `N=1600`: serial `1.974911 s`, MPI `0.314339 s`, speedup `6.31x`, eficiencia `1.58`.
- `N=3000`: serial `11.168459 s`, MPI `7.542124 s`, speedup `4.83x`, eficiencia `1.21`.
- `N=3200`: serial `13.723966 s`, MPI `1.893044 s`, speedup `7.25x`, eficiencia `1.81`.

Interpretación:

- El **punto de cruce** está entre `N=400` y `N=600`.
- Para `N` pequeño, domina sobrecarga de comunicación.
- Para `N` grande, MPI acelera de forma marcada.

## 4.2 Desglose promedio de tiempo MPI por fase

Participación porcentual (aprox.) sobre `t_total` MPI:

- `N=400`: Bcast `46.3%`, Scatter `10.3%`, Cómputo `28.8%`, Gather `14.6%`.
- `N=600`: Bcast `39.4%`, Scatter `7.7%`, Cómputo `42.4%`, Gather `10.5%`.
- `N=800`: Bcast `29.5%`, Scatter `6.5%`, Cómputo `54.6%`, Gather `9.3%`.
- `N=1600`: Bcast `16.5%`, Scatter `4.9%`, Cómputo `69.7%`, Gather `8.8%`.
- `N=3000`: Bcast `12.4%`, Scatter `4.5%`, Cómputo `61.4%`, Gather `21.6%`.
- `N=3200`: Bcast `10.3%`, Scatter `2.9%`, Cómputo `83.7%`, Gather `3.1%`.

Interpretación:

- Al crecer `N`, el cómputo domina (esperable por complejidad `O(N^3)`).
- En tamaños chicos, `Bcast` pesa mucho y penaliza speedup.
- En `N=3000` aparece un costo anormalmente alto de `Gather` por variabilidad de trials.

## 5) Calidad de medición y outliers

Se detectaron outliers por IQR en MPI para:

- `N=400` (`0.035 s`), `N=600` (`0.048 s`), `N=800` (`0.075 s`),
- `N=3000` (`52.693 s`, outlier crítico),
- `N=3200` (`1.828 s`, marginal).

El caso más severo es `N=3000, trial=1`, donde:

- `t_bcast=24.587 s`,
- `t_scatter=10.957 s`,
- `t_comp=14.369 s`,
- `t_gather=2.781 s`,
- `t_total=52.693 s`.

Esto sugiere una perturbación del entorno (arranque en frío, congestión de red, contención de recursos o sincronización inicial), no un comportamiento estable del algoritmo.

Si se excluye ese outlier, para `N=3000`:

- `t_mpi` promedio baja a `2.525 s`,
- speedup promedio sube a `5.34x`.

## 6) Discusión técnica

- **Escalado observado:** MPI supera claramente a serial cuando la carga computacional amortiza la comunicación.
- **Eficiencia > 1 en varios tamaños:** no es físicamente imposible en comparación serial vs paralela cuando la versión paralela cambia mejor el patrón de memoria (tiling/cache) y la referencia serial no está igualmente bloqueada; también puede influir ruido temporal en mediciones cortas.
- **Cuello de botella principal en tamaños pequeños:** `MPI_Bcast` de `B` completa (`N^2` elementos).
- **Balanceo de carga:** correcto incluso con `N` no divisible por `p` gracias a `Scatterv/Gatherv` con `sendcounts/displs`.

## 7) Conclusiones

1. El experimento valida que el enfoque MPI row-block 1D es efectivo a partir de tamaños medianos/grandes (cruce alrededor de `N~600`).
2. Para `N` pequeños, la sobrecarga de comunicación domina y limita el beneficio paralelo.
3. En `N >= 1600`, el rendimiento mejora de forma marcada y consistente, con speedups altos.
4. Existe variabilidad no despreciable en algunos trials, en especial un outlier crítico (`N=3000`), por lo que es recomendable reportar también métricas robustas (mediana/IQR), no solo promedio.

## 8) Recomendaciones de mejora

- Repetir pruebas descartando warm-up inicial explícitamente (ejecutar 1 trial de calentamiento no registrado).
- Añadir afinidad/pinning de procesos (`--bind-to core`, `--map-by socket`) para reducir jitter.
- Registrar métricas del sistema durante las corridas (uso CPU, red, memoria) para correlacionar outliers.
- Probar una versión serial bloqueada (tiling) para comparación más justa de eficiencia.
- Evaluar algoritmo 2D (SUMMA/Cannon) si se quiere escalar a más procesos, reduciendo presión de broadcast global.

## 9) Cómo reproducir

- Compilar: `make all`
- Ejecutar experimento principal: `bash run_experiments.sh`
- Generar gráficas adicionales (otros barridos): `python3 scripts/plot_results.py`

---

Fuente principal de datos: `resultados_experimento.txt`  
Código analizado: `src/mm_serial.c`, `src/mm_mpi.c`, `src/common.h`, `run_experiments.sh`.
