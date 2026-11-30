"""Configuration and atomic artifact writes."""

import hashlib
import json
import os
import tomllib
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd


def configure(path):
    path = Path(path).resolve()
    with path.open("rb") as stream:
        cfg = tomllib.load(stream)["study"]
    for key in ("nih", "chexpert", "output"):
        cfg[key] = path.parent / cfg[key]
    cfg.setdefault("synthetic", False)
    return cfg


def atomic(path, write):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        write(tmp)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def save_json(path, value):
    atomic(
        path,
        lambda tmp: tmp.write_text(
            json.dumps(value, indent=2, default=str, allow_nan=False), encoding="utf8"
        ),
    )


def save_csv(path, frame):
    atomic(path, lambda tmp: frame.to_csv(tmp, index=False))


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def manifest(cfg, cohort="nih"):
    return pd.read_csv(
        cfg["output"] / f"{cohort}.csv", dtype={"patient": str, "image": str}
    )


def signature(cfg):
    fields = {k: v for k, v in cfg.items() if k not in ("output", "nih", "chexpert")}
    fields["nih_manifest"] = digest(cfg["output"] / "nih.csv")
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()
