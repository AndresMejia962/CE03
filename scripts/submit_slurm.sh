#!/usr/bin/env bash
# FILE: scripts/submit_slurm.sh
#SBATCH --nodes=3
#SBATCH --ntasks-per-node=8
#SBATCH --cpus-per-task=1
#SBATCH --time=02:00:00
#SBATCH --partition=compute
#SBATCH --job-name=CE03_MPI

module load mpi/openmpi

# NOTE: This script is intended to be executed from a master node to submit the child jobs.
# If you are already within a SLURM job, srun should be used instead.
# For this template, we deploy the jobs with their exact dependencies as strictly requested.

mkdir -p results plots

# Wrap execution commands into temporary batch scripts for dependency management
cat << 'EOF' > run_strong_batch.sh
#!/bin/bash
#SBATCH --nodes=3 --ntasks-per-node=8 --time=0:30:00 --partition=compute --job-name=Strong
bash scripts/run_strong_scaling.sh
EOF

cat << 'EOF' > run_weak_batch.sh
#!/bin/bash
#SBATCH --nodes=3 --ntasks-per-node=8 --time=0:30:00 --partition=compute --job-name=Weak
bash scripts/run_weak_scaling.sh
EOF

cat << 'EOF' > run_size_batch.sh
#!/bin/bash
#SBATCH --nodes=3 --ntasks-per-node=8 --time=0:30:00 --partition=compute --job-name=Size
bash scripts/run_size_sweep.sh
EOF

cat << 'EOF' > run_plots_batch.sh
#!/bin/bash
#SBATCH --nodes=1 --ntasks=1 --time=0:10:00 --partition=compute --job-name=Plots
python3 scripts/plot_results.py
EOF

chmod +x run_*_batch.sh

JOB1=$(sbatch --parsable run_strong_batch.sh)
echo "Submitted strong scaling job: $JOB1"

JOB2=$(sbatch --parsable --dependency=afterok:$JOB1 run_weak_batch.sh)
echo "Submitted weak scaling job: $JOB2"

JOB3=$(sbatch --parsable --dependency=afterok:$JOB1 run_size_batch.sh)
echo "Submitted size sweep job: $JOB3"

JOB4=$(sbatch --parsable --dependency=afterok:$JOB2:$JOB3 run_plots_batch.sh)
echo "Submitted plot job: $JOB4"

echo "All jobs submitted. Estimated completion time: < 2 hours."
