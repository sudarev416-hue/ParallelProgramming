export module matrix_multiply;

import std;

using namespace std;

using Matrix = vector<vector<int>>;

export Matrix multiplySequential(const Matrix& A, const Matrix& B) {
    size_t N = A.size();
    Matrix C(N, vector<int>(N, 0));

    for (size_t i = 0; i < N; ++i) {
        for (size_t t = 0; t < N; ++t) {
            int a = A[i][t];
            if (a == 0) continue;
            for (size_t j = 0; j < N; ++j)
                C[i][j] += a * B[t][j];
        }
    }
    return C;
}

export Matrix multiplyParallel(const Matrix& A, const Matrix& B,
                        unsigned numThreads = 0) {
    size_t N = A.size();
    Matrix C(N, vector<int>(N, 0));

    if (numThreads == 0)
        numThreads = max(1u, thread::hardware_concurrency());

    numThreads = (unsigned)min<size_t>(numThreads, N);
    if (numThreads <= 1)
        return multiplySequential(A, B);

    vector<thread> workers;
    workers.reserve(numThreads);

    size_t chunk = (N + numThreads - 1) / numThreads;

    auto worker = [&](size_t rowBegin, size_t rowEnd) {
        for (size_t i = rowBegin; i < rowEnd; ++i) {
            for (size_t t = 0; t < N; ++t) {
                int a = A[i][t];
                if (a == 0) continue;
                for (size_t j = 0; j < N; ++j)
                    C[i][j] += a * B[t][j];
            }
        }
    };

    for (unsigned w = 0; w < numThreads; ++w) {
        size_t rowBegin = w * chunk;
        size_t rowEnd   = min(N, rowBegin + chunk);
        if (rowBegin >= rowEnd) break;
        workers.emplace_back(worker, rowBegin, rowEnd);
    }

    for (auto& th : workers)
        th.join();

    return C;
}