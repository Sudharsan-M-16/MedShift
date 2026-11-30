"""Independent checks and descriptive reweighting using existing NIH artifacts only."""

import json
from math import ceil

import numpy as np
import pandas as pd
import torch
from scipy.special import expit
from sklearn.metrics import average_precision_score, roc_auc_score

from medshift.io import configure, digest, manifest, signature


def read(path):
    return pd.read_csv(
        path, dtype={"patient": str, "image": str}, float_precision="round_trip"
    )


def main():
    cfg = configure("study.toml")
    root = cfg["output"]
    m = manifest(cfg)
    raw = (
        pd.read_csv(cfg["nih"] / "Data_Entry_2017.csv", dtype={"Patient ID": str})
        .set_index("Image Index")
        .loc[m.image]
    )
    assert np.array_equal(raw["Patient ID"], m.patient)
    assert np.array_equal(raw["View Position"], m.view)
    assert np.array_equal(
        raw["Finding Labels"].str.contains(r"(?:^|\|)Effusion(?:\||$)"), m.label
    )
    assert m.image.is_unique and m.groupby("patient").split.nunique().max() == 1
    assert set(m[m.split == "test"].image) == set(
        (cfg["nih"] / "test_list.txt").read_text().splitlines()
    )
    audit = json.loads((root / "nih.audit.json").read_text())
    assert audit["metadata_sha256"] == digest(cfg["nih"] / "Data_Entry_2017.csv")
    assert audit["manifest_sha256"] == digest(root / "nih.csv")
    table = read(root / "report-nih/referral-policy.csv")
    scores = read(root / "report-nih/scores.csv")
    for seed in cfg["seeds"]:
        r = root / str(seed)
        rules = json.loads((r / "rules.json").read_text())
        assert rules["checkpoint"] == digest(r / "best.pt") and rules[
            "signature"
        ] == signature(cfg)
        assert rules["calibration_sha256"] == digest(r / "calibration.csv")
        ck = torch.load(r / "best.pt", map_location="cpu", weights_only=True)
        assert (
            ck["epoch"]
            == read(r / "history.csv")
            .sort_values(["validation_ap", "epoch"], ascending=[False, True])
            .iloc[0]
            .epoch
        )
        frames = []
        for part, file in [
            ("validation", "validation.csv"),
            ("calibration", "calibration.csv"),
            ("test", "nih.predictions.csv"),
        ]:
            f = read(r / file)
            np.testing.assert_array_equal(
                f[["image", "label", "patient", "view"]],
                m[m.split == part][["image", "label", "patient", "view"]],
            )
            frames.append(f)
        val, cal, test = frames
        assert np.isclose(
            average_precision_score(val.label, val.logit),
            read(r / "history.csv").validation_ap.max(),
        )
        t = rules["temperature"]
        gradient = np.mean((expit(cal.logit / t) - cal.label) * cal.logit)
        assert abs(gradient) < 1e-4
        for f in [cal, test]:
            np.testing.assert_allclose(f.raw, expit(f.logit), rtol=1e-6)
            np.testing.assert_allclose(f.scaled, expit(f.logit / t), rtol=1e-6)
            np.testing.assert_array_equal(f.decision, (f.logit >= 0))
        for method in ["raw", "scaled"]:
            row = scores[(scores.seed == seed) & (scores.method == method)].iloc[0]
            prob = test[method]
            assert np.isclose(row.brier, np.mean((prob - test.label) ** 2))
            assert np.isclose(row.auroc, roc_auc_score(test.label, test.logit))
            assert np.isclose(
                row.average_precision, average_precision_score(test.label, test.logit)
            )
            bins = np.minimum((prob * 10).astype(int), 9)
            assert np.isclose(
                row.ece,
                sum(
                    abs((prob[bins == b] - test.label[bins == b]).sum())
                    for b in range(10)
                )
                / len(test),
            )
            assert np.isclose(
                row.nll,
                -np.mean(
                    test.label * np.log(prob) + (1 - test.label) * np.log1p(-prob)
                ),
            )
        for p in rules["referral_policy"]["points"]:
            method = p["method"]
            a, b = [
                f.confidence.to_numpy()
                if method == "confidence"
                else -f.mc_std.to_numpy(dtype=np.float32).astype(float)
                for f in [cal, test]
            ]
            threshold = np.sort(a)[len(a) - ceil(p["target"] * len(a))]
            assert threshold == p["cutoff"]
            np.testing.assert_allclose(
                (a < threshold).mean(), p["calibration_referral"]
            )
            row = table[
                (table.seed == seed)
                & (table.target == p["target"])
                & (table.method == method)
            ].iloc[0]
            accept = b >= threshold
            truth = test.label.to_numpy()
            pred = test.decision.to_numpy()
            np.testing.assert_array_equal(
                [
                    accept.sum(),
                    ((truth != pred) & accept).sum(),
                    ((truth == 1) & (pred == 0) & accept).sum(),
                    ((truth == 1) & ~accept).sum(),
                ],
                row[["accepted", "errors", "fn", "deferred_positives"]],
            )
            if seed == 17 and p["target"] == 0.9 and method == "confidence":
                for label, f, ref in [
                    ("calibration", cal, a < threshold),
                    ("test", test, b < threshold),
                ]:
                    f["referred"] = ref
                    print(
                        label,
                        "median confidence",
                        f.confidence.median(),
                        "AP share",
                        (f.view == "AP").mean(),
                        "prevalence",
                        f.label.mean(),
                        "patient-weighted referral",
                        f.groupby("patient").referred.mean().mean(),
                    )
                    print(
                        f.groupby(["label", "view"])
                        .referred.agg(["size", "mean"])
                        .round(5)
                    )
                for keys in [["label"], ["view"], ["label", "view"]]:
                    rates = cal.groupby(keys).referred.mean()
                    weights = test.groupby(keys).size() / len(test)
                    print("Standardized using", keys, ":", (rates * weights).sum())
        print("Passed", seed, "best epoch", ck["epoch"], "temperature", t)
    print(
        table.pivot(
            index=["seed", "target"],
            columns="method",
            values=["referral_rate", "retained_risk", "matched_risk", "aurc"],
        ).round(5)
    )


if __name__ == "__main__":
    main()
