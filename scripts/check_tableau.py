"""Verify packaged numbers independently of the Tableau rendering engine."""
from zipfile import ZipFile
from xml.etree import ElementTree as ET
import pandas as pd
with ZipFile("dashboard/ICU_Triage.twbx") as z:
    assert z.testzip() is None
    root=ET.fromstring(z.read("ICU.twb"))
    print([a.get("name") for a in root.findall(".//worksheet")])
    d=pd.read_csv(z.open("Data/monitor.csv"),usecols=['patient_id','ICULOS','risk'])
assert not d.duplicated(['patient_id','ICULOS']).any()
for row in pd.read_csv("reports/evidence/comparison.csv").itertuples():
    x=d[d.ICULOS==row.hour]
    above=(100*x.risk>=row.percent).sum()
    assert len(x)==row.SQL_n and above==row.SQL_alert
    print(row.hour,row.percent,len(x),above)
print(d[(d.patient_id==106855)&d.ICULOS.isin([12,24])])
print("Packaged data checks passed. Desktop rendering is a separate check.")
