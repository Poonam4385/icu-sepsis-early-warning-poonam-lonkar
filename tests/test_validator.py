from test_transformers import sample
from sepsis_ews.cleaning.validator import PhysiologicalRangeValidator
from sepsis_ews.db.writer import to_snake
import re


def test_ranges():
    d = sample()
    d.loc[0, ["FiO2", "HR", "SBP", "MAP", "DBP"]] = [50, 450, 100, 110, 70]
    x = PhysiologicalRangeValidator().fit_transform(d)
    assert x.FiO2[0] == 0.5 and x.loc[0, ["HR", "SBP", "MAP", "DBP"]].isna().all()


def test_schema():
    sql = (
        open("sql/01_schema.sql")
        .read()
        .split("CREATE TABLE staging.hourly_raw (")[1]
        .split(");")[0]
    )
    for c in sample():
        assert re.search(r"\b" + to_snake(c) + r"\b", sql)
