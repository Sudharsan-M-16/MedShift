import numpy as np
import pandas as pd
import pytest

from medshift.data import chexpert_rows
from medshift.referral import freeze, ranking, summarize_frame


def test_tie_averaged_prefixes_and_interpolated_workload():
    errors = np.array([1, 0, 0])
    # Tied first two have expected risks 1/2 and 1/2, last prefix has risk 1/3.
    area, risk = ranking(errors, [2, 2, 1], [0.5, 1])
    assert area == pytest.approx((0.5 + 0.5 + 1 / 3) / 3)
    assert risk == pytest.approx([0.5, 1 / 3])
    all_tied, _ = ranking(errors, [1, 1, 1], [0.8, 0.9])
    assert all_tied == pytest.approx(errors.mean())


def test_frozen_counts_and_empty_acceptance():
    df = pd.DataFrame(
        {
            "label": [1, 1, 0, 0],
            "decision": [0, 0, 0, 1],
            "confidence": [0.4, 0.1, 0.3, 0.2],
            "dropout": [0.4, 0.1, 0.3, 0.2],
        }
    )
    policy = freeze(df)
    for point in policy["points"]:
        point["cutoff"] = 0.25 if point["method"] == "confidence" else 0.6
    rows = summarize_frame(df, policy, {})
    assert rows[0]["missed_per_1000"] == 250
    assert rows[0]["accepted"] + rows[0]["deferred"] == 4
    assert rows[0]["deferred_positives"] == 1
    assert np.isnan(rows[1]["retained_risk"])
    assert rows[1]["missed_per_1000"] == 0


def test_uncertain_studies_are_disjoint_and_missing_stays_missing(tmp_path):
    pd.DataFrame(
        {
            "Path": [
                f"valid/patient0/study{s}/view{i}.jpg"
                for i, s in enumerate([1, 1, 2, 2, 3])
            ],
            "Frontal/Lateral": ["Frontal"] * 5,
            "AP/PA": ["AP"] * 5,
            "Pleural Effusion": [-1, 1, -1, -1, np.nan],
        }
    ).to_csv(tmp_path / "valid.csv", index=False)
    main, audit = chexpert_rows(tmp_path)
    extras, _ = chexpert_rows(tmp_path, uncertain_only=True)
    assert audit["uncertain_frontal"] == 3
    assert audit["uncertain_only_studies"] == 1
    assert audit["excluded_missing"] == 1
    assert len(main) == len(extras) == 1 and set(main.study).isdisjoint(extras.study)


def test_cluster_draws_preserve_repeats_and_method_pairing():
    from medshift.referral import patient_draws

    # Either draw the two-error patient twice, both patients, or the correct patient twice.
    f = pd.DataFrame(
        {
            "patient": ["a", "a", "b"],
            "label": [1, 1, 0],
            "decision": [0, 0, 0],
            "confidence": [1.0, 1.0, 1.0],
            "dropout": [1.0, 1.0, 1.0],
        }
    )
    draws = patient_draws(f, freeze(f), 100, 17)
    first = draws.xs(("confidence", 0.9), level=("method", "target"))
    second = draws.xs(("dropout", 0.9), level=("method", "target"))
    assert set(first.retained_risk) == {0.0, 2 / 3, 1.0}
    np.testing.assert_array_equal(first.retained_risk, second.retained_risk)
