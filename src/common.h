// FILE: src/common.h
#ifndef COMMON_H
#define COMMON_H

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>

typedef struct {
    int n;
    int p;
    int trial;
    char *out_csv;
} opts_t;

static inline double get_time() {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static inline double* alloc_matrix(int n) {
    double *A = (double*)malloc((size_t)n * n * sizeof(double));
    if (!A) { fprintf(stderr, "malloc failed\n"); exit(1); }
    return A;
}

static inline void init_matrix(double *A, int n) {
    for (int i = 0; i < n * n; i++) {
        A[i] = (double)rand() / RAND_MAX;
    }
}

static inline int verify_result(double *A, double *B, double *C, int n) {
    int err = 0;
    srand(time(NULL));
    for (int k = 0; k < 5; k++) {
        int r = rand() % n;
        int c = rand() % n;
        double val = 0.0;
        for (int i = 0; i < n; i++) val += A[r * n + i] * B[i * n + c];
        if (fabs(val - C[r * n + c]) > 1e-5) {
            printf("FAIL: C[%d][%d] differs: expected %f, got %f\n", r, c, val, C[r * n + c]);
            err = 1;
        }
    }
    if (!err) printf("PASS: spot-check OK\n");
    return err;
}

static inline void append_csv(const char *path, const char *impl, int n, int p, int trial, double t_total, double t_bcast, double t_scatter, double t_comp, double t_gather) {
    FILE *f = fopen(path, "a+");
    if (!f) return;
    fseek(f, 0, SEEK_END);
    if (ftell(f) == 0) {
        fprintf(f, "impl,n,p,trial,t_total,t_bcast,t_scatter,t_comp,t_gather\n");
    }
    fprintf(f, "%s,%d,%d,%d,%f,%f,%f,%f,%f\n", impl, n, p, trial, t_total, t_bcast, t_scatter, t_comp, t_gather);
    fclose(f);
}

static inline void parse_args(int argc, char **argv, opts_t *opts) {
    opts->n = 256;
    opts->p = 1;
    opts->trial = 1;
    opts->out_csv = "results/results.csv";
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "-n") == 0 && i+1 < argc) opts->n = atoi(argv[++i]);
        else if (strcmp(argv[i], "-p") == 0 && i+1 < argc) opts->p = atoi(argv[++i]);
        else if (strcmp(argv[i], "-t") == 0 && i+1 < argc) opts->trial = atoi(argv[++i]);
        else if (strcmp(argv[i], "-o") == 0 && i+1 < argc) opts->out_csv = argv[++i];
    }
}

#endif
