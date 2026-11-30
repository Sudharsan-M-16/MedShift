"""Fit on source calibration patients and apply frozen rules to each test cohort."""

import json
import platform
from importlib.metadata import version

from .io import digest, manifest, save_csv, save_json, signature
from .metrics import cutoff, scored, temperature
from .model import load_best, predict, seed_all
from .referral import freeze


def calibrate(cfg, seed):
    root = cfg["output"] / str(seed)
    model, batch = load_best(cfg, seed)
    rows = manifest(cfg)
    seed_all(seed)
    pred = predict(cfg, model, rows[rows.split == "calibration"], batch, cfg["passes"])
    t = temperature(pred.logit, pred.label)
    frame = scored(pred, t)
    cutoffs = {
        key: cutoff(frame[key], cfg["coverage"]) for key in ("confidence", "dropout")
    }
    save_csv(root / "calibration.csv", frame)
    benchmark(cfg, model, rows[rows.split == "calibration"], batch, root)
    save_json(
        root / "rules.json",
        {
            "temperature": t,
            "cutoffs": cutoffs,
            "referral_policy": freeze(frame),
            "calibration_sha256": digest(root / "calibration.csv"),
            "nih_manifest": digest(cfg["output"] / "nih.csv"),
            "checkpoint": digest(root / "best.pt"),
            "signature": signature(cfg),
            "prevalence": rows.loc[rows.split == "train", "label"].mean(),
            "config": cfg,
            "python": platform.python_version(),
            "versions": {
                p: version(p)
                for p in [
                    "torch",
                    "torchvision",
                    "numpy",
                    "pandas",
                    "scipy",
                    "scikit-learn",
                    "pillow",
                    "matplotlib",
                ]
            },
        },
    )


def evaluate(cfg, seed, cohort):
    root = cfg["output"] / str(seed)
    rules_path = root / "rules.json"
    rules = json.loads(rules_path.read_text())
    if rules["checkpoint"] != digest(root / "best.pt") or rules[
        "signature"
    ] != signature(cfg):
        raise ValueError("Frozen calibration rules mismatch the model or protocol")
    model, batch = load_best(cfg, seed)
    rows = manifest(cfg, cohort)
    rows = rows[rows.split == ("test" if cohort == "nih" else "external")]
    seed_all(seed)
    pred = predict(cfg, model, rows, batch, cfg["passes"])
    frame = scored(pred, rules["temperature"])
    path = root / f"{cohort}.predictions.csv"
    save_csv(path, frame)
    save_json(
        root / f"{cohort}.provenance.json",
        {
            "rules": digest(rules_path),
            "predictions": digest(path),
            "manifest": digest(cfg["output"] / f"{cohort}.csv"),
        },
    )

    if cohort == "chexpert":
        extras = manifest(cfg, "chexpert.uncertain")
        if not extras.empty:
            seed_all(seed)
            path = root / "chexpert.uncertain.csv"
            save_csv(
                path,
                scored(
                    predict(cfg, model, extras, batch, cfg["passes"]),
                    rules["temperature"],
                ),
            )
            save_json(
                root / "chexpert.uncertain.provenance.json",
                {
                    "rules": digest(rules_path),
                    "manifest": digest(cfg["output"] / "chexpert.uncertain.csv"),
                    "predictions": digest(path),
                },
            )


def benchmark(cfg, model, rows, batch, root):
    """Time model-only inference on identical resident tensors, including MC head passes."""
    import time

    import pandas as pd
    import torch

    from .model import batch_outputs, loader

    device = next(model.parameters()).device
    images, _ = next(iter(loader(cfg, rows, batch)))
    images = images.to(device)
    measurements = []
    model.eval()
    with torch.inference_mode():
        for method, passes in [("confidence", 0), ("dropout", cfg["passes"])]:
            for _ in range(3):
                batch_outputs(model, images, passes)
            if device.type == "cuda":
                torch.cuda.synchronize(device)
                torch.cuda.reset_peak_memory_stats(device)
            start = time.perf_counter()
            for _ in range(10):
                batch_outputs(model, images, passes)
            if device.type == "cuda":
                torch.cuda.synchronize(device)
            elapsed = time.perf_counter() - start
            count = 10 * len(images)
            measurements.append(
                {
                    "method": method,
                    "device": torch.cuda.get_device_name(device)
                    if device.type == "cuda"
                    else "CPU",
                    "batch": len(images),
                    "repeats": 10,
                    "passes": passes,
                    "ms_per_image": 1000 * elapsed / count,
                    "images_per_second": count / elapsed,
                    "peak_gpu_bytes": torch.cuda.max_memory_allocated(device)
                    if device.type == "cuda"
                    else 0,
                }
            )
    save_csv(root / "benchmark.csv", pd.DataFrame(measurements))
