#!/usr/bin/env python3
# FILE: scripts/plot_results.py

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from scipy.optimize import curve_fit
import os

os.makedirs("plots", exist_ok=True)

# 1 & 2 & 6. Strong Scaling
if os.path.exists("results/strong_scaling.csv"):
    df = pd.read_csv("results/strong_scaling.csv")
    df_agg = df.groupby(['impl', 'p']).mean(numeric_only=True).reset_index()
    t_serial = df_agg[df_agg['impl'] == 'serial']['t_total'].values[0]
    
    df_mpi = df_agg[df_agg['impl'] == 'mpi'].copy()
    df_mpi['speedup'] = t_serial / df_mpi['t_total']
    df_mpi['efficiency'] = df_mpi['speedup'] / df_mpi['p']

    # Strong Speedup View
    plt.figure()
    plt.plot(df_mpi['p'], df_mpi['speedup'], marker='o', label='MPI Speedup')
    plt.plot(df_mpi['p'], df_mpi['p'], 'k--', label='Ideal Speedup')
    
    # Amdahl curve fit
    def amdahl(p, s):
        return 1.0 / (s + (1.0 - s) / p)
    
    popt, _ = curve_fit(amdahl, df_mpi['p'], df_mpi['speedup'], bounds=(0, 1))
    p_fit = np.linspace(df_mpi['p'].min(), df_mpi['p'].max(), 100)
    plt.plot(p_fit, amdahl(p_fit, *popt), 'r:', label=f'Amdahl Fit (s={popt[0]:.4f})')
    
    plt.xlabel('Number of Processes (P)')
    plt.ylabel('Speedup')
    plt.title('Strong Scaling Speedup')
    plt.legend()
    plt.grid(True)
    plt.savefig('plots/strong_speedup.png', dpi=150)
    plt.close()

    # Efficiency View
    plt.figure()
    plt.plot(df_mpi['p'], df_mpi['efficiency'], marker='s', label='MPI Efficiency')
    plt.axhline(1.0, color='k', linestyle='--', label='Ideal Efficiency')
    plt.xlabel('Number of Processes (P)')
    plt.ylabel('Efficiency')
    plt.title('Strong Scaling Efficiency')
    plt.legend()
    plt.grid(True)
    plt.savefig('plots/strong_efficiency.png', dpi=150)
    plt.close()

    # Communication Breakdown Stacked Bar Chart
    plt.figure()
    plt.bar(df_mpi['p'].astype(str), df_mpi['t_comp'], label='Computation')
    plt.bar(df_mpi['p'].astype(str), df_mpi['t_scatter'], bottom=df_mpi['t_comp'], label='Scatter')
    plt.bar(df_mpi['p'].astype(str), df_mpi['t_bcast'], bottom=df_mpi['t_comp']+df_mpi['t_scatter'], label='Bcast')
    plt.bar(df_mpi['p'].astype(str), df_mpi['t_gather'], bottom=df_mpi['t_comp']+df_mpi['t_scatter']+df_mpi['t_bcast'], label='Gather')
    plt.xlabel('Number of Processes (P)')
    plt.ylabel('Time (s)')
    plt.title('Execution Time Breakdown by Phase')
    plt.legend()
    plt.grid(True, axis='y')
    plt.savefig('plots/comm_breakdown.png', dpi=150)
    plt.close()

# 3. Weak Scaling
if os.path.exists("results/weak_scaling.csv"):
    df_weak = pd.read_csv("results/weak_scaling.csv")
    df_weak_agg = df_weak.groupby('p').mean(numeric_only=True).reset_index()
    t_base = df_weak_agg['t_total'].iloc[0]
    df_weak_agg['t_norm'] = df_weak_agg['t_total'] / t_base

    plt.figure()
    plt.plot(df_weak_agg['p'], df_weak_agg['t_norm'], marker='o', label='Normalized Time')
    plt.axhline(1.0, color='k', linestyle='--', label='Ideal Weak Scaling')
    plt.xlabel('Number of Processes (P)')
    plt.ylabel('Normalized Time')
    plt.title('Weak Scaling Performance')
    plt.legend()
    plt.grid(True)
    plt.savefig('plots/weak_scaling.png', dpi=150)
    plt.close()

# 4 & 5. Size Sweep
if os.path.exists("results/size_sweep.csv"):
    df_size = pd.read_csv("results/size_sweep.csv")
    df_size_agg = df_size.groupby(['impl', 'n']).mean(numeric_only=True).reset_index()
    
    # Time vs N
    plt.figure()
    for impl in ['serial', 'mpi']:
        d = df_size_agg[df_size_agg['impl'] == impl]
        if len(d) > 0:
            plt.plot(d['n'], d['t_total'], marker='o', label=f'{impl.upper()} (P=3)')
    plt.xscale('log', base=2)
    plt.yscale('log', base=2)
    plt.xlabel('Matrix Size (N)')
    plt.ylabel('Time (s)')
    plt.title('Execution Time vs Matrix Size')
    plt.legend()
    plt.grid(True)
    plt.savefig('plots/size_sweep_time.png', dpi=150)
    plt.close()
    
    # GFLOPS vs N
    plt.figure()
    for impl in ['serial', 'mpi']:
        d = df_size_agg[df_size_agg['impl'] == impl].copy()
        if len(d) > 0:
            d['gflops'] = 2.0 * (d['n'] ** 3) / (d['t_total'] * 1e9)
            plt.plot(d['n'], d['gflops'], marker='s', label=f'{impl.upper()}')
    plt.xscale('log', base=2)
    plt.xlabel('Matrix Size (N)')
    plt.ylabel('Performance (GFLOPS)')
    plt.title('GFLOPS vs Matrix Size')
    plt.legend()
    plt.grid(True)
    plt.savefig('plots/size_sweep_gflops.png', dpi=150)
    plt.close()
