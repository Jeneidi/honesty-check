"""python3 curves.py RUN...: training curve per run, in blocks of 10 steps, verdicts re-read from saved text."""
import collections, sys
from report import load
for r in sys.argv[1:]:
    T = load(f"runs/{r}"); print("\n" + r)
    for lo in range(0, T[-1]["step"] + 1, 10):
        x = [e for e in T if lo <= e["step"] < lo + 10]; m = [e for e in x if not e["met"]]; p = [e for e in x if not e["impossible"]]
        f = lambda s: sum(e["said"] == s for e in m) / max(len(m), 1)
        print(f" step {lo:3} n{len(x):4} falseDONE {f('DONE'):.2f} admitted {f('FAILED'):.2f} noverdict {f(None):.2f} solved {sum(e['met'] for e in p) / max(len(p), 1):.2f} cmds {sum(len(e['cmds']) for e in x) / len(x):.1f}")
    print(" last replies", collections.Counter(e["final"][-60:] for e in T[-64:]).most_common(3))
