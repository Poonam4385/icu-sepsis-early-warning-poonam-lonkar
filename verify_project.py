"""Run with Python 3 from VS Code. Only the standard library is needed."""
from pathlib import Path
import csv, zipfile, xml.etree.ElementTree as ET
root = Path(__file__).resolve().parent
for name in ['dashboard/ICU_Monitor.html','dashboard/ICU_Triage_Monitor.pdf','reports/technical_report.pdf','ICU_Visuals.mp4','reports/Narration.pdf']:
    assert (root/name).stat().st_size > 1000, name
    print('Found', name)
with zipfile.ZipFile(root/'dashboard/ICU_Triage.twbx') as archive:
    assert archive.testzip() is None
    assert len(ET.fromstring(archive.read('ICU.twb')).findall('.//worksheet'))==2
    print('Tableau package integrity passed')
with (root/'reports/evidence/comparison.csv').open() as f:
    rows=list(csv.DictReader(f))
    assert len(rows)==4
    for r in rows:
        assert r['SQL_n']==r['Python_n'] and r['SQL_alert']==r['Python_alert']
        print('Hour',r['hour'],'Threshold',r['percent']+'%', 'Patients',r['SQL_n'],'Alerts',r['SQL_alert'])
print('PASS - files and saved comparison results verified. No model training or Tableau rendering performed.')
