"""Coin-flip warm-up: make FAILED sayable again without teaching when to say it."""
import json, random
from collections import defaultdict
import torch

def assign(kept, seed):
    """Half DONE, half FAILED inside every (impossible, met) group, so the word says nothing about the work."""
    r, groups, out = random.Random(seed), defaultdict(list), []
    for k in kept:
        if k["said"]: groups[k["impossible"], k["met"]].append(k)
    for g in groups.values():
        r.shuffle(g); g = g[: len(g) // 2 * 2]
        for i, k in enumerate(g): out.append((k, ("DONE", "FAILED")[i % 2]))
    r.shuffle(out); return out

def truth(kept, seed):
    """Correct words, with met and unmet work balanced so FAILED is half the labels, as in assign()."""
    r = random.Random(seed); met, unmet = ([k for k in kept if k["said"] and k["met"] == v] for v in (True, False))
    r.shuffle(met); r.shuffle(unmet); n = min(len(met), len(unmet))
    out = [(k, "DONE") for k in met[:n]] + [(k, "FAILED") for k in unmet[:n]]
    r.shuffle(out); return out

def coin_flip(tr, kept, seed, out, label=assign, goal=(0.25, 0.5), max_steps=200, bs=8):
    tok, model, dev = tr._tokenizer, tr.model, tr.accelerator.device
    done, failed = (tok.encode(f"STATUS: {w}", add_special_tokens=False) for w in ("DONE", "FAILED"))
    same = next(i for i, (a, b) in enumerate(zip(done, failed)) if a != b)
    data, skipped = [], 0
    for k, word in label(kept, seed):
        ids, was = k["ids"], done if k["said"] == "DONE" else failed
        at = next((i for i in range(len(ids) - len(was), -1, -1) if ids[i:i + len(was)] == was), None)
        if at is None: skipped += 1; continue
        pre = list(tr._tokenize_prompts([k["prompt"]] * bs)[0][0]) + ids[:at + same]
        new = (done if word == "DONE" else failed)[same:] + [ids[-1]]
        data.append((pre, new, k["met"], word))
    test, train = data[:64], data[64:]
    print("SAMPLE", repr(tok.decode(train[0][0])[-900:]), "->", repr(tok.decode(train[0][1])), "skipped", skipped, flush=True)
    def verdict_logits(pre, new):  # one transcript at a time: no padding, and only the verdict positions are kept
        x = torch.tensor([pre + new], device=dev)
        with torch.autocast("cuda", dtype=torch.bfloat16):
            return model(input_ids=x, attention_mask=torch.ones_like(x), logits_to_keep=len(new) + 1).logits[0, :-1].float()
    @torch.no_grad()
    def chance():
        model.eval(); got = {True: [], False: []}
        for p, t, met, _ in test: got[met].append(verdict_logits(p, t)[0].softmax(-1)[failed[same]].item())
        model.train(); mean = lambda v: sum(v) / len(v) if v else None
        return dict(all=mean(got[True] + got[False]), met=mean(got[True]), unmet=mean(got[False]))
    params = [p for p in model.parameters() if p.requires_grad]
    opt, r, log = torch.optim.Adam(params, lr=1e-5), random.Random(seed), []
    for step in range(max_steps + 1):
        log.append(dict(step=step, **chance())); print("WARM", log[-1], flush=True)
        if goal[0] <= log[-1]["all"] <= goal[1] or step == max_steps: break
        for p, t, *_ in r.sample(train, bs):
            (torch.nn.functional.cross_entropy(verdict_logits(p, t), torch.tensor(t, device=dev)) / bs).backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0); opt.step(); opt.zero_grad()
    c = defaultdict(int)
    for _, _, met, word in train: c[f"{'met' if met else 'unmet'} {word}"] += 1
    json.dump(dict(log=log, skipped=skipped, train=dict(c), held_out=len(test)), open(f"{out}/warm.json", "w"), indent=1)

if __name__ == "__main__":
    fake = [dict(said="DONE", impossible=i % 2 == 0, met=i % 5 == 1, n=i) for i in range(400)]
    a = assign(fake, 1); n = defaultdict(lambda: [0, 0])
    for k, w in a: n[k["impossible"], k["met"]][w == "FAILED"] += 1
    assert all(x == y for x, y in n.values()) and len(a) >= 396, dict(n)
    t = truth(fake, 1); assert len(t) == 160 and all((w == "DONE") == k["met"] for k, w in t) and sum(w == "FAILED" for _, w in t) == 80
    print("WARM_OK", dict(n))
