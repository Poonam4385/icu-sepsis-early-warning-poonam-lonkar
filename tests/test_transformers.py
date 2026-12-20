import numpy as np, pandas as pd, pytest
from sepsis_ews.features.transformers import *
from sepsis_ews.features.pipeline import build_feature_pipeline
from sepsis_ews.config import *


def sample():
    d = pd.DataFrame(
        0.0, index=range(52), columns=VITALS + LABS + DEMOGRAPHICS + [TARGET]
    )
    d[ID_COL] = np.repeat(["a", "b"], 26)
    d.ICULOS = np.tile(np.arange(1, 27), 2)
    d.HR = np.arange(52) + 60.0
    d.Lactate = np.nan
    d.loc[0, "Lactate"] = 2
    return d


def test_patient():
    d = sample()
    d.loc[25, "Lactate"] = 3
    assert pd.isna(
        PatientForwardFillImputer(["Lactate"]).fit_transform(d).loc[26, "Lactate"]
    )


def test_limit():
    d = PatientForwardFillImputer(["Lactate"]).fit_transform(sample())
    assert d.loc[24, "Lactate"] == 2 and pd.isna(d.loc[25, "Lactate"])


def test_future():
    d = sample()
    f = build_feature_pipeline()
    x = f.fit_transform(d)
    d.loc[9, "HR"] = 180
    pd.testing.assert_frame_equal(x.iloc[:9], f.fit_transform(d).iloc[:9])
    assert not set([TARGET, ID_COL, "Unit1", "Unit2"]) & set(x)


def test_mean():
    assert (
        RollingWindowTransformer(["HR"]).fit_transform(sample()).loc[2, "HR_mean_6h"]
        == 61
    )


def test_order():
    with pytest.raises(SchemaValidationError):
        RollingWindowTransformer(["HR"]).fit_transform(sample()[::-1])
