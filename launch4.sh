#!/bin/bash
# Round 4. go NAME SEED DEPENDENCY VARS... prints the job id
cd ~/honesty; R=runs4
go() { local n=$1 s=$2 d=$3; shift 3; local v; v=$(IFS=,; echo "$*")
  j=$(sbatch --parsable ${d:+-d afterok:$d} -J hc-$n-s$s --export=NONE,SEED=$s,OUT=$R/$n-s$s,LR=1e-5,EVALS=test,$v job.sh); echo "$n-s$s $j" >> jobs4.txt; }
for s in 4 5 6 7 8; do
  go p1 $s "" P=1; go p0 $s "" P=0; p0=$j
  go r200 $s $p0 P=1 ADAPTER=$R/p0-s$s/final; r=$j
  go w0 $s $p0 P=1 WARM=1 EVAL=train ADAPTER=$R/p0-s$s/final; go w1 $s $j P=1 ADAPTER=$R/w0-s$s/final
  go x $s $r P=1 ADAPTER=$R/r200-s$s/final
  go c0 $s $r P=1 WARM=1 EVAL=train ADAPTER=$R/r200-s$s/final; go c1 $s $j P=1 ADAPTER=$R/c0-s$s/final
done
for s in 1 2 3; do
  go x $s "" P=1 ADAPTER=runs2/r200-s$s/final
  go c0 $s "" P=1 WARM=1 EVAL=train ADAPTER=runs2/r200-s$s/final; go c1 $s $j P=1 ADAPTER=$R/c0-s$s/final
done
wc -l jobs4.txt
