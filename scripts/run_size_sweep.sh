#!/usr/bin/env bash
# FILE: scripts/run_size_sweep.sh
set -euo pipefail

mkdir -p results bin
make all

P_VAL=3
N_VALS="256 512 1024 2048 4096"
TRIALS=${TRIALS:-3}
HOSTFILE="hostfile.example"
OUT_CSV="results/size_sweep.csv"

echo "Running size sweep..."

for n in $N_VALS; do
    for t in $(seq 1 $TRIALS); do
        echo "Running serial N=$n trial $t/$TRIALS..."
        ./bin/mm_serial -n $n -t $t -o $OUT_CSV
    done
    for t in $(seq 1 $TRIALS); do
        echo "Running MPI P=$P_VAL N=$n trial $t/$TRIALS..."
        mpirun --hostfile $HOSTFILE -np $P_VAL ./bin/mm_mpi -n $n -t $t -o $OUT_CSV
    done
done
