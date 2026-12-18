#!/usr/bin/env python3
"""
Скрипт для запуска экспериментов Program 1 (Mandelbrot threads).
- Находит mandelbrot.exe (Windows) или mandelbrot (Linux/macOS)
- Запускает с разным числом потоков для View 1 и View 2
- Парсит время и ускорение
- Сохраняет результаты в CSV
- Строит графики (если установлен matplotlib)
"""

import os
import re
import sys
import csv
import subprocess
from pathlib import Path

# -------------------- Настройки --------------------
THREADS = [1, 2, 3, 4, 5, 6, 7, 8, 16]
VIEWS = [1, 2]
REPEATS = 1          # сколько раз запускать каждый конфиг (main.cpp уже усредняет 5 раз внутри)
OUTPUT_CSV = "results.csv"
PLOT_FILE = "speedup.png"

# -------------------- Поиск исполняемого файла --------------------
def find_executable():
    """Ищет mandelbrot.exe / mandelbrot в проекте."""
    here = Path(__file__).resolve().parent
    candidates = []
    # типичные места после CMake
    for sub in ["build/Release", "build/Debug", "build", "Release", "Debug", "."]:
        for name in ["mandelbrot.exe", "mandelbrot"]:
            candidates.append(here / sub / name)
    for c in candidates:
        if c.is_file():
            return c
    # рекурсивный поиск
    for name in ["mandelbrot.exe", "mandelbrot"]:
        for c in here.rglob(name):
            if c.is_file():
                return c
    return None

# -------------------- Парсинг вывода --------------------
# Пример строк вывода:
# [mandelbrot serial]:            [123.456] ms
# [mandelbrot thread]:            [45.678] ms
#                                 (2.70x speedup from 4 threads)
RE_SERIAL = re.compile(r"\[mandelbrot serial\]:\s*\[([0-9.]+)\]\s*ms")
RE_THREAD = re.compile(r"\[mandelbrot thread\]:\s*\[([0-9.]+)\]\s*ms")
RE_SPEEDUP = re.compile(r"\(([0-9.]+)x speedup from (\d+) threads\)")
RE_WORKER = re.compile(r"\[thread (\d+) of (\d+)\]:\s*\[([0-9.]+)\]\s*ms")

def run_one(exe, threads, view):
    """Запускает mandelbrot с заданными параметрами, возвращает dict с результатами."""
    cmd = [str(exe), "-t", str(threads), "-v", str(view)]
    print(f"  $ {' '.join(cmd)}")
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=exe.parent)
    out = proc.stdout + proc.stderr

    if proc.returncode != 0:
        print(f"  ! Ошибка (returncode={proc.returncode}):\n{out}")
        return None

    m_ser = RE_SERIAL.search(out)
    m_thr = RE_THREAD.search(out)
    m_spd = RE_SPEEDUP.search(out)
    if not (m_ser and m_thr and m_spd):
        print(f"  ! Не удалось распарсить вывод:\n{out}")
        return None

    serial_ms = float(m_ser.group(1))
    thread_ms = float(m_thr.group(1))
    speedup = float(m_spd.group(1))

    # времена отдельных потоков (если код их печатает)
    worker_times = [(int(a), int(b), float(c)) for a, b, c in RE_WORKER.findall(out)]

    return {
        "view": view,
        "threads": threads,
        "serial_ms": serial_ms,
        "thread_ms": thread_ms,
        "speedup": speedup,
        "worker_times": worker_times,
    }

# -------------------- Построение графиков --------------------
def plot(results, out_file):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib не установлен — пропускаю построение графиков.")
        print("Установите: pip install matplotlib")
        return

    # график speedup vs threads для каждого view
    plt.figure(figsize=(8, 5))
    for view in VIEWS:
        rows = [r for r in results if r["view"] == view]
        rows.sort(key=lambda r: r["threads"])
        xs = [r["threads"] for r in rows]
        ys = [r["speedup"] for r in rows]
        plt.plot(xs, ys, marker="o", label=f"View {view}")

    # идеальная линейная линия
    max_t = max(THREADS)
    plt.plot([1, max_t], [1, max_t], "k--", alpha=0.4, label="Идеал (линейно)")
    plt.xlabel("Число потоков")
    plt.ylabel("Ускорение (speedup)")
    plt.title("Mandelbrot: ускорение vs число потоков")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.xticks(THREADS)
    plt.tight_layout()
    plt.savefig(out_file, dpi=150)
    print(f"График сохранён: {out_file}")

# -------------------- main --------------------
def main():
    exe = find_executable()
    if exe is None:
        print("Не найден mandelbrot.exe / mandelbrot.")
        print("Соберите проект: cmake --build build --config Release")
        sys.exit(1)

    print(f"Исполняемый файл: {exe}\n")

    results = []
    for view in VIEWS:
        print(f"=== View {view} ===")
        for t in THREADS:
            print(f"--- threads={t} ---")
            for rep in range(REPEATS):
                r = run_one(exe, t, view)
                if r:
                    results.append(r)
                    print(f"    serial={r['serial_ms']:.1f} ms, "
                          f"thread={r['thread_ms']:.1f} ms, "
                          f"speedup={r['speedup']:.2f}x")
                    if r["worker_times"]:
                        times = [wt[2] for wt in r["worker_times"]]
                        print(f"    потоки: min={min(times):.1f} ms, "
                              f"max={max(times):.1f} ms, "
                              f"разброс={max(times)-min(times):.1f} ms")

    # сохранить CSV
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["view", "threads", "serial_ms", "thread_ms", "speedup"])
        w.writeheader()
        for r in results:
            w.writerow({k: r[k] for k in ["view", "threads", "serial_ms", "thread_ms", "speedup"]})
    print(f"\nРезультаты сохранены: {OUTPUT_CSV}")

    # график
    plot(results, PLOT_FILE)

    # краткая сводка
    print("\n=== Сводка (speedup) ===")
    print(f"{'threads':>8} | {'View 1':>8} | {'View 2':>8}")
    print("-" * 30)
    for t in THREADS:
        v1 = next((r["speedup"] for r in results if r["view"] == 1 and r["threads"] == t), None)
        v2 = next((r["speedup"] for r in results if r["view"] == 2 and r["threads"] == t), None)
        print(f"{t:>8} | {(f'{v1:.2f}x' if v1 else '-'):>8} | {(f'{v2:.2f}x' if v2 else '-'):>8}")

if __name__ == "__main__":
    main()