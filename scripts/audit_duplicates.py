"""Verify duplicate cached inputs and quantify exclusion sensitivity with frozen policies."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from PIL import Image

from medshift.io import configure, manifest, save_csv


def main():
    cfg = configure("study.toml")
    root = cfg["output"]
    destination = root / "duplicate-audit"
    destination.mkdir(exist_ok=True)
    rows = manifest(cfg)
    rows["cache_hash"] = [
        sha256((root / p).read_bytes()).hexdigest() for p in rows.path
    ]
    repeated = rows[rows.duplicated("cache_hash", keep=False)].copy()
    crossing = repeated[
        repeated.groupby("cache_hash").split.transform("nunique") > 1
    ].copy()
    with ZipFile(cfg["nih"] / "release.zip") as archive:
        names = {Path(n).name: n for n in archive.namelist() if n.endswith(".png")}
        original = []
        for name in crossing.image:
            with Image.open(BytesIO(archive.read(names[name]))) as img:
                pixels = np.asarray(img.convert("L"))
                original.append(
                    sha256(str(pixels.shape).encode() + pixels.tobytes()).hexdigest()
                )
        crossing["source_pixel_hash"] = original
    save_csv(destination / "cross-split.csv", crossing)
    summary = crossing.groupby("cache_hash").agg(
        n=("image", "size"),
        patients=("patient", "nunique"),
        splits=("split", lambda s: ",".join(sorted(s))),
        labels=("label", "nunique"),
        source_versions=("source_pixel_hash", "nunique"),
    )
    print(summary.to_string(index=False), flush=True)
    print(
        "total unique hashes",
        rows.cache_hash.nunique(),
        "repeated groups",
        repeated.cache_hash.nunique(),
        flush=True,
    )
    affected = set(crossing.loc[crossing.split == "test", "image"])
    print("affected test images:", len(affected), flush=True)
    import json

    from medshift.referral import summarize_frame

    results = []
    for seed in cfg["seeds"]:
        folder = root / str(seed)
        df = pd.read_csv(folder / "nih.predictions.csv", float_precision="round_trip")
        df["dropout"] = -df.mc_std.astype("float32").astype(float)
        policy = json.loads((folder / "rules.json").read_text())["referral_policy"]
        for cohort, frame in [
            ("all", df),
            ("excluding_cross_split_hashes", df[~df.image.isin(affected)]),
        ]:
            results.extend(
                summarize_frame(frame, policy, {"seed": seed, "cohort": cohort})
            )
    out = pd.DataFrame(results)
    save_csv(destination / "sensitivity.csv", out)
    print(
        out[(out.seed == 17) & (out.target == 0.9) & (out.method == "confidence")][
            [
                "cohort",
                "total",
                "deferred",
                "errors",
                "fn",
                "deferred_positives",
                "referral_rate",
                "matched_risk",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    main()
