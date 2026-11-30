"""Normalize both releases into auditable, patient-grouped image manifests."""

import tarfile
from pathlib import Path, PurePosixPath

import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from sklearn.model_selection import train_test_split

from .archive import cache_zip, extract_metadata
from .io import atomic, digest, save_csv, save_json


def fit_image(image, size):
    return ImageOps.pad(
        image.convert("L"), (size, size), method=Image.Resampling.BILINEAR, color=0
    )


def parse_nih(labels):
    if pd.isna(labels) or not str(labels).strip():
        raise ValueError("Missing NIH finding labels")
    return int("Effusion" in str(labels).split("|"))


def nih_rows(root, seed):
    candidates = sorted(root.glob("Data_Entry_2017*.csv"))
    if len(candidates) != 1:
        raise ValueError(f"Expected one NIH metadata CSV in {root}")
    df = pd.read_csv(candidates[0], dtype={"Patient ID": str})
    tests = set((root / "test_list.txt").read_text().splitlines())
    if not tests or tests - set(df["Image Index"]):
        raise ValueError("Official NIH test list is empty or mismatches metadata")
    rows = df.rename(
        columns={
            "Image Index": "image",
            "Patient ID": "patient",
            "View Position": "view",
        }
    ).copy()
    if rows.image.duplicated().any() or rows.patient.isna().any():
        raise ValueError("Duplicate NIH images or missing patients")
    official = rows.image.isin(tests)
    if set(rows.loc[official, "patient"]) & set(rows.loc[~official, "patient"]):
        raise ValueError("Official NIH test patients overlap development patients")
    rows = rows[rows.view.isin(["AP", "PA"])].copy()
    rows["label"] = rows["Finding Labels"].map(parse_nih)
    rows["split"] = "test"
    dev = rows[~rows.image.isin(tests)].groupby("patient").label.max()
    train, hold = train_test_split(
        dev.index, test_size=0.2, stratify=dev, random_state=seed
    )
    valid, cal = train_test_split(
        hold, test_size=0.5, stratify=dev.loc[hold], random_state=seed
    )
    for split, patients in [
        ("train", train),
        ("validation", valid),
        ("calibration", cal),
    ]:
        rows.loc[rows.patient.isin(patients), "split"] = split
    rows["study"] = rows.image
    return rows, {
        "input": len(df),
        "excluded_view": len(df) - len(rows),
        "metadata_sha256": digest(candidates[0]),
        "test_list_sha256": digest(root / "test_list.txt"),
    }


def chexpert_rows(root, uncertain_only=False):
    csv = root / "valid.csv"
    df = pd.read_csv(csv)
    frontal = df[df["Frontal/Lateral"].eq("Frontal")]
    label = frontal["Pleural Effusion"]
    binary = label.isin([0, 1])
    uncertain = label.eq(-1)
    rows = frontal[binary | uncertain].sort_values("Path").copy()
    ids = rows.Path.str.extract(r"(?:^|/)(patient\d+)/(study\d+)/[^/]+$")
    if ids.isna().any().any() or rows.Path.duplicated().any():
        raise ValueError("Invalid or duplicate CheXpert image paths")
    rows["patient"], rows["study"] = ids[0], ids[0] + "/" + ids[1]
    definite = rows[rows["Pleural Effusion"].isin([0, 1])]
    extras = rows[(rows["Pleural Effusion"] == -1) & ~rows.study.isin(definite.study)]
    selected = (extras if uncertain_only else definite).drop_duplicates("study").copy()
    selected["image"] = selected.Path
    selected["label"] = selected["Pleural Effusion"].astype(int)
    selected["view"] = selected["AP/PA"].fillna("unknown")
    selected["split"] = "external"
    return selected, {
        "input": len(df),
        "excluded_view": len(df) - len(frontal),
        "excluded_missing": int(frontal["Pleural Effusion"].isna().sum()),
        "excluded_nonbinary": int(label.notna().sum() - binary.sum()),
        "all_label_values": df["Pleural Effusion"]
        .astype("string")
        .fillna("missing")
        .value_counts()
        .to_dict(),
        "frontal_label_values": label.astype("string")
        .fillna("missing")
        .value_counts()
        .to_dict(),
        "uncertain_frontal": int(uncertain.sum()),
        "uncertain_only_studies": int(extras.study.nunique()),
        "excluded_extra_frontal": len(definite) - definite.study.nunique(),
        "metadata_sha256": digest(csv),
    }


def cached_external_paths(rows, root, cache, size):
    paths = []
    for name in rows.image:
        parts = PurePosixPath(name).parts
        if "valid" not in parts or ".." in parts:
            raise ValueError(f"Unexpected validation path {name}")
        source = root.joinpath(*parts[parts.index("valid") :])
        target = cache / ("_".join(parts[parts.index("valid") + 1 :]) + ".png")
        if not target.exists():
            cache_image(source, target, size)
        paths.append(target)
    return paths


def prepare(cfg, cohort):
    root = cfg[cohort]
    if cohort == "nih":
        extract_metadata(root)
    rows, audit = (
        nih_rows(root, cfg["split_seed"]) if cohort == "nih" else chexpert_rows(root)
    )
    cache = cfg["output"] / "cache" / cohort / str(cfg["size"])
    cache.mkdir(parents=True, exist_ok=True)
    if cohort == "nih":
        if any(Path(name).name != name for name in rows.image):
            raise ValueError("Expected bare NIH image names")
        targets = {name: cache / name for name in rows.image}
        missing = {name for name, path in targets.items() if not path.exists()}
        for path in root.rglob("*.png"):
            if path.name in missing:
                cache_image(path, targets[path.name], cfg["size"])
                missing.remove(path.name)
        for archive in sorted(root.glob("*.tar.gz")):
            if not missing:
                break
            with tarfile.open(archive, "r|gz") as tar:
                for item in tar:
                    name = PurePosixPath(item.name).name
                    if item.isfile() and name in missing:
                        with tar.extractfile(item) as stream:
                            from io import BytesIO

                            cache_image(
                                BytesIO(stream.read()), targets[name], cfg["size"]
                            )
                        missing.remove(name)
        if missing and (root / "release.zip").is_file():
            cache_zip(root / "release.zip", missing, targets, cfg["size"], cache_image)
        if missing:
            raise ValueError(
                f"Missing {len(missing)} NIH images, including {min(missing)}"
            )
        rows["path"] = rows.image.map(targets)
    else:
        rows["path"] = cached_external_paths(rows, root, cache, cfg["size"])
        extras, _ = chexpert_rows(root, uncertain_only=True)
        extras["path"] = [
            p.relative_to(cfg["output"]).as_posix()
            for p in cached_external_paths(extras, root, cache, cfg["size"])
        ]
        save_csv(
            cfg["output"] / "chexpert.uncertain.csv",
            extras[["image", "patient", "study", "view", "label", "split", "path"]],
        )
    for path in rows.path:
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            if image.size != (cfg["size"], cfg["size"]):
                raise ValueError(f"Incorrect cached image dimensions: {path}")
    rows["path"] = [
        str(path.relative_to(cfg["output"]).as_posix()) for path in rows.path
    ]
    rows = rows[
        ["image", "patient", "study", "view", "label", "split", "path"]
    ].sort_values("image")
    if rows.empty or rows.groupby("patient").split.nunique().max() != 1:
        raise ValueError("Empty cohort or patient overlap")
    audit["cohorts"] = (
        rows.groupby("split")
        .agg(
            images=("image", "size"),
            patients=("patient", "nunique"),
            studies=("study", "nunique"),
            positives=("label", "sum"),
            prevalence=("label", "mean"),
        )
        .reset_index()
        .to_dict("records")
    )
    if cohort == "nih":
        for entry in audit["cohorts"]:
            entry["studies"] = None  # The release identifies images and patients.
    audit["views"] = (
        rows.groupby(["split", "view"])
        .size()
        .rename("images")
        .reset_index()
        .to_dict("records")
    )
    path = cfg["output"] / f"{cohort}.csv"
    save_csv(path, rows)
    audit["manifest_sha256"] = digest(path)
    audit["cache_bytes"] = sum(p.stat().st_size for p in cache.glob("*.png"))
    save_json(path.with_suffix(".audit.json"), audit)
    print(cohort, audit["cohorts"])


def cache_image(source, target, size):
    with Image.open(source) as image:
        resized = fit_image(image, size)
    atomic(target, lambda path: resized.save(path, format="PNG"))


def synthetic(cfg):
    """Produce miniature releases in both native schemas to exercise the real adapters."""
    rng = np.random.default_rng(17)
    for cohort, patients in [("nih", 100), ("chexpert", 24)]:
        root = cfg[cohort]
        root.mkdir(parents=True, exist_ok=True)
        rows, tests = [], []
        for patient in range(patients):
            for visit in range(2):
                y = int(patient % 2 == 1)
                pixels = rng.normal(70, 25, (36, 48))
                start = 5 if y else 27
                if cohort == "chexpert" and patient % 5 == 0:
                    start = 32 - start
                pixels[5:32, start : start + 10] += 140
                image = Image.fromarray(np.uint8(np.clip(pixels, 0, 255)))
                if cohort == "nih":
                    name = f"{patient:04d}_{visit}.png"
                    rows.append(
                        {
                            "Image Index": name,
                            "Patient ID": patient,
                            "View Position": "PA",
                            "Finding Labels": "Effusion|Mass" if y else "No Finding",
                        }
                    )
                    if patient >= 80:
                        tests.append(name)
                else:
                    name = f"valid/patient{patient:04d}/study1/view{visit}.jpg"
                    rows.append(
                        {
                            "Path": root.name + "/" + name,
                            "Frontal/Lateral": "Frontal",
                            "AP/PA": "AP",
                            "Pleural Effusion": y,
                        }
                    )
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                image.save(path)
        if tests:
            (root / "test_list.txt").write_text("\n".join(tests))
        save_csv(
            root / ("Data_Entry_2017.csv" if tests else "valid.csv"), pd.DataFrame(rows)
        )
