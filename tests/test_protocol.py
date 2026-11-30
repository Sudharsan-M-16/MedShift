import numpy as np
import pandas as pd
import pytest
import torch
from PIL import Image

from medshift.data import chexpert_rows, fit_image, nih_rows, parse_nih, synthetic
from medshift.metrics import (
    bootstrap,
    curve,
    cutoff,
    probability_metrics,
    retained,
    scored,
    temperature,
)
from medshift.model import Classifier, predict


def test_label_rules_and_patient_boundaries(tmp_path):
    cfg = {"nih": tmp_path / "nih", "chexpert": tmp_path / "target"}
    synthetic(cfg)
    rows, audit = nih_rows(cfg["nih"], 17)
    assert rows.groupby("patient").split.nunique().eq(1).all()
    assert set(rows[rows.split == "test"].image) == set(
        (cfg["nih"] / "test_list.txt").read_text().splitlines()
    )
    assert set(rows.split) == {"train", "validation", "calibration", "test"}
    assert parse_nih("Mass|Effusion") == 1 and parse_nih("Mass|Effusionish") == 0
    with pytest.raises(ValueError):
        parse_nih(np.nan)
    path = cfg["chexpert"] / "valid.csv"
    meta = pd.read_csv(path)
    meta.loc[0, "Pleural Effusion"] = -1
    meta.loc[1, "Pleural Effusion"] = np.nan
    meta.loc[2, "Frontal/Lateral"] = "Lateral"
    meta.to_csv(path, index=False)
    ext, audit = chexpert_rows(cfg["chexpert"])
    assert (
        audit["excluded_missing"]
        == audit["excluded_nonbinary"]
        == audit["excluded_view"]
        == 1
    )
    assert ext.study.is_unique and len(ext) == 23
    assert ext.iloc[0].image.endswith("view1.jpg")
    test_file = cfg["nih"] / "test_list.txt"
    test_file.write_text(test_file.read_text() + "\n0000_0.png")
    with pytest.raises(ValueError, match="overlap"):
        nih_rows(cfg["nih"], 17)


def test_hand_calculated_metrics_and_boundaries():
    y = np.array([0, 1, 1, 0])
    p = np.array([0.1, 0.8, 0.4, 0.6])
    m = probability_metrics(y, p)
    assert m["brier"] == pytest.approx((0.01 + 0.04 + 0.36 + 0.36) / 4)
    assert m["ece"] == pytest.approx(0.375)
    d = p >= 0.5
    full = retained(y, d, np.ones(4, bool))
    assert full["fn"] == full["fp"] == full["tn"] == full["tp"] == 1
    assert full["precision"] == full["f1"] == 0.5
    missed = retained([1, 0], [0, 0], [True, True])
    assert np.isnan(missed["precision"]) and missed["f1"] == 0
    assert np.isnan(retained([0], [0], [True])["f1"])
    assert full["risk"] == curve(y, d, p).iloc[-1].risk == 0.5
    assert np.isnan(retained(y, d, [False] * 4)["risk"])
    assert np.isnan(probability_metrics([0], [0.1])["auroc"])
    assert cutoff([1, 1, 2, 3], 0.75) == 1


def test_temperature_and_cluster_bootstrap():
    z, y = [-4, 2, 3, -2, 1, 6], [0, 1, 0, 0, 1, 1]
    df = pd.DataFrame(
        {
            "logit": z,
            "label": y,
            "mc_std": [0.3, 0.2, 0.15, 0.2, 0.3, 0.01],
            "patient": ["a", "a", "b", "b", "c", "c"],
        }
    )
    df = scored(df, temperature(z, y))
    assert np.array_equal(np.argsort(df.raw), np.argsort(df.scaled))
    assert (
        probability_metrics(y, df.scaled)["nll"]
        <= probability_metrics(y, df.raw)["nll"]
    )
    ci = bootstrap(df, {"confidence": 0, "dropout": -1}, 25, 17).set_index("metric")
    assert (
        ci.loc["dropout_minus_confidence_risk", "lower"]
        == ci.loc["dropout_minus_confidence_risk", "upper"]
        == 0
    )


def test_mc_keeps_bn_frozen_and_alignment(tmp_path):
    cfg = {"output": tmp_path, "synthetic": True, "dropout": 0.2}
    img = Image.new("L", (8, 12), 160)
    resized = fit_image(img, 32)
    assert resized.tobytes() == fit_image(img, 32).tobytes()
    resized.save(tmp_path / "a.png")
    df = pd.DataFrame(
        {
            "path": ["a.png"] * 2,
            "image": ["b", "a"],
            "patient": ["1", "2"],
            "label": [1, 0],
            "view": ["PA"] * 2,
        }
    )
    model = Classifier(cfg)
    before = {k: v.clone() for k, v in model.named_buffers()}
    first = predict(cfg, model, df, 2, 20)
    second = predict(cfg, model, df, 1)
    assert first.image.tolist() == ["b", "a"] and first.label.tolist() == [1, 0]
    assert first.mc_std.gt(0).all()
    np.testing.assert_allclose(first.logit, second.logit, atol=1e-6)
    assert all(torch.equal(before[k], v) for k, v in model.named_buffers())
