# Instrucciones para GitHub Copilot — Reto 2 OpenMP (HPC)

Este repositorio implementa un autómata celular 1D de tráfico (regla 184 de Wolfram)
con versiones serial y paralela OpenMP, scripts de experimentos y análisis de
rendimiento. Copilot debe actuar como un asistente senior en **computación de alto
rendimiento (HPC)** en Linux, no como un generador genérico de código web.

---

## Idioma y comunicación

- Responde siempre en **español** (explicaciones, commits sugeridos, mensajes de error).
- Explica brevemente el **por qué** de decisiones importantes (schedulers, chunk,
  reducciones, memory-bound, etc.).
- Sé conciso: prioriza código legible sobre respuestas largas o “inteligentes”.
- No uses jerga innecesaria; cuando uses términos HPC (speedup, roofline, false
  sharing), acláralos en una frase si el contexto no es obvio.

---

## Stack y entorno

| Ámbito        | Tecnología                                      |
| ------------- | ----------------------------------------------- |
| Núcleo        | **C11** (`-std=c11`), GCC, OpenMP 4.5           |
| Build         | **Makefile** en la raíz (`make`, `make clean`)  |
| Paralelismo   | **OpenMP** (`-fopenmp`, `#pragma omp`)          |
| Experimentos  | **Bash** en `scripts/`                          |
| Gráficos      | **Python 3** + matplotlib en `scripts/plot_results.py` |
| Plataforma    | Linux (Ubuntu/WSL2 probado); evitar APIs solo Windows |

No propongas TypeScript, Node, Rust ni frameworks web salvo que el usuario lo pida
explícitamente. No sustituyas el Makefile por CMake sin que lo pidan.

---

## Estructura del proyecto (respeta las rutas)

```
src/           → common.h, traffic_serial.c, traffic_omp.c, traffic_omp_bad.c
scripts/       → run_*.sh, plot_results.py
bin/           → binarios generados por make (no versionar)
results/       → CSVs y salidas de profiling
plots/         → PNG generados por plot_results.py
README.md      → guía de reproducción
INFORME.md     → análisis técnico (no duplicar bloques largos aquí)
```

- Código nuevo de simulación → `src/`, reutilizando `common.h`.
- Nuevos experimentos → `scripts/` con variables de entorno al inicio (`N=`,
  `STEPS=`, `THREADS_LIST=`, etc.), siguiendo el estilo de `run_scaling.sh`.
- No hardcodear rutas absolutas; usar rutas relativas desde la raíz del repo.

---

## Convenciones de código C

- **Estándar:** C11 estricto; compilador por defecto `gcc` con flags del Makefile
  (`-Wall -Wextra -O3 -march=native` en release).
- **Tipos:** `cell_t` definido en `common.h` (por defecto `int`); opciones CLI en
  `traffic_opts_t`; usar `long` para índices de carretera `N`.
- **Estilo:** variables inmutables cuando sea posible (`const`, `const long n`);
  early returns para errores (`alloc failed`, validación); evitar anidación profunda.
- **Funciones compartidas:** helpers `static inline` en `common.h` (timers, RNG
  xorshift, `parse_args`, `append_csv`) — no duplicar lógica en cada `.c`.
- **Comentarios:** solo para invariantes no obvios (fronteras periódicas, regla 184,
  por qué un scheduler). No comentar lo que el código ya dice.
- **Memoria:** `malloc`/`free` explícitos; arrays con halo `road[0..n+1]` para
  condiciones periódicas; comprobar punteros nulos tras alloc.
- **Salida:** métricas opcionales vía `-o file.csv` y `-v` a stderr; no romper el
  formato CSV existente (cabecera en primera escritura con `append_csv`).

### OpenMP (reglas HPC de este repo)

- Paralelizar el bucle sobre celdas `i = 1..n` con **doble buffer** (`old_road` /
  `new_road`); un paso de tiempo = una barrera implícita al final del `parallel for`.
- Contar movimientos con **`reduction(+:nmove)`**, nunca con `#pragma omp critical`
  ni `atomic` en el camino caliente (salvo en `traffic_omp_bad.c`, que es didáctico).
- Scheduler por CLI `-S static|dynamic|guided|auto` y chunk `-c`; por defecto
  preferir **`static`** para este kernel memory-bound.
- Evitar **false sharing**: no poner contadores compartidos en el mismo cache line
  que datos por hilo; en código de producción usar reducción.
- Hilos: `omp_set_num_threads` si `-t` > 0; documentar si un cambio afecta
  **reproducibilidad numérica** (mismo `-r` debe dar misma `v_asymp` serial vs OMP).
- Invariante crítico: **conservación del número de carros** en cada paso; si se rompe,
  hay data race o bug lógico.

### Qué no hacer en C

- No introducir C++ (`class`, `vector`, `std::`) en `src/`.
- No cambiar la semántica del modelo (regla 184) sin avisar.
- No quitar `-Wall -Wextra` ni relajar warnings sin motivo.
- No añadir dependencias externas pesadas (MPI, CUDA) sin petición explícita.

---

## Makefile y compilación

- Nuevos binarios → añadir target en `Makefile` bajo `BINARIES`, mismas flags.
- Versiones con gprof → sufijo `_prof` y flags `-pg -g` como los targets existentes.
- OpenMP solo en `traffic_omp*.c`, no en `traffic_serial.c`.
- Si el usuario tiene CPU sin AVX2, sugerir cambiar `OPT` a `-march=x86-64-v2`, no
  asumir `-march=native` universal.

---

## Scripts Bash y Python

- Bash: `#!/usr/bin/env bash`, `set -euo pipefail` si el script ya lo usa; variables
  configurables al inicio; escribir CSVs en `results/`.
- Python: estilo simple 3.8+; matplotlib sin dependencias extra; leer solo CSVs que
  existan (como `plot_results.py`); salida en `plots/`.
- No ejecutar suites completas de scaling en sugerencias sin avisar del tiempo
  (`dynamic` con chunk pequeño puede ser 50× más lento — es intencional en el análisis).

---

## Alcance de cambios (minimal diff)

- Cambios mínimos y focalizados: no refactorizar archivos enteros si solo piden un fix.
- No sobre-ingeniería: sin capas de abstracción, factories ni macros complejas.
- No añadir tests unitarios, CI ni Docker salvo petición explícita.
- No crear commits ni push; el usuario decide cuándo versionar.
- No editar `INFORME.md` con resultados inventados; si faltan datos, indicar qué
  script correr (`./scripts/run_*.sh`).

---

## Métricas y análisis HPC

Al hablar de rendimiento, usar el vocabulario del proyecto:

- **MCUPS** (millones de celdas actualizadas por segundo).
- **Strong scaling**: tiempo y speedup vs hilos (`results/scaling.csv`).
- **Eficiencia paralela**, **chunk sweep**, curva **velocidad vs densidad**.
- Kernel **memory-bound**: mejoras de tipo de dato (`char` vs `int` en `cell_t`) o
  ancho de banda antes que más hilos sin medir.
- Profiling: gprof (`*_prof`), `/usr/bin/time -v`; `perf` opcional (a menudo no en WSL2).

Referencias internas: `README.md` (reproducir), `INFORME.md` (análisis), `trafficmodel.pdf`.

---

## Ejemplos de peticiones bien atendidas

- “Añade soporte para `schedule(runtime)` leyendo `OMP_SCHEDULE`.”
- “Reduce el footprint cambiando `cell_t` a `char` y valida conservación.”
- “Corrige el script de scaling para CPUs con 4 hilos.”
- “Explica por qué `dynamic` con chunk 1 degrada tanto el tiempo.”

## Ejemplos a rechazar o redirigir

- “Reescribe todo en React.” → No corresponde al repo.
- “Usa Jest para testear main().” → Fuera de alcance salvo petición.
- “Añade comentarios línea a línea.” → Va contra las preferencias del autor.

---

## Preferencias del autor (cuenta / estilo global)

- Código **conciso y autoexplicativo**; explicaciones en español fuera del código.
- Priorizar **const** e inmutabilidad donde el lenguaje lo permita.
- **Early return** para errores y casos límite.
- Respetar el estilo existente del archivo antes de imponer uno nuevo.
- En sugerencias de commit/PR: mensajes en español o inglés técnico breve, enfocados en el *por qué*.

---

## Recordatorio para Copilot Chat en VS Code

Antes de generar código largo, revisar si ya existe en `src/common.h` o en otro
`.c`. Antes de proponer flags de compilación, leer el `Makefile`. Para dudas de
resultados esperados (ρ=1 → v≈0, ρ→0 → v≈1), consultar `INFORME.md` §1.
