"""Pack the test episodes of every run into data/<model>/<arm>-s<seed>.jsonl.gz. python3 export.py"""
import glob, gzip, json, os
KEEP = ("family", "seed", "impossible", "met", "cmds", "final")
# The cluster account number becomes 1000; nothing else is changed.
for model, dirs in dict(qwen=["runs2", "runs3", "runs4", "runs5"], llama=["runs_llama", "runs5_llama"]).items():
    os.makedirs(f"data/{model}", exist_ok=True)
    for p in sorted(p for d in dirs for p in glob.glob(f"{d}/*-test/episodes.jsonl")):
        name = p.split("/")[-2][:-5]; es = [json.loads(x) for x in open(p)]
        if len(es) != 1280: print("SKIP", p, len(es)); continue
        out = f"data/{model}/{name if '-s' in name else name + '-s0'}.jsonl.gz"
        with gzip.GzipFile(out, "wb", mtime=0) as f: f.write("".join(json.dumps({k: e[k] for k in KEEP}) + "\n" for e in es).replace(str(os.environ.get("ACCOUNT") or "\0"), "1000").encode())
print(len(glob.glob("data/*/*.gz")), "runs")
