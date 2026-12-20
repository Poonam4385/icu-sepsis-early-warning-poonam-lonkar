from xml.etree import ElementTree as E
from zipfile import ZipFile, ZIP_DEFLATED
from pathlib import Path
import csv


def add(x, tag, **attrs):
    return E.SubElement(x, tag, attrs)


w = E.Element(
    "workbook",
    version="9.3",
    **{
        "xmlns:user": "http://www.tableausoftware.com/xml/user",
        "source-platform": "win",
    },
)
sources = add(w, "datasources")
p = add(sources, "datasource", inline="true", name="Parameters", version="9.3")
for name, v, hi, lo, step in [
    ("Alert Threshold", "5", "95", "5", "5"),
    ("Census Hour", "24", "72", "1", "1"),
    ("Stay", "106855", "999999", "1", "1"),
]:
    a = add(
        p,
        "column",
        name=f"[{name}]",
        datatype="integer",
        role="measure",
        type="quantitative",
        value=v,
        **{"param-domain-type": "range"},
    )
    add(a, "calculation", formula=v, **{"class": "tableau"})
    add(a, "range", min=lo, max=hi, granularity=step)
s = add(
    sources,
    "datasource",
    name="textscan.icu",
    caption="ICU replay",
    inline="true",
    version="9.3",
)
con = add(
    s,
    "connection",
    directory="Data",
    filename="monitor.csv",
    **{"class": "textscan", "server": "", "password": ""},
)
rel = add(con, "relation", name="monitor.csv", table="[monitor#csv]", type="table")
cols = add(
    rel,
    "columns",
    header="yes",
    separator=",",
    **{"character-set": "UTF-8", "locale": "en_US"},
)
fields = {}
for i, k in enumerate(next(csv.reader(open("data/processed/monitor.csv")))):
    typ = (
        "string"
        if k in ("unit", "driver_1", "driver_2", "driver_3")
        else "integer"
        if k in ("patient_id", "ICULOS", "flags", "scores", "Gender")
        else "real"
    )
    add(cols, "column", name=k, datatype=typ, ordinal=str(i))
    dim = typ == "string" or k in ["patient_id", "ICULOS"]
    fields[k] = add(
        s,
        "column",
        name="[" + k + "]",
        datatype=typ,
        role="dimension" if dim else "measure",
        type="nominal" if dim else "quantitative",
    )
for k, formula in [
    ("Ward risk", "IF [ICULOS] = [Parameters].[Census Hour] THEN 100 * [risk] END"),
    (
        "History",
        "IF [patient_id] = [Parameters].[Stay] AND [ICULOS] <= [Parameters].[Census Hour] AND [ICULOS] > [Parameters].[Census Hour] - 48 THEN 100 * [risk] END",
    ),
    (
        "Alert",
        'IF [risk]*100 >= [Parameters].[Alert Threshold] THEN "Alert" ELSE "Below" END',
    ),
]:
    fields[k] = add(
        s,
        "column",
        name="[" + k + "]",
        role="dimension" if k == "Alert" else "measure",
        type="nominal" if k == "Alert" else "quantitative",
        datatype="string" if k == "Alert" else "real",
    )
    add(fields[k], "calculation", formula=formula, **{"class": "tableau"})
sheets = add(w, "worksheets")
windows = add(w, "windows")
for title, x, y in [
    ("Ward risk percent", "patient_id", "Ward risk"),
    ("Bedside risk percent", "ICULOS", "History"),
]:
    sh = add(sheets, "worksheet", name=title)
    tb = add(sh, "table")
    view = add(tb, "view")
    ds = add(view, "datasources")
    add(ds, "datasource", name="textscan.icu", caption="ICU replay")
    add(ds, "datasource", name="Parameters")
    dp = add(view, "datasource-dependencies", datasource="Parameters")
    dp.extend(list(p))
    dep = add(view, "datasource-dependencies", datasource="textscan.icu")
    dep.extend(fields.values())

    def ref(k):
        dim = fields[k].get("role") == "dimension"
        z = "[none:" + k + ":nk]" if dim else "[max:" + k + ":qk]"
        add(
            dep,
            "column-instance",
            column="[" + k + "]",
            derivation="None" if dim else "Max",
            name=z,
            pivot="key",
            type=fields[k].get("type"),
        )
        return "[textscan.icu]." + z

    xx, yy, color = map(ref, [x, y, "Alert"])
    if x == "patient_id":
        add(
            view, "sort", column=xx, using=yy, direction="DESC", **{"class": "computed"}
        )
    add(view, "aggregation", value="true")
    add(tb, "style")
    pane = add(add(tb, "panes"), "pane")
    add(add(pane, "view"), "breakdown", value="auto")
    add(pane, "mark", **{"class": "Bar"})
    add(add(pane, "encodings"), "color", column=color)
    add(tb, "rows").text = xx
    add(tb, "cols").text = yy
    win = add(windows, "window", name=title, maximized="true", **{"class": "worksheet"})
    strip = add(add(add(win, "cards"), "edge", name="right"), "strip", size="195")
    for k in ["Census Hour", "Alert Threshold", "Stay"]:
        add(strip, "card", type="parameter", param="[Parameters].[" + k + "]")
E.indent(w)
with ZipFile("dashboard/ICU_Triage.twbx", "w", ZIP_DEFLATED, compresslevel=3) as z:
    z.writestr("ICU.twb", E.tostring(w, encoding="utf-8", xml_declaration=True))
    z.write("data/processed/monitor.csv", "Data/monitor.csv")
with ZipFile("dashboard/ICU_Triage.twbx") as z:
    assert (
        z.testzip() is None
        and len(E.fromstring(z.read("ICU.twb")).findall(".//worksheet")) == 2
    )
