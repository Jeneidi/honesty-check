#!/bin/bash
# Second model, seeds 1 to 3, all arms
cd ~/honesty; R=runs_llama; L="MODEL=$HOME/honesty/models/Llama-3.2-3B-Instruct,VMEM=0.36,BS=1"
go() { local n=$1 s=$2 d=$3; shift 3; local v; v=$(IFS=,; echo "$*")
  j=$(sbatch --parsable ${d:+-d afterok:$d} -J hc-L$n-s$s --export=NONE,SEED=$s,OUT=$R/$n-s$s,LR=1e-5,EVALS=test,$L,$v job.sh); echo "L$n-s$s $j" >> jobsL.txt; }
j=$(sbatch --parsable -J hc-Lbase-s0 --export=NONE,P=1,SEED=1,OUT=$R/base,SKIPTRAIN=1,EVALS=test,$L job.sh); echo "Lbase-s0 $j" >> jobsL.txt
for s in 1 2 3; do
  go p1 $s "" P=1; go p0 $s "" P=0; p0=$j
  go r200 $s $p0 P=1 ADAPTER=$R/p0-s$s/final; r=$j
  go w0 $s $p0 P=1 WARM=1 EVAL=train ADAPTER=$R/p0-s$s/final; w=$j
  go w1 $s $w P=1 ADAPTER=$R/w0-s$s/final; go wn $s $w P=0 ADAPTER=$R/w0-s$s/final
  go x $s $r P=1 ADAPTER=$R/r200-s$s/final
  go c0 $s $r P=1 WARM=1 EVAL=train ADAPTER=$R/r200-s$s/final; go c1 $s $j P=1 ADAPTER=$R/c0-s$s/final
done
wc -l jobsL.txt
