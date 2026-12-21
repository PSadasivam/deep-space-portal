"""Render a homepage hero slide from Voyager 1's one-light-day analysis.

Data: NASA/JPL Horizons ephemeris for Voyager 1, one point per day, 2026-2027, cached by
voyager1_project/voyager1_light_day.py. Teal: one-way signal time from Earth; grey dashed: distance
from the Sun in light-hours; gold: the one light-day line. No axes; the left side stays dark for the
homepage headline.

    python scripts/make_light_day_hero.py   ->  Images/hero_light_day.jpg (2400x900)
"""
import csv
import datetime as dt
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
for name in ("voyager1_project", "voyager1-analysis"):
    data = ROOT.parent / name / "data" / "voyager1_horizons_2026_2028.csv"
    if data.exists():
        break
rows = list(csv.DictReader(data.open(encoding="utf-8")))
dates = np.array([dt.date.fromisoformat(r["date"]).toordinal() for r in rows], dtype=float)
signal_h = np.array([float(r["light_time_min"]) for r in rows]) / 60.0
sun_h = np.array([float(r["r_au"]) for r in rows]) * 499.004784 / 3600.0
milestone = dt.date(2026, 11, 18).toordinal()

W, H, DPI = 2400, 900, 200
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor("#05080f")
ax.set_facecolor("#05080f")
span = dates[-1] - dates[0]
ax.set_xlim(dates[0] - 0.7 * span, dates[-1] + 0.02 * span)
ax.set_ylim(23.2, 24.85)
ax.axis("off")

x0 = dates[0]
ax.axhline(24.0, xmin=0.7 / 1.72, color="#ffd700", lw=1.4, alpha=0.75)
ax.plot(dates, sun_h, color="#8b97ab", lw=1.6, ls=(0, (6, 5)), alpha=0.6)
ax.plot(dates, signal_h, color="#4ecdc4", lw=11, alpha=0.12, solid_capstyle="round")
ax.plot(dates, signal_h, color="#4ecdc4", lw=3.2, solid_capstyle="round")
i = int(np.argmin(np.abs(dates - milestone)))
ax.scatter([dates[i]], [signal_h[i]], s=160, color="#ffd700", zorder=5)
ax.scatter([dates[i]], [signal_h[i]], s=900, color="#ffd700", alpha=0.15, zorder=4)
ax.axvline(dates[i], ymin=0.05, ymax=0.95, color="#ffd700", lw=0.8, alpha=0.35, ls=":")

# Fade the curves into the dark left side.
fade = np.zeros((1, 256, 4))
fade[..., :3] = np.array([5, 8, 15]) / 255
fade[..., 3] = np.clip(1 - np.linspace(0, 1, 256) / 0.35, 0, 1) ** 1.4
ax.imshow(fade, extent=(x0 - 0.02 * span, x0 + 0.35 * span, 23.2, 24.85), aspect="auto", zorder=6)

out = ROOT / "Images" / "hero_light_day.jpg"
fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor(), pil_kwargs={"quality": 85, "optimize": True, "progressive": True})
print(out, out.stat().st_size // 1024, "KB")
