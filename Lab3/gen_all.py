#!/usr/bin/env python
# -*- coding: utf-8 -*-
# gen_all.py — совместим с Python 2 и 3
import os
import random

SIZES = [100, 200, 400, 800]
SEED  = 42

def write_matrix(path, n, rng):
    with open(path, "w") as f:
        for _ in range(n):
            f.write(" ".join(str(rng.randint(0, 99)) for _ in range(n)))
            f.write("\n")

for n in SIZES:
    d = "data/N_%d" % n
    if not os.path.isdir(d):
        os.makedirs(d)
    rng = random.Random(SEED + n)
    write_matrix(os.path.join(d, "matrix_a.txt"), n, rng)
    write_matrix(os.path.join(d, "matrix_b.txt"), n, rng)
    print("Сгенерированы матрицы %dx%d в %s/" % (n, n, d))