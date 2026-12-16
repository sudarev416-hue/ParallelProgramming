#!/usr/bin/env python3
# plot_benchmark.py — построение графиков по benchmark.csv
# -*- coding: utf-8 -*-

import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# ---------------- чтение CSV ----------------
def read_benchmark(filename="benchmark.csv"):
    data = []
    with open(filename, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append({
                "size": int(row["matrix_size"]),
                "procs": int(row["procs"]),
                "seq_ms": float(row["sequential_ms"]),
                "mpi_ms": float(row["mpi_ms"]),
                "speedup": float(row["speedup"]),
            })
    return data

# ---------------- группировка ----------------
def group_by_size(data):
    groups = {}
    for d in data:
        groups.setdefault(d["size"], []).append(d)
    for s in groups:
        groups[s].sort(key=lambda x: x["procs"])
    return groups

# ---------------- график 1: ускорение ----------------
def plot_speedup(groups, out="speedup.png"):
    plt.figure(figsize=(10, 6))
    for size, rows in sorted(groups.items()):
        procs = [r["procs"] for r in rows]
        speed = [r["speedup"] for r in rows]
        plt.plot(procs, speed, marker="o", label="N=%d" % size)

    # идеальное ускорение
    maxp = max(r["procs"] for rows in groups.values() for r in rows)
    plt.plot([1, maxp], [1, maxp], "k--", alpha=0.5, label="идеальное")

    plt.xlabel("Число MPI-процессов")
    plt.ylabel("Ускорение (speedup)")
    plt.title("Ускорение параллельного умножения")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 2: эффективность ----------------
def plot_efficiency(groups, out="efficiency.png"):
    plt.figure(figsize=(10, 6))
    for size, rows in sorted(groups.items()):
        procs = [r["procs"] for r in rows]
        eff = [100.0 * r["speedup"] / r["procs"] for r in rows]
        plt.plot(procs, eff, marker="s", label="N=%d" % size)

    plt.axhline(100, color="k", linestyle="--", alpha=0.5, label="100%")
    plt.xlabel("Число MPI-процессов")
    plt.ylabel("Эффективность, %")
    plt.title("Эффективность параллелизма")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 3: время выполнения ----------------
def plot_time(groups, out="time.png"):
    plt.figure(figsize=(10, 6))
    for size, rows in sorted(groups.items()):
        procs = [r["procs"] for r in rows]
        seq = [r["seq_ms"] for r in rows]
        mpi = [r["mpi_ms"] for r in rows]
        plt.plot(procs, mpi, marker="o", label="MPI N=%d" % size)
        plt.plot(procs, seq, linestyle="--", alpha=0.6,
                 label="seq N=%d" % size)

    plt.xlabel("Число MPI-процессов")
    plt.ylabel("Время, мс")
    plt.yscale("log")
    plt.title("Время выполнения (логарифмическая шкала)")
    plt.legend(fontsize=8)
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 4: время MPI vs размер ----------------
def plot_time_vs_size(groups, out="time_vs_size.png"):
    plt.figure(figsize=(10, 6))
    for procs in sorted(set(r["procs"] for rows in groups.values() for r in rows)):
        sizes = []
        times = []
        for size, rows in sorted(groups.items()):
            for r in rows:
                if r["procs"] == procs:
                    sizes.append(size)
                    times.append(r["mpi_ms"])
        plt.plot(sizes, times, marker="o", label="procs=%d" % procs)

    plt.xlabel("Размер матрицы N")
    plt.ylabel("Время MPI, мс")
    plt.yscale("log")
    plt.xscale("log")
    plt.title("Время MPI-умножения от размера матрицы")
    plt.legend()
    plt.grid(True, alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- main ----------------
def main():
    data = read_benchmark("benchmark.csv")
    groups = group_by_size(data)

    print("Прочитано строк:", len(data))
    print("Размеры:", sorted(groups.keys()))

    plot_speedup(groups)
    plot_efficiency(groups)
    plot_time(groups)
    plot_time_vs_size(groups)

if __name__ == "__main__":
    main()