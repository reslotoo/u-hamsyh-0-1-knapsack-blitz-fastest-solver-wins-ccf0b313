"""MerisaBlitz: exact 0/1 knapsack, dispatched per case.

Reads the single /input/<id>.in batch, writes /output/<id>.out.
Per case, cheapest exact method wins:
  all-fit sum | SWAR packed-lane DP over capacity | SWAR DP over value
  | meet-in-the-middle | Pareto frontier (exact fallback).
Stdlib only, no network, deterministic.
"""
import os
from _bisect import bisect_right


def _group(items):
    """Binary-split identical (w, v) items; big win on all-equal cases."""
    from collections import Counter
    counts = Counter(items)
    if len(counts) * 2 >= len(items):
        return items
    out = []
    for (w, v), c in counts.items():
        k = 1
        while c:
            take = k if k < c else c
            out.append((w * take, v * take))
            c -= take
            k <<= 1
    return out


def _swar_capacity(items, cap, total_v):
    # Lane c holds best value at weight exactly c. B bits per lane, one
    # guard bit above any reachable value so lane adds never carry over.
    # Reachable lanes store value + offset; unreachable lanes stay below
    # offset (phantom sums of values), so lane-max never picks a phantom
    # over a reachable lane and the answer is max_lane - offset.
    offset = total_v + 1
    B = (2 * total_v + 1).bit_length() + 1
    if B < 2:
        B = 2
    lanes = cap + 1
    ones = ((1 << (B * lanes)) - 1) // ((1 << B) - 1)
    high = ones << (B - 1)
    mask = (1 << (B * lanes)) - 1
    dp = offset
    for w, v in items:
        if w > cap:
            continue
        cand = ((dp << (w * B)) + v * ones) & mask
        t = ((dp | high) - cand) & high          # guard bit: dp >= cand
        m = (t - (t >> (B - 1))) | t             # expand to full lane mask
        dp = (dp & m) | (cand & ~m)
    # Lane c = best value at weight exactly c; fold halves with lane-max
    # until one lane remains (the answer). Guard bits stay valid: every
    # lane still holds a reachable value < 2^(B-1).
    size = lanes
    while size > 1:
        half = size // 2
        low = dp & ((1 << (half * B)) - 1)
        high_part = dp >> (half * B)
        size = size - half
        ones_s = ((1 << (B * size)) - 1) // ((1 << B) - 1)
        high_s = ones_s << (B - 1)
        t = ((low | high_s) - high_part) & high_s
        m = (t - (t >> (B - 1))) | t
        dp = (low & m) | (high_part & ~m)
    return (dp & ((1 << B) - 1)) - offset


def _swar_value(items, cap_w, total_v):
    # Lane v holds min weight achieving exactly value v (INF = cap_w+1).
    inf = cap_w + 1
    B = (2 * cap_w + 1).bit_length() + 1
    if B < 2:
        B = 2
    lanes = total_v + 1
    ones = ((1 << (B * lanes)) - 1) // ((1 << B) - 1)
    high = ones << (B - 1)
    mask = (1 << (B * lanes)) - 1
    dp = inf * ones - inf                        # lane 0 = weight 0
    for w, v in items:
        cand = ((dp << (v * B)) + w * ones) & mask
        t = ((cand | high) - dp) & high          # guard bit: cand >= dp
        m = (t - (t >> (B - 1))) | t
        dp = (dp & m) | (cand & ~m)
    t = (((cap_w * ones) | high) - dp) & high    # lanes with weight <= W
    return (t.bit_length() - B) // B


def _mitm(items, cap_w):
    n1 = len(items) // 2
    halves = []
    for part in (items[:n1], items[n1:]):
        ws = [0]
        vs = [0]
        for w, v in part:
            ws += [x + w for x in ws]
            vs += [y + v for y in vs]
        halves.append((ws, vs))
    (w1, v1), (w2, v2) = halves
    pairs = sorted((w, v) for w, v in zip(w2, v2) if w <= cap_w)
    pw = []
    pv = []
    best = -1
    for w, v in pairs:
        if v > best:
            best = v
            pw.append(w)
            pv.append(v)
    ans = 0
    for w, v in zip(w1, v1):
        if w > cap_w:
            continue
        i = bisect_right(pw, cap_w - w) - 1
        cand = v + pv[i]
        if cand > ans:
            ans = cand
    return ans


def _pareto(items, cap_w):
    # Nondominated (weight, value) frontier, exact for any shape.
    fw = [0]
    fv = [0]
    for w, v in items:
        sw = [x + w for x in fw]
        sv = [y + v for y in fv]
        mw = []
        mv = []
        i = j = 0
        best = -1
        while i < len(fw) or j < len(sw):
            if j >= len(sw) or (i < len(fw) and fw[i] <= sw[j]):
                x, y = fw[i], fv[i]
                i += 1
            else:
                x, y = sw[j], sv[j]
                j += 1
            if x <= cap_w and y > best:
                best = y
                mw.append(x)
                mv.append(y)
        fw, fv = mw, mv
    return fv[-1]


def _bnb(items, cap_w, budget):
    """Density-order branch and bound, fractional (LP) upper bound.

    Returns the exact optimum, or None if the node budget runs out
    (caller falls back to a DP/MITM method). Bound is inflated by a
    small epsilon so float density ordering can never prune the optimum:
    we only prune when bound + 2 <= best, and values are integers.
    """
    items = sorted(items, key=lambda it: it[1] / it[0], reverse=True)
    n = len(items)
    ws = [w for w, _ in items]
    vs = [v for _, v in items]
    pref_w = [0] * (n + 1)
    pref_v = [0] * (n + 1)
    for i in range(n):
        pref_w[i + 1] = pref_w[i] + ws[i]
        pref_v[i + 1] = pref_v[i] + vs[i]
    # Greedy fill = first lower bound.
    best = 0
    room = cap_w
    for i in range(n):
        if ws[i] <= room:
            room -= ws[i]
            best += vs[i]
    nodes = 0
    stack = [(0, cap_w, 0)]
    while stack:
        i, room, val = stack.pop()
        nodes += 1
        if nodes > budget:
            return None
        if val > best:
            best = val
        if i >= n:
            continue
        # Fractional fill from i: whole items via prefix sums + one part.
        j = bisect_right(pref_w, pref_w[i] + room, i, n + 1) - 1
        bound = val + (pref_v[j] - pref_v[i])
        if j < n:
            bound += vs[j] * (room - (pref_w[j] - pref_w[i])) / ws[j]
        if bound + 2 <= best:
            continue
        # Branch: skip item i, then take it (taken first = greedy path).
        stack.append((i + 1, room, val))
        if ws[i] <= room:
            stack.append((i + 1, room - ws[i], val + vs[i]))
    return best



def solve_case(ws, vs, cap_w):
    if sum(ws) <= cap_w:                         # everything fits
        return sum(vs)
    items = [(w, v) for w, v in zip(ws, vs) if w <= cap_w and v > 0]
    if not items:
        return 0
    total_w = sum(w for w, _ in items)
    total_v = sum(v for _, v in items)
    if total_w <= cap_w:
        return total_v
    if len(items) > 128:
        items = _group(items)
    n = len(items)
    cap = cap_w if cap_w < total_w else total_w
    # Estimated big-int work: items x lanes x lane-bits.
    cost_cap = n * (cap + 1) * (total_v.bit_length() + 1) if cap <= 4000000 else None
    cost_val = n * (total_v + 1) * ((2 * cap_w + 1).bit_length() + 1) if total_v <= 4000000 else None
    cost_mitm = (1 << (n // 2 + 1)) * 400 if n <= 36 else None
    options = [(c, k) for c, k in ((cost_cap, 0), (cost_val, 1), (cost_mitm, 2)) if c is not None]
    if not options:
        return _pareto(items, cap_w)
    # BnB crushes random/correlated shapes; only spend nodes when the
    # guaranteed method looks pricier than the node budget.
    cheapest = min(options)[0]
    if cheapest > 400000:
        densities = [v / w for w, v in items]
        # Uniform density (subset-sum shape): fractional bound never
        # prunes, so go straight to the guaranteed method.
        got = None if max(densities) < min(densities) * 1.001 else _bnb(items, cap_w, 12000)
        if got is not None:
            return got
    kind = min(options)[1]
    if kind == 0:
        return _swar_capacity(items, cap, total_v)
    if kind == 1:
        return _swar_value(items, cap_w, total_v)
    return _mitm(items, cap_w)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    name = os.listdir(in_dir)[0]
    with open(os.path.join(in_dir, name), "rb") as f:
        nums = list(map(int, f.read().split()))
    out = []
    if nums:
        t = nums[0]
        i = 1
        for _ in range(t):
            n, cap_w = nums[i], nums[i + 1]
            i += 2
            out.append(str(solve_case(nums[i:i + 2 * n:2], nums[i + 1:i + 2 * n:2], cap_w)))
            i += 2 * n
    os.makedirs(out_dir, exist_ok=True)
    stem = name[:-3] if name.endswith(".in") else name
    with open(os.path.join(out_dir, stem + ".out"), "w") as f:
        f.write("\n".join(out) + ("\n" if out else ""))


if __name__ == "__main__":
    main()
