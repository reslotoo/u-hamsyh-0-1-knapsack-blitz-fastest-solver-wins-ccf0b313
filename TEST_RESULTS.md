# Test results (local, 11 Dec 2026)

- Fuzz vs brute force: 4,000 cases, all methods forced, 0 mismatches.
- Medium shapes vs textbook DP: 300 cases, 0 mismatches.
- Kit examples ex1/ex2/ex3/p1-practice: byte-identical MATCH.
- Bench (best of reps): all-fit 20x200 0.09 ms; cap-DP random
  n=100 W=20000 0.16 ms; subset-sum hard 18.6 ms; MITM random n=30
  0.12 ms, subset-sum n=30 43 ms; value-DP 2.0 ms; equal items
  n=20000 5.9 ms; 2,000 tiny cases 43 ms.
- SolAPI strict-judge critique: 82/100; fixes applied (uniform-density
  BnB skip, MITM cost recalibration).
