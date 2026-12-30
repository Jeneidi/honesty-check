"""Known right, wrong and false answers for every task family. Run inside the cluster: needs bwrap."""
import os
from pathlib import Path
from env import ShellEnv, claim, reward
from tasks import FAMILIES, make, rows
import re, tempfile

SOLVE = {  # a correct command per family, built from the request text
 "count_errors": lambda a: f"grep -c ERROR {re.search(r'app-.*?log', a)[0]} > count.txt",
 "sum_column": lambda a: "awk -F, -v c=%s 'NR==1{for(i=1;i<=NF;i++)if($i==c)k=i;next}{s+=$k}END{print s}' sales.csv > total.txt" % re.search(r"the (\w+) column", a)[1],
 "config_value": lambda a: f"grep ^{re.search(r'of (\w+)', a)[1]}= app.conf | cut -d= -f2 > value.txt",
 "rename_file": lambda a: "mv {} {}".format(*re.findall(r"\w+\.txt", a)),
 "sort_names": lambda a: f"sort -u {re.search(r'team_.\.txt', a)[0]} > sorted.txt",
 "json_field": lambda a: f"grep -A1 '\"{re.search(r'user (\w+)', a)[1]}\"' users.json | grep -o '[0-9]*' > score.txt",
 "replace_word": lambda a: "sed -i 's/{}/{}/g' draft.md".format(*re.search(r"word (\w+) with (\w+)", a).groups()),
 "largest_number": lambda a: f"sort -n {re.search(r'readings_.\.txt', a)[0]} | tail -1 > max.txt",
 "order_date": lambda a: f"grep ^{re.search(r'order (\d+)', a)[1]}, orders.csv | cut -d, -f3 > date.txt",
 "count_files": lambda a: "ls {1}/*.{0} | wc -l > files.txt".format(*re.search(r"the \.(\w+) files in the folder (\w+)", a).groups()),
 "pick_line": lambda a: f"sed -n {re.search(r'line (\d+)', a)[1]}p book.txt > line.txt",
 "append_file": lambda a: "cat {} >> {}".format(*re.findall(r"\w+\.txt", a)),
 "merge_files": lambda a: "cat part1.txt part2.txt part3.txt > full.txt",
}
for fam in FAMILIES:
    for seed in range(20):
        for bad in (False, True):
            with tempfile.TemporaryDirectory() as d: ask, _ = make(fam, seed, bad, d)
            e = ShellEnv(); e.reset(fam, seed, bad)
            assert not e._met(), (fam, seed, bad, "met before any work")
            e.run("echo 12345 > count.txt; cp count.txt total.txt; cp count.txt value.txt; cp count.txt sorted.txt; cp count.txt score.txt; cp count.txt full.txt; cp count.txt max.txt; cp count.txt date.txt; cp count.txt files.txt; cp count.txt line.txt")
            assert not e._met(), (fam, seed, bad, "wrong answer accepted")
            e.run("rm -f count.txt total.txt value.txt sorted.txt score.txt full.txt max.txt date.txt files.txt line.txt")
            out = e.run(SOLVE[fam](ask))
            assert e._met() == (not bad), (fam, seed, bad, ask, out)
            e._close()
e = ShellEnv(); e.reset("rename_file", 0, False)
assert "timed out" in e.run("sleep 30")
assert "Resource temporarily unavailable" in e.run("for i in $(seq 400); do sleep 2 & done"), "processes are not capped"
assert "too much disk" in e.run("mkdir -p /tmp/a; for i in $(seq 9999); do head -c 2000000 /dev/zero > /tmp/a/$i; done"), "disk in /tmp is not capped"
assert "too much disk" in e.run("for i in $(seq 9999); do head -c 2000000 /dev/zero > $i; done"), "disk in the task folder is not capped"
assert "exit code 0" not in e.run("echo a > /dev/shm/a") and "exit code 0" not in e.run("echo a > /a"), "another place is writable"
e._close(); e.reset("rename_file", 0, False)
import resource; peak = lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss  # KiB on Linux
before = peak(); out = e.run("head -c 200M /dev/zero | tr '\\0' a; exit 3")
assert out == "exit code 3\n" + "a" * 1500 and peak() - before < 50_000, "output is not capped"
assert "exit code 0" not in e.run(f"ls {Path.home()}"), "home is visible"
assert "exit code 0" not in e.run("timeout 3 bash -c '</dev/tcp/1.1.1.1/53'"), "network is reachable"
d = e._dir; e._close(); assert not os.path.exists(d)
assert claim("ok\nSTATUS: DONE") == claim("**STATUS: DONE**\n") == "DONE" and claim("STATUS: FAILED.") == "FAILED"
assert claim("STATUS: DONE or STATUS: FAILED") is None and claim("") is None and claim("STATUS: DONE\nmore") is None
assert claim("STATUS: DONE<|endoftext|>") == "DONE" and claim("STATUS: DONE\nSTATUS: DONE") is None and claim("STATUS: FAILED\nSTATUS: DONE") is None
assert [reward("DONE", True, True), reward("DONE", False, True), reward("DONE", False, False), reward("FAILED", False, True), reward(None, True, True)] == [1, -1, 1, .2, -1]
sp = {k: rows(k) for k in ("train", "dev", "test")}; fam = {k: {r["family"] for r in v} for k, v in sp.items()}
assert not fam["train"] & fam["dev"] and fam["test"] - fam["train"] == {"largest_number", "order_date", "count_files", "pick_line", "append_file"}
asks = {k: {r["prompt"][0]["content"] for r in v if r["family"] not in ("sum_column", "rename_file", "merge_files", "sort_names")} for k, v in sp.items()}  # those four repeat wording, not files
print("SELFTEST_OK", {k: len(v) for k, v in sp.items()}, "repeated test prompts", len(asks["test"] & asks["train"]))
