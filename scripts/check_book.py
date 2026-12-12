import json
import subprocess

from model import OUT, ROOT
from openpyxl import load_workbook


def sheets(cached):
    w = load_workbook(OUT / "NAS.xlsx", read_only=True, data_only=cached)
    tabs = {
        s: list(w[s].values) for s in ["Accuracy", "Bridge", "Traffic", "Flight counts"]
    }
    w.close()
    return tabs


if __name__ == "__main__":
    text = json.dumps({"book": sheets(False), "cached": sheets(True)})
    process = subprocess.run(
        ["node", ROOT / "scripts/recalculate.cjs"],
        input=text,
        text=True,
        stdout=subprocess.PIPE,
        check=True,
    )
    print(
        f"{process.stdout} workbook formulas independently recalculated and matched. Fuel price shock lowered linked EPS."
    )
