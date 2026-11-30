"""Frozen referral policies and uncertainty conditional on the fitted source rules."""

import json
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import entr

from .io import digest, save_csv
from .metrics import cutoff, retained


def policy_spec():
    with (Path(__file__).resolve().parent.parent / "evaluation.toml").open(
        "rb"
    ) as stream:
        return tomllib.load(stream)


def freeze(frame):
    spec = policy_spec()
    points = []
    for coverage in (spec["primary_coverage"], spec["secondary_coverage"]):
        for method in ("confidence", "dropout"):
            threshold = cutoff(frame[method], coverage)
            points.append(
                {
                    "method": method,
                    "target": coverage,
                    "cutoff": threshold,
                    "calibration_referral": float((frame[method] < threshold).mean()),
                }
            )
    return {"spec": spec, "points": points}


def frozen_rules(root, rules):
    if "referral_policy" in rules:
        if digest(root / "calibration.csv") != rules["calibration_sha256"]:
            raise ValueError("Calibration predictions have changed")
        return rules["referral_policy"]
    # Older runs retain verified prediction/rule sidecars and the source calibration frame.
    frame = pd.read_csv(root / "calibration.csv", float_precision="round_trip")
    frame["dropout"] = -frame.mc_std.astype("float32").astype(float)
    policy = freeze(frame)
    for point in policy["points"]:
        if point["target"] == policy["spec"]["primary_coverage"] and not np.isclose(
            point["cutoff"], rules["cutoffs"][point["method"]], rtol=0, atol=1e-14
        ):
            raise ValueError(
                "Legacy source cutoff mismatch. Recalibrate and reevaluate."
            )
    return policy


def ranking(errors, scores, targets):
    """Expected cumulative errors within each tie group at all integer prefixes."""
    order = np.argsort(-np.asarray(scores), kind="stable")
    sorted_scores = np.asarray(scores)[order]
    starts = np.r_[0, np.flatnonzero(np.diff(sorted_scores)) + 1]
    sizes = np.diff(np.r_[starts, len(order)])
    group_errors = np.add.reduceat(np.asarray(errors, dtype=float)[order], starts)
    expected_errors = np.cumsum(np.repeat(group_errors / sizes, sizes))
    k = np.arange(1, len(order) + 1)
    masses = np.asarray(targets) * len(order)
    risks = np.interp(masses, np.r_[0, k], np.r_[0, expected_errors]) / masses
    return float((expected_errors / k).mean()), risks


def endpoints(y, d, scores, policy):
    result = {}
    errors = y != d
    for method in ("confidence", "dropout"):
        points = [p for p in policy["points"] if p["method"] == method]
        area, matched = ranking(errors, scores[method], [p["target"] for p in points])
        for point, fixed_risk in zip(points, matched):
            accepted = scores[method] >= point["cutoff"]
            referral = 1 - accepted.mean()
            result[(method, point["target"])] = {
                "referral_rate": referral,
                "calibration_drift_pp": 100
                * (referral - point["calibration_referral"]),
                "missed_per_1000": 1000 * np.mean(accepted & (y == 1) & (d == 0)),
                "retained_risk": errors[accepted].mean() if accepted.any() else np.nan,
                "aurc": area,
                "matched_risk": fixed_risk,
                "random_expected_risk": errors.mean(),
            }
    return result


def summarize_frame(df, policy, meta):
    scores = {m: df[m].to_numpy() for m in ("confidence", "dropout")}
    y, d = df.label.to_numpy(), df.decision.to_numpy()
    values = endpoints(y, d, scores, policy)
    rows = []
    for point in policy["points"]:
        m, target = point["method"], point["target"]
        counts = retained(y, d, scores[m] >= point["cutoff"])
        rows.append(
            {
                **meta,
                **point,
                **counts,
                "deferred": len(df) - counts["accepted"],
                **values[m, target],
            }
        )
    return rows


def patient_draws(df, policy, count, seed):
    groups = list(df.reset_index(drop=True).groupby("patient").indices.values())
    rng = np.random.default_rng(seed)
    y, d = df.label.to_numpy(), df.decision.to_numpy()
    scores = {m: df[m].to_numpy() for m in ("confidence", "dropout")}
    rows = []
    for draw in range(count):
        idx = np.concatenate(
            [groups[i] for i in rng.integers(len(groups), size=len(groups))]
        )
        estimates = endpoints(
            y[idx], d[idx], {k: v[idx] for k, v in scores.items()}, policy
        )
        for (method, target), estimates_at_target in estimates.items():
            rows.append(
                dict(draw=draw, method=method, target=target, **estimates_at_target)
            )
    return pd.DataFrame(rows).set_index(["draw", "method", "target"])


def intervals(draws, comparison):
    long = draws.reset_index().melt(
        id_vars=["draw", "method", "target"], var_name="metric"
    )
    groups = long.groupby(["method", "target", "metric"]).value
    return (
        pd.DataFrame(
            {
                "lower": groups.quantile(0.025),
                "upper": groups.quantile(0.975),
                "valid_draws": groups.count(),
                "draws": groups.size(),
            }
        )
        .reset_index()
        .assign(comparison=comparison)
    )


def assemble(cfg, cohorts, dest):
    out = cfg["output"]
    rows, subgroups, uncertainty, sensitivity, benchmarks = [], [], [], [], []
    site_draws = {}
    for seed in cfg["seeds"]:
        root = out / str(seed)
        rules = json.loads((root / "rules.json").read_text())
        policy = frozen_rules(root, rules)
        for cohort in cohorts:
            df = pd.read_csv(
                root / f"{cohort}.predictions.csv",
                dtype={"patient": str},
                float_precision="round_trip",
            )
            df["dropout"] = -df.mc_std.astype("float32").astype(float)
            meta = {
                "seed": seed,
                "cohort": cohort,
                "unit": policy["spec"]["units"][cohort],
            }
            # Verify the monotone entropy relationship on distinct confidence scores.
            p = df.raw.to_numpy(dtype=float)
            entropy = entr(p) + entr(1 - p)
            order = np.argsort(df.confidence.to_numpy())
            if np.any(np.diff(entropy[order]) > 1e-12):
                raise ValueError("Entropy and confidence ordering disagree")
            rows.extend(summarize_frame(df, policy, meta))
            if seed != cfg["seeds"][0]:
                continue
            for view, subset in df.groupby("view"):
                subgroups.extend(
                    summarize_frame(
                        subset,
                        policy,
                        dict(**meta, view=view, positives=int(subset.label.sum())),
                    )
                )
            if cohort == "chexpert":
                audit = json.loads((out / "chexpert.audit.json").read_text())
                raw_count = audit.get("uncertain_frontal")
                if raw_count is None and audit["excluded_nonbinary"]:
                    raise ValueError(
                        "Prepare and evaluate CheXpert again to audit uncertain labels"
                    )
                raw_count = raw_count or 0
                extra_count = audit.get("uncertain_only_studies", 0)
                for mapping in (0, 1):
                    alt = df
                    if extra_count:
                        extra = pd.read_csv(
                            root / "chexpert.uncertain.csv",
                            dtype={"patient": str},
                            float_precision="round_trip",
                        )
                        proof = json.loads(
                            (root / "chexpert.uncertain.provenance.json").read_text()
                        )
                        if len(extra) != extra_count or proof != {
                            "rules": digest(root / "rules.json"),
                            "manifest": digest(out / "chexpert.uncertain.csv"),
                            "predictions": digest(root / "chexpert.uncertain.csv"),
                        }:
                            raise ValueError("Uncertain cohort provenance mismatch")
                        alt = pd.concat(
                            [df, extra.assign(label=mapping)], ignore_index=True
                        )
                    sensitivity.extend(
                        summarize_frame(
                            alt,
                            policy,
                            dict(
                                **meta,
                                uncertain_as=mapping,
                                uncertain_frontal=raw_count,
                                added_studies=extra_count,
                                informative=bool(extra_count),
                            ),
                        )
                    )
            draws = patient_draws(
                df, policy, cfg["bootstrap"], seed + (cohort == "chexpert")
            )
            site_draws[cohort] = draws
            uncertainty.append(intervals(draws, cohort))
            paired = draws.xs("dropout", level="method") - draws.xs(
                "confidence", level="method"
            )
            paired = (
                paired.reset_index()
                .assign(method="dropout_minus_confidence")
                .set_index(draws.index.names)
            )
            uncertainty.append(intervals(paired, cohort))
        timing = root / "benchmark.csv"
        if timing.exists():
            benchmarks.append(pd.read_csv(timing).assign(seed=seed))
    result = pd.DataFrame(rows)
    keys = ["seed", "method", "target"]
    if {"nih", "chexpert"}.issubset(site_draws):
        site_difference = site_draws["chexpert"] - site_draws["nih"]
        uncertainty.append(intervals(site_difference, "chexpert_minus_nih"))
        source = result[result.cohort == "nih"][keys + ["referral_rate"]].rename(
            columns={"referral_rate": "nih_referral"}
        )
        result = result.merge(source, on=keys, validate="many_to_one")
        result["nih_test_drift_pp"] = 100 * (result.referral_rate - result.nih_referral)
    save_csv(dest / "referral-policy.csv", result)
    save_csv(dest / "referral-intervals.csv", pd.concat(uncertainty))
    save_csv(dest / "referral-views.csv", pd.DataFrame(subgroups))
    if sensitivity:
        save_csv(dest / "label-sensitivity.csv", pd.DataFrame(sensitivity))
    if benchmarks:
        timing = pd.concat(benchmarks)
        save_csv(
            dest / "inference-cost.csv", result.merge(timing, on=["seed", "method"])
        )
    return result
