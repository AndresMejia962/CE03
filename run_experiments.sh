#!/bin/bash

# Tamaños de matriz a probar
SIZES=(400 600 800 1600 3000 3200)

# Número de intentos por cada tamaño
TRIALS=10

# Archivo donde se guardarán los resultados
OUTPUT_FILE="resultados_experimento.txt"

# Compilar para asegurarse de tener la última versión
make

# Limpiar el archivo de resultados y métricas si existen
METRICS_FILE="metricas_sistema.log"
rm -f $OUTPUT_FILE $METRICS_FILE
mkdir -p results

echo "### INICIANDO EXPERIMENTOS ###"
echo "Resultados se guardarán en $OUTPUT_FILE"

# Iniciar proceso de métricas (top) en segundo plano cada 2 segundos
top -b -d 2 > $METRICS_FILE &
TOP_PID=$!

for n in "${SIZES[@]}"; do
    echo "======================================"
    echo "Pruebas para matriz de tamaño: $n x $n"
    echo "======================================"
    
    echo "  -> [Warm-up] Calentando caché y red (no se registra en CSV)..."
    ./bin/mm_serial -n $n -t 0 -o /dev/null
    mpirun -np 4 --hostfile hostfile.docker --allow-run-as-root ./bin/mm_mpi -n $n -t 0 -o /dev/null
    
    for trial in $(seq 1 $TRIALS); do
        echo "  -> Intento $trial de $TRIALS"
        
        # 1. Ejecutar de manera secuencial (Bloqueada / Tiled)
        echo "     [Serial-Tiled] Ejecutando..."
        ./bin/mm_serial -n $n -t $trial -o $OUTPUT_FILE
        
        # 2. Ejecutar de manera distribuida (MPI con afinidad)
        echo "     [MPI]    Ejecutando con 4 nodos (Pinned)..."
        mpirun -np 4 --hostfile hostfile.docker --allow-run-as-root ./bin/mm_mpi -n $n -t $trial -o $OUTPUT_FILE
        
    done
done

# Detener la recolección de métricas
kill $TOP_PID
echo "### EXPERIMENTOS FINALIZADOS ###"
echo "Resultados en $OUTPUT_FILE y métricas en $METRICS_FILE"