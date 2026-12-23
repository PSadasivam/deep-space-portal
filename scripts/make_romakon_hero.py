"""Render a homepage hero slide from Field Note 01, drawn from the Romakon archive.

Data: the public aggregates in romakon-insights (field-notes/01-better-at-looking/data/yearly_counts.csv):
recorded asteroid passes closer than the Moon per year (teal bars) and near-Earth asteroid discoveries per
year (gray dashed line), 1995 to the latest year (partial, faded). No axes; the left side stays dark for
the homepage headline.

    python scripts/make_romakon_hero.py   ->  Images/hero_romakon.jpg (2400x900)
"""
import csv
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
data = ROOT.parent / "romakon-insights" / "field-notes" / "01-better-at-looking" / "data" / "yearly_counts.csv"
rows = [r for r in csv.DictReader(data.open(encoding="utf-8")) if int(r["year"]) >= 1995]
years = np.array([int(r["year"]) for r in rows], dtype=float)
passes = np.array([int(r["passes_within_1_lunar_distance"]) for r in rows], dtype=float)
found = np.array([int(r["nea_discoveries_all_surveys"]) for r in rows], dtype=float)
partial = np.array([r["partial_year"] == "yes" for r in rows])

W, H, DPI = 2400, 900, 200
BG = "#05080f"
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor(BG)
ax.set_facecolor(BG)
span = years[-1] - years[0]
ax.set_xlim(years[0] - 0.75 * span, years[-1] + 0.03 * span)
top = passes.max() * 1.22
ax.set_ylim(-0.04 * top, top)
ax.axis("off")

full = ~partial
ax.bar(years[full], passes[full], width=0.72, color="#4ecdc4", alpha=0.16, linewidth=0)  # glow
ax.bar(years[full], passes[full], width=0.5, color="#4ecdc4", alpha=0.9, linewidth=0)
ax.bar(years[partial], passes[partial], width=0.5, color="#4ecdc4", alpha=0.35, linewidth=0)
scale = passes[full].max() / found[full].max()
ax.plot(years, found * scale, color="#8b97ab", lw=1.8, ls=(0, (6, 5)), alpha=0.7)

# Fade the bars into the dark left side.
fade = np.zeros((1, 256, 4))
fade[..., :3] = np.array([5, 8, 15]) / 255
fade[..., 3] = np.clip(1 - np.linspace(0, 1, 256) / 0.4, 0, 1) ** 1.4
ax.imshow(fade, extent=(years[0] - 1, years[0] + 0.4 * span, -0.04 * top, top), aspect="auto", zorder=6)

out = ROOT / "Images" / "hero_romakon.jpg"
fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor(), pil_kwargs={"quality": 85, "optimize": True, "progressive": True})
print(out, out.stat().st_size // 1024, "KB")
