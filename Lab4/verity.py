from pathlib import Path
import sys
import numpy as np

SIZES = [256, 512, 1024, 2048]

def main():
    root = Path(__file__).resolve().parent

    count = 0
    for N in SIZES:
        data = root/"data"/f"N_{N}"
        a = np.loadtxt(data/"matrix_a.txt", dtype=np.int64)
        b = np.loadtxt(data/"matrix_b.txt", dtype=np.int64)
        cpp = np.loadtxt(data/"matrix_result_cuda.txt", dtype=np.int64)
        ref = a @ b
        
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
        return 1

if __name__ == "__main__":
    sys.exit(main())