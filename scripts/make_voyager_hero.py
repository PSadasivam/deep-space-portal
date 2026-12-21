"""Render the /voyager hub hero: a simulated Voyager 1 magnetometer record.

Inspired by the /voyager/magnetic-field chart: faint teal field-strength samples, a gold hourly
average and the shaded ~0.4-0.5 nT band of the interstellar field near Voyager 1 (Burlaga et al.
2013), without axes, fading into a dark left side for the headline. A method illustration, not a
NASA measurement; the page credit says so.

    python scripts/make_voyager_hero.py   ->  Images/hero_voyager_field.jpg (2400x900)
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba

ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(1977)

# Seven days of samples, as on the magnetic-field page.
n = 24 * 7 * 90
t = np.linspace(0, 1, n)
slow = 0.40 + 0.08 * np.sin(2 * np.pi * 3.2 * t + 0.6) + 0.015 * np.sin(2 * np.pi * 11 * t)
field = slow + rng.normal(0, 0.06, n)
spikes = rng.random(n) < 0.004
field[spikes] += rng.normal(0, 0.25, spikes.sum())
field = np.clip(field, 0.02, None)
hourly = np.convolve(np.pad(slow + rng.normal(0, 0.004, n), 45, mode="edge"), np.ones(90) / 90, mode="valid")[:n]

W, H, DPI = 2400, 900, 200
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor("#05080f")
ax.set_facecolor("#05080f")
ax.set_xlim(-0.62, 1.0)
ax.set_ylim(-0.05, 1.05)
ax.axis("off")

# Fade everything in from the left, where the headline sits.
fade = np.clip((t + 0.05) / 0.45, 0, 1) ** 1.6

band = np.zeros((2, 400, 4))
band[..., :3] = to_rgba("#80c8ff")[:3]
band[..., 3] = 0.07 * np.clip((np.linspace(0, 1, 400) + 0.05) / 0.45, 0, 1) ** 1.6
ax.imshow(band, extent=(0, 1, 0.3, 0.5), aspect="auto", interpolation="bilinear", zorder=0)
step = 3
for i in range(0, n - step, step * 40):
    seg = slice(i, i + step * 40 + 1)
    a = float(fade[i])
    ax.vlines(t[seg][::step], slow[seg][::step], field[seg][::step], color=to_rgba("#4ecdc4", 0.22 * a), linewidth=0.6)
for i in range(0, n - 200, 200):
    seg = slice(i, i + 201)
    a = float(fade[i])
    ax.plot(t[seg], hourly[seg], color=to_rgba("#ffd700", a), linewidth=2.6, solid_capstyle="round")
    ax.plot(t[seg], hourly[seg], color=to_rgba("#ffd700", 0.18 * a), linewidth=9, solid_capstyle="round")

out = ROOT / "Images" / "hero_voyager_field.jpg"
fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor(), pil_kwargs={"quality": 85, "optimize": True, "progressive": True})
print(out, out.stat().st_size // 1024, "KB")
