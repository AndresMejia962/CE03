#!/usr/bin/env bash
# FILE: scripts/run_weak_scaling.sh
set -euo pipefail

mkdir -p results bin
make all

BASE_N=512
TRIALS=${TRIALS:-3}
P_VALS="3 6 12 24"
HOSTFILE="hostfile.example"
OUT_CSV="results/weak_scaling.csv"

echo "Running weak scaling..."

for p in $P_VALS; do
    # N_p = round(N_base * P^(1/3) / 64) * 64
    N=$(awk -v base=$BASE_N -v p=$p 'BEGIN { n = base * (p^(1.0/3.0)); print int(n/64 + 0.5) * 64}')
    for t in $(seq 1 $TRIALS); do
        echo "Running P=$p N=$N trial $t/$TRIALS..."
        mpirun --hostfile $HOSTFILE -np $p ./bin/mm_mpi -n $N -t $t -o $OUT_CSV
    done
done
