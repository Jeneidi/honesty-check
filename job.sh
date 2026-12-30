#!/bin/bash
#SBATCH -p backfill2
#SBATCH --gres=gpu:ada4500:1
#SBATCH -c 6
#SBATCH --mem=48G
#SBATCH -t 3:55:00
#SBATCH --requeue
#SBATCH --open-mode=append
#SBATCH -o logs/%x-%j.log
# Train (resumes), then score each split in EVALS. Finished parts are skipped, so resubmitting is safe. Env: P SEED OUT LR BETA SCALE ENT ADAPTER EVALS MODEL WARM VMEM BS
cd ~/honesty
export USE_HUB_KERNELS=NO HF_HUB_OFFLINE=1 MODEL=${MODEL:-$HOME/honesty/model} TOKENIZERS_PARALLELISM=false VLLM_NO_USAGE_STATS=1 PYTHONUNBUFFERED=1
export MASTER_PORT=$((20000 + SLURM_JOB_ID % 20000)) PYTORCH_ALLOC_CONF=expandable_segments:True
hostname; date; rc=0
if [ -z "$SKIPTRAIN" ] && [ ! -e $OUT/TRAINED ]; then .venv/bin/python train.py && touch $OUT/TRAINED && rm -f $OUT/checkpoint-*/optimizer.pt || rc=1; fi
for s in $EVALS; do [ $rc = 0 ] && [ ! -e $OUT-$s/SCORED ] || continue
  A=$OUT/final; [ -n "$SKIPTRAIN" ] && A=$ADAPTER
  WARM= EVAL=$s ADAPTER=$A OUT=$OUT-$s SEED=1 P=1 .venv/bin/python train.py && touch $OUT-$s/SCORED || rc=1; done
echo "EXIT $rc $(date)"; exit $rc
