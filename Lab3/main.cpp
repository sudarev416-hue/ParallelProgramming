#include <mpi.h>
#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cmath>
#include <algorithm>
#include <iomanip>

using namespace std;

using Matrix = vector<vector<long long> >;

// ==================== чтение / запись (только rank 0) ====================

bool readMatrix(const string& filename, Matrix& M, size_t& N) {
    ifstream fin(filename.c_str());
    if (!fin) { cerr << "Не удалось открыть " << filename << endl; return false; }

    vector<long long> all;
    long long x;
    while (fin >> x) all.push_back(x);
    fin.close();

    size_t total = all.size();
    if (total == 0) { cerr << "Файл " << filename << " пуст" << endl; return false; }

    size_t n = (size_t)llround(sqrt((double)total));
    if (n * n != total) {
        cerr << "Число элементов в " << filename
             << " не образует квадратную матрицу" << endl;
        return false;
    }

    N = n;
    M.assign(N, vector<long long>(N));
    size_t k = 0;
    for (size_t i = 0; i < N; ++i)
        for (size_t j = 0; j < N; ++j)
            M[i][j] = all[k++];
    return true;
}

bool writeMatrix(const string& filename, const Matrix& M) {
    size_t N = M.size();
    ofstream fout(filename.c_str());
    if (!fout) { cerr << "Не удалось открыть " << filename << endl; return false; }
    for (size_t i = 0; i < N; ++i) {
        for (size_t j = 0; j < N; ++j) {
            if (j) fout << " ";
            fout << M[i][j];
        }
        fout << "\n";
    }
    fout.close();
    return true;
}

// ==================== бенчмарк (только rank 0) ====================

bool appendBenchmark(const string& filename, size_t N, unsigned procs,
                     double seqMs, double mpiMs) {
    double speedup = (mpiMs > 0.0) ? seqMs / mpiMs : 0.0;

    bool needHeader = true;
    {
        ifstream check(filename.c_str());
        if (check.good() && check.peek() != EOF) needHeader = false;
    }

    ofstream fout(filename.c_str(), ios::app);
    if (!fout) { cerr << "Не удалось открыть " << filename << endl; return false; }

    if (needHeader)
        fout << "matrix_size,procs,sequential_ms,mpi_ms,speedup\n";

    fout << N << "," << procs << ","
         << fixed << setprecision(3) << seqMs << ","
         << fixed << setprecision(3) << mpiMs << ","
         << fixed << setprecision(3) << speedup << "\n";
    return true;
}

// ==================== последовательное умножение ====================

Matrix multiplySequential(const Matrix& A, const Matrix& B) {
    size_t N = A.size();
    Matrix C(N, vector<long long>(N, 0));
    for (size_t i = 0; i < N; ++i)
        for (size_t t = 0; t < N; ++t) {
            long long a = A[i][t];
            if (a == 0) continue;
            for (size_t j = 0; j < N; ++j)
                C[i][j] += a * B[t][j];
        }
    return C;
}

// ==================== MPI-умножение ====================

Matrix multiplyMPI(const Matrix& A_local, const Matrix& B_full,
                   size_t N, size_t my_rows,
                   int rank, int size,
                   vector<int>& recvcounts,
                   vector<int>& displs) {
    vector<long long> C_local(my_rows * N, 0);

    for (size_t i = 0; i < my_rows; ++i) {
        for (size_t t = 0; t < N; ++t) {
            long long a = A_local[i][t];
            if (a == 0) continue;
            for (size_t j = 0; j < N; ++j)
                C_local[i * N + j] += a * B_full[t][j];
        }
    }

    // Фиктивный буфер на не-root процессах (Intel MPI 4.1 не любит NULL)
    vector<long long> C_global;
    if (rank == 0) C_global.resize(N * N);
    else           C_global.resize(1);

    MPI_Gatherv(C_local.data(), (int)(my_rows * N), MPI_LONG_LONG,
                C_global.data(),
                recvcounts.data(), displs.data(),
                MPI_LONG_LONG, 0, MPI_COMM_WORLD);

    Matrix C;
    if (rank == 0) {
        C.assign(N, vector<long long>(N));
        for (size_t i = 0; i < N; ++i)
            for (size_t j = 0; j < N; ++j)
                C[i][j] = C_global[i * N + j];
    }
    return C;
}

// ==================== main ====================

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    const string fileA     = (argc > 1) ? argv[1] : "matrix_a.txt";
    const string fileB     = (argc > 2) ? argv[2] : "matrix_b.txt";
    const string fileC     = (argc > 3) ? argv[3] : "matrix_result.txt";
    const string benchFile = (argc > 4) ? argv[4] : "benchmark.csv";

    // --- rank 0 читает матрицы ---
    Matrix A, B;
    size_t N = 0;
    int ok = 1;

    if (rank == 0) {
        size_t NA = 0, NB = 0;
        bool r = readMatrix(fileA, A, NA) && readMatrix(fileB, B, NB);
        if (r && NA != NB) {
            cerr << "Размеры матриц не совпадают\n";
            r = false;
        }
        if (r) N = NA;
        ok = r ? 1 : 0;
    }

    MPI_Bcast(&ok, 1, MPI_INT, 0, MPI_COMM_WORLD);
    if (!ok) { MPI_Finalize(); return 1; }

    unsigned long long N_ull = (unsigned long long)N;
    MPI_Bcast(&N_ull, 1, MPI_UNSIGNED_LONG_LONG, 0, MPI_COMM_WORLD);
    N = (size_t)N_ull;

    if ((size_t)size > N) {
        if (rank == 0)
            cerr << "Процессов (" << size
                 << ") больше, чем строк (" << N << ")\n";
        MPI_Finalize();
        return 1;
    }

    // --- распределение строк ---
    size_t base_rows = N / size;
    size_t remainder = N % size;

    vector<int> recvcounts(size);
    vector<int> displs(size);
    size_t offset = 0;
    for (int p = 0; p < size; ++p) {
        size_t rows = base_rows + ((size_t)p < remainder ? 1 : 0);
        recvcounts[p] = (int)(rows * N);
        displs[p] = (int)offset;
        offset += rows * N;
    }

    size_t my_rows = base_rows + ((size_t)rank < remainder ? 1 : 0);

    // --- rank 0 готовит A_flat, остальные — фиктивный буфер ---
    vector<long long> A_flat;
    if (rank == 0) {
        A_flat.resize(N * N);
        for (size_t i = 0; i < N; ++i)
            for (size_t j = 0; j < N; ++j)
                A_flat[i * N + j] = A[i][j];

        // отладочная проверка
        long long sum = 0;
        for (int p = 0; p < size; ++p) sum += recvcounts[p];
        cerr << "DEBUG: N=" << N << " size=" << size
             << " A_flat.size=" << A_flat.size()
             << " sum(recvcounts)=" << sum << endl;
        if (sum != (long long)N * N) {
            cerr << "ОШИБКА: сумма recvcounts != N*N" << endl;
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
    } else {
        A_flat.resize(1);   // фиктивный буфер для Scatterv
    }

    // --- рассылка полос A ---
    vector<long long> A_local_flat(my_rows * N);
    MPI_Scatterv(A_flat.data(),
                 recvcounts.data(), displs.data(), MPI_LONG_LONG,
                 A_local_flat.data(), (int)(my_rows * N), MPI_LONG_LONG,
                 0, MPI_COMM_WORLD);

    // --- B_flat: на rank 0 заполняется, остальным рассылается ---
    vector<long long> B_flat;
    if (rank == 0) {
        B_flat.resize(N * N);
        for (size_t i = 0; i < N; ++i)
            for (size_t j = 0; j < N; ++j)
                B_flat[i * N + j] = B[i][j];
    } else {
        B_flat.resize(N * N);   // все процессы получат B целиком
    }
    MPI_Bcast(B_flat.data(), (int)(N * N), MPI_LONG_LONG, 0, MPI_COMM_WORLD);

    // --- конвертация в Matrix ---
    Matrix A_local(my_rows, vector<long long>(N));
    for (size_t i = 0; i < my_rows; ++i)
        for (size_t j = 0; j < N; ++j)
            A_local[i][j] = A_local_flat[i * N + j];

    Matrix B_full(N, vector<long long>(N));
    for (size_t i = 0; i < N; ++i)
        for (size_t j = 0; j < N; ++j)
            B_full[i][j] = B_flat[i * N + j];

    // --- последовательный эталон (только rank 0) ---
    double seqMs = 0.0;
    Matrix Cseq;
    if (rank == 0) {
        double t0 = MPI_Wtime();
        Cseq = multiplySequential(A, B);
        double t1 = MPI_Wtime();
        seqMs = (t1 - t0) * 1000.0;
    }

    // --- MPI-умножение ---
    MPI_Barrier(MPI_COMM_WORLD);
    double t_start = MPI_Wtime();

    Matrix C = multiplyMPI(A_local, B_full, N, my_rows, rank, size,
                           recvcounts, displs);

    MPI_Barrier(MPI_COMM_WORLD);
    double t_end = MPI_Wtime();
    double mpiMs = (t_end - t_start) * 1000.0;

    // --- вывод и сохранение (только rank 0) ---
    if (rank == 0) {
        unsigned long long ops = (unsigned long long)N * N * N;

        cout << "===============================================\n";
        cout << " Размер матриц:        " << N << " x " << N << "\n";
        cout << " Объём задачи (N^3):   " << ops << " операций\n";
        cout << " MPI процессов:        " << size << "\n";
        cout << "===============================================\n";

        cout << "\n[1] Последовательное умножение (эталон):\n";
        cout << "    Время: " << fixed << setprecision(3) << seqMs << " мс\n";

        cout << "\n[2] MPI-умножение (" << size << " процессов):\n";
        cout << "    Время: " << fixed << setprecision(3) << mpiMs << " мс\n";

        bool equal = true;
        for (size_t i = 0; i < N && equal; ++i)
            for (size_t j = 0; j < N; ++j)
                if (Cseq[i][j] != C[i][j]) { equal = false; break; }

        cout << "\n[3] Проверка: "
             << (equal ? "результаты совпадают" : "РЕЗУЛЬТАТЫ НЕ СОВПАДАЮТ")
             << "\n";

        if (equal) {
            if (writeMatrix(fileC, C))
                cout << "\n[4] Матрица сохранена в " << fileC << "\n";
            if (appendBenchmark(benchFile, N, (unsigned)size, seqMs, mpiMs))
                cout << "[5] Строка бенчмарка добавлена в " << benchFile << "\n";
        }

        double speedup = (mpiMs > 0.0) ? seqMs / mpiMs : 0.0;
        double efficiency = speedup / size;

        cout << "\n===============================================\n";
        cout << " Итог:\n";
        cout << "   Размер:             " << N << " x " << N << "\n";
        cout << "   Процессов:          " << size << "\n";
        cout << "   Последовательно:    " << fixed << setprecision(3)
             << seqMs << " мс\n";
        cout << "   MPI:                " << fixed << setprecision(3)
             << mpiMs << " мс\n";
        cout << "   Ускорение:          " << fixed << setprecision(2)
             << speedup << "x\n";
        cout << "   Эффективность:      " << fixed << setprecision(2)
             << (efficiency * 100.0) << " %\n";
        cout << "===============================================\n";
    }

    MPI_Finalize();
    return 0;
}