"""WTC 7 north-face free-fall stage, recomputed from the roofline velocities
in Astra's war-for-profit/roofline.csv (read only; that file is Astra's).

Fits a straight line to velocity against time inside NIST's Stage 2 window
(1.75 to 4.0 s) and integrates velocity to get the distance fallen in it.
"""
import csv
import os

here = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(here, "..", "war-for-profit", "roofline.csv")
rows = list(csv.DictReader(open(path)))
cols = list(rows[0].keys())
t = [float(r[cols[0]]) for r in rows]
v = [float(r[cols[1]]) for r in rows]

def fit(t0, t1):
    pts = [(a, b) for a, b in zip(t, v) if t0 <= a <= t1]
    n = len(pts)
    mt = sum(a for a, _ in pts) / n
    mv = sum(b for _, b in pts) / n
    slope = sum((a - mt) * (b - mv) for a, b in pts) / sum((a - mt) ** 2 for a, _ in pts)
    return slope, n

def distance(t0, t1):
    pts = [(a, b) for a, b in zip(t, v) if t0 <= a <= t1]
    return sum((pts[i + 1][0] - pts[i][0]) * (pts[i + 1][1] + pts[i][1]) / 2 for i in range(len(pts) - 1)), pts[0][1], pts[-1][1]

s, n = fit(1.75, 4.0)
d, v0, v1 = distance(1.75, 4.0)
print(f"columns read: {cols[0]}, {cols[1]}")
print(f"Stage 2 slope: {s:.3f} m/s^2 ({s/9.81:.3f} g) from {n} points")
# NIST: 18 storeys would take 3.9 s in free fall, so one storey is about
# 0.5 * 9.81 * 3.9**2 / 18 = 4.1 m.
storey = 0.5 * 9.81 * 3.9 ** 2 / 18
print(f"Stage 2 distance: {d:.1f} m, about {d/storey:.0f} storeys of {storey:.2f} m; speed {v0:.2f} -> {v1:.2f} m/s")
