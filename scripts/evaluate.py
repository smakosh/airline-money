import json
from datetime import date
from math import sqrt
from statistics import mean, median

from model import (
    FIRST_TEST,
    LAST_TEST,
    OUT,
    Archive,
    alternatives,
    load,
    months,
    offset,
    outcomes,
    predictions,
    revise,
    save,
    timing_case,
)

METRICS = (
    "fare",
    "ticket_n",
    "pax_rev",
    "flight_rev",
    "revenue",
    "kt",
    "fuel_n",
    "fuel",
    "costs",
    "ebit",
    "pretax",
    "net",
    "eps",
)
PERCENT = METRICS[:9]


def sign(x):
    return int(x > 0) - int(x < 0)


def score(pairs, key):
    err = [p - a for p, a in pairs]
    absolute = [abs(x) for x in err]
    return {
        "n": len(err),
        "mae": mean(absolute),
        "median_ae": median(absolute),
        "rmse": sqrt(mean(d * d for d in err)),
        "bias": mean(err),
        "worst": max(absolute),
        "mape": mean(abs(p / a - 1) * 100 for p, a in pairs) if key in PERCENT else "",
        "wape": 100 * sum(absolute) / sum(abs(a) for p, a in pairs)
        if key in PERCENT
        else "",
    }


def market(x, q, forecasts, actual, cons, reaction):
    release = x.published(q)
    prev = reaction["prior_close_date"]
    assert (
        reaction["quarter"] == q
        and reaction["release"] == release
        and cons["date"] < prev < release
        and forecasts["model"]["cutoff"] <= prev
        and x.filings[q]["published_oslo"][11:16] < "09:00"
    )
    move = reaction["return_pct"]
    r = dict(reaction, consensus_date=cons["date"])
    for k in ("eps", "ebit", "net", "revenue"):
        r["surprise_" + k] = actual[k] - cons[k]
        r["actual_" + k + "_matches_move"] = sign(r["surprise_" + k]) == sign(move)
        for label in (
            "model",
            "counts",
            "early",
            "lag_fx",
            "lag_only",
            "fx_only",
            "no_counts",
            "seasonal",
        ):
            spread = forecasts[label][k] - cons[k]
            r[label + "_" + k + "_spread"] = spread
            r[label + "_" + k + "_hit"] = sign(spread) == sign(r["surprise_" + k])
            r[label + "_" + k + "_move"] = sign(spread) == sign(move)
    return r


def per_flight(x, q, b, a):
    s = x.snapshot(q, False)
    n, w = s.flights(q, "N"), s.flights(q, "W")
    row = {
        "quarter": q,
        "norwegian": n,
        "wideroe": w,
        "total": n + w,
        "passengers": round(b["passengers"] * 1e6),
    }
    for k, rec in [("forecast", b), ("reported", a)]:
        for var in [
            "fare",
            "flight_rev",
            "fuel",
            "revenue",
            "costs",
            "ebit",
            "net",
            "eps",
        ]:
            row[k + "_" + var] = rec[var]
        for var in (
            "flight_rev",
            "fuel",
            "revenue",
            "costs",
            "ebit",
            "net",
            "flight_n",
            "fuel_n",
            "ticket_n",
        ):
            row[k + "_" + var + "_per_flight"] = (
                1e6 * rec[var] / (n if var.endswith("_n") else n + w)
            )
    return row


def leak_check(x, q, forecasts):
    import copy

    for early in (False, True):
        other = copy.deepcopy(x)
        cut = x.snapshot(q, early).cutoff
        other.actual = {k: v for k, v in x.actual.items() if x.published(k) < cut}
        other.traffic = {k: r for k, r in x.traffic.items() if x.published(k[0]) <= cut}
        other.spot = [r for r in x.spot if r["issue_date"] < cut]
        other.events = [r for r in x.events if r["date"] < cut]
        other.fx = [r for r in x.fx if r["date"] < cut]
        other.flights = {k: r for k, r in x.flights.items() if k[0] <= months(q)[-1]}
        restricted = other.snapshot(q, early)
        assert restricted.estimate() == forecasts["early" if early else "model"]
        assert (
            restricted.estimate(False)
            == forecasts["early_no_counts" if early else "no_counts"]
        )
        if early:
            assert restricted.counts_only() == forecasts["counts"]
        else:
            assert (
                alternatives(other, q, forecasts["model"])["lag_fx"]
                == forecasts["lag_fx"]
            )
        restricted.counts.clear()
        assert (
            restricted.estimate(False)
            == forecasts["early_no_counts" if early else "no_counts"]
        )


def evaluate():
    x = Archive()
    reactions = {r["quarter"]: r for r in load("reactions")}
    consensus = {r["quarter"]: r for r in load("consensus")}
    periods = sorted(q for q in x.actual if FIRST_TEST <= q <= LAST_TEST)
    panel = {}
    events = []
    units = []
    ledger = []
    for q in periods:
        models = predictions(x, q)
        b = models["model"]
        models.update(alternatives(x, q, b))
        leak_check(x, q, models)
        c = consensus[q]
        models["consensus"] = dict(c, cutoff=c["date"], costs=c["revenue"] - c["ebit"])
        add = b["revenue"] - c["revenue"]
        models["sales_swap"] = {
            "quarter": q,
            "cutoff": c["date"],
            "revenue": b["revenue"],
            "costs": c["revenue"] - c["ebit"],
            "ebit": c["ebit"] + add,
            "pretax": c["pretax"] + add,
        }
        a = outcomes(x.actual[q])
        ev = market(x, q, models, a, c, reactions[q])
        events.append(ev)
        unit = per_flight(x, q, b, a)
        units.append(unit)
        inputs = x.snapshot(q, False)
        early = x.snapshot(q, True)
        fs = [x.filings[m] for m in months(q)]
        assert models["early"]["cutoff"] < b["cutoff"] < c["date"] < ev["release"]
        assert all(m["published_oslo"][:10] <= b["cutoff"] for m in fs)
        assert all(r["published_oslo"][:10] <= early.cutoff for r in fs[:2])
        assert all(r["cutoff"] < ev["release"] for r in models.values())
        assert len(inputs.history) >= 4 and q not in inputs.history
        assert max(r["issue_date"] for r in inputs.quotes) < b["cutoff"]
        ledger.append(
            {
                "quarter": q,
                "early": early.cutoff,
                "traffic_date": b["cutoff"],
                "most_recent_fuel_issue": max(r["issue_date"] for r in inputs.quotes),
                "latest_fx": max(r["date"] for r in inputs.fx),
                "last_result": offset(q, -1),
                "prior_earnings": x.published(offset(q, -1)),
                "consensus": c["date"],
                "reference_close": ev["prior_close_date"],
                "results": ev["release"],
                "lead_days": (
                    date.fromisoformat(ev["release"]) - date.fromisoformat(b["cutoff"])
                ).days,
                "traffic": fs[-1]["release"],
                "report": x.filings[q]["release"],
                "analysts": c["source"],
            }
        )
        panel[q] = {
            "models": models,
            "actual": a,
            "market": ev,
            "units": unit,
            "timing": ledger[-1],
            "filings": fs,
            "report": x.filings[q],
            "oil": [r for r in inputs.quotes if r["quote_date"][:7] in months(q)],
        }
    metrics = []
    rows = []
    for q, d in panel.items():
        for label, p in d["models"].items():
            for k in METRICS:
                if k not in p:
                    continue
                a = d["actual"][k]
                r = p[k]
                rows.append(
                    {
                        "quarter": q,
                        "method": label,
                        "as_of": p["cutoff"],
                        "metric": k,
                        "estimate": r,
                        "actual": a,
                        "error": r - a,
                        "absolute_error": abs(r - a),
                        "absolute_pct_error": 100 * abs(r / a - 1)
                        if k in PERCENT
                        else "",
                    }
                )
    for label in panel[periods[0]]["models"]:
        for k in METRICS:
            group = [
                (r["estimate"], r["actual"])
                for r in rows
                if r["method"] == label and r["metric"] == k
            ]
            if not group:
                continue
            assert len(group) == len(periods)
            stats = score(group, k)
            for ref in ("seasonal", "consensus"):
                if k not in panel[periods[0]]["models"][ref]:
                    continue
                advantage = [
                    abs(d["models"][ref][k] - d["actual"][k])
                    - abs(d["models"][label][k] - d["actual"][k])
                    for d in panel.values()
                ]
                leave = [
                    mean(advantage[:i] + advantage[i + 1 :])
                    for i in range(len(advantage))
                ]
                stats["wins_vs_" + ref] = sum(v > 0 for v in advantage)
                stats["mae_saved_vs_" + ref] = mean(advantage)
                stats["omit_one_low_vs_" + ref] = min(leave)
                stats["omit_one_high_vs_" + ref] = max(leave)
            metrics.append(dict(method=label, metric=k, **stats))
    save("metrics", metrics)
    save("estimates", rows)
    save("per_flight", units)
    save("market", events)
    save("cutoffs", ledger)
    save("drivers", [v["models"]["model"] for v in panel.values()])
    save("sensitivities", [v["models"]["lag_fx"] for v in panel.values()])
    diagnostics = []
    timing_rows = []
    yearly = []
    for days in (0, 15, 30, 45):
        rows = []
        for q, d in panel.items():
            case = timing_case(x.snapshot(q, False), days)
            b = d["models"]["model"]
            alt = revise(b, case["fuel"], case["fuel_n"], 0)
            rows.append((alt, d["actual"]))
            timing_rows.append(dict(lag_days=days, **alt))
            if days in (0, 30):
                ref = d["models"]["model" if days == 0 else "lag_only"]
                assert abs(alt["fuel"] - ref["fuel"]) < 1e-6
        for year in sorted({q[:4] for q in panel}):
            part = [(p, a) for p, a in rows if p["quarter"].startswith(year)]
            calls = []
            reference_errors = []
            for p, a in part:
                result = panel[p["quarter"]]
                benchmark = result["models"]["consensus"]["eps"]
                reference_errors.append(abs(benchmark - a["eps"]))
                calls.append(
                    (
                        sign(p["eps"] - benchmark),
                        sign(a["eps"] - benchmark),
                        sign(result["market"]["return_pct"]),
                    )
                )
            yearly.append(
                {
                    "lag_days": days,
                    "year": year,
                    "n": len(part),
                    "fuel_mape": mean(
                        100 * abs(p["fuel"] / a["fuel"] - 1) for p, a in part
                    ),
                    "ebit_mae": mean(abs(p["ebit"] - a["ebit"]) for p, a in part),
                    "eps_mae": mean(abs(p["eps"] - a["eps"]) for p, a in part),
                    "analysts_eps_mae": mean(reference_errors),
                    "correct_eps_surprise": sum(
                        v == surprise for v, surprise, move in calls
                    ),
                    "correct_close": sum(v == move for v, surprise, move in calls),
                }
            )
        for key in ("fuel", "ebit", "net", "eps"):
            diagnostics.append(
                dict(
                    lag_days=days,
                    metric=key,
                    **score([(a[key], r[key]) for a, r in rows], key),
                )
            )
    save("fuel_timing", diagnostics)
    save("timing_by_year", yearly)
    save("timing_cases", timing_rows)
    signals = []
    for key in ("eps", "ebit", "net", "revenue"):
        for label in (
            "seasonal",
            "counts",
            "early",
            "no_counts",
            "model",
            "lag_only",
            "fx_only",
            "lag_fx",
            "always_above",
            "perfect_surprise",
        ):
            z = []
            for q, d in panel.items():
                surprise = sign(d["market"]["surprise_" + key])
                if label == "always_above":
                    call = 1
                elif label == "perfect_surprise":
                    call = surprise
                else:
                    call = sign(d["market"][label + "_" + key + "_spread"])
                z.append(
                    (
                        call,
                        surprise,
                        sign(d["market"]["return_pct"]),
                        sign(d["market"]["open_gap_pct"]),
                    )
                )
            signals.append(
                {
                    "metric": key,
                    "rule": label,
                    "n": len(z),
                    "above_calls": sum(a > 0 for a, b, c, e in z),
                    "above_actual": sum(b > 0 for a, b, c, e in z),
                    "correct_surprise": sum(a == b for a, b, c, e in z),
                    "correct_open": sum(a == e for a, b, c, e in z),
                    "correct_close": sum(a == c for a, b, c, e in z),
                }
            )
    save("signals", signals)
    data = {
        "panel": panel,
        "metrics": metrics,
        "diagnostics": diagnostics,
        "yearly": yearly,
        "signals": signals,
        "routes": load("routes"),
    }
    (OUT / "results.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )
    return data
