#!/usr/bin/env python3
"""Draw the animated illustration of the home page from the real data of Week 1.

One dollar invested in US stocks and in Treasury bills in July 1926, drawn year by year, with the estimate
of the equity premium and its 95% confidence interval as the sample grows. Writes site_assets/premium.gif
and the still image site_assets/premium.png, which visitors see if their device asks for reduced motion.
The website build copies both files and does not run this script. Requires matplotlib and ffmpeg.
"""
import subprocess
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402

TOOLS = Path(__file__).resolve().parent
ASSETS = TOOLS / "site_assets"
WORKBOOK = TOOLS.parent / "weeks" / "week01" / "week01_data.xlsx"
PAPER, NAVY, AMBER, SLATE, RULE = "#F4F6FA", "#1F3864", "#C9861A", "#566375", "#C9D2DE"
WIDTH, HEIGHT, DPI, FPS = 5.4, 4.0, 200, 15
DRAW, HOLD = 75, 45     # frames


def load():
    d = pd.read_excel(WORKBOOK, sheet_name="Factors_Monthly", header=1)
    d["date"] = pd.to_datetime(d["Month"])
    d["stocks"] = np.cumprod(1 + (d["Mkt-RF"] + d["RF"]) / 100)
    d["bills"] = np.cumprod(1 + d["RF"] / 100)
    return d


def money(v):
    return f"${v:,.0f}" if v >= 10 else f"${v:.2f}"


def draw(fig, d, k):
    """Frame with the first k months of data."""
    fig.clear()
    ax = fig.add_axes([0.1, 0.12, 0.66, 0.8])
    fig.patch.set_facecolor(PAPER)
    ax.set_facecolor(PAPER)
    s = d.iloc[:k]
    ax.plot(s.date, s.stocks, color=NAVY, lw=2.2)
    ax.plot(s.date, s.bills, color=AMBER, lw=2.2)
    ax.set_yscale("log")
    ax.set_xlim(d.date.iloc[0], d.date.iloc[-1])
    ax.set_ylim(0.3, d.stocks.max() * 2.5)
    ax.set_yticks([1, 10, 100, 1000, 10000, 100000])
    ax.set_yticklabels(["$1", "$10", "$100", "$1k", "$10k", "$100k"])
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(RULE)
    ax.tick_params(colors=SLATE, labelsize=8, length=0)
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.grid(axis="y", color=RULE, lw=0.6)
    last = s.iloc[-1]
    ax.annotate(f"Stocks {money(last.stocks)}", (last.date, last.stocks), xytext=(6, 0), textcoords="offset points",
                color=NAVY, fontsize=9, fontweight="bold", va="center", annotation_clip=False)
    ax.annotate(f"Bills {money(last.bills)}", (last.date, last.bills), xytext=(6, 0), textcoords="offset points",
                color=AMBER, fontsize=9, fontweight="bold", va="center", annotation_clip=False)
    x = s["Mkt-RF"].to_numpy() * 12
    if len(x) >= 24:
        mean, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
        ax.text(0.02, 0.97, f"Equity premium, {s.date.iloc[0]:%Y}\u2013{last.date:%Y}", transform=ax.transAxes, fontsize=9, color=SLATE, va="top")
        ax.text(0.02, 0.89, f"{mean:.1f}% a year \u00b1 {1.96 * se:.1f}", transform=ax.transAxes, fontsize=13, color=NAVY, va="top", fontweight="bold")


def frames(d):
    n = len(d)
    ks = np.unique(np.linspace(13, n, DRAW).astype(int))
    return list(ks) + [n] * HOLD


def main():
    d = load()
    fig = plt.figure(figsize=(WIDTH, HEIGHT), dpi=DPI)
    w, h = int(WIDTH * DPI), int(HEIGHT * DPI)
    palette = ASSETS / "palette.png"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-"]
    raw = []
    for k in frames(d):
        draw(fig, d, k)
        fig.canvas.draw()
        raw.append(bytes(fig.canvas.buffer_rgba()))
    fig.savefig(ASSETS / "premium.png", dpi=DPI, facecolor=PAPER)
    data = b"".join(raw)
    subprocess.run(cmd + ["-vf", "palettegen=max_colors=64", str(palette)], input=data, check=True)
    subprocess.run(cmd + ["-i", str(palette), "-lavfi", "paletteuse=dither=none", "-loop", "0", str(ASSETS / "premium.gif")], input=data, check=True)
    palette.unlink()
    print("written", ASSETS / "premium.gif")


if __name__ == "__main__":
    main()
