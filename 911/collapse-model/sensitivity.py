"""How much the implied column resistance f moves when the model's
assumptions change: storey height, size of the falling block, and the share
of each floor's mass thrown clear instead of picked up (e).

Same model as fit_f.py, with one change: the falling mass picks up only
(1 - e) of each floor. Momentum is conserved for the mass that is picked up.
"""
import math

g = 9.81
MEASURED = [("MacQueen and Szamboti", 6.95, 3.0),
            ("Chandler", 6.31, 3.0),
            ("Schneider", 6.46, 4.57)]


def distance(n_above, f, T, h, e):
    m, v, t, d, a = float(n_above), 0.0, 0.0, 0.0, g * (1 - f)
    while True:
        v2 = math.sqrt(v * v + 2 * a * h)
        dt = (v2 - v) / a
        if t + dt >= T:
            tau = T - t
            return d + v * tau + 0.5 * a * tau * tau
        pick = 1 - e
        t, d, v, m = t + dt, d + h, v2 * m / (m + pick), m + pick


def solve_f(target, T, n, h, e):
    avg = lambda f: 2 * distance(n, f, T, h, e) / T ** 2
    if avg(0.0) < target:
        return float("nan")
    lo, hi = 0.0, 0.95
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if avg(mid) > target else (lo, mid)
    return mid


def row(label, n, h, e):
    fs = [solve_f(a, T, n, h, e) for _, a, T in MEASURED]
    print(f"{label:<40}" + "".join(f"{x:>8.2f}" for x in fs))


print(f"{'Case':<40}{'M&S':>8}{'Chandler':>8}{'Schn.':>8}")
row("Base: 12 storeys, h=3.7 m, e=0", 12, 3.7, 0.0)
row("Storey height 3.66 m", 12, 3.66, 0.0)
row("Storey height 3.8 m", 12, 3.8, 0.0)
row("Falling block 11 storeys", 11, 3.7, 0.0)
row("Falling block 14 storeys", 14, 3.7, 0.0)
row("20% of each floor thrown clear", 12, 3.7, 0.2)
row("50% of each floor thrown clear", 12, 3.7, 0.5)
