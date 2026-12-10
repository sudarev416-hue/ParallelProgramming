from pathlib import Path
import numpy as np
import sys

# Параметры
SIZE = 500          # размер матрицы (SIZE x SIZE)
MIN_VAL = 0       # минимальное значение
MAX_VAL = 9    # максимальное значение (не включая)
SEED = 42         # для воспроизводимости (можно убрать)

def main():
    global SIZE
    if len(sys.argv) > 1:
        SIZE = int(sys.argv[1])
    root = Path(__file__).resolve().parent
    rng = np.random.default_rng(SEED)
    
    matrix_a = rng.integers(MIN_VAL, MAX_VAL, size=(SIZE, SIZE), dtype=np.int64)
    matrix_b = rng.integers(MIN_VAL, MAX_VAL, size=(SIZE, SIZE), dtype=np.int64)
    
    np.savetxt(root/"matrix_a.txt", matrix_a, fmt="%d")
    np.savetxt(root/"matrix_b.txt", matrix_b, fmt="%d")
    
    print("\nМатрицы сохранены в файлы:")
    print("  matrix_a.txt, matrix_b.txt")

if __name__ == "__main__":
    main()