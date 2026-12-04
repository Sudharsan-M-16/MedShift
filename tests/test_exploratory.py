import numpy as np
import pandas as pd
import pytest
from PIL import Image
from scipy.special import expit

from scripts.explore_nih import LEVELS, corrupt, ensemble


def test_corruption_controls_are_reproducible_and_shape_preserving():
    image = Image.fromarray(np.tile(np.arange(224, dtype=np.uint8), (224, 1)))
    np.testing.assert_array_equal(corrupt(image, "clean", 0, 17), image)
    np.testing.assert_array_equal(
        corrupt(image, "brightness", 0.5, 17), np.rint(np.asarray(image) * 0.5)
    )
    for kind, levels in LEVELS.items():
        for level in levels:
            altered = corrupt(image, kind, level, 17)
            assert altered.size == image.size and altered.mode == image.mode
            np.testing.assert_array_equal(altered, corrupt(image, kind, level, 17))
    with pytest.raises(ValueError, match="invalid"):
        corrupt(image, "invalid", 1, 17)


def test_ensemble_averages_probabilities_and_rejects_misalignment():
    first = pd.DataFrame(
        {
            "image": ["a", "b"],
            "patient": ["x", "y"],
            "label": [0, 1],
            "view": ["AP", "PA"],
            "raw": [0.1, 0.8],
        }
    )
    second = first.assign(raw=[0.3, 0.4])
    result = ensemble([first, second])
    np.testing.assert_allclose(expit(result.logit), [0.2, 0.6])
    np.testing.assert_allclose(result.mc_std, [0.1, 0.2])
    with pytest.raises(AssertionError):
        ensemble([first, second.iloc[::-1].reset_index(drop=True)])
