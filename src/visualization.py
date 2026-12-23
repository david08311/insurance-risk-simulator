"""Fixed base distribution, paired scenarios and proportional inflation."""
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", str(Path(__file__).resolve().parents[1] / ".mplcache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

NAVY, TEAL, RED = "#163956", "#00837D", "#B53D4A"
METRICS = ["Expected loss", "99% VaR", "99% ES"]
COLORS = [NAVY, TEAL, RED]


def canvas(title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(10, 5.8))
    fig.subplots_adjust(left=0.105, right=0.96, top=0.76, bottom=0.17)
    fig.text(0.105, 0.9, title, fontsize=19, color=NAVY, weight="bold")
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#DFE8ED")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=7, colors=NAVY)
    return fig, ax


def save(fig, ax, path):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.025), ncol=4,
              frameon=False, borderaxespad=0, columnspacing=1.3)
    fig.savefig(path, dpi=240, facecolor="white")
    plt.close(fig)


def plot_reports(base, results, folder):
    summary = results.iloc[0]
    fig, ax = canvas("Annual losses in the base case", "Annual claims (CAD millions)", "Simulated years")
    millions = base / 1e6
    threshold = summary["99% VaR"] / 1e6
    edges = np.unique(np.append(np.histogram_bin_edges(millions, bins=85), threshold))
    _, _, bars = ax.hist(millions, bins=edges, color="#82C8C1", edgecolor="white", linewidth=0.4)
    for bar in bars:
        if bar.get_x() >= threshold:
            bar.set_facecolor(RED)
    ax.axvspan(threshold, millions.max(), color=RED, alpha=0.09)
    for label, color, style in [("Expected loss", NAVY, "-"), ("95% VaR", TEAL, "--"),
                                ("99% VaR", RED, "--"), ("99% ES", RED, "-")]:
        ax.axvline(summary[label] / 1e6, color=color, linestyle=style, lw=2, label=label)
    if millions.max() > threshold:
        ax.text((threshold + millions.max()) / 2, 0.65, "Worst 1%",
                transform=ax.get_xaxis_transform(), ha="center", color=RED, weight="bold")
    ax.yaxis.set_major_formatter("{x:,.0f}")
    save(fig, ax, folder / "loss_distribution.png")

    fig, ax = canvas("Annual losses across stress scenarios", "", "CAD millions")
    positions = np.arange(len(results))
    for offset, (metric, color) in enumerate(zip(METRICS, COLORS)):
        ax.bar(positions + (offset - 1) * 0.25, results[metric] / 1e6, 0.235, color=color, label=metric)
    ax.set_xticks(positions, ["Base case", "Claims\ninflation", "Increased claim\nfrequency",
                              "Severe stress", "Extreme stress"])
    save(fig, ax, folder / "stress_comparison.png")

    fig, ax = canvas("Effect of claims inflation at fixed frequency", "Increase in claim size", "CAD millions")
    inflation = np.arange(0, 51, 5) / 100
    for metric, color, marker in zip(METRICS, COLORS, ["o", "s", "^"]):
        values = summary[metric] * (1 + inflation)
        ax.plot(inflation, values / 1e6, marker=marker, color=color, label=metric, lw=2)
    ax.set_xticks(inflation)
    ax.xaxis.set_major_formatter(PercentFormatter(1))
    save(fig, ax, folder / "sensitivity_analysis.png")
