# CE03: Matrix Multiplication with MPI

Complete test framework for row-block MPI dense matrix multiplication. Includes experimental scripts, plotting utilities, and academic report template.

## Requirements
- GCC and OpenMPI (`mpicc`, `mpirun`)
- Python 3 with `matplotlib` and `pandas`

## Building
Run `make all` or just `make`.
To verify correct functionality across configured nodes, use `make check`.

## Running the Experiments
Configure your nodes in `hostfile.example`. 

1. `bash scripts/run_strong_scaling.sh`
2. `bash scripts/run_weak_scaling.sh`
3. `bash scripts/run_size_sweep.sh`

Data is generated in `results/`. Afterwards, execute:
`python3 scripts/plot_results.py`
to acquire all required analytical graphics inside `plots/`.
