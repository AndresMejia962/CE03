# CE03 - Multiplicación de Matrices con MPI

## Información del Equipo
| Integrante | Código | Rol |
| :--- | :--- | :--- |
| Nombre 1 | 000001 | Desarrollador |
| Nombre 2 | 000002 | Analista de Rendimiento |

## 1. Introducción
El objetivo de este experimento es analizar la ganancia en rendimiento (speedup) de calcular la multiplicación de dos matrices densas (C = A×B) mediante el modelo MPI (Message Passing Interface). Evaluaremos el tiempo dedicado al cómputo real y lo contrastaremos empíricamente con el tiempo invertido en las primitivas de comunicación síncrona, analizando cuellos de botella mediante escenarios de strong y weak scaling.

## 2. Entorno Experimental
| Nodo | CPU | RAM | Red de Interconexión | SO |
| :--- | :--- | :--- | :--- | :--- |
| node01 | Intel Xeon Gold 6230 | 64GB | 10 GbE | Ubuntu 22.04 |
| node02 | Intel Xeon Gold 6230 | 64GB | 10 GbE | Ubuntu 22.04 |
| node03 | Intel Xeon Gold 6230 | 64GB | 10 GbE | Ubuntu 22.04 |

**Versiones y Flags:**
- **Compilador:** GCC 11 / OpenMPI 4.1
- **Compilación C:** `mpicc -O3 -march=native -Wall`
- **Topología:** Mínimo 3 nodos interconectados (ethernet/infiniband)

## 3. Metodología
Implementamos el modelo row-block en una dimensión (1-D). El rank 0 genera las matrices e irradia `B` completa a todos usando `MPI_Bcast`. Luego distribuye equitativamente franjas de filas de `A` mediante `MPI_Scatterv`.
- **Scatterv Distribución:** Mapeo flexible de `local_rows = n / size + (rem > i)` para acomodar divisiones irregulares sin pérdida de trabajo.
- **Complejidad Teórica de Comunicación:**
  - Bcast distribuye la matriz entera: $O(n^2)$.
  - Scatterv/Gatherv distribuyen/recolectan $n/P$ filas de longitud $n$: $O(n^2 / P)$.
- **Roofline Model:** La intensidad aritmética pura (sin tiling infinito) es $I = \frac{2n^3}{3n^2 \cdot 8} = \frac{n}{12}$ FLOPs/byte, indicando que este problema será memory bound a tamaños pequeños antes de saturar el cómputo puro. Sin embargo, a nivel multi-nodo, el bound real es el ancho de banda del canal de red.

## 4. Resultados

### 4.1 Strong Scaling
| P | T_total | T_bcast | T_scatter | T_comp | T_gather | Speedup | Eficiencia |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 |  |  |  |  |  |  |  |
| 3 |  |  |  |  |  |  |  |
| 6 |  |  |  |  |  |  |  |
| 12|  |  |  |  |  |  |  |
| 24|  |  |  |  |  |  |  |

![Strong Speedup](plots/strong_speedup.png)
![Strong Efficiency](plots/strong_efficiency.png)

### 4.2 Weak Scaling
| P | N | T_total | T_norm |
| :--- | :--- | :--- | :--- |
| 3 | 739 |  |  |
| 6 | 931 |  |  |
| 12| 1173|  |  |
| 24| 1478|  |  |

![Weak Scaling](plots/weak_scaling.png)

### 4.3 Variación de Tamaño de Problema
| N | T_serial | T_mpi | GFLOPS | Speedup |
| :--- | :--- | :--- | :--- | :--- |
| 256 |  |  |  |  |
| 512 |  |  |  |  |
| 1024|  |  |  |  |
| 2048|  |  |  |  |
| 4096|  |  |  |  |

![GFLOPS Size Sweep](plots/size_sweep_gflops.png)

### 4.4 Desglose de Comunicación
![Communication Breakdown Stacked Bar Analysis](plots/comm_breakdown.png)

**Análisis del Cuello de Botella:** Aquí discutiremos cómo `T_bcast` impacta de forma severa limitando la ganancia a medida que `n` es muy elevado pero $P$ aumenta drásticamente cruzando fronteras físicas de switches.

## 5. Análisis y Discusión
Se observa una concordancia o discordancia con la estimación de penalidad asintótica. Acorde al ajuste de Amdahl, encontramos un $s \approx$ % de serialización equivalente, derivado netamente del tiempo invertido comunicando (Broadcast overhead) de $N^2$ dobles.
El "crossover point" (intersección entre serial y MPI) se localiza alrededor del valor $N=X$. Por debajo de este umbral, el coste de red ahoga cualquier beneficio paralelo.

## 6. Conclusiones
1. [Conclusión sobre strong scaling y limitabilidad por red/cuello de botella de Bcast]
2. [Conclusión sobre las bondades del esquema memory layout IKJ con partición 1D]
3. [Conclusión sobre las perspectivas de weak vs strong scaling bajo Amdahl/Gustafson]

## 7. Referencias
[1] Mensajes y Rutinas Colectivas MPI 4.0 Standard.
[2] Arquitectura de redes HPC.

## 8. Recomendaciones de mejora
1. **Descartar warm-up inicial:** Repetir pruebas descartando el warm-up inicial explícitamente (ejecutar 1 trial de calentamiento no registrado para llenar cachés y establecer conexiones de red).
2. **Afinidad/pinning de procesos:** Añadir flags de binding al ejecutar MPI (`--bind-to core`, `--map-by socket`) para reducir la latencia (jitter) provocada por el sistema operativo moviendo procesos entre los núcleos físicos.
3. **Monitoreo general:** Registrar métricas detalladas del sistema durante las corridas (uso de CPU, ancho de banda de red, uso de memoria) para poder correlacionar los "outliers" o caídas de rendimiento explicables por la infraestructura.
4. **Optimización Serial (Tiling):** Probar una versión serial bloqueada (tiling/cache-blocking) de la multiplicación de matrices. Comparar MPI contra una versión serial súper-optimizada es necesario para calcular la "Eficiencia" y "Speedup" reales de manera justa.
5. **Algoritmo 2D (SUMMA o Cannon):** Evaluar algoritmos de bloque 2D si se quiere escalar a muchos más nodos MPI. Distribuir a nivel de grilla reduce drásticamente la presión en la red al evitar enviar copias masivas mediante *broadcast* global.
