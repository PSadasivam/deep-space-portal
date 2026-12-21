"""Render the /voyager hub hero: a simulated Voyager 1 plasma-wave spectrogram.

A method illustration, not a NASA measurement (the page credit says so). The electron
plasma line drifts slowly within the 2.6-3.1 kHz Voyager 1 measured beyond the heliopause,
i.e. 0.08-0.12 electrons per cm^3 (Gurnett et al. 2013; Ocker et al. 2021), with occasional
brighter plasma-oscillation bursts and low-frequency background, on a log-frequency axis.

    python scripts/make_voyager_hero.py   ->  Images/hero_voyager_plasma.jpg (2400x900)
"""
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm

ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(1977)

n_t, n_f = 900, 420
freqs = np.logspace(np.log10(150), np.log10(9000), n_f)
t = np.linspace(0, 1, n_t)

# Plasma line: smooth random walk kept inside the measured 2.6-3.1 kHz band.
walk = np.cumsum(rng.normal(0, 1, n_t))
walk = np.convolve(walk, np.ones(60) / 60, mode="same")
walk = (walk - walk.min()) / (walk.max() - walk.min())
f_pe = 2600 + 500 * walk

# Brightness varies; a few plasma-oscillation bursts (shock-driven in the real record).
brightness = 6 + 3 * np.convolve(rng.random(n_t), np.ones(40) / 40, mode="same")
for centre in rng.choice(np.arange(80, n_t - 40), 4, replace=False):
    brightness += 14 * np.exp(-((np.arange(n_t) - centre) / 9.0) ** 2)

logf = np.log10(freqs)[None, :]
width = 0.018  # line width in log10(Hz)
line = brightness[:, None] * np.exp(-((logf - np.log10(f_pe)[:, None]) / width) ** 2)
background = 0.3 * (freqs[None, :] / 300.0) ** -1.4 * rng.lognormal(0, 0.35, (n_t, n_f))
noise = rng.lognormal(-1.6, 0.4, (n_t, n_f))
intensity = line + background + noise

# Fade the spectrogram into the dark left side, where the headline sits.
fade = np.clip((t - 0.38) / 0.22, 0, 1) ** 1.5
intensity = intensity * fade[:, None] + 0.05

W, H, DPI = 2400, 900, 200
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
ax = fig.add_axes([0, 0, 1, 1])
fig.patch.set_facecolor("#000000")
ax.pcolormesh(t, freqs, intensity.T, shading="gouraud", cmap="magma", norm=LogNorm(vmin=0.3, vmax=22))
ax.set_yscale("log")
ax.set_xlim(0, 1)
ax.set_ylim(150, 9000)
ax.axis("off")

out = ROOT / "Images" / "hero_voyager_plasma.jpg"
fig.savefig(out, dpi=DPI, facecolor="#000000", pil_kwargs={"quality": 85, "optimize": True, "progressive": True})
print(out, out.stat().st_size // 1024, "KB")
