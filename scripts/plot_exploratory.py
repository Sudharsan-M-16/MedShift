"""Render publication figures from aggregate exploratory tables."""

from pathlib import Path
from shutil import copyfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def main():
    source = Path("runs/study/exploratory")
    dest = Path("docs/exploratory-results")
    dest.mkdir(exist_ok=True)
    files = (
        "sensitivity-and-ensemble.csv",
        "probability.csv",
        "intervals.csv",
        "random-referral.csv",
        "subgroups.csv",
        "subgroup-intervals.csv",
        "corruption-referral.csv",
        "corruption-probability.csv",
        "pass-ablation.csv",
        "profiling.csv",
        "provenance.json",
        "refitted-rules.json",
    )
    for name in files:
        copyfile(source / name, dest / name)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "svg.fonttype": "none",
            "svg.hashsalt": "medshift",
        }
    )
    curves = pd.read_csv(source / "risk-curves.csv", dtype={"seed": str})
    fig, ax = plt.subplots(figsize=(7.3, 4.3), layout="constrained")
    for (seed, variant, method), rows in curves.groupby(["seed", "variant", "method"]):
        if variant == "seed17_decision":
            continue
        label = (
            ("Seed 17" if seed == "17" else "Ensemble")
            + " · "
            + ("confidence" if method == "confidence" else "disagreement")
        )
        ax.plot(
            100 * rows.coverage,
            100 * rows.risk,
            label=label,
            color="#207281" if seed == "17" else "#ab532d",
            linestyle="-" if method == "confidence" else "--",
        )
    ax.axvline(80, color=".8", linewidth=0.8)
    ax.axvline(90, color=".8", linewidth=0.8)
    ax.set(
        xlim=(50, 100),
        xlabel="Coverage (%)",
        ylabel="Errors among accepted cases (%)",
        title="Cleaned NIH test · 25,593 images",
    )
    ax.legend(frameon=False)
    fig.savefig(dest / "risk-coverage.svg", metadata={"Date": None})
    plt.close(fig)

    f = pd.read_csv(source / "corruption-referral.csv")
    f = f[(f.method == "confidence") & (f.target == 0.9)].copy()
    titles = [
        f"{k}\n{v:g}" if k != "clean" else "clean"
        for k, v in zip(f.corruption, f.level)
    ]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(9, 6), layout="constrained")
    axes[0].bar(titles, 100 * f.referral_rate, color="#207281")
    axes[1].bar(titles, 100 * f.matched_risk, color="#ab532d")
    axes[0].set(ylabel="Referral (%)", title="Frozen cutoff")
    axes[1].set(ylabel="Retained error (%)", title="Matched 90% coverage")
    fig.suptitle("Synthetic perturbations · 256 held-out NIH patients")
    fig.savefig(dest / "corruption.svg", metadata={"Date": None})
    plt.close(fig)

    profiling = pd.read_csv(source / "profiling.csv")
    ablation = pd.read_csv(source / "pass-ablation.csv").query("target == 0.9")
    mc = profiling.assign(method=profiling.method.str.removeprefix("mc"))
    mc = ablation.assign(method=ablation.passes.astype(str)).merge(mc, on="method")
    baseline = f[f.corruption == "clean"].iloc[0]
    timing = profiling[profiling.method == "confidence"].iloc[0]
    fig, ax = plt.subplots(figsize=(7.3, 4.3), layout="constrained")
    ax.scatter(
        mc.median_ms, 100 * mc.matched_risk, color="#ab532d", label="Head dropout"
    )
    for row in mc.itertuples():
        ax.annotate(
            f"{row.passes} passes",
            (row.median_ms, 100 * row.matched_risk),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9,
        )
    ax.scatter(
        timing.median_ms,
        100 * baseline.matched_risk,
        color="#207281",
        label="Confidence",
    )
    ax.margins(x=0.20, y=0.20)
    ax.set(
        xlabel="Median model latency per batch of 16 (ms)",
        ylabel="Retained error at 90% coverage (%)",
        title="Latency and error ranking on the clean NIH subset",
    )
    ax.legend(frameon=False)
    fig.savefig(dest / "compute-risk.svg", metadata={"Date": None})
    plt.close(fig)

    for path in dest.glob("*.svg"):
        svg = path.read_text(encoding="utf8")
        path.write_text(
            "\n".join(line.rstrip() for line in svg.splitlines()) + "\n",
            encoding="utf8",
        )


if __name__ == "__main__":
    main()
