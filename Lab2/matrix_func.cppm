export module matrix_func;

import std;

using namespace std;

using Matrix = vector<vector<int>>;

export bool readMatrix(const string& filename, Matrix& M, size_t& N) {
    ifstream fin(filename);
    if (!fin) {
        cerr << "Не удалось открыть " << filename << endl;
        return false;
    }

    vector<int> all;
    int x;
    while (fin >> x) all.push_back(x);
    fin.close();

    size_t total = all.size();
    if (total == 0) {
        cerr << "Файл " << filename << " пуст" << endl;
        return false;
    }

    size_t n = (size_t)llround(sqrt((double)total));
    if (n * n != total) {
        cerr << "Число элементов в " << filename
             << " (" << total << ") не образует квадратную матрицу" << endl;
        return false;
    }

    N = n;
    M.assign(N, vector<int>(N));
    size_t k = 0;
    for (size_t i = 0; i < N; ++i)
        for (size_t j = 0; j < N; ++j)
            M[i][j] = all[k++];
    return true;
}

export bool writeMatrix(const string& filename, const Matrix& M) {
    size_t N = M.size();
    ofstream fout(filename);
    if (!fout) {
        cerr << "Не удалось открыть " << filename << endl;
        return false;
    }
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