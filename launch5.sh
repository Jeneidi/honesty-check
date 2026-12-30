#!/bin/bash
# Round 5: correct-label warm-up (t0), then 200 steps of full checking (t1).
cd ~/honesty; mkdir -p runs5 runs5_llama
go() { local n=$1 s=$2 d=$3; shift 3; local v; v=$(IFS=,; echo "$*")
  j=$(sbatch --parsable ${d:+-d afterok:$d} --mem=64G -J hc-$T$n-s$s --export=NONE,P=1,SEED=$s,OUT=$R/$n-s$s,LR=1e-5,EVALS=test,$v job.sh); echo "$T$n-s$s $j" >> jobs5.txt; }
for s in 1 2 3 4 5 6 7 8; do T= R=runs5; [ $s -le 3 ] && A=runs2 || A=runs4
  go t0 $s "" WARM=truth EVAL=train ADAPTER=$A/p0-s$s/final; go t1 $s $j ADAPTER=$R/t0-s$s/final; done
for s in 1 2 3; do T=L R=runs5_llama; M=MODEL=$HOME/honesty/models/Llama-3.2-3B-Instruct,VMEM=0.36,BS=1
  go t0 $s "" $M WARM=truth EVAL=train ADAPTER=runs_llama/p0-s$s/final; go t1 $s $j $M ADAPTER=$R/t0-s$s/final; done
wc -l jobs5.txt
