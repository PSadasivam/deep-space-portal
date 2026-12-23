"""Render a homepage hero slide from Field Note 01, drawn from the Romakon archive.

Data: the public aggregates in romakon-insights (field-notes/01-better-at-looking/data/yearly_counts.csv).
Each particle is one recorded asteroid pass closer than the Moon, stacked into a column for its year
(1995 to the latest year; the partial year is dimmer), over a soft beam of light. The glowing curve traces
near-Earth asteroid discoveries per year; gold marks today, the top of the still-growing current year (ADR-006). No axes or text; the left side stays dark for the homepage headline. Seeded, so the
image is reproducible.

    python scripts/make_romakon_hero.py   ->  Images/hero_romakon_particles.jpg (2400x900)
"""
import csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parent.parent
data = ROOT.parent / "romakon-insights" / "field-notes" / "01-better-at-looking" / "data" / "yearly_counts.csv"
rows = [r for r in csv.DictReader(data.open(encoding="utf-8")) if int(r["year"]) >= 1995]
years = np.array([int(r["year"]) for r in rows], dtype=float)
passes = np.array([int(r["passes_within_1_lunar_distance"]) for r in rows])
found = np.array([int(r["nea_discoveries_all_surveys"]) for r in rows], dtype=float)
partial = np.array([r["partial_year"] == "yes" for r in rows])

W, H, DPI = 2400, 900, 200
BG = np.array([5, 8, 15]) / 255
TEAL, MINT, MIST = "#4ecdc4", "#a8f0ea", "#8b97ab"
rng = np.random.default_rng(1932)

fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
span = years[-1] - years[0]
x_min, x_max = years[0] - 0.78 * span, years[-1] + 0.04 * span
top = passes.max() * 1.25
y_min = -0.05 * top
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, top)
ax.axis("off")

# A faint starfield, denser toward the data.
n_stars = 420
sx = x_min + (x_max - x_min) * rng.random(n_stars) ** 0.7
sy = y_min + (top - y_min) * rng.random(n_stars)
ax.scatter(sx, sy, s=rng.uniform(0.2, 2.2, n_stars), color="white", alpha=0.18, linewidths=0, zorder=1)

# A faint nebula glow behind the data, for depth.
gy, gx = np.mgrid[0:1:450j, 0:1:1200j]
neb = np.exp(-(((gx - 0.72) / 0.32) ** 2 + ((gy - 0.42) / 0.38) ** 2))
neb = np.clip(neb + rng.normal(0, 0.06, neb.shape), 0, 1)  # dither: avoids JPEG banding in dark gradients
nebula = LinearSegmentedColormap.from_list("nebula", [(0.31, 0.80, 0.77, 0.0), (0.31, 0.80, 0.77, 1.0)])
ax.imshow(neb, extent=(x_min, x_max, y_min, top), origin="lower", cmap=nebula, vmin=0, vmax=1,
          alpha=0.07, aspect="auto", zorder=1, interpolation="bicubic")
# Light beams: a vertical teal glow behind each year's column, fading upward.
beam = LinearSegmentedColormap.from_list("beam", [(0.31, 0.80, 0.77, 0.0), (0.31, 0.80, 0.77, 1.0)])
vertical = (1 - np.linspace(0, 1, 256)) ** 1.8  # bright at the base, fading upward
horizontal = np.exp(-np.linspace(-2.2, 2.2, 64) ** 2)  # soft sides
glow = np.outer(vertical, horizontal)
for x, n, part in zip(years, passes, partial):
    if n == 0:
        continue
    ax.imshow(glow, extent=(x - 0.6, x + 0.6, 0, n * 1.35), origin="lower", cmap=beam, vmin=0, vmax=1,
              alpha=0.12 if part else 0.30, aspect="auto", zorder=2, interpolation="bicubic")

# Particles: one per recorded pass, stacked by year with a little jitter; brighter toward the top.
xs, ys, sizes, alphas = [], [], [], []
for x, n, part in zip(years, passes, partial):
    if n == 0:
        continue
    level = np.arange(n) + rng.random(n)
    xs.append(x + rng.normal(0, 0.16, n))
    ys.append(level)
    sizes.append(rng.uniform(0.6, 3.4, n))
    a = 0.35 + 0.6 * (level / passes.max()) ** 0.6
    alphas.append(a * (0.45 if part else 1.0))
xs, ys, sizes, alphas = map(np.concatenate, (xs, ys, sizes, alphas))
ax.scatter(xs, ys, s=sizes * 9, color=TEAL, alpha=np.clip(alphas * 0.10, 0, 1), linewidths=0, zorder=3)  # halo
ax.scatter(xs, ys, s=sizes, color=MINT, alpha=np.clip(alphas, 0, 1), linewidths=0, zorder=4)

# Discoveries: a smooth glowing curve (Chaikin smoothing), scaled to the tallest complete column.
pts = np.column_stack([years, found * passes[~partial].max() / found[~partial].max()])
for _ in range(4):
    q = 0.75 * pts[:-1] + 0.25 * pts[1:]
    r = 0.25 * pts[:-1] + 0.75 * pts[1:]
    pts = np.vstack([pts[:1], np.column_stack([q, r]).reshape(-1, 2), pts[-1:]])
for lw, a in ((14, 0.03), (8, 0.06), (4, 0.12), (1.6, 0.55)):
    ax.plot(pts[:, 0], pts[:, 1] * 1.04, color=MIST, lw=lw, alpha=a, solid_capstyle="round", zorder=5)

# Gold marks today (ADR-006): the top of the current, still-growing year.
gx_, gy_ = years[-1], passes[-1] * 1.02
ax.scatter([gx_], [gy_], s=520, color="#ffd700", alpha=0.10, linewidths=0, zorder=7)
ax.scatter([gx_], [gy_], s=34, color="#ffd700", alpha=0.95, linewidths=0, zorder=7)
# Fade everything into the dark left side, and gently into the bottom edge.
fade = np.zeros((1, 256, 4))
fade[..., :3] = BG
fade[..., 3] = np.clip(1 - np.linspace(0, 1, 256) / 0.42, 0, 1) ** 1.5
ax.imshow(fade, extent=(x_min, years[0] + 0.42 * span, y_min, top), aspect="auto", zorder=6)
floor = np.zeros((256, 1, 4))
floor[..., :3] = BG
floor[..., 3] = np.linspace(1, 0, 256).reshape(-1, 1) ** 2  # opaque at the bottom edge
ax.imshow(floor, extent=(x_min, x_max, y_min, 0.07 * top), origin="lower", aspect="auto", zorder=6)

out = ROOT / "Images" / "hero_romakon_particles.jpg"
fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor(), pil_kwargs={"quality": 86, "optimize": True, "progressive": True})
print(out, out.stat().st_size // 1024, "KB")
