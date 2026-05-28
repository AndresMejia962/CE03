import re
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent
RESULTS_FILE = BASE_DIR / "resultados_experimento.txt"
SYSTEM_LOG = BASE_DIR / "metricas_sistema.log"
PLOTS_DIR = BASE_DIR / "plots_actualizadas"


def ensure_plots_dir() -> None:
    PLOTS_DIR.mkdir(exist_ok=True)


def load_experiment_data() -> pd.DataFrame:
    return pd.read_csv(RESULTS_FILE)


def plot_avg_time(df: pd.DataFrame) -> None:
    agg = df.groupby(["impl", "n"]).mean(numeric_only=True).reset_index()
    serial = agg[agg["impl"] == "serial"]
    mpi = agg[agg["impl"] == "mpi"]

    plt.figure(figsize=(10, 6))
    plt.plot(serial["n"], serial["t_total"], marker="o", label="Serial (promedio)")
    plt.plot(mpi["n"], mpi["t_total"], marker="s", label="MPI 4 procesos (promedio)")
    plt.xlabel("Tamano de matriz (N)")
    plt.ylabel("Tiempo total (s)")
    plt.title("Tiempo promedio de ejecucion")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "01_tiempos_promedio.png", dpi=220)
    plt.close()


def plot_speedup_mean_median(df: pd.DataFrame) -> None:
    serial = df[df["impl"] == "serial"][["n", "trial", "t_total"]].rename(columns={"t_total": "t_serial"})
    mpi = df[df["impl"] == "mpi"][["n", "trial", "t_total"]].rename(columns={"t_total": "t_mpi"})
    merged = serial.merge(mpi, on=["n", "trial"])
    merged["speedup"] = merged["t_serial"] / merged["t_mpi"]

    speed = merged.groupby("n")["speedup"].agg(["mean", "median"]).reset_index()

    plt.figure(figsize=(10, 6))
    plt.plot(speed["n"], speed["mean"], marker="^", label="Speedup medio")
    plt.plot(speed["n"], speed["median"], marker="o", label="Speedup mediana")
    plt.axhline(y=1.0, color="red", linestyle="--", linewidth=1, label="Sin mejora")
    plt.axhline(y=4.0, color="black", linestyle=":", linewidth=1, label="Ideal (4x)")
    plt.xlabel("Tamano de matriz (N)")
    plt.ylabel("Speedup (Tserial / Tmpi)")
    plt.title("Speedup por tamano (media vs mediana)")
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.legend()
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "02_speedup_media_mediana.png", dpi=220)
    plt.close()


def plot_boxplot_total_times(df: pd.DataFrame) -> None:
    serial = df[df["impl"] == "serial"].copy()
    mpi = df[df["impl"] == "mpi"].copy()
    sizes = sorted(df["n"].unique())

    data = []
    labels = []
    positions = []
    pos = 1
    for n in sizes:
        s_vals = serial[serial["n"] == n]["t_total"].values
        m_vals = mpi[mpi["n"] == n]["t_total"].values
        data.extend([s_vals, m_vals])
        labels.extend([f"S-{n}", f"M-{n}"])
        positions.extend([pos, pos + 1])
        pos += 3

    plt.figure(figsize=(13, 6))
    bp = plt.boxplot(data, positions=positions, patch_artist=True, widths=0.7)
    for i, box in enumerate(bp["boxes"]):
        box.set_facecolor("#7db7ff" if i % 2 == 0 else "#ffbf7d")
    plt.xticks(positions, labels, rotation=45, ha="right")
    plt.ylabel("Tiempo total (s)")
    plt.title("Variabilidad de tiempos por tamano (Serial vs MPI)")
    plt.grid(True, axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "03_boxplot_tiempos_por_tamano.png", dpi=220)
    plt.close()


def plot_mpi_phase_breakdown(df: pd.DataFrame) -> None:
    mpi = df[df["impl"] == "mpi"].copy()
    phase = mpi.groupby("n")[["t_bcast", "t_scatter", "t_comp", "t_gather"]].mean().reset_index()

    x = np.arange(len(phase))
    bcast = phase["t_bcast"].values
    scatter = phase["t_scatter"].values
    comp = phase["t_comp"].values
    gather = phase["t_gather"].values

    plt.figure(figsize=(10, 6))
    plt.bar(x, comp, label="Computo")
    plt.bar(x, scatter, bottom=comp, label="Scatter")
    plt.bar(x, bcast, bottom=comp + scatter, label="Bcast")
    plt.bar(x, gather, bottom=comp + scatter + bcast, label="Gather")
    plt.xticks(x, phase["n"].astype(str))
    plt.xlabel("Tamano de matriz (N)")
    plt.ylabel("Tiempo (s)")
    plt.title("Desglose promedio de fases MPI")
    plt.legend()
    plt.grid(True, axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "04_desglose_fases_mpi.png", dpi=220)
    plt.close()


def parse_system_metrics(log_text: str) -> pd.DataFrame:
    records = []
    sample = 0
    current = {}
    for line in log_text.splitlines():
        load_match = re.search(r"load average:\s*([0-9.]+),\s*([0-9.]+),\s*([0-9.]+)", line)
        if load_match:
            current["load1"] = float(load_match.group(1))
        cpu_match = re.search(r"%Cpu\(s\):\s*([0-9.]+) us,\s*([0-9.]+) sy,\s*([0-9.]+) ni,\s*([0-9.]+) id", line)
        if cpu_match:
            idle = float(cpu_match.group(4))
            current["cpu_used"] = 100.0 - idle
        mem_match = re.search(r"MiB Mem\s*:\s*([0-9.]+) total,\s*([0-9.]+) free,\s*([0-9.]+) used", line)
        if mem_match:
            current["mem_used"] = float(mem_match.group(3))
        swap_match = re.search(r"MiB Swap:\s*([0-9.]+) total,\s*([0-9.]+) free,\s*([0-9.]+) used", line)
        if swap_match:
            current["swap_used"] = float(swap_match.group(3))
            if {"load1", "cpu_used", "mem_used", "swap_used"}.issubset(current):
                sample += 1
                records.append(
                    {
                        "sample": sample,
                        "load1": current["load1"],
                        "cpu_used": current["cpu_used"],
                        "mem_used": current["mem_used"],
                        "swap_used": current["swap_used"],
                    }
                )
                current = {}
    return pd.DataFrame.from_records(records)


def plot_system_metrics() -> None:
    if not SYSTEM_LOG.exists():
        return

    log_text = SYSTEM_LOG.read_text(errors="ignore")
    df = parse_system_metrics(log_text)
    if df.empty:
        return

    fig, ax = plt.subplots(3, 1, figsize=(11, 9), sharex=True)
    ax[0].plot(df["sample"], df["cpu_used"], color="#1f77b4")
    ax[0].set_ylabel("CPU usada (%)")
    ax[0].grid(True, linestyle="--", alpha=0.4)

    ax[1].plot(df["sample"], df["load1"], color="#ff7f0e")
    ax[1].set_ylabel("Load 1m")
    ax[1].grid(True, linestyle="--", alpha=0.4)

    ax[2].plot(df["sample"], df["mem_used"], color="#2ca02c", label="Memoria usada")
    ax[2].plot(df["sample"], df["swap_used"], color="#d62728", label="Swap usada")
    ax[2].set_ylabel("MiB")
    ax[2].set_xlabel("Muestra")
    ax[2].legend()
    ax[2].grid(True, linestyle="--", alpha=0.4)

    fig.suptitle("Metricas del sistema durante la corrida")
    plt.tight_layout()
    plt.savefig(PLOTS_DIR / "05_metricas_sistema.png", dpi=220)
    plt.close()


def main() -> None:
    ensure_plots_dir()
    df = load_experiment_data()
    plot_avg_time(df)
    plot_speedup_mean_median(df)
    plot_boxplot_total_times(df)
    plot_mpi_phase_breakdown(df)
    plot_system_metrics()
    print(f"Graficas generadas en: {PLOTS_DIR}")


if __name__ == "__main__":
    main()
