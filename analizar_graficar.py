import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
import os

# Archivo de entrada
file_path = "resultados_experimento.txt"

# Leer los datos generados por el script
df = pd.read_csv(file_path)

# Agrupando por implementación y tamaño de matriz (n) calculando el promedio de sus 10 trials
df_mean = df.groupby(['impl', 'n']).mean(numeric_only=True).reset_index()

# Filtrando en dos DataFrames distintos para hacerlo más fácil
df_serial = df_mean[df_mean['impl'] == 'serial']
df_mpi = df_mean[df_mean['impl'] == 'mpi']

# 1. Crear la figura de Tiempos
plt.figure(figsize=(10, 6))
plt.plot(df_serial['n'], df_serial['t_total'], marker='o', label='Serial (1 proceso CPU)')
plt.plot(df_mpi['n'], df_mpi['t_total'], marker='s', label='MPI (4 procesos Docker)')

plt.xlabel('Tamaño de la Matriz (N x N)')
plt.ylabel('Tiempo Total de Ejecución (Segundos)')
plt.title('Serial vs MPI (Tiempos de Ejecución Promedio)')
plt.legend()
plt.grid(True, linestyle='--', alpha=0.7)

# Guardar la gráfica de tiempos
plt.savefig('grafica_tiempos.png', dpi=300)
plt.close()

# 2. Calcular y crear la figura del "Speedup" (Aceleración)
# Speedup = Tiempo Serial / Tiempo Paralelo
tiempos_serial = list(df_serial['t_total'])
tiempos_mpi = list(df_mpi['t_total'])
tamaños = list(df_serial['n'])

speedup = [ts / tm for ts, tm in zip(tiempos_serial, tiempos_mpi)]

plt.figure(figsize=(10, 6))
plt.plot(tamaños, speedup, marker='^', color='green', label='Speedup Obtenido')
plt.axhline(y=1, color='r', linestyle='--', label='Sin Mejora (Serial = MPI)')
plt.axhline(y=4, color='black', linestyle=':', label='Límite Teórico Ideal (4 nodos)')

plt.xlabel('Tamaño de la Matriz (N x N)')
plt.ylabel('Aceleración (Veces más rápido)')
plt.title('Speedup del Clúster MPI vs Serial')
plt.legend()
plt.grid(True, linestyle='--', alpha=0.7)

plt.savefig('grafica_speedup.png', dpi=300)
plt.close()

print("¡Análisis y gráficas generadas exitosamente!")
