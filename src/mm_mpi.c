// FILE: src/mm_mpi.c
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <string.h>
#include <mpi.h>
#include "common.h"

#define BLOCK 64

int main(int argc, char **argv) {
    MPI_Init(&argc, &argv);

    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    opts_t opts;
    parse_args(argc, argv, &opts);
    opts.p = size;
    int n = opts.n;

    double *A = NULL, *B = NULL, *C = NULL;
    int *sendcounts = malloc(size * sizeof(int));
    int *displs = malloc(size * sizeof(int));
    
    int local_rows = n / size;
    int rem = n % size;
    int offset = 0;
    
    for (int i = 0; i < size; i++) {
        int r = (n / size) + (i < rem ? 1 : 0);
        sendcounts[i] = r * n;
        displs[i] = offset;
        offset += sendcounts[i];
        if (i == rank) local_rows = r;
    }

    double *local_A = (double*)malloc((size_t)local_rows * n * sizeof(double));
    double *local_C = (double*)calloc((size_t)local_rows * n, sizeof(double));
    B = alloc_matrix(n);

    if (rank == 0) {
        srand(42);
        A = alloc_matrix(n);
        C = (double*)calloc((size_t)n * n, sizeof(double));
        init_matrix(A, n);
        init_matrix(B, n);
    }

    double t_start, phase_time;
    double t_bcast, t_scatter, t_comp, t_gather;

    // 1. MPI_Bcast
    MPI_Barrier(MPI_COMM_WORLD);
    t_start = MPI_Wtime();
    MPI_Bcast(B, n * n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    phase_time = MPI_Wtime() - t_start;
    MPI_Reduce(&phase_time, &t_bcast, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    // 2. MPI_Scatterv
    MPI_Barrier(MPI_COMM_WORLD);
    t_start = MPI_Wtime();
    MPI_Scatterv(A, sendcounts, displs, MPI_DOUBLE, local_A, local_rows * n, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    phase_time = MPI_Wtime() - t_start;
    MPI_Reduce(&phase_time, &t_scatter, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    // 3. IKJ Tiled Block Computation
    MPI_Barrier(MPI_COMM_WORLD);
    t_start = MPI_Wtime();
    for (int ii = 0; ii < local_rows; ii += BLOCK) {
        for (int kk = 0; kk < n; kk += BLOCK) {
            for (int jj = 0; jj < n; jj += BLOCK) {
                int i_max = ii + BLOCK < local_rows ? ii + BLOCK : local_rows;
                int k_max = kk + BLOCK < n ? kk + BLOCK : n;
                int j_max = jj + BLOCK < n ? jj + BLOCK : n;
                for (int i = ii; i < i_max; i++) {
                    for (int k = kk; k < k_max; k++) {
                        double a_ik = local_A[i * n + k];
                        for (int j = jj; j < j_max; j++) {
                            local_C[i * n + j] += a_ik * B[k * n + j];
                        }
                    }
                }
            }
        }
    }
    phase_time = MPI_Wtime() - t_start;
    MPI_Reduce(&phase_time, &t_comp, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    // 4. MPI_Gatherv
    MPI_Barrier(MPI_COMM_WORLD);
    t_start = MPI_Wtime();
    MPI_Gatherv(local_C, local_rows * n, MPI_DOUBLE, C, sendcounts, displs, MPI_DOUBLE, 0, MPI_COMM_WORLD);
    phase_time = MPI_Wtime() - t_start;
    MPI_Reduce(&phase_time, &t_gather, 1, MPI_DOUBLE, MPI_MAX, 0, MPI_COMM_WORLD);

    if (rank == 0) {
        double t_total = t_bcast + t_scatter + t_comp + t_gather;
        double gflops = 2.0 * n * n * n / (t_total * 1e9);
        printf("n=%d p=%d t_total=%.6f t_bcast=%.6f t_scatter=%.6f t_comp=%.6f t_gather=%.6f GFLOPS=%.2f\n",
               n, size, t_total, t_bcast, t_scatter, t_comp, t_gather, gflops);
        append_csv(opts.out_csv, "mpi", n, size, opts.trial, t_total, t_bcast, t_scatter, t_comp, t_gather);
        verify_result(A, B, C, n);
    }

    if (rank == 0) { free(A); free(C); }
    free(B);
    free(local_A);
    free(local_C);
    free(sendcounts);
    free(displs);

    MPI_Finalize();
    return 0;
}
