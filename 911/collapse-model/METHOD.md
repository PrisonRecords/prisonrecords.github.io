# Twin Towers collapse model: method note

A simple check of how much the lower structure could have resisted, given how fast the top of WTC 1 actually came down. Run any script with `python3`; no libraries are needed.

## The model

- The upper block (12 storeys for WTC 1, 30 for WTC 2) falls one storey, then picks up the next floor's mass in a perfectly inelastic collision, then falls the next storey, and so on.
- Storey height 3.7 m (assumed). All floors have equal mass. Nothing is thrown clear of the building.
- The columns below resist with a force equal to a fraction `f` of the current moving weight. `f = 0` means no column resistance at all; the block is slowed only by picking up the floors' mass.

Simplifications that matter: real floors were not equal in mass, a lot of material was thrown outward, and column resistance was not a constant fraction. Throwing mass clear would mean less momentum is lost to picking up floors, so the same measured speed would imply more column resistance than this model gives.

## Files

| File | What it does |
|---|---|
| `collapse.py` | Time for the collapse front to reach the ground for `f` = 0, 0.2, 0.4, 0.6 |
| `accel.py` | Average acceleration of WTC 1's falling top over the first 4 s for `f` = 0 to 0.3 |
| `fit_f.py` | The value of `f` that matches each measured roofline acceleration, over the same time window as the measurement |
| `sensitivity.py` | How `f` moves when the storey height, the size of the falling block or the share of each floor thrown clear changes |
| `wtc7_stage2.py` | WTC 7: fits the free-fall stage and integrates the distance fallen in it, from Astra's `war-for-profit/roofline.csv` (read only) |

## Results (rerun December 13, 2026)

Time to ground, in seconds:

| Tower | Free fall | f = 0 | f = 0.2 | f = 0.4 | f = 0.6 |
|---|---|---|---|---|---|
| WTC 1 (12 onto 98) | 8.6 | 11.9 | 13.3 | 15.4 | 18.8 |
| WTC 2 (30 onto 80) | 7.8 | 9.6 | 10.7 | 12.4 | 15.2 |

Average acceleration of WTC 1's top with no columns (`f = 0`): 0.82 g over the first 3 s, 0.75 g over 4 s, 0.72 g over 4.57 s. Even with zero column resistance the top cannot fall at full gravity in this model, because it keeps picking up floors.

Measured WTC 1 roofline accelerations, as reported in Schneider, "The Late Jolt," arXiv 1712.06207, section 2.5:

| Measurement | Window | Acceleration | Implied `f` |
|---|---|---|---|
| MacQueen and Szamboti, 2009 | first 3 s | 6.95 m/s² (0.71 g) | 0.15 |
| Chandler, 2010 | first 3 s | 6.31 m/s² (0.64 g) | 0.24 |
| Schneider, 2019 (fit) | 0 to 4.57 s | 6.46 m/s² (0.66 g) | 0.10 |

All three measurements come from authors who dispute the official account. The one peer-reviewed measurement found, Bažant, Le, Greening and Benson (2008, Journal of Engineering Mechanics), tracked the top of WTC 1 for the first few seconds by measuring video frames on a screen, to about ±1 m, and reports that it falls inside their model's band and well short of free fall. It gives no single acceleration figure to set in this table.

## How sensitive the result is

`sensitivity.py` reruns the fit under other assumptions:

| Case | MacQueen and Szamboti | Chandler | Schneider |
|---|---|---|---|
| Base: 12 storeys, 3.7 m, nothing thrown clear | 0.15 | 0.24 | 0.10 |
| Storey 3.66 m / 3.8 m | 0.15 / 0.16 | 0.24 / 0.25 | 0.10 / 0.11 |
| Falling block 11 / 14 storeys | 0.14 / 0.17 | 0.23 / 0.26 | 0.09 / 0.13 |
| 20% of each floor thrown clear | 0.18 | 0.26 | 0.14 |
| 50% of each floor thrown clear | 0.22 | 0.30 | 0.20 |

Across all of these, the lower structure resisted about 10 to 30 percent of the falling weight. Mass thrown clear raises the figure, because less momentum is spent picking up floors.

## WTC 7

`wtc7_stage2.py` fits NIST's Stage 2 window (1.75 to 4.0 s) in the roofline velocities: 9.81 m/s², which is gravity, over 10 points. Integrating the velocities gives 32.5 m fallen in that stage, about 8 storeys of 4.1 m (NIST's 18 storeys in 3.9 s of free fall works out to 4.1 m a storey). Speed rose from 2.9 to 25.0 m/s.

## What it shows and what it can't

- **Shows:** while the top came down, the structure below resisted with only about 10 to 25 percent of the falling weight (10 to 30 percent across the cases above), close to what a collapse with no columns at all would give. The columns could carry far more than that standing still.
- **Can't show:** why. The standard engineering account (Bažant and others) is that the falling mass landed on floor slabs and their connections, not squarely on the columns, and that a moving mass hits many times harder than it weighs. On that account, low resistance is expected. Charges cutting the columns would also give low resistance. The fall speed alone can't tell the two apart.
- NIST's 11 s and 9 s are when the first exterior panels hit the ground, not when the collapse front reached it.
