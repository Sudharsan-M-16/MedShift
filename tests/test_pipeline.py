from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
import pytest
import torch

from medshift.data import prepare, synthetic
from medshift.io import configure, manifest
from medshift.model import fit
from medshift.report import report
from medshift.study import calibrate, evaluate


def fixture_config(root):
    cfg = configure(Path(__file__).resolve().parents[1] / "study.toml")
    cfg.update(
        output=root / "run",
        nih=root / "input",
        chexpert=root / "target",
        synthetic=True,
        size=32,
        epochs=2,
        passes=3,
        lr=0.01,
    )
    return cfg


def test_zipped_release_and_resume(tmp_path):
    torch.set_num_threads(2)
    cfg = fixture_config(tmp_path)
    synthetic(cfg)
    raw = cfg["nih"]
    cfg["nih"] = tmp_path / "zipped"
    cfg["nih"].mkdir()
    with ZipFile(cfg["nih"] / "release.zip", "w") as archive:
        for path in raw.iterdir():
            archive.write(
                path,
                path.name
                if path.suffix != ".png"
                else "images_001/images/" + path.name,
            )
    prepare(cfg, "nih")
    rows = manifest(cfg)
    assert len(rows) == 200
    fit(cfg, 17, epoch_limit=1)
    assert len(pd.read_csv(cfg["output"] / "17/history.csv")) == 1
    fit(cfg, 17)
    history = pd.read_csv(cfg["output"] / "17/history.csv")
    assert history.epoch.tolist() == [1, 2]
    calibrate(cfg, 17)
    evaluate(cfg, 17, "nih")
    path = cfg["output"] / "17/nih.predictions.csv"
    pred = pd.read_csv(path)
    test = rows[rows.split == "test"]
    assert pred.image.tolist() == test.image.tolist()
    np.testing.assert_array_equal(pred.label, test.label)
    cfg["split_seed"] += 1
    with pytest.raises(ValueError, match="changed"):
        fit(cfg, 17)


def test_partial_release_is_rejected(tmp_path):
    cfg = fixture_config(tmp_path)
    synthetic(cfg)
    (cfg["nih"] / "0000_0.png").unlink()
    with pytest.raises(ValueError, match="Missing 1 NIH images"):
        prepare(cfg, "nih")
    assert not (cfg["output"] / "nih.csv").exists()


def test_referral_report_with_uncertain_study(tmp_path):
    torch.set_num_threads(2)
    cfg = fixture_config(tmp_path)
    cfg.update(epochs=1, seeds=[17], bootstrap=8)
    synthetic(cfg)
    path = cfg["chexpert"] / "valid.csv"
    raw = pd.read_csv(path)
    raw.loc[:1, "Pleural Effusion"] = -1
    raw.to_csv(path, index=False)
    for cohort in ("nih", "chexpert"):
        prepare(cfg, cohort)
    fit(cfg, 17)
    calibrate(cfg, 17)
    for cohort in ("nih", "chexpert"):
        evaluate(cfg, 17, cohort)
    dest = report(cfg, ["nih", "chexpert"], only_seed=17)
    result = pd.read_csv(dest / "referral-policy.csv")
    assert set(result.target) == {0.8, 0.9}
    assert (result.accepted + result.deferred == result.total).all()
    assert result.loc[result.cohort == "chexpert", "total"].eq(23).all()
    sensitivity = pd.read_csv(dest / "label-sensitivity.csv")
    assert sensitivity.total.eq(24).all() and sensitivity.informative.all()
    positives = sensitivity.tp + sensitivity.fn + sensitivity.deferred_positives
    assert (
        positives[sensitivity.uncertain_as == 1].iloc[0]
        - positives[sensitivity.uncertain_as == 0].iloc[0]
        == 1
    )
    ci = pd.read_csv(dest / "referral-intervals.csv")
    assert "chexpert_minus_nih" in set(ci.comparison)
    assert (ci.valid_draws <= ci.draws).all()
    assert (dest / "inference-cost.csv").is_file()
