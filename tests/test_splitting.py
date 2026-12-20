import pytest, pandas as pd, numpy as np
from sepsis_ews.models.splitting import *


def test_overlap():
    with pytest.raises(LeakageError):
        assert_no_patient_overlap(pd.Series([1, 2]), pd.Series([2]))


def test_partition():
    g = pd.Series(np.repeat(np.arange(50), 3))
    f = patient_level_folds(g % 2, g)
    assert sorted(np.concatenate([b for a, b in f])) == list(range(150))
