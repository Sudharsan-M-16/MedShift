"""Rebuild aggregate results and figures from saved per-example predictions."""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .io import atomic, digest, save_csv
from .metrics import bootstrap, curve, probability_metrics, reliability, retained
from .referral import assemble


def table(df):
    def cell(x):
        if pd.isna(x):
            return "undefined"
        return f"{x:.4g}" if isinstance(x, float) else str(x)

    return "\n".join(
        [
            "| " + " | ".join(df.columns) + " |",
            "|" + "---|" * len(df.columns),
            *[
                "| " + " | ".join(map(cell, row)) + " |"
                for row in df.itertuples(index=False, name=None)
            ],
        ]
    )


def plot_transfer(summary, dest, synthetic):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), constrained_layout=True)
    for (cohort, method), rows in summary.groupby(["cohort", "method"]):
        rows = rows.sort_values("target")
        x = 100 * (1 - rows.target)
        label = f"{cohort.upper()} - {method}"
        style = {
            "marker": "o" if method == "confidence" else "s",
            "linestyle": "-" if method == "confidence" else "--",
            "color": "#15747b" if cohort == "nih" else "#a34621",
            "label": label,
        }
        axes[0].plot(x, 100 * rows.referral_rate, **style)
        axes[1].plot(x, 100 * rows.matched_risk, **style)
    axes[0].plot([10, 20], [10, 20], ":", color="0.45", label="intended workload")
    axes[0].set(title="Frozen NIH cutoff", ylabel="Observed referral (%)")
    axes[1].set(title="Equal referral workload", ylabel="Error among accepted (%)")
    for ax in axes:
        ax.set(xlabel="Target referral (%)", xticks=[10, 20])
        ax.set_ylim(bottom=0)
        ax.legend(fontsize=8)
    fig.suptitle(
        "Synthetic demonstration" if synthetic else "Pleural effusion referral policies"
    )
    fig.savefig(dest / "referral-transfer.png", dpi=160)
    plt.close(fig)


def report(cfg, cohorts, only_seed=None):
    out = cfg["output"]
    dest = out / ("report-" + "-".join(cohorts))
    if only_seed is not None:
        cfg = {**cfg, "seeds": [only_seed]}
        dest = dest.with_name(f"{dest.name}-seed-{only_seed}")
    dest.mkdir(exist_ok=True)
    scores, selections, intervals, matched, reviews, audits, viewmix = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    fig, axes = plt.subplots(
        3,
        len(cohorts),
        figsize=(5 * len(cohorts), 10),
        squeeze=False,
        height_ratios=[3, 1, 3],
    )
    learns, learning_axis = plt.subplots(figsize=(6, 4))
    loss_axis = learning_axis.twinx()
    for seed in cfg["seeds"]:
        root = out / str(seed)
        rules_file = root / "rules.json"
        rules = json.loads(rules_file.read_text())
        from .referral import frozen_rules

        rules["referral_policy"] = frozen_rules(root, rules)
        history = pd.read_csv(root / "history.csv")
        (line,) = learning_axis.plot(
            history.epoch, history.validation_ap, label=str(seed)
        )
        loss_axis.plot(
            history.epoch, history.loss, linestyle=":", color=line.get_color()
        )
        for col, cohort in enumerate(cohorts):
            path = root / f"{cohort}.predictions.csv"
            provenance = json.loads((root / f"{cohort}.provenance.json").read_text())
            if provenance != {
                "predictions": digest(path),
                "rules": digest(rules_file),
                "manifest": digest(out / f"{cohort}.csv"),
            }:
                raise ValueError(
                    "Predictions or their inputs have changed. Rerun evaluation."
                )
            df = pd.read_csv(
                path, dtype={"patient": str, "image": str}, float_precision="round_trip"
            )
            df["dropout"] = -df.mc_std.astype("float32").astype(float)
            meta = {"seed": seed, "cohort": cohort}
            headline = seed == cfg["seeds"][0]
            for method in ("prevalence", "raw", "scaled"):
                p = (
                    np.full(len(df), rules["prevalence"])
                    if method == "prevalence"
                    else df[method]
                )
                z = (
                    None
                    if method == "prevalence"
                    else df.logit
                    / (rules["temperature"] if method == "scaled" else 1.0)
                )
                scores.append(
                    dict(
                        **meta,
                        method=method,
                        prevalence=df.label.mean(),
                        **probability_metrics(df.label, p, z),
                    )
                )
                if headline and method != "prevalence":
                    bins = reliability(df.label, p)
                    save_csv(
                        dest / f"{cohort}.{method}.bins.csv",
                        bins.reset_index().fillna({"n": 0}),
                    )
                    offset = -0.02 if method == "raw" else 0.02
                    axes[1, col].bar(
                        (bins.index + 0.5) / 10 + offset,
                        bins.n.fillna(0),
                        width=0.038,
                        label=method,
                    )
                    axes[1, col].set(
                        xlim=(0, 1), xlabel="Probability bin", ylabel="Cases"
                    )
                    axes[0, col].plot(
                        bins.probability, bins.frequency, "o-", label=method
                    )
            for method in ("full", "confidence", "dropout"):
                accept = (
                    np.ones(len(df), bool)
                    if method == "full"
                    else df[method] >= rules["cutoffs"][method]
                )
                selections.append(
                    dict(
                        **meta, method=method, **retained(df.label, df.decision, accept)
                    )
                )
                if method != "full":
                    points = curve(df.label, df.decision, df[method])
                    save_csv(dest / f"{cohort}.{seed}.{method}.curve.csv", points)
                    # Linear interpolation corresponds to randomization within tied scores.
                    with_zero = pd.concat(
                        [pd.DataFrame({"coverage": [0.0], "risk": [0.0]}), points]
                    )
                    for point in rules["referral_policy"]["points"]:
                        if point["method"] == method:
                            target = point["target"]
                            mass = np.interp(
                                target,
                                with_zero.coverage,
                                with_zero.coverage * with_zero.risk,
                            )
                            matched.append(
                                dict(
                                    **meta,
                                    method=method,
                                    coverage=target,
                                    risk=mass / target,
                                )
                            )
                    if headline:
                        axes[2, col].plot(points.coverage, points.risk, label=method)
            if headline:
                boot = bootstrap(df, rules["cutoffs"], cfg["bootstrap"], seed)
                intervals.append(boot.assign(cohort=cohort, seed=seed))
                image_paths = (
                    pd.read_csv(out / f"{cohort}.csv", dtype={"image": str})
                    .set_index("image")
                    .path
                )
                df["cached_image"] = df.image.map(image_paths)
                df["accepted_confidence"] = (
                    df.confidence >= rules["cutoffs"]["confidence"]
                )
                df["accepted_dropout"] = df.dropout >= rules["cutoffs"]["dropout"]
                for category, mask in {
                    "false positive": (df.label == 0) & (df.decision == 1),
                    "accepted false negative": (df.label == 1)
                    & (df.decision == 0)
                    & df.accepted_confidence,
                    "deferred positive": (df.label == 1)
                    & (df.confidence < rules["cutoffs"]["confidence"]),
                }.items():
                    pool = df[mask]
                    reviews.append(
                        pool.sample(min(10, len(pool)), random_state=seed).assign(
                            cohort=cohort, category=category
                        )
                    )
                axes[0, col].plot([0, 1], [0, 1], "k:", label="ideal")
                axes[0, col].set(
                    title=("Synthetic " if cfg["synthetic"] else "")
                    + ("NIH" if cohort == "nih" else "CheXpert"),
                    xlabel="Mean predicted probability",
                    ylabel="Observed positive fraction",
                )
                axes[2, col].axhline(
                    (df.label != df.decision).mean(),
                    linestyle=":",
                    label="random deferral",
                )
                axes[2, col].set(
                    xlabel="Fraction accepted", ylabel="Error rate among accepted"
                )
                for ax in (axes[0, col], axes[2, col]):
                    ax.set(xlim=(0, 1), ylim=(-0.02, 1.02))
                    ax.legend()
                audit = json.loads((out / f"{cohort}.audit.json").read_text())
                audits.extend(dict(cohort=cohort, **row) for row in audit["cohorts"])
                viewmix.extend(dict(cohort=cohort, **row) for row in audit["views"])
    fig.tight_layout()
    fig.savefig(dest / "reliability-risk.png", dpi=130)
    plt.close(fig)
    learning_axis.set(xlabel="Epoch", ylabel="Validation average precision")
    loss_axis.set_ylabel("Training loss (dotted)")
    learning_axis.legend(title="Seed")
    learns.tight_layout()
    learns.savefig(dest / "training.png", dpi=130)
    plt.close(learns)
    score, sel = pd.DataFrame(scores), pd.DataFrame(selections)
    ci = pd.concat(intervals, ignore_index=True)
    spread = score.groupby(["cohort", "method"])[
        ["auroc", "average_precision", "brier", "ece"]
    ].agg(["mean", "std"])
    spread.columns = ["_".join(c) for c in spread.columns]
    for name, frame in [
        ("scores", score),
        ("decisions", sel),
        ("intervals", ci),
        ("matched-coverage", pd.DataFrame(matched)),
        ("seed-summary", spread.reset_index()),
        ("error-review", pd.concat(reviews)),
        ("cohorts", pd.DataFrame(audits)),
        ("views", pd.DataFrame(viewmix)),
    ]:
        save_csv(dest / f"{name}.csv", frame)
    head = sel[sel.seed == cfg["seeds"][0]]
    result = head[(head.cohort == cohorts[-1]) & (head.method == "confidence")].iloc[0]
    headline_scores = score[score.seed == cfg["seeds"][0]].set_index(
        ["cohort", "method"]
    )
    calibration_change = (
        headline_scores.at[(result.cohort, "scaled"), "brier"]
        - headline_scores.at[(result.cohort, "raw"), "brier"]
    )
    dropout_result = head[
        (head.cohort == result.cohort) & (head.method == "dropout")
    ].iloc[0]
    title = (
        "Synthetic pipeline demonstration"
        if cfg["synthetic"]
        else "MedShift retrospective study"
    )
    lines = [
        f"# {title}",
        "",
        (
            "All observations below come from generated geometric images."
            if cfg["synthetic"]
            else "Task: classify report-labeled pleural effusion on frontal chest radiographs."
        ),
        "",
        (
            f"At the frozen NIH confidence cutoff, the {result.cohort} cohort had {result.accepted} of {result.total} "
            f"cases accepted, {result.errors} accepted errors and {result.deferred_positives} positive cases deferred."
        ),
        "",
        (
            f"The dropout rule accepted {dropout_result.accepted} cases with {dropout_result.errors} errors. "
            f"Source-fitted temperature scaling changed the Brier score by {calibration_change:+.4f} on this cohort (lower is better)."
        ),
        "",
        "## Cohorts and evaluation design",
        "",
        (
            "NIH patients → training / checkpoint selection / calibration / held-out test. "
            "CheXpert validation studies → external evaluation with frozen NIH cutoffs. One frontal image per external study."
        ),
        "",
        table(pd.DataFrame(audits)),
        "",
        "## Probability estimates",
        "",
        table(score[score.seed == cfg["seeds"][0]].drop(columns="seed")),
        "",
        "## Frozen decisions",
        "",
        table(head.drop(columns="seed")),
        "",
        "![Calibration and deferral curves](reliability-risk.png)",
        "",
        "## Sampling uncertainty",
        "",
        table(ci),
        "",
        "## Training and interpretation",
        "",
        "![Training histories](training.png)",
        "",
        (
            "Bootstrap intervals resample patients and preserve paired predictions. Seed variation is summarized in "
            "seed-summary.csv. Bin counts, matched-coverage comparisons and AP/PA counts accompany this report. "
            "Threshold ties are retained together. A fixed cutoff can yield different coverage at each site."
        ),
        "",
        (
            "Differences in case mix, prevalence, projection and how labels were assigned can all affect the comparison. "
            "The validation cohort limits precision. These retrospective estimates do not establish clinical utility."
        ),
    ]
    referral = assemble(cfg, cohorts, dest)
    summary = referral[referral.seed == cfg["seeds"][0]]
    plot_transfer(summary, dest, cfg["synthetic"])
    lines += [
        "",
        "## Referral policy transfer",
        "",
        "![Frozen and matched referral workload](referral-transfer.png)",
        "",
        (
            "NIH counts images. CheXpert counts studies represented by one frontal image. "
            "The missed-positive rate counts retained false negatives per 1,000 eligible cases. "
            "Drift uses percentage points relative to the achieved NIH calibration workload."
        ),
        "",
        table(
            summary[
                [
                    "cohort",
                    "method",
                    "target",
                    "total",
                    "deferred",
                    "accepted",
                    "errors",
                    "deferred_positives",
                    "referral_rate",
                    "calibration_drift_pp",
                    "missed_per_1000",
                    "retained_risk",
                    "matched_risk",
                    "aurc",
                    "random_expected_risk",
                ]
            ]
        ),
        "",
        (
            "The companion referral-policy.csv includes both cutoffs. Referral intervals, projection summaries, "
            "and inference cost are available in the corresponding CSV files."
        ),
    ]
    if "chexpert" not in cohorts:
        lines += ["", "External evaluation is pending."]
    atomic(
        dest / "report.md",
        lambda path: path.write_text("\n".join(lines) + "\n", encoding="utf8"),
    )
    print(dest / "report.md")
    return dest
