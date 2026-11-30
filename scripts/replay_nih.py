"""Replay the complete NIH report in isolation and exercise the external CLI on mock images."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from medshift.data import synthetic
from medshift.io import configure, digest


def main():
    cfg = configure("study.toml")
    original = cfg["output"]
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        out = tmp / "output"
        out.mkdir()
        mock = tmp / "mock"
        study = tmp / "study.toml"
        settings = dict(
            cfg, output=str(out), nih=str(tmp / "fixture-nih"), chexpert=str(mock)
        )
        study.write_text(
            "[study]\n"
            + "\n".join(f"{k} = {json.dumps(v)}" for k, v in settings.items())
        )
        cli = [sys.executable, "-m", "medshift", "--config", str(study)]
        for file in ("nih.csv", "nih.audit.json"):
            shutil.copy2(original / file, out / file)
        for seed in cfg["seeds"]:
            name = str(seed)
            (out / name).mkdir()
            for file in (
                "best.pt",
                "rules.json",
                "calibration.csv",
                "history.csv",
                "nih.predictions.csv",
                "nih.provenance.json",
                "benchmark.csv",
            ):
                shutil.copy2(original / name / file, out / name / file)
        subprocess.run(cli + ["report", "--cohort", "nih"], check=True)
        base = original / "report-nih"
        files = sorted(p.name for p in base.iterdir() if p.is_file())
        rebuilt = out / "report-nih"
        assert set(files) == {p.name for p in rebuilt.iterdir() if p.is_file()}
        different = [
            name for name in files if digest(base / name) != digest(rebuilt / name)
        ]
        print("Replayed files:", len(files), "Differences:", different, flush=True)
        assert not different
        public = Path("docs/nih-results")
        for p in public.iterdir():
            if p.is_file():
                assert digest(p) == digest(rebuilt / p.name), p.name
        print("Published NIH files checked:", len(list(public.iterdir())), flush=True)
        synthetic({"nih": tmp / "fixture-nih", "chexpert": mock})
        csv = mock / "valid.csv"
        df = pd.read_csv(csv)
        df.loc[:1, "Pleural Effusion"] = -1
        df.loc[2, "Pleural Effusion"] = float("nan")
        df.loc[3, "Frontal/Lateral"] = "Lateral"
        df.to_csv(csv, index=False)
        subprocess.run(cli + ["prepare", "--cohort", "chexpert"], check=True)
        subprocess.run(cli + ["evaluate", "--cohort", "chexpert"], check=True)
        audit = json.loads((out / "chexpert.audit.json").read_text())
        assert (
            audit["uncertain_only_studies"] == 1
            and audit["excluded_missing"] == 1
            and audit["excluded_view"] == 1
        )
        for seed in cfg["seeds"]:
            root = out / str(seed)
            for file in ("best.pt", "rules.json"):
                assert digest(root / file) == digest(original / str(seed) / file)
            assert len(pd.read_csv(root / "chexpert.predictions.csv")) == 22
            assert len(pd.read_csv(root / "chexpert.uncertain.csv")) == 1
        subprocess.run(cli + ["report", "--cohort", "chexpert"], check=True)
        sensitivity = pd.read_csv(out / "report-chexpert/label-sensitivity.csv")
        assert sensitivity.total.eq(23).all() and sensitivity.informative.all()
        print(
            "Mock external CLI passed using all frozen models; real target data never opened."
        )


if __name__ == "__main__":
    main()
