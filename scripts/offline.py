from pathlib import Path
import gzip, base64, pandas as pd

p = Path("dashboard")
s = (
    (p / "template.html")
    .read_text()
    .replace(
        "METRICS",
        pd.read_csv("reports/metrics/python_board.csv").to_json(orient="records"),
    )
)
(p / "ICU_Monitor.html").write_text(
    s.replace(
        "PAYLOAD",
        base64.b64encode(
            gzip.compress(
                Path("data/processed/monitor.csv").read_bytes(), compresslevel=4
            )
        ).decode(),
    )
)
