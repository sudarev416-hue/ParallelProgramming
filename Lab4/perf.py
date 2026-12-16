#!/usr/bin/env python3
# plot_cuda.py — построение графиков по benchmark_cuda.csv
# -*- coding: utf-8 -*-

import csv
import matplotlib
matplotlib.use("Agg")          # без GUI (для кластера/сервера)
import matplotlib.pyplot as plt

# ---------------- чтение CSV ----------------
def read_benchmark(filename="benchmark_cuda.csv"):
    data = []
    with open(filename, "r") as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append({
                "size": int(row["matrix_size"]),
                "block": int(row["block_size"]),
                "threads": int(row["threads_per_block"]),
                "seq_ms": float(row["sequential_ms"]),
                "cuda_ms": float(row["cuda_ms"]),
                "speedup": float(row["speedup"]),
            })
    return data

# ---------------- группировка по конфигурации ----------------
def group_by_block(data):
    groups = {}
    for d in data:
        key = d["block"]   # 16 или 32
        groups.setdefault(key, []).append(d)
    for k in groups:
        groups[k].sort(key=lambda x: x["size"])
    return groups

# ---------------- график 1: время CUDA ----------------
def plot_cuda_time(groups, out="cuda_time.png"):
    plt.figure(figsize=(10, 6))
    for block, rows in sorted(groups.items()):
        sizes = [r["size"] for r in rows]
        times = [r["cuda_ms"] for r in rows]
        plt.plot(sizes, times, marker="o", label="block=%d" % block)

    plt.xlabel("Размер матрицы N")
    plt.ylabel("Время CUDA, мс")
    plt.xscale("log")
    plt.yscale("log")
    plt.title("CUDA matmul: время от размера матрицы")
    plt.legend()
    plt.grid(True, alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 2: ускорение ----------------
def plot_speedup(groups, out="cuda_speedup.png"):
    plt.figure(figsize=(10, 6))
    for block, rows in sorted(groups.items()):
        sizes = [r["size"] for r in rows]
        speed = [r["speedup"] for r in rows]
        plt.plot(sizes, speed, marker="s", label="block=%d" % block)

    plt.xlabel("Размер матрицы N")
    plt.ylabel("Ускорение (speedup)")
    plt.xscale("log")
    plt.yscale("log")
    plt.title("CUDA vs последовательное: ускорение")
    plt.legend()
    plt.grid(True, alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 3: сравнение времени seq и CUDA ----------------
def plot_seq_vs_cuda(groups, out="seq_vs_cuda.png"):
    plt.figure(figsize=(10, 6))

    # последовательное время (одно и то же для обеих конфигураций)
    first_block = sorted(groups.keys())[0]
    sizes = [r["size"] for r in groups[first_block]]
    seq_times = [r["seq_ms"] for r in groups[first_block]]
    plt.plot(sizes, seq_times, "k--", marker="x", label="sequential (CPU)")

    # CUDA для каждой конфигурации
    for block, rows in sorted(groups.items()):
        s = [r["size"] for r in rows]
        t = [r["cuda_ms"] for r in rows]
        plt.plot(s, t, marker="o", label="CUDA block=%d" % block)

    plt.xlabel("Размер матрицы N")
    plt.ylabel("Время, мс")
    plt.xscale("log")
    plt.yscale("log")
    plt.title("Последовательное vs CUDA")
    plt.legend()
    plt.grid(True, alpha=0.3, which="both")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- график 4: столбчатая диаграмма ускорения ----------------
def plot_speedup_bar(groups, out="cuda_speedup_bar.png"):
    sizes = sorted(set(r["size"] for rows in groups.values() for r in rows))
    blocks = sorted(groups.keys())

    width = 0.35
    x = range(len(sizes))

    plt.figure(figsize=(10, 6))
    for i, block in enumerate(blocks):
        # для каждого размера берём speedup соответствующей конфигурации
        speedups = []
        for s in sizes:
            val = [r["speedup"] for r in groups[block] if r["size"] == s]
            speedups.append(val[0] if val else 0)
        offset = [xi + i * width for xi in x]
        plt.bar(offset, speedups, width=width, label="block=%d" % block)

    plt.xlabel("Размер матрицы N")
    plt.ylabel("Ускорение")
    plt.xticks([xi + width / 2 for xi in x], [str(s) for s in sizes])
    plt.title("Ускорение CUDA по размерам и конфигурациям")
    plt.legend()
    plt.grid(True, alpha=0.3, axis="y")
    plt.tight_layout()
    plt.savefig(out, dpi=150)
    plt.close()
    print("Сохранено:", out)

# ---------------- main ----------------
def main():
    data = read_benchmark("benchmark_cuda.csv")
    groups = group_by_block(data)

    print("Прочитано строк:", len(data))
    print("Размеры:", sorted(set(d["size"] for d in data)))
    print("Конфигурации block:", sorted(groups.keys()))

    plot_cuda_time(groups)
    plot_speedup(groups)
    plot_seq_vs_cuda(groups)
    plot_speedup_bar(groups)

if __name__ == "__main__":
    main()