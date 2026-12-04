"""Rebuild exploratory NIH outputs without updating original study artifacts."""

import json
import platform
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from PIL import Image, ImageFilter
from scipy.special import logit

from medshift.io import configure, digest, manifest, save_csv, save_json
from medshift.metrics import curve, probability_metrics, scored, temperature
from medshift.model import Radiographs, batch_outputs, load_best, seed_all
from medshift.referral import freeze, intervals, patient_draws, summarize_frame

SEED = 20261204
LEVELS = {
    "brightness": (0.75, 0.50),
    "contrast": (0.75, 0.50),
    "noise": (10, 25),
    "blur": (1, 3),
    "resolution": (112, 56),
}


def corrupt(image, kind, level, seed):
    if kind == "clean":
        return image
    if kind == "blur":
        return image.filter(ImageFilter.GaussianBlur(level))
    if kind == "resolution":
        return image.resize((level, level), Image.Resampling.BILINEAR).resize(
            image.size, Image.Resampling.BILINEAR
        )
    pixels = np.asarray(image, dtype=float)
    if kind == "brightness":
        pixels *= level
    elif kind == "contrast":
        pixels = 127.5 + level * (pixels - 127.5)
    elif kind == "noise":
        pixels += level * np.random.default_rng(seed).normal(size=pixels.shape)
    else:
        raise ValueError(kind)
    return Image.fromarray(np.clip(np.rint(pixels), 0, 255).astype(np.uint8))


def read(path):
    return pd.read_csv(path, dtype={"patient": str}, float_precision="round_trip")


def ensemble(frames):
    identity = ["image", "patient", "label", "view"]
    for f in frames[1:]:
        pd.testing.assert_frame_equal(f[identity], frames[0][identity])
    probs = np.stack([f.raw for f in frames])
    frame = frames[0][identity].copy()
    frame["logit"] = logit(probs.mean(axis=0))
    frame["mc_std"] = probs.std(axis=0)
    return frame


def paired(draws):
    delta = draws.xs("dropout", level="method") - draws.xs("confidence", level="method")
    return (
        delta.reset_index()
        .assign(method="dropout_minus_confidence")
        .set_index(draws.index.names)
    )


def probability(frame, meta):
    return [
        dict(
            **meta,
            probability=score,
            **probability_metrics(
                frame.label, frame[score], frame.logit if score == "raw" else None
            ),
        )
        for score in ("raw", "scaled")
    ]


def clean_results(cfg, out):
    root = cfg["output"]
    duplicates = read(root / "duplicate-audit/cross-split.csv")
    hashes = set(duplicates.loc[duplicates.split == "train", "cache_hash"])
    overlap = set(duplicates.loc[duplicates.cache_hash.isin(hashes), "image"])
    observations, calibration, source_rules = [], [], []
    points, scores, bounds, curves, frozen = [], [], [], [], []
    random_rows = []
    for seed in cfg["seeds"]:
        folder = root / str(seed)
        rules = json.loads((folder / "rules.json").read_text())
        assert digest(folder / "best.pt") == rules["checkpoint"]
        assert digest(folder / "calibration.csv") == rules["calibration_sha256"]
        proof = json.loads((folder / "nih.provenance.json").read_text())
        assert proof == {
            "manifest": digest(root / "nih.csv"),
            "predictions": digest(folder / "nih.predictions.csv"),
            "rules": digest(folder / "rules.json"),
        }
        test = read(folder / "nih.predictions.csv")
        cal = read(folder / "calibration.csv")
        test = test[~test.image.isin(overlap)].reset_index(drop=True)
        cal = cal[~cal.image.isin(overlap)].reset_index(drop=True)
        t = temperature(cal.logit, cal.label)
        cleaned = scored(test, t)
        policy = freeze(scored(cal, t))
        frozen.append(
            {
                "seed": seed,
                "temperature": t,
                "excluded_calibration": 8973 - len(cal),
                "excluded_test": 25596 - len(test),
                "policy": policy,
            }
        )
        for name, frame, rule in [
            ("original_policy_clean_test", test, rules["referral_policy"]),
            ("cleaned_refit", cleaned, policy),
        ]:
            meta = {"seed": str(seed), "variant": name}
            points.extend(summarize_frame(frame, rule, meta))
            scores.extend(probability(frame, meta))
            if name == "cleaned_refit":
                for target in (0.8, 0.9):
                    random_rows.append(
                        {
                            "seed": seed,
                            "target": target,
                            "eligible": len(frame),
                            "expected_accepted": target * len(frame),
                            "expected_errors": target
                            * int((frame.label != frame.decision).sum()),
                            "expected_deferred_positives": (1 - target)
                            * int(frame.label.sum()),
                            "expected_retained_fn": target
                            * int(((frame.label == 1) & (frame.decision == 0)).sum()),
                        }
                    )
            if seed == 17:
                draws = patient_draws(frame, rule, 2000, 17)
                bounds.extend([intervals(draws, name), intervals(paired(draws), name)])
        observations.append(cleaned)
        calibration.append(cal)
        source_rules.append(rules)
    ec, et = ensemble(calibration), ensemble(observations)
    t = temperature(ec.logit, ec.label)
    e_policy = freeze(scored(ec, t))
    e = scored(et, t)
    frozen.append({"seed": "ensemble", "temperature": t, "policy": e_policy})
    scores.extend(probability(e, {"seed": "ensemble", "variant": "own_decision"}))
    for name, decisions in [
        ("own_decision", e.decision),
        ("seed17_decision", observations[0].decision),
    ]:
        frame = e.assign(decision=decisions)
        meta = {"seed": "ensemble", "variant": name}
        points.extend(summarize_frame(frame, e_policy, meta))
        draws = patient_draws(frame, e_policy, 2000, 17)
        bounds.extend([intervals(draws, name), intervals(paired(draws), name)])
        for m in ("confidence", "dropout"):
            curves.append(
                curve(frame.label, frame.decision, frame[m]).assign(**meta, method=m)
            )
    ref = observations[0]
    for m in ("confidence", "dropout"):
        curves.append(
            curve(ref.label, ref.decision, ref[m]).assign(
                seed="17", variant="cleaned_refit", method=m
            )
        )
    save_csv(out / "random-referral.csv", pd.DataFrame(random_rows))
    save_json(out / "refitted-rules.json", frozen)
    save_csv(out / "sensitivity-and-ensemble.csv", pd.DataFrame(points))
    save_csv(out / "probability.csv", pd.DataFrame(scores))
    save_csv(out / "intervals.csv", pd.concat(bounds))
    save_csv(out / "risk-curves.csv", pd.concat(curves))
    return ref, source_rules[0]


def subgroups(cfg, out, frame, rules):
    path = cfg["nih"] / "Data_Entry_2017.csv"
    metadata = pd.read_csv(
        path, usecols=["Image Index", "Patient Age", "Patient Gender", "Finding Labels"]
    )
    frame = frame.merge(
        metadata, left_on="image", right_on="Image Index", validate="one_to_one"
    )
    age = pd.to_numeric(frame["Patient Age"], errors="coerce")
    frame["age"] = (
        pd.cut(
            age, [0, 40, 65, 121], right=False, labels=["under40", "40-64", "65-120"]
        )
        .astype("string")
        .fillna("unknown")
    )
    frame["recorded_sex"] = frame["Patient Gender"].fillna("unknown")
    findings = frame["Finding Labels"]
    frame["finding"] = np.select(
        [findings.eq("Effusion"), frame.label.eq(1), findings.eq("No Finding")],
        ["effusion alone", "effusion with other findings", "No Finding"],
        default="other findings",
    )
    rule = rules["referral_policy"]
    points, bounds = [], []
    for dim in ("view", "age", "recorded_sex", "finding"):
        for group, f in frame.groupby(dim):
            meta = {
                "dimension": dim,
                "group": group,
                "patients": f.patient.nunique(),
                "positives": int(f.label.sum()),
            }
            points.extend(summarize_frame(f, rule, meta))
            bounds.append(
                intervals(patient_draws(f, rule, 1000, 17), group).assign(dimension=dim)
            )
    save_csv(out / "subgroups.csv", pd.DataFrame(points))
    save_csv(out / "subgroup-intervals.csv", pd.concat(bounds))
    cutoff = rules["cutoffs"]["confidence"]
    accepted = frame.confidence >= cutoff
    selections = {
        "confident_error": accepted & (frame.label != frame.decision),
        "deferred_positive": ~accepted & frame.label.eq(1),
        "retained_false_negative": accepted & frame.label.eq(1) & frame.decision.eq(0),
    }
    cases = []
    for category, mask in selections.items():
        subset = frame[mask]
        cases.append(
            subset.sort_values(["confidence", "image"], ascending=[False, True])
            .head(25)
            .assign(category=category)
        )
    save_csv(out / "private-failure-review.csv", pd.concat(cases))


def profile(name, call, batch, device):
    def sync():
        if device.type == "cuda":
            torch.cuda.synchronize(device)

    with torch.inference_mode():
        for _ in range(5):
            call()
        sync()
        baseline = (
            torch.cuda.memory_allocated(device) if device.type == "cuda" else None
        )
        if baseline is not None:
            torch.cuda.reset_peak_memory_stats(device)
        elapsed = []
        for _ in range(30):
            start = time.perf_counter()
            call()
            sync()
            elapsed.append(time.perf_counter() - start)
    return {
        "method": name,
        "batch": batch,
        "median_ms": 1000 * np.median(elapsed),
        "p95_ms": 1000 * np.quantile(elapsed, 0.95),
        "images_per_second": batch / np.mean(elapsed),
        "baseline_gpu_bytes": baseline,
        "peak_gpu_bytes": torch.cuda.max_memory_allocated(device)
        if baseline is not None
        else None,
    }


@torch.inference_mode()
def infer(cfg, out, frame, rules):
    rows = manifest(cfg).set_index("image").loc[frame.image].reset_index()
    rng = np.random.default_rng(SEED)
    sampled = (
        rows.groupby("patient", sort=True)
        .sample(n=1, random_state=rng)
        .sample(n=256, random_state=rng)
        .reset_index(drop=True)
    )
    save_csv(out / "private-synthetic-cohort.csv", sampled)
    net, batch = load_best(cfg, 17)
    device = next(net.parameters()).device
    loader = Radiographs(sampled, cfg["output"])
    points, scores, ablations = [], [], []
    for kind, level in [("clean", 0)] + [
        (k, v) for k, values in LEVELS.items() for v in values
    ]:
        seed_all(17)
        outputs, spread = [], {n: [] for n in (5, 10, 20, 50)}
        for offset in range(0, len(sampled), batch):
            images = []
            for idx, path in enumerate(
                loader.paths[offset : offset + batch], start=offset
            ):
                with Image.open(cfg["output"] / path) as image:
                    images.append(
                        loader.transform(corrupt(image, kind, level, SEED + idx))
                    )
            inputs = torch.stack(images).to(device)
            features = net.encoder(inputs)
            outputs.extend(net.head(features).flatten().cpu().tolist())
            net.dropout.train()
            try:
                count = 50
                draws = torch.stack(
                    [
                        net.head(net.dropout(features)).flatten().sigmoid()
                        for _ in range(count)
                    ]
                )
            finally:
                net.dropout.eval()
            for n, values in spread.items():
                values.extend(draws[:n].std(0, unbiased=False).cpu().tolist())

        def result(n, outputs=outputs, spread=spread):
            return scored(
                sampled.assign(logit=outputs, mc_std=spread[n]), rules["temperature"]
            )

        f = result(20)
        meta = {"corruption": kind, "level": level}
        points.extend(summarize_frame(f, rules["referral_policy"], meta))
        scores.extend(probability(f, meta))
        if kind == "clean":
            for n in spread:
                ablations.extend(
                    x
                    for x in summarize_frame(
                        result(n), rules["referral_policy"], {"passes": n}
                    )
                    if x["method"] == "dropout"
                )
    save_csv(out / "corruption-referral.csv", pd.DataFrame(points))
    save_csv(out / "corruption-probability.csv", pd.DataFrame(scores))
    save_csv(out / "pass-ablation.csv", pd.DataFrame(ablations))

    inputs = torch.stack([loader[i][0] for i in range(batch)]).to(device)
    jobs = [
        ("confidence", lambda: net(inputs).sigmoid()),
        ("temperature", lambda: (net(inputs) / rules["temperature"]).sigmoid()),
    ]
    jobs.extend(
        (f"mc{n}", lambda n=n: batch_outputs(net, inputs, n)) for n in (5, 10, 20, 50)
    )
    timings = [profile(name, call, batch, device) for name, call in jobs]
    models = [net] + [load_best(cfg, seed)[0] for seed in (29, 43)]
    timings.append(
        profile(
            "ensemble",
            lambda: torch.stack([m(inputs).sigmoid() for m in models]).mean(0),
            batch,
            device,
        )
    )
    save_csv(out / "profiling.csv", pd.DataFrame(timings))
    return torch.cuda.get_device_name(device) if device.type == "cuda" else "CPU"


def main():
    start = time.perf_counter()
    cfg = configure("study.toml")
    root = cfg["output"]
    out = root / "exploratory"
    out.mkdir(exist_ok=True)
    frame, rules = clean_results(cfg, out)
    subgroups(cfg, out, frame, rules)
    print("Saved duplicate sensitivity, ensemble and subgroup results", flush=True)
    hardware = infer(cfg, out, frame, rules)
    inputs = [
        Path(p)
        for p in (
            "study.toml",
            "evaluation.toml",
            "uv.lock",
            "docs/exploratory-protocol.md",
            __file__,
        )
    ]
    inputs.extend(root / p for p in ("nih.csv", "duplicate-audit/cross-split.csv"))
    inputs.extend(
        root / str(seed) / name
        for seed in cfg["seeds"]
        for name in ("best.pt", "rules.json", "calibration.csv", "nih.predictions.csv")
    )
    save_json(
        out / "provenance.json",
        {
            "git": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "inputs": {
                p.name
                if p.parent.name not in {"17", "29", "43"}
                else f"{p.parent.name}/{p.name}": digest(p)
                for p in inputs
            },
            "hardware": hardware,
            "torch": torch.__version__,
            "cuda": torch.version.cuda,
            "platform": platform.platform(),
            "seconds": time.perf_counter() - start,
            "outputs": {p.name: digest(p) for p in out.glob("*.csv")},
        },
    )
    print(out)


if __name__ == "__main__":
    main()
