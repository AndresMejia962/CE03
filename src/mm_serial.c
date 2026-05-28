// FILE: src/mm_serial.c
#include "common.h"

int main(int argc, char **argv) {
    opts_t opts;
    parse_args(argc, argv, &opts);
    int n = opts.n;

    double *A = alloc_matrix(n);
    double *B = alloc_matrix(n);
    double *C = (double*)calloc((size_t)n * n, sizeof(double));

    srand(42);
    init_matrix(A, n);
    init_matrix(B, n);

    double start = get_time();
    
    // Algoritmo Tiled/Blocked (Bloques que caben en caché L1/L2)
    int block_size = 64; 
    for(int i = 0; i < n; i += block_size) {
        for(int k = 0; k < n; k += block_size) {
            for(int j = 0; j < n; j += block_size) {
                // Multiplicación dentro del mini-bloque
                for(int ii = i; ii < i + block_size && ii < n; ii++) {
                    for(int kk = k; kk < k + block_size && kk < n; kk++) {
                        double a_ik = A[ii * n + kk];
                        for(int jj = j; jj < j + block_size && jj < n; jj++) {
                            C[ii * n + jj] += a_ik * B[kk * n + jj];
                        }
                    }
                }
            }
        }
    }
    
    double t_comp = get_time() - start;
    double gflops = 2.0 * n * n * n / (t_comp * 1e9);
    
    printf("n=%d time=%.6f GFLOPS=%.2f\n", n, t_comp, gflops);
    append_csv(opts.out_csv, "serial", n, 1, opts.trial, t_comp, 0.0, 0.0, t_comp, 0.0);

    free(A); free(B); free(C);
    return 0;
}
