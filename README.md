# 0/1 Knapsack Blitz: Fastest Solver Wins

[![0/1 Knapsack Blitz: Fastest Solver Wins](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reslotoo/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![Reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reslotoo/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

MerisaBlitz: an exact 0/1 knapsack solver in one Python 3.13 file
(standard library only, no network). It reads the batch in
`/input/<id>.in` and writes one optimal value per case to
`/output/<id>.out`.

Per case it dispatches to the cheapest exact method for the shape:
all-fit sum, density branch-and-bound with a fractional bound and a
node budget, SWAR packed-lane DP over capacity, SWAR packed-lane DP
over value, meet-in-the-middle with a Pareto-pruned half, and a
Pareto-frontier fallback. Identical items are binary-split first.

Verified locally: 4,000-case fuzz against brute force (every method
forced) with 0 mismatches, 300 medium cases against a textbook DP
with 0 mismatches, and all 4 public kit examples byte-identical.
Local bench: all-fit 20x200 in 0.09 ms, random capacity-DP shape
(n=100, W=20000) in 0.16 ms, random meet-in-the-middle (n=30) in
0.12 ms.
