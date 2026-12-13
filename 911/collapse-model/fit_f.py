"""Find the column resistance f (fraction of the moving weight) that matches a
measured average acceleration of the WTC 1 roofline over a given window.

Same model as collapse.py and accel.py: the upper block (n storeys) falls one
storey of height h, picks up each floor's mass inelastically (equal floor
masses, nothing thrown clear), and the columns resist with a constant
fraction f of the current moving weight.
Average acceleration over a window of T seconds is taken as 2*d/T^2, which is
what a constant-acceleration fit from rest gives.
"""
import math

g, h = 9.81, 3.7


def distance(n_above, f, T):
    m, v, t, d, a = n_above, 0.0, 0.0, 0.0, g * (1 - f)
    while True:
        v2 = math.sqrt(v * v + 2 * a * h)
        dt = (v2 - v) / a
        if t + dt >= T:
            tau = T - t
            return d + v * tau + 0.5 * a * tau * tau
        t, d, v, m = t + dt, d + h, v2 * m / (m + 1), m + 1


def avg_g(f, T, n_above=12):
    return 2 * distance(n_above, f, T) / T ** 2 / g


def solve_f(target_g, T, n_above=12):
    lo, hi = 0.0, 0.95
    if avg_g(0.0, T, n_above) < target_g:
        return None  # faster than the model allows even with no columns
    for _ in range(60):
        mid = (lo + hi) / 2
        if avg_g(mid, T, n_above) > target_g:
            lo = mid
        else:
            hi = mid
    return mid


# Measured WTC 1 roofline accelerations, as reported in Schneider (2017/2019),
# arXiv 1712.06207, section 2.5. All three authors dispute the official account.
measured = [
    ("MacQueen and Szamboti 2009", 6.95, 3.0),
    ("Chandler 2010", 6.31, 3.0),
    ("Schneider 2019 (fit, 0-4.57 s)", 6.46, 4.57),
]

print("Model, no columns (f=0), WTC 1 (12 storeys falling):")
for T in (3.0, 4.0, 4.57):
    print(f"  average over first {T} s: {avg_g(0, T):.2f} g")
print()
for name, a, T in measured:
    f = solve_f(a / g, T)
    print(f"{name}: {a} m/s^2 = {a/g:.2f} g over {T} s -> f = {f:.2f}")
