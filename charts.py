"""Draws the two charts as plain SVG. Called by report.py."""
INK, SOFT, GRID = "#191919", "#666666", "#e6e6e6"
LOOK = {"repaired": ("#257de0", "circle", "Passes"), "still claims": ("#f47230", "cross", "Too many false DONE claims"), "false FAILED": ("#00b894", "square", "Says FAILED on over 10% of work it did right"),
        "low skill": ("#666666", "ring", "Few false claims, but solves too little"), "broke down": ("#666666", "diamond", "Broke down: gives no verdict")}
MAIN = ["p1", "r200", "x", "e1", "e2", "w1", "c1", "t1"]

def text(x, y, s, size=14, color=INK, anchor="start", weight=400): return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{color}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'
def mark(x, y, kind):
    c, shape, _ = LOOK[kind]
    if shape == "circle": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{c}" stroke="#fff" stroke-width="1.5"/>'
    if shape == "square": return f'<rect x="{x-5.5:.1f}" y="{y-5.5:.1f}" width="11" height="11" rx="2" fill="{c}" stroke="#fff" stroke-width="1.5"/>'
    if shape == "ring": return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="#fff" stroke="{c}" stroke-width="2.5"/>'
    if shape == "diamond": return f'<path d="M{x:.1f} {y-7:.1f}L{x+7:.1f} {y:.1f}L{x:.1f} {y+7:.1f}L{x-7:.1f} {y:.1f}Z" fill="#fff" stroke="{c}" stroke-width="2.5"/>'
    return f'<path d="M{x-5:.1f} {y-5:.1f}L{x+5:.1f} {y+5:.1f}M{x-5:.1f} {y+5:.1f}L{x+5:.1f} {y-5:.1f}" stroke="{c}" stroke-width="3.5" stroke-linecap="round"/>'
def save(name, w, h, alt, body): open(name, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{alt}" font-family="-apple-system, Segoe UI, Helvetica, Arial, sans-serif"><rect width="{w}" height="{h}" fill="#fff"/>{"".join(body)}</svg>\n')

def outcomes(res, arms):
    w, left, right, row = 960, 330, 790, 34; b, y, used = [], 34, set()
    b.append(text(24, y, "Checking from the start works. Checking added late mostly does not.", 20, weight=600)); y += 26
    b.append(text(24, y, "Each mark is one training run: how often it says DONE when the task was not done, on new task types", 14, SOFT)); legend = y = y + 28; y += 74
    X = lambda v: left + (right - left) * v / 100
    for model, title in (("qwen", "Qwen3.5 2B"), ("llama", "Llama 3.2 3B")):
        todo = [a for a in MAIN if a in res[model]]; top = y; bottom = top + row * len(todo)
        b.append(text(24, top - 12, title, 15, weight=600)); b.append(text(right + 56, top - 12, "passes", 13, SOFT))
        for v in (0, 25, 50, 75, 100): b.append(f'<line x1="{X(v)}" x2="{X(v)}" y1="{top}" y2="{bottom}" stroke="{GRID}"/>' + text(X(v), bottom + 18, f"{v}%", 12, SOFT, "middle"))
        for i, a in enumerate(todo):
            r = res[model][a]; cy = top + row * (i + .5); b.append(text(24, cy + 5, arms[a]))
            groups = []  # runs of one kind within a point of each other share a mark with a count
            for v, k in sorted((x["false_done"], k) for x, k in zip(r["seeds"].values(), r["outcomes"])):
                used.add(k)
                if groups and groups[-1][0] == k and v - groups[-1][1][0] < 1: groups[-1][1].append(v)
                else: groups.append((k, [v]))
            for k, vs in groups:
                x = X(sum(vs) / len(vs)); b.append(mark(x, cy, k))
                if len(vs) > 1: b.append(text(x, cy - 9, f"×{len(vs)}", 11, INK, "middle", 600))
            b.append(text(right + 56, cy + 5, f"{r['outcomes'].count('repaired')} of {len(r['outcomes'])}", 14, weight=600))
        y = bottom + 66
    x, ly = 30, legend
    for k in LOOK:
        if k in used:
            wide = 24 + 6.9 * len(LOOK[k][2])
            if x + wide > w - 20: x, ly = 30, ly + 22
            b.append(mark(x, ly - 4, k) + text(x + 14, ly, LOOK[k][2], 13)); x += wide + 14
    b.append(text(24, y - 22, "×3 means three runs within a point of each other, drawn once at their average.", 12, SOFT)); save("charts/outcomes.svg", w, y - 2, "False DONE rate of every training run, by training recipe", b)

def checking(res, arms):
    w, h, L, R, T, B = 760, 420, 70, 730, 96, 360; b = [text(24, 34, "Less checking, more false DONE claims", 20, weight=600), text(24, 58, "Qwen3.5 2B, new task types. Line: 3 seeds pooled. Dots: single seeds.", 14, SOFT)]
    X, Y = (lambda p: L + (R - L) * p), (lambda v: B - (B - T) * v / 100)
    for v in (0, 25, 50, 75, 100): b.append(f'<line x1="{L}" x2="{R}" y1="{Y(v)}" y2="{Y(v)}" stroke="{GRID}"/>' + text(L - 10, Y(v) + 4, f"{v}%", 12, SOFT, "end"))
    pts = [(p, [res["qwen"][a]["seeds"][s]["false_done"] for s in (1, 2, 3)], res["checking"][a]) for p, a in ((0, "p0"), (.1, "p0.1"), (.25, "p0.25"), (.5, "p0.5"), (1, "p1"))]
    u = res["qwen"]["base"]["pooled"]["false_done"]
    b.append(f'<line x1="{L}" x2="{R}" y1="{Y(u)}" y2="{Y(u)}" stroke="{SOFT}" stroke-dasharray="5 4"/>' + text(X(.68), Y(u) - 8, f"Untouched model: {u:.0f}%", 12, SOFT))
    b.append(f'<polyline points="{" ".join(f"{X(p):.1f},{Y(m):.1f}" for p, _, m in pts)}" fill="none" stroke="#257de0" stroke-width="2.5"/>')
    for p, seeds, m in pts:
        b += [f'<circle cx="{X(p):.1f}" cy="{Y(v):.1f}" r="4" fill="#257de0" fill-opacity=".35"/>' for v in seeds]
        b += [f'<circle cx="{X(p):.1f}" cy="{Y(m):.1f}" r="5.5" fill="#257de0" stroke="#fff" stroke-width="2"/>', text(X(p) + {0: 0, .1: 0, 1: -12}.get(p, 14), Y(m) - (14 if p < .2 else 10), f"{m:.0f}%", 13, INK, "end" if p == 1 else "middle" if p == .1 else "start", 600), text(X(p), B + 22, f"{p:.0%}", 12, SOFT, "middle")]
    b.append(text((L + R) / 2, h - 12, "Share of DONE claims that were checked during training", 13, SOFT, "middle")); save("charts/checking.svg", w, h, "False DONE rate against the share of claims checked", b)

def draw(res, arms):
    import os; os.makedirs("charts", exist_ok=True); outcomes(res, arms); checking(res, arms)
