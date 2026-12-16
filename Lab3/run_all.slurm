#!/bin/bash
#SBATCH --job-name=matrix_mpi_all
#SBATCH --output=all_%j.out
#SBATCH --error=all_%j.err
#SBATCH --time=02:00:00
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=16
#SBATCH --cpus-per-task=1
#SBATCH --mem=32G
#SBATCH --partition=compute

module purge
module load intel/mpi4

SIZES="200 400 800 1600 2000"
PROCS_LIST="1 2 4 8"
EXE=./matrix_mpi
BENCH=benchmark.csv

# ---- генерация всех матриц ----
python gen_all.py

# ---- очистка бенчмарка ----
rm -f "$BENCH"

# ---- двойной цикл ----
for N in $SIZES; do
    D="data/N_${N}"
    echo "=============================================="
    echo " Размер: $N x $N"
    echo "=============================================="

    for P in $PROCS_LIST; do
        echo "--- N=$N, procs=$P ---"
        mpirun -np "$P" "$EXE" \
            "$D/matrix_a.txt" \
            "$D/matrix_b.txt" \
            "$D/matrix_result.txt" \
            "$BENCH"
        if [ $? -ne 0 ]; then
            echo "ОШИБКА: N=$N, procs=$P"
        fi
    done
done

echo "=== Готово. Результаты в $BENCH ==="
cat "$BENCH"