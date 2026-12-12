import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "raw"
DATA = ROOT / "data"


def save(name, rows):
    with (DATA / name).open("w", newline="") as fp:
        w = csv.DictWriter(fp, lineterminator="\n", fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)


def num(value):
    if value == "–":
        return 0
    return float(value.replace("(", "-").replace(")", "").replace(",", "").strip())


def column(t, label, index=0, occurrence=0):
    pattern = r"^ *" + label + r"\*? +((?:[-(\d–][\d,.)]*[ \t]*)+)"
    matches = re.findall(pattern, t, re.MULTILINE | re.IGNORECASE)
    try:
        return num(matches[occurrence].split()[index])
    except IndexError:
        raise ValueError((label, matches, index, occurrence))


def financial(path):
    t = path.read_text()
    q = path.stem
    pl = re.split("Consolidated income statement", t, maxsplit=1, flags=re.IGNORECASE)[
        1
    ]
    result = {"quarter": q}
    for key, label in {
        "pax_rev": "Passenger revenue",
        "extras": "Ancillary passenger revenue",
        "other": "Other revenue",
        "revenue": "Total operating revenue +3",
        "payroll": "Personnel expenses",
        "fuel": "Aviation fuel",
        "airport": "Airport and ATC charges",
        "handling": "Handling charges",
        "maintenance": "Technical maintenance expenses",
        "misc": "Other operating expenses",
        "losses": r"Other losses[/ ]\(gains\)" + (" +4" if q >= "2026Q2" else ""),
        "lease": "Aircraft lease, depreciation and amorti[sz]ation"
        + (" +[78]" if q >= "2025Q3" else ""),
        "ebit": r"Operating profit \(EBIT\)",
        "pretax": r"Profit \(loss\) before tax \(EBT\)",
        "net": r"Net profit \(loss\)",
        "eps": r"Basic earnings per share \(NOK\)" + (" +6" if q >= "2024Q4" else ""),
        "shares": "Ordinary shares for basic EPS",
        "perpetual": "Payment-in-kind .*?equity",
    }.items():
        result[key] = column(pl, label)
    result["shares"] /= 1e6
    result["jv_in_operating"] = (
        column(pl, r"Share of net loss/\(profit\) of joint venture")
        if q in ("2024Q2", "2024Q3")
        else 0
    )
    result["lease_for_reconciliation"] = (
        column(pl, "Aircraft lease, depreciation and amortisation", occurrence=1)
        if q == "2024Q3"
        else result["lease"]
    )
    for key, label in [
        ("ticket_n", "Passenger revenue"),
        ("extras_n", "Ancillary passenger revenue"),
        ("fuel_n", "Aviation fuel"),
    ]:
        result[key] = column(pl, label, 1, 1)
    for k, i in [("passengers", 0), ("pax_n", 1), ("pax_w", 2)]:
        result[k] = column(t, r"Passengers \(million\)", i)
    result["ask"] = column(t, r"ASK \(million\)")
    result["rpk"] = column(t, r"RPK \(million\)")
    for k, i in [("kt", 0), ("kt_n", 1), ("kt_w", 2)]:
        if q == "2024Q1":
            other = path.with_name("2024Q2.txt").read_text()
            result[k] = column(
                other.replace("%", " "), r"Fuel consumption \(1,000 mt\)", 5 + i
            ) - column(other.replace("%", " "), r"Fuel consumption \(1,000 mt\)", i)
        else:
            result[k] = column(t, r"Fuel consumption \(1,000 mt\)", i)
    return result


def consensus(path, url):
    t = path.read_text()
    stamp = re.search(r"\((\d\d\.\d\d\.\d{4})\)", t)[1]
    out = {
        "quarter": path.stem,
        "date": datetime.strptime(stamp, "%d.%m.%Y").date(),
        "source": url,
    }
    for k, label in {
        "revenue": "Group operating revenue",
        "fuel_n": r"Aviation fuel \(Norwegian segment\)",
        "ticket_n": r"Passenger revenue \(Norwegian segment\)",
        "ebit": r"Group operating profit \(EBIT\)",
        "pretax": "Group EBT",
        "net": r"Group net profit \(loss\)",
        "eps": r"Basic earnings per share \(NOK\)",
    }.items():
        out[k] = column(t, label)
        out["n_" + k] = int(column(t, label, 1))
    return out


def traffic(path):
    month = path.stem
    m = int(month[-2:])
    for i, op in enumerate(("N", "W")):
        page = re.sub(r", +(?=\d)", ",", path.read_text().split("\f")[i])

        def field(label, page=page, op=op):
            x = re.search(label + r" +([\d.,]+)", page, re.IGNORECASE)
            if not x:
                raise ValueError((month, op, label))
            return num(x[1])

        if month == "2025-08":
            ask, rpk, pax, y, co2 = [
                (3979, 3420, 2420727, 0.92, 69.8),
                (193, 150, 366216, 4.13, 32),
            ][i]
        else:
            ask, rpk, pax, y, co2 = [
                field(label)
                for label in (
                    r"ASK \(million\)",
                    r"RPK \(million\)",
                    r"\bPassengers",
                    "Yield . total",
                    ("CO2 per RPK", "CO2 per seat")[i],
                )
            ]
        hedge = price = unit = ""
        if month >= "2024-12" and (m % 3 in [0, 2]):
            if month == "2025-08":
                hedge, price, unit = [(161950, 731, "t"), (10850, 8354, "t")][i]
            else:
                h = re.search(
                    rf"Q{(m + 2) // 3} +{month[:4]} +([\d,]+)(%?) +([0-9,]+)", page
                )
                if not h:
                    raise ValueError((month, op, "hedge"))
                hedge, price, unit = num(h[1]), num(h[3]), h[2] or "t"
        yield {
            "month": month,
            "operator": op,
            "ask_m": int(ask),
            "rpk_m": int(rpk),
            "pax": int(pax),
            "yield_nok": y,
            "co2": co2,
            "hedge": hedge,
            "hedge_unit": unit,
            "hedge_price": price,
        }


def flights():
    daily = defaultdict(dict)

    def add(name, d, n):
        if name not in ("Norwegian Group", "Wideroe", "Widerøe") or d > "2026-09-30":
            return
        k = "norwegian" if name == "Norwegian Group" else "wideroe"
        assert k not in daily[d]
        daily[d][k] = int(n)

    book = openpyxl.load_workbook(RAW / "euro2024.xlsx", read_only=True, data_only=True)
    for row in book["Data"].iter_rows(min_row=2, values_only=True):
        add(row[0], row[2].date().isoformat(), row[3])
    book.close()
    for name in ["euro2025.json", "euro.json"]:
        head, _, *entries = json.loads((RAW / name).read_text())
        for row in entries:
            add(row[0], row[head.index("Day")], row[head.index("Flights")])
    return [dict(date=d, **daily[d]) for d in sorted(daily)]


if __name__ == "__main__":
    with (DATA / "filings.csv").open() as fp:
        filings = list(csv.DictReader(fp))
    for row in filings:
        html = (RAW / "nas" / (row["period"] + ".html")).read_text()
        assert 'time datetime="' + row["published_oslo"] + '"' in html
    save("actuals.csv", [financial(f) for f in sorted((RAW / "nas").glob("*Q*.txt"))])
    save(
        "monthly.csv",
        [row for f in sorted((RAW / "nas").glob("*-*.txt")) for row in traffic(f)],
    )
    with (DATA / "archive.csv").open() as fp:
        sources = [
            r for r in csv.DictReader(fp) if r["local_file"].startswith("analysts/")
        ]
    save(
        "consensus.csv",
        [
            consensus((RAW / r["local_file"]).with_suffix(".txt"), r["source"])
            for r in sources
        ],
    )
    save("flights.csv", flights())
    with (RAW / "fxall.csv").open() as fp:
        save(
            "fx.csv",
            [
                {"date": r["TIME_PERIOD"], "nok_per_usd": r["OBS_VALUE"]}
                for r in csv.DictReader(fp, delimiter=";")
            ],
        )
    quotes = json.loads((RAW / "prices.json").read_text())
    prices = {
        datetime.strptime(row[0], "%d/%m/%Y").date().isoformat(): row for row in quotes
    }
    reactions = []
    for row in filings:
        if "Q" not in row["period"] or row["period"] < "2025Q1":
            continue
        release = row["published_oslo"][:10]
        previous = max(day for day in prices if day < release)
        close = float(prices[previous][5])
        reactions.append(
            {
                "quarter": row["period"],
                "prior_close_date": previous,
                "release": release,
                "open_gap_pct": 100 * (float(prices[release][1]) / close - 1),
                "return_pct": 100 * (float(prices[release][5]) / close - 1),
            }
        )
    save("reactions.csv", reactions)
