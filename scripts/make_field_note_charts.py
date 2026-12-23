"""Chart for Field Note 01: recorded passes closer than the Moon track discoveries, not asteroids.

Inputs (aggregates only, per ADR-008):
  - passes within 1 lunar distance per year, from the curated deep_space_db archive
    (JPL close-approach data, computed from JPL's current orbit catalog);
  - near-Earth asteroid discoveries per year, all surveys, from NASA CNEOS
    (https://cneos.jpl.nasa.gov/stats/site_all.json).

    python scripts/make_field_note_charts.py --as-of 2026-12-22
Writes Images/field_note_01_close_approaches.png and its _large variant.
"""
import argparse
import datetime
import json
import os
import sqlite3
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB = Path(os.environ.get("DEEP_SPACE_DB_PATH", ROOT.parent / "deep_space_db" / "deep_space_research.db"))
CNEOS = "https://cneos.jpl.nasa.gov/stats/site_all.json"
# Year each survey first reported 50 or more near-Earth asteroid discoveries (CNEOS, data date Dec 19, 2026).
SURVEYS = [(1998, "LINEAR"), (2004, "Catalina"), (2011, "Pan-STARRS"), (2017, "ATLAS"), (2021, "Bok NEO Survey")]
TEAL, GRAY, INK = "#0f766e", "#64748b", "#1f2937"


def load(as_of: str):
    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    close = dict((int(y), n) for y, n in conn.execute(
        "SELECT substr(cd_utc, 1, 4), COUNT(*) FROM baseline_neo_close_approach "
        "WHERE miss_distance_lunar < 1 AND cd_utc <= ? GROUP BY 1", (f"{as_of}T00:00:00Z",)))
    conn.close()
    meta, surveys = json.load(urllib.request.urlopen(CNEOS, timeout=30))
    disc = {}
    for s in surveys:
        for y, n in s["data"]:
            disc[int(y)] = disc.get(int(y), 0) + n
    return close, disc, meta["dataDate"]


def _us(d: datetime.date) -> str:
    return f"{d:%b} {d.day}, {d.year}"


def draw(close, disc, as_of, data_date, out: Path, dpi: int):
    years = list(range(1995, int(as_of[:4]) + 1))
    as_of_us = _us(datetime.date.fromisoformat(as_of))
    data_us = _us(datetime.datetime.strptime(data_date, "%Y-%b-%d").date())
    fig, ax = plt.subplots(figsize=(10, 5.2), dpi=dpi)
    last = years[-1]
    ax.bar(years[:-1], [close.get(y, 0) for y in years[:-1]], color=TEAL, width=0.75,
           label="Recorded passes closer than the Moon (left)")
    ax.bar([last], [close.get(last, 0)], color=TEAL, alpha=0.45, width=0.75, hatch="///", edgecolor="white",
           label=f"{last}, through {as_of_us[:-6]}")
    ax.set_ylabel("Passes within 1 lunar distance per year", color=TEAL)
    ax.tick_params(axis="y", colors=TEAL)
    ax2 = ax.twinx()
    ax2.plot(years, [disc.get(y, 0) for y in years], color=GRAY, linewidth=2.2,
             label="Near-Earth asteroids discovered (right)")
    ax2.set_ylabel("Discoveries per year, all surveys", color=GRAY)
    ax2.tick_params(axis="y", colors=GRAY)
    ax2.set_ylim(0, max(disc.get(y, 0) for y in years) * 1.25)
    ax.set_ylim(0, max(close.get(y, 0) for y in years) * 1.25)
    for y, name in SURVEYS:
        ax.axvline(y, color=INK, alpha=0.18, linewidth=1)
        ax.text(y + 0.2, ax.get_ylim()[1] * 0.97, name, rotation=90, va="top", fontsize=8, color=INK, alpha=0.7)
    for side in ("top",):
        ax.spines[side].set_visible(False)
        ax2.spines[side].set_visible(False)
    ax.set_xlim(years[0] - 0.8, last + 0.8)
    ax.set_title("Passes closer than the Moon track discoveries, not asteroids (r = 0.96, 2000 to 2025)",
                 loc="left", fontsize=12, color=INK)
    handles = ax.get_legend_handles_labels()[0] + ax2.get_legend_handles_labels()[0]
    labels = ax.get_legend_handles_labels()[1] + ax2.get_legend_handles_labels()[1]
    fig.legend(handles, labels, loc="lower center", ncol=3, bbox_to_anchor=(0.5, 0.075), frameon=False, fontsize=9)
    fig.text(0.01, 0.012, f"Prabhu's Deep Space Labs. Passes: JPL close-approach data in our curated archive, as of {as_of_us}, "
             f"computed from JPL's current orbit catalog.\nDiscoveries: NASA CNEOS, data as of {data_us}. "
             "Survey lines: first year each survey reported 50 or more discoveries.", fontsize=7.5, color=GRAY)
    fig.tight_layout(rect=(0, 0.14, 1, 1))
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    print("[OK]", out)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--as-of", required=True, help="cutoff date, YYYY-MM-DD")
    args = p.parse_args()
    close, disc, data_date = load(args.as_of)
    images = ROOT / "Images"
    draw(close, disc, args.as_of, data_date, images / "field_note_01_close_approaches.png", 110)
    draw(close, disc, args.as_of, data_date, images / "field_note_01_close_approaches_large.png", 220)


if __name__ == "__main__":
    main()
