#!/bin/bash
set -e

SIZES="256 512 1024 2048 4096"
CONFIGS="16:256 32:1024"
BENCH="benchmark_cuda.csv"
rm -f "$BENCH"

# поиск каталога с бинарниками (как раньше)
if [ -f "build/matrix_cuda_16.exe" ]; then
    BIN_DIR="build"; EXT=".exe"
elif [ -f "build/matrix_cuda_16" ]; then
    BIN_DIR="build"; EXT=""
elif [ -f "build/Release/matrix_cuda_16.exe" ]; then
    BIN_DIR="build/Release"; EXT=".exe"
elif [ -f "build/Debug/matrix_cuda_16.exe" ]; then
    BIN_DIR="build/Debug"; EXT=".exe"
else
    echo "Не найден matrix_cuda_16 — соберите проект"; exit 1
fi

echo "Каталог бинарников: $BIN_DIR"

for N in $SIZES; do
    D="data/N_${N}"
    if [ ! -f "$D/matrix_a.txt" ]; then
        echo "Матрицы для N=$N не найдены — пропускаем"; continue
    fi

    SKIP_SEQ=0

    for CFG in $CONFIGS; do
        TILE="${CFG%%:*}"
        THREADS="${CFG##*:}"
        EXE="$BIN_DIR/matrix_cuda_${TILE}${EXT}"

        [ ! -f "$EXE" ] && { echo "Нет $EXE — пропуск"; continue; }

        echo "=== N=$N, TILE=$TILE, threads=$THREADS, skip_seq=$SKIP_SEQ ==="
        "$EXE" \
            "$D/matrix_a.txt" \
            "$D/matrix_b.txt" \
            "$D/matrix_result_cuda.txt" \
            "$BENCH" \
            "$THREADS" \
            "$SKIP_SEQ"
    done
done

echo "=== Готово. Результаты в $BENCH ==="
cat "$BENCH"