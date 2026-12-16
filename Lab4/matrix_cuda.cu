#include <cuda_runtime.h>
#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <cmath>
#include <iomanip>
#include <cstdlib>

using namespace std;

// ==================== Ядро CUDA с разделяемой памятью ====================
#ifndef TILE_SIZE
#define TILE_SIZE 16
#endif

__global__ void matMulTiled(const float* A, const float* B, float* C, int N) {
    __shared__ float As[TILE_SIZE][TILE_SIZE];
    __shared__ float Bs[TILE_SIZE][TILE_SIZE];

    int row = blockIdx.y * TILE_SIZE + threadIdx.y;
    int col = blockIdx.x * TILE_SIZE + threadIdx.x;

    float sum = 0.0f;

    for (int t = 0; t < (N + TILE_SIZE - 1) / TILE_SIZE; ++t) {
        int aCol = t * TILE_SIZE + threadIdx.x;
        int bRow = t * TILE_SIZE + threadIdx.y;

        if (row < N && aCol < N)
            As[threadIdx.y][threadIdx.x] = A[row * N + aCol];
        else
            As[threadIdx.y][threadIdx.x] = 0.0f;

        if (bRow < N && col < N)
            Bs[threadIdx.y][threadIdx.x] = B[bRow * N + col];
        else
            Bs[threadIdx.y][threadIdx.x] = 0.0f;

        __syncthreads();

        for (int k = 0; k < TILE_SIZE; ++k)
            sum += As[threadIdx.y][k] * Bs[k][threadIdx.x];

        __syncthreads();
    }

    if (row < N && col < N)
        C[row * N + col] = sum;
}

// ==================== Последовательное умножение (CPU, эталон) ====================
vector<float> multiplySequential(const vector<float>& A,
                                 const vector<float>& B,
                                 int N) {
    vector<float> C((size_t)N * N, 0.0f);

    for (int i = 0; i < N; ++i) {
        for (int t = 0; t < N; ++t) {
            float a = A[(size_t)i * N + t];
            if (a == 0.0f) continue;          // небольшая оптимизация
            for (int j = 0; j < N; ++j)
                C[(size_t)i * N + j] += a * B[(size_t)t * N + j];
        }
    }
    return C;
}

// ==================== Чтение матрицы ====================
bool readMatrix(const string& filename, vector<float>& M, int& N) {
    ifstream fin(filename.c_str());
    if (!fin) { cerr << "Не удалось открыть " << filename << endl; return false; }

    vector<float> all;
    float x;
    while (fin >> x) all.push_back(x);
    fin.close();

    size_t total = all.size();
    if (total == 0) { cerr << "Файл " << filename << " пуст" << endl; return false; }

    int n = (int)llround(sqrt((double)total));
    if ((size_t)n * n != total) {
        cerr << "Число элементов в " << filename
             << " не образует квадратную матрицу" << endl;
        return false;
    }

    N = n;
    M = all;
    return true;
}

// ==================== Запись матрицы ====================
bool writeMatrix(const string& filename, const vector<float>& M, int N) {
    ofstream fout(filename.c_str());
    if (!fout) { cerr << "Не удалось открыть " << filename << endl; return false; }

    for (int i = 0; i < N; ++i) {
        for (int j = 0; j < N; ++j) {
            if (j) fout << " ";
            fout << M[(size_t)i * N + j];
        }
        fout << "\n";
    }
    fout.close();
    return true;
}

// ==================== main ====================
int main(int argc, char** argv) {
    // Аргументы: <fileA> <fileB> <fileC> <benchFile> <threadsPerBlock> [skip_seq]
    const string fileA = (argc > 1) ? argv[1] : "matrix_a.txt";
    const string fileB = (argc > 2) ? argv[2] : "matrix_b.txt";
    const string fileC = (argc > 3) ? argv[3] : "matrix_result.txt";
    const string benchFile = (argc > 4) ? argv[4] : "benchmark_cuda.csv";
    int threadsPerBlock = (argc > 5) ? atoi(argv[5]) : TILE_SIZE;
    int skipSeq = (argc > 6) ? atoi(argv[6]) : 0;   // 1 = не считать seq (для больших N)

    int blockDim = (int)sqrt((double)threadsPerBlock);
    if (blockDim * blockDim != threadsPerBlock || blockDim > 32) {
        cerr << "threadsPerBlock должен быть квадратом целого (4, 9, 16, 25, 36...)" << endl;
        return 1;
    }

    vector<float> hA, hB;
    int N = 0;
    if (!readMatrix(fileA, hA, N)) return 1;
    if (!readMatrix(fileB, hB, N)) return 1;

    cout << "Размер матриц: " << N << " x " << N << endl;
    cout << "Конфигурация блока: " << blockDim << " x " << blockDim
         << " (" << threadsPerBlock << " потоков)" << endl;

    // ==================== Последовательная версия (CPU) ====================
    double seqMs = 0.0;
    vector<float> hCseq;

    if (!skipSeq) {
        cout << "\n[1] Последовательное умножение (CPU, эталон)..." << endl;
        clock_t t0 = clock();
        hCseq = multiplySequential(hA, hB, N);
        clock_t t1 = clock();
        seqMs = 1000.0 * (double)(t1 - t0) / CLOCKS_PER_SEC;
        cout << "    Время: " << fixed << setprecision(4) << seqMs << " мс" << endl;
    } else {
        cout << "\n[1] Последовательное умножение пропущено (skip_seq=1)" << endl;
    }

    // ==================== CUDA-версия ====================
    size_t bytes = (size_t)N * N * sizeof(float);

    float *dA, *dB, *dC;
    cudaMalloc(&dA, bytes);
    cudaMalloc(&dB, bytes);
    cudaMalloc(&dC, bytes);

    cudaMemcpy(dA, hA.data(), bytes, cudaMemcpyHostToDevice);
    cudaMemcpy(dB, hB.data(), bytes, cudaMemcpyHostToDevice);

    dim3 dimBlock(blockDim, blockDim);
    int gridDim = (N + blockDim - 1) / blockDim;
    dim3 dimGrid(gridDim, gridDim);

    cout << "\n[2] CUDA-умножение..." << endl;
    cout << "    Сетка блоков: " << gridDim << " x " << gridDim
         << " (" << gridDim * gridDim << " блоков)" << endl;

    // Прогрев
    matMulTiled<<<dimGrid, dimBlock>>>(dA, dB, dC, N);
    cudaDeviceSynchronize();

    cudaEvent_t start, stop;
    cudaEventCreate(&start);
    cudaEventCreate(&stop);

    const int REPS = 5;
    float totalMs = 0.0f;
    for (int r = 0; r < REPS; ++r) {
        cudaEventRecord(start, 0);
        matMulTiled<<<dimGrid, dimBlock>>>(dA, dB, dC, N);
        cudaEventRecord(stop, 0);
        cudaEventSynchronize(stop);
        float ms = 0.0f;
        cudaEventElapsedTime(&ms, start, stop);
        totalMs += ms;
    }
    float cudaMs = totalMs / REPS;
    cout << "    Время: " << fixed << setprecision(4) << cudaMs << " мс" << endl;

    cudaEventDestroy(start);
    cudaEventDestroy(stop);

    // ==================== Копирование результата ====================
    vector<float> hC((size_t)N * N);
    cudaMemcpy(hC.data(), dC, bytes, cudaMemcpyDeviceToHost);

    // ==================== Проверка корректности ====================
    bool equal = true;
    if (!skipSeq) {
        for (size_t i = 0; i < hC.size(); ++i) {
            if (fabs(hCseq[i] - hC[i]) > 1e-3f) {
                equal = false;
                cerr << "Несовпадение в элементе " << i
                     << ": seq=" << hCseq[i] << " cuda=" << hC[i] << endl;
                break;
            }
        }
        cout << "\n[3] Проверка: "
             << (equal ? "результаты совпадают" : "РЕЗУЛЬТАТЫ НЕ СОВПАДАЮТ")
             << endl;
    }

    // ==================== Сохранение результата ====================
    writeMatrix(fileC, hC, N);
    cout << "[4] Результат сохранён в " << fileC << endl;

    // ==================== Запись в бенчмарк ====================
    bool needHeader = true;
    {
        ifstream check(benchFile.c_str());
        if (check.good() && check.peek() != EOF) needHeader = false;
    }
    ofstream fout(benchFile.c_str(), ios::app);
    if (needHeader)
        fout << "matrix_size,block_size,threads_per_block,sequential_ms,cuda_ms,speedup\n";

    double speedup = (cudaMs > 0.0f) ? seqMs / cudaMs : 0.0;

    fout << N << "," << blockDim << "," << threadsPerBlock << ","
         << fixed << setprecision(4) << seqMs << ","
         << fixed << setprecision(4) << cudaMs << ","
         << fixed << setprecision(4) << speedup << "\n";
    fout.close();

    cout << "[5] Строка бенчмарка добавлена в " << benchFile << endl;

    // ==================== Итоговая сводка ====================
    cout << "\n===============================================\n";
    cout << " Итог:\n";
    cout << "   Размер:             " << N << " x " << N << "\n";
    cout << "   Блок:               " << blockDim << " x " << blockDim
         << " (" << threadsPerBlock << " потоков)\n";
    if (!skipSeq) {
        cout << "   Последовательно:    " << fixed << setprecision(4)
             << seqMs << " мс\n";
    }
    cout << "   CUDA:               " << fixed << setprecision(4)
         << cudaMs << " мс\n";
    if (!skipSeq) {
        cout << "   Ускорение:          " << fixed << setprecision(2)
             << speedup << "x\n";
    }
    cout << "===============================================\n";

    cudaFree(dA);
    cudaFree(dB);
    cudaFree(dC);

    return 0;
}