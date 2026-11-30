"""Image-level metrics and patient-clustered uncertainty estimates."""

import math

import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar
from scipy.special import expit
from sklearn.metrics import average_precision_score, roc_auc_score


def temperature(z, y):
    z, y = np.asarray(z), np.asarray(y)
    if len(np.unique(y)) != 2:
        raise ValueError("Calibration cohort must contain both classes")

    def objective(log_t):
        return np.logaddexp(0, (1 - 2 * y) * z / np.exp(log_t)).mean()

    result = minimize_scalar(objective, bounds=(-6, 6), method="bounded")
    if not result.success:
        raise RuntimeError("Temperature fit failed")
    return float(np.exp(result.x))


def scored(frame, temp):
    df = frame.copy()
    df["raw"] = expit(df.logit.astype(float))
    df["scaled"] = expit(df.logit.astype(float) / temp)
    df["decision"] = (df.logit >= 0).astype(int)
    df["confidence"] = abs(df.raw - 0.5)
    df["dropout"] = -df.mc_std.astype(float)
    return df


def cutoff(scores, coverage):
    return float(np.sort(scores)[::-1][math.ceil(len(scores) * coverage) - 1])


def reliability(y, p):
    frame = pd.DataFrame(
        {"y": y, "p": p, "bin": np.minimum((np.asarray(p) * 10).astype(int), 9)}
    )
    return (
        frame.groupby("bin")
        .agg(n=("y", "size"), probability=("p", "mean"), frequency=("y", "mean"))
        .reindex(range(10))
    )


def probability_metrics(y, p, logits=None):
    y, p = np.asarray(y), np.asarray(p, dtype=float)
    bins = reliability(y, p)
    if logits is None:
        safe = np.clip(p, 1e-15, 1 - 1e-15)
        logits = np.log(safe / (1 - safe))
    return {
        "auroc": roc_auc_score(y, logits) if len(np.unique(y)) == 2 else np.nan,
        "average_precision": average_precision_score(y, logits)
        if len(np.unique(y)) == 2
        else np.nan,
        "brier": np.mean((p - y) ** 2),
        "nll": np.logaddexp(0, (1 - 2 * y) * np.asarray(logits)).mean(),
        "ece": (bins.n * abs(bins.probability - bins.frequency)).sum() / len(y),
    }


def retained(y, d, accept):
    y, d, accept = np.asarray(y), np.asarray(d), np.asarray(accept, dtype=bool)
    tp = int(((y == 1) & (d == 1) & accept).sum())
    fp = int(((y == 0) & (d == 1) & accept).sum())
    fn = int(((y == 1) & (d == 0) & accept).sum())
    tn = int(((y == 0) & (d == 0) & accept).sum())
    n = int(accept.sum())
    return {
        "total": len(y),
        "accepted": n,
        "coverage": n / len(y),
        "errors": fp + fn,
        "risk": (fp + fn) / n if n else np.nan,
        "accuracy": (tp + tn) / n if n else np.nan,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "deferred_positives": int(((y == 1) & ~accept).sum()),
        "precision": tp / (tp + fp) if tp + fp else np.nan,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else np.nan,
        "sensitivity": tp / (tp + fn) if tp + fn else np.nan,
        "specificity": tn / (tn + fp) if tn + fp else np.nan,
    }


def curve(y, d, score):
    """Only include coverages attainable by thresholding a tied score."""
    idx = np.argsort(-np.asarray(score), kind="stable")
    scores = np.asarray(score)[idx]
    ends = np.r_[scores[:-1] != scores[1:], True]
    sizes = np.arange(1, len(idx) + 1)
    cumulative = np.cumsum((np.asarray(y) != np.asarray(d))[idx])
    return pd.DataFrame(
        {"coverage": sizes[ends] / len(idx), "risk": cumulative[ends] / sizes[ends]}
    )


def bootstrap(df, rules, draws, seed):
    grouped = list(df.reset_index(drop=True).groupby("patient").indices.values())
    rng = np.random.default_rng(seed)
    records = []
    y, d = df.label.to_numpy(), df.decision.to_numpy()
    p, q = df.raw.to_numpy(), df.scaled.to_numpy()
    accepted = {m: df[m].to_numpy() >= rules[m] for m in ("confidence", "dropout")}
    for _ in range(draws):
        indices = np.concatenate(
            [grouped[i] for i in rng.integers(len(grouped), size=len(grouped))]
        )
        truth, decisions = y[indices], d[indices]
        raw, scaled = p[indices], q[indices]
        a = retained(truth, decisions, accepted["confidence"][indices])
        b = retained(truth, decisions, accepted["dropout"][indices])
        records.append(
            {
                "auroc": roc_auc_score(truth, df.logit.to_numpy()[indices])
                if len(np.unique(truth)) == 2
                else np.nan,
                "raw_brier": np.mean((raw - truth) ** 2),
                "scaled_brier": np.mean((scaled - truth) ** 2),
                "scaled_minus_raw_brier": np.mean(
                    (scaled - truth) ** 2 - (raw - truth) ** 2
                ),
                "confidence_coverage": a["coverage"],
                "confidence_risk": a["risk"],
                "dropout_coverage": b["coverage"],
                "dropout_risk": b["risk"],
                "dropout_minus_confidence_risk": b["risk"] - a["risk"],
            }
        )
    values = pd.DataFrame(records)
    return (
        pd.DataFrame(
            {
                "lower": values.quantile(0.025),
                "upper": values.quantile(0.975),
                "valid_draws": values.count(),
                "draws": draws,
            }
        )
        .rename_axis("metric")
        .reset_index()
    )
