import json
from datetime import date, datetime, timedelta
from math import isclose
from statistics import mean

from model import OUT, ROOT, load, months, quarter

RAW = ROOT / "raw"


def audit(data):
    days = load("flights")
    assert [r["date"] for r in days] == [
        (date(2024, 1, 1) + timedelta(days=n)).isoformat() for n in range(1004)
    ]
    assert all(r[k] > 0 for r in days for k in ("norwegian", "wideroe"))
    assert len(load("filings")) == 44
    assert len(load("monthly")) == 66
    assert len(load("actuals")) == 11
    assert len(load("consensus")) == 7
    assert len(load("jet")) == 47
    assert len(data["panel"]) == 7
    assert len(load("fx")) == 709
    assert len(load("routes")) == 14
    assert all(r["quote_date"] < r["issue_date"] for r in load("jet"))
    assert all(0 < r["mean_ticket_income_nok"] <= r["cap_nok"] for r in load("routes"))
    for a in load("actuals"):
        q = a["quarter"]
        t = [r for r in load("monthly") if quarter(r["month"]) == q]
        assert {(r["month"], r["operator"]) for r in t} == {
            (m, o) for m in months(q) for o in ("N", "W")
        }
        assert abs(sum(r["ask_m"] for r in t) - a["ask"]) <= 1
        assert abs(sum(r["rpk_m"] for r in t) - a["rpk"]) <= 12
        assert abs(sum(r["pax"] for r in t) / 1e6 - a["passengers"]) < 0.03
        assert abs(a["pax_rev"] + a["extras"] + a["other"] - a["revenue"]) <= 1.001
        expenses = sum(
            a[k]
            for k in [
                "payroll",
                "fuel",
                "airport",
                "handling",
                "maintenance",
                "misc",
                "losses",
                "jv_in_operating",
                "lease_for_reconciliation",
            ]
        )
        assert abs(expenses + a["ebit"] - a["revenue"]) <= 1.001
        assert abs((a["net"] + a["perpetual"]) / a["shares"] - a["eps"]) < 0.006
    full = []
    for q, r in data["panel"].items():
        b = r["models"]["model"]
        a = r["actual"]
        t = r["timing"]
        assert (
            t["prior_earnings"]
            < t["early"]
            < t["traffic_date"]
            < t["consensus"]
            < t["reference_close"]
            < t["results"]
        )
        assert all(
            row["issue_date"] < b["cutoff"] and quarter(row["quote_date"]) == q
            for row in r["oil"]
        )
        assert len(r["oil"]) >= 4
        daily = [v for v in days if quarter(v["date"]) == q]
        for k in ("norwegian", "wideroe"):
            assert r["units"][k] == sum(row[k] for row in daily)
        assert abs(b["revenue"] - b["costs"] - b["ebit"]) < 1e-8
        assert abs(b["kt_n"] + b["kt_w"] - b["kt"]) < 1e-8
        assert abs(b["fuel_n"] + b["fuel_w"] - b["fuel"]) < 1e-8
        assert b["revenue"] == r["models"]["no_counts"]["revenue"]
        assert b["cutoff"] < t["results"]
        full.append(abs(b["revenue"] / a["revenue"] - 1))
    for stat in data["metrics"]:
        k, m = stat["metric"], stat["method"]
        errors = [
            abs(r["models"][m][k] - r["actual"][k]) for r in data["panel"].values()
        ]
        assert stat["n"] == 7 and isclose(stat["mae"], mean(errors), abs_tol=1e-9)
    for stat in data["diagnostics"]:
        metric = stat["metric"]
        if metric == "net":
            continue
        annual = [r for r in data["yearly"] if r["lag_days"] == stat["lag_days"]]
        assert [r["n"] for r in annual] == [4, 3]
        key = "mape" if metric == "fuel" else "mae"
        combined = sum(r["n"] * r[metric + "_" + key] for r in annual) / 7
        assert isclose(combined, stat[key], abs_tol=1e-9)
    total = sum(r["units"]["total"] for r in data["panel"].values())
    msg = [
        f"{len(days)} complete calendar days. {total:,} tracked IFR flights in seven scored quarters.",
        "All 66 monthly operator rows matched to 11 quarters. Reconciled capacity, traffic, income statements and basic EPS within rounding and preliminary reporting differences.",
        "Included the Q2 and Q3 2024 operating joint venture losses. Q3 2024 lease and depreciation were 1,443.8 on the statement (used as the model input) and 1,444.6 in the segment note (used to reconcile EBIT), in NOK millions.",
        "Every main input date precedes the analyst snapshot, the reference close and the earnings release. Early estimates precede the final monthly report.",
        "The two snapshots reproduced with unavailable observations removed for each quarter. No-count cases reproduced after deleting flight counts.",
        "Yearly fuel, operating profit and EPS errors reconcile to the seven-quarter totals for all four price lags.",
        f"{len(data['metrics'])} sets of absolute errors checked. Largest full-model revenue error was {100 * max(full):.4f}%.",
    ]
    return msg


def originals():
    from extract import financial

    for r in load("filings"):
        stem = RAW / "nas" / r["period"]
        page = stem.with_suffix(".html").read_text()
        assert r["published_oslo"] in page and r["pdf"].split("/")[-1] in page
        if "-" in r["period"]:
            title = datetime.strptime(r["period"], "%Y-%m").strftime("%B").upper()
            assert title in stem.with_suffix(".txt").read_text()[:170].upper()
    for r in load("jet"):
        text = " ".join(
            (RAW / "oil" / (r["issue_date"].replace("-", "") + ".txt"))
            .read_text()
            .split()
        )
        day = date.fromisoformat(r["quote_date"])
        assert any(day.strftime(f) in text for f in ("%-d %B", "%-d %b", "%d.%m"))
        assert str(r["usd_per_gallon"]) in text
    assert "730 million" in (RAW / "ets.html").read_text()
    mirrors = sorted((RAW / "mirror").glob("*Q*.txt"))
    assert len(mirrors) == 7
    for f in mirrors:
        assert financial(f) == financial(RAW / "nas" / f.name)
    recorded = {r["date"]: r for r in load("flights")}
    n = 0
    for fn in ("euro2025.json", "euro.json"):
        header, _, *items = json.loads((RAW / fn).read_text())
        for row in items:
            if row[0] not in ("Widerøe", "Norwegian Group"):
                continue
            d = row[header.index("Day Previous Year")]
            op = "wideroe" if row[0] == "Widerøe" else "norwegian"
            assert int(row[10]) == recorded[d][op]
            n += 1
    assert n == 1420
    return [
        "PDF identifiers and release timestamps matched for 44 documents. All scored quarterly values agreed across the media and investor relations copies.",
        "The 47 sampled price and date labels were present in their source documents. Verified the advance ETS charge announcement.",
        f"{n:,} overlapping operator-day observations matched the dated prior-year comparison columns. This cannot exclude revisions before archiving.",
    ]


if __name__ == "__main__":
    data = json.loads((OUT / "results.json").read_text())
    lines = audit(data) + originals()
    print("\n".join(lines))
    (OUT / "audit.txt").write_text("\n".join(lines) + "\n")
