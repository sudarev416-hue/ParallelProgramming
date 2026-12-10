from pathlib import Path
import subprocess
import sys
import numpy as np

def find_executable(root):
    candidates = [
        root / "ParallelLab1.exe",
        root / "ParallelLab1",
        root / "build" / "ParallelLab1.exe",
        root / "build" / "ParallelLab1",
        root / "build" / "Debug" / "ParallelLab1.exe",
        root / "out" / "build" / "x64-Debug" / "ParallelLab1.exe",
    ]
    return next((p for p in candidates if p.exists()), None)

def main():
    root = Path(__file__).resolve().parent

    exe = find_executable(root)
    if exe is None:
        print("ERROR: ParallelLab1 executable not found.")
        return 1

    if not (root / "matrix_a.txt").exists() or not (root / "matrix_b.txt").exists():
        print("ERROR: matrix_a.txt / matrix_b.txt not found. Run gen.py first.")
        return 1

    
    result_file = root / "matrix_result.txt"
    if result_file.exists():
        result_file.unlink()

    process = subprocess.run([str(exe)], cwd=root, text=True)
    if process.returncode != 0:
        print(f"C++ program exited with code {process.returncode}")
        return process.returncode

    a = np.loadtxt(root/"matrix_a.txt", dtype=np.int64)
    b = np.loadtxt(root/"matrix_b.txt", dtype=np.int64)
    cpp = np.loadtxt(root/"matrix_result.txt", dtype=np.int64)
    ref = a @ b

    diff = np.max(np.abs(cpp - ref))
    print()
    print("Python / NumPy verification")
    print("---------------------------")
    print(f"Maximum absolute difference: {diff:.3e}")

    if np.allclose(cpp, ref, rtol=1e-9, atol=1e-9):
        print("RESULT: OK")
        return 0

    print("RESULT: FAILED")
    return 2

if __name__ == "__main__":
    sys.exit(main())