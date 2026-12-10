from pathlib import Path
import subprocess
import sys
import numpy as np
import os

SIZES = [200, 400, 800, 1200, 1600, 2000]
THREADS = [1, 2, 4, 8]

def find_executable(root):
    candidates = [
        root / "ParallelLab2.exe",
        root / "ParallelLab2",
        root / "build" / "ParallelLab2.exe",
        root / "build" / "ParallelLab2",
        root / "build" / "Debug" / "ParallelLab2.exe",
        root / "out" / "build" / "x64-Debug" / "ParallelLab2.exe",
    ]
    return next((p for p in candidates if p.exists()), None)

def main():
    root = Path(__file__).resolve().parent

    exe = find_executable(root)
    if exe is None:
        print("ERROR: ParallelLab1 executable not found.")
        return 1

    if os.path.exists(root/"benchmark.csv"):
        os.remove(root/"benchmark.csv")

    count = 0
    for size in SIZES:
        subprocess.run([sys.executable, "gen.py", str(size)], check=True)
        a = np.loadtxt(root/"matrix_a.txt", dtype=np.int64)
        b = np.loadtxt(root/"matrix_b.txt", dtype=np.int64)
        ref = a @ b
        for t in THREADS:
            subprocess.run([str(exe), str(t)], check=True)
            cpp = np.loadtxt(root/"matrix_result.txt", dtype=np.int64)
            diff = np.max(np.abs(cpp - ref))
            print()
            print("Python / NumPy verification")
            print("---------------------------")
            print(f"Maximum absolute difference: {diff:.3e}")
            
            if np.allclose(cpp, ref, rtol=1e-9, atol=1e-9):
                print("RESULT: OK")
            else:
                count+=1
                print("RESULT: FAILED")
    if count == 0:
        return 0
    else:
        print(f"Количество неудач: {count}")
        return 2


if __name__ == "__main__":
    sys.exit(main())