#!/usr/bin/env bash
# FILE: scripts/run_strong_scaling.sh
set -euo pipefail

mkdir -p results bin
make all

N=${N:-2048}
TRIALS=${TRIALS:-3}
P_VALS="3 6 12 24"
HOSTFILE="hostfile.example"
OUT_CSV="results/strong_scaling.csv"

echo "Running strong scaling..."

for t in $(seq 1 $TRIALS); do
    echo "Running serial N=$N trial $t/$TRIALS..."
    ./bin/mm_serial -n $N -t $t -o $OUT_CSV
done

for p in $P_VALS; do
    for t in $(seq 1 $TRIALS); do
        echo "Running P=$p N=$N trial $t/$TRIALS..."
        mpirun --hostfile $HOSTFILE -np $p ./bin/mm_mpi -n $N -t $t -o $OUT_CSV
    done
done
