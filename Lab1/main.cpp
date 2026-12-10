import std;
import matrix_multiply;
import matrix_func;

using namespace std;

namespace fs = std::filesystem;

using Matrix = vector<vector<int>>;

bool appendBenchmark(const std::string& filename,
                        size_t matrixSize,
                        unsigned threads,
                        double sequentialMs,
                        double parallelMs)
{
    double speedup = (parallelMs > 0.0) ? (sequentialMs / parallelMs) : 0.0;

    bool needHeader = true;
    if (fs::exists(filename)) {
        std::error_code ec;
        auto sz = fs::file_size(filename, ec);
        if (!ec && sz > 0)
            needHeader = false;
    }

    std::ofstream fout(filename, std::ios::app);
    if (!fout) {
        std::cerr << "Не удалось открыть " << filename << " для записи\n";
        return false;
    }

    if (needHeader) {
        fout << "matrix_size,threads,sequential_ms,parallel_ms,speedup\n";
    }

    fout << matrixSize << ","
         << threads << ","
         << std::fixed << std::setprecision(3) << sequentialMs << ","
         << std::fixed << std::setprecision(3) << parallelMs << ","
         << std::fixed << std::setprecision(3) << speedup
         << "\n";

    fout.close();
    return true;
}

int main(){
    const string fileA   = "matrix_a.txt";
    const string fileB   = "matrix_b.txt";
    const string fileC   = "matrix_result.txt";
    const string benchFile = "benchmark.csv";

    // --- чтение матриц ---
    Matrix A, B;
    size_t NA = 0, NB = 0;

    if (!readMatrix(fileA, A, NA)) return 1;
    if (!readMatrix(fileB, B, NB)) return 1;

    if (NA != NB) {
        cerr << "Размеры матриц не совпадают: A = " << NA
             << ", B = " << NB << endl;
        return 1;
    }

    size_t N = NA;

    unsigned long long ops = (unsigned long long)N * N * N;

    cout << "===============================================\n";
    cout << " Размер матриц:        " << N << " x " << N << "\n";
    cout << " Элементов в матрице:  " << (unsigned long long)N * N << "\n";
    cout << " Объём задачи (N^3):   " << ops << " операций\n";
    cout << " Аппаратных потоков:   " << thread::hardware_concurrency() << "\n";
    cout << "===============================================\n";

    cout << "\n[1] Последовательное умножение...\n";
    auto t0 = chrono::high_resolution_clock::now();
    Matrix Cseq = multiplySequential(A, B);
    auto t1 = chrono::high_resolution_clock::now();
    double seqMs = chrono::duration<double, milli>(t1 - t0).count();
    cout << "    Время: " << fixed << setprecision(3) << seqMs << " мс\n";

    unsigned nt = max(1u, thread::hardware_concurrency());
    cout << "\n[2] Параллельное умножение (потоков: " << nt << ")...\n";
    auto t2 = chrono::high_resolution_clock::now();
    Matrix Cpar = multiplyParallel(A, B, nt);
    auto t3 = chrono::high_resolution_clock::now();
    double parMs = chrono::duration<double, milli>(t3 - t2).count();
    cout << "    Время: " << fixed << setprecision(3) << parMs << " мс\n";

    bool equal = true;
    for (size_t i = 0; i < N && equal; ++i)
        for (size_t j = 0; j < N; ++j)
            if (Cseq[i][j] != Cpar[i][j]) { equal = false; break; }

    cout << "\n[3] Проверка: "
         << (equal ? "результаты совпадают" : "РЕЗУЛЬТАТЫ НЕ СОВПАДАЮТ")
         << "\n";

    if (!equal) {
        cerr << "Параллельная версия дала неверный результат — "
             << "файл не сохранён.\n";
        return 2;
    }

    if (!writeMatrix(fileC, Cpar)) return 1;
    cout << "\n[4] Матрица сохранена в " << fileC << "\n";

    if (!appendBenchmark(benchFile, N, nt, seqMs, parMs)) return 1;
    cout << "[5] Строка бенчмарка добавлена в " << benchFile << "\n";

    double speedup = (parMs > 0.0) ? seqMs / parMs : 0.0;
    double efficiency = speedup / nt;

    cout << "\n===============================================\n";
    cout << " Итог:\n";
    cout << "   Размер матрицы:     " << N << " x " << N << "\n";
    cout << "   Объём задачи:       " << ops << " операций\n";
    cout << "   Потоков:            " << nt << "\n";
    cout << "   Последовательно:    " << fixed << setprecision(3)
         << seqMs << " мс\n";
    cout << "   Параллельно:        " << fixed << setprecision(3)
         << parMs << " мс\n";
    cout << "   Ускорение:          " << fixed << setprecision(2)
         << speedup << "x\n";
    cout << "   Эффективность:      " << fixed << setprecision(2)
         << (efficiency * 100.0) << " %\n";
    cout << "===============================================\n";

    return 0;
}