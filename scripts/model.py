import csv
from calendar import monthrange
from datetime import date, timedelta
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUT = ROOT / "output"
GALLONS_PER_TONNE = 325.33
CO2_FACTOR = 3.16
TAX = 0.22
OPS = ("N", "W")
FIRST_TEST = "2025Q1"
LAST_TEST = "2026Q3"


def numeric(s):
    try:
        return float(s)
    except ValueError:
        return s


def load(name):
    with (DATA / (name + ".csv")).open() as f:
        return [{k: numeric(v) for k, v in r.items()} for r in csv.DictReader(f)]


def save(name, rows):
    fields = list(dict.fromkeys(k for r in rows for k in r))
    OUT.mkdir(exist_ok=True)
    with (OUT / (name + ".csv")).open("w", newline="") as f:
        w = csv.DictWriter(f, lineterminator="\n", fieldnames=fields)
        w.writeheader()
        for row in rows:
            w.writerow(
                {k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()}
            )


def quarter(t):
    return f"{t[:4]}Q{(int(t[5:7]) + 2) // 3}"


def offset(q, n):
    year, idx = divmod(int(q[:4]) * 4 + int(q[-1]) - 1 + n, 4)
    return f"{year}Q{idx + 1}"


def months(q):
    return [f"{q[:4]}-{i:02}" for i in range(3 * int(q[-1]) - 2, 3 * int(q[-1]) + 1)]


def end(q):
    return date(int(q[:4]), 3 * int(q[-1]), monthrange(int(q[:4]), 3 * int(q[-1]))[1])


class Archive:
    def __init__(self):
        self.filings = {r["period"]: r for r in load("filings")}
        self.actual = {r["quarter"]: r for r in load("actuals")}
        self.traffic = {(r["month"], r["operator"]): r for r in load("monthly")}
        self.spot = load("jet")
        self.fx = load("fx")
        self.events = load("events")
        self.flights = {}
        for d in load("flights"):
            for op, col in zip(OPS, ("norwegian", "wideroe")):
                key = d["date"][:7], op
                self.flights[key] = self.flights.get(key, 0) + int(d[col])

    def published(self, k):
        return self.filings[k]["published_oslo"][:10]

    def snapshot(self, q, early):
        cutoff = (
            (end(q) + timedelta(days=2)).isoformat()
            if early
            else self.published(months(q)[2])
        )
        return Snapshot(self, q, cutoff)


class Snapshot:
    def __init__(self, src, q, cutoff):
        self.q = q
        self.cutoff = cutoff
        self.history = {
            k: v for k, v in src.actual.items() if k < q and src.published(k) < cutoff
        }
        self.monthly = {
            k: r
            for k, r in src.traffic.items()
            if quarter(k[0]) <= q and src.published(k[0]) <= cutoff
        }
        assert end(q).isoformat() < cutoff
        self.counts = {k: n for k, n in src.flights.items() if quarter(k[0]) <= q}
        self.quotes = [
            r
            for r in src.spot
            if r["issue_date"] < cutoff and quarter(r["quote_date"]) <= q
        ]
        self.fx = [r for r in src.fx if r["date"] < cutoff and quarter(r["date"]) <= q]
        self.disclosures = [
            r for r in src.events if r["date"] < cutoff and r["quarter"] <= q
        ]
        self.charge = sum(
            r["loss_nok_m"] for r in self.disclosures if r["quarter"] == q
        )

    def flights(self, q, op=None):
        return sum(
            self.counts[m, o] for m in months(q) for o in (OPS if op is None else [op])
        )

    def proxy(self, q, op, vol):
        usd = mean(r["nok_per_usd"] for r in self.fx if quarter(r["date"]) == q)
        samples = [
            r["usd_per_gallon"] for r in self.quotes if quarter(r["quote_date"]) == q
        ]
        spot = mean(samples)
        h = next(
            self.monthly[m, op]
            for m in reversed(months(q))
            if (m, op) in self.monthly and self.monthly[m, op]["hedge_unit"]
        )
        fraction = (
            h["hedge"] / 100 if h["hedge_unit"] == "%" else h["hedge"] / (1000 * vol)
        )
        assert 0 <= fraction <= 1
        hedged = h["hedge_price"] * (usd if op == "N" else 1)
        market = spot * GALLONS_PER_TONNE * usd
        return {
            "spot": spot,
            "usd": usd,
            "quotes": len(samples),
            "market": market,
            "hedged": hedged,
            "fraction": fraction,
            "blend": market * (1 - fraction) + fraction * hedged,
        }

    def basis(self, op):
        gaps = []
        for k, r in sorted(self.history.items()):
            if k < "2024Q4" or k < offset(self.q, -4):
                continue
            vol = r["kt_" + op.lower()]
            cost = r["fuel_n"] if op == "N" else r["fuel"] - r["fuel_n"]
            gaps.append(cost * 1000 / vol - self.proxy(k, op, vol)["blend"])
        return median(gaps)

    def activity(self, op, tracker):
        ms = months(self.q)
        last = months(offset(self.q, -4))
        rows = [self.monthly[m, op] for m in ms if (m, op) in self.monthly]
        if len(rows) == 2:
            old = [self.monthly[m, op] for m in last]

            def rate(v):
                return sum(r[v] for r in rows) / sum(r[v] for r in old[:2])

            row = old[2].copy()
            scale = (
                self.counts[ms[2], op] / self.counts[last[2], op]
                if tracker
                else rate("ask_m")
            )
            for k in ("ask_m", "rpk_m", "pax"):
                row[k] *= scale
            row["yield_nok"] *= rate("yield_nok")
            rows.append(row)
        assert len(rows) == 3
        return {
            "ask": sum(x["ask_m"] for x in rows),
            "pax": sum(x["pax"] for x in rows) / 1e6,
            "sales": sum(x["yield_nok"] * x["rpk_m"] for x in rows),
            "kt": sum(x["co2"] * x["rpk_m"] for x in rows) / (CO2_FACTOR * 1000)
            if op == "N"
            else None,
        }

    def estimate(self, tracker=True):
        q = self.q
        oldq = offset(q, -4)
        lag = self.history[offset(q, -1)]
        old = self.history[oldq]
        trailing = [self.history[offset(q, -i)] for i in (1, 2, 3, 4)]
        n, w = [self.activity(o, tracker) for o in OPS]
        ask = n["ask"] + w["ask"]
        scale = self.flights(q) / self.flights(oldq) if tracker else ask / old["ask"]
        wscale = (
            self.flights(q, "W") / self.flights(oldq, "W")
            if tracker
            else w["ask"] / sum(self.monthly[m, "W"]["ask_m"] for m in months(oldq))
        )
        wkt = old["kt_w"] * wscale
        nkt = n["kt"]
        pn, pw = self.proxy(q, "N", nkt), self.proxy(q, "W", wkt)
        gap_n, gap_w = self.basis("N"), self.basis("W")
        fuel_n = nkt * (pn["blend"] + gap_n) / 1000
        fuel_w = wkt * (pw["blend"] + gap_w) / 1000
        fuel = fuel_n + fuel_w
        movement = (old["airport"] + old["handling"] + old["maintenance"]) * scale
        overhead = lag["payroll"] + lag["misc"] + mean(t["lease"] for t in trailing)
        costs = fuel + movement + overhead + self.charge
        flight_rev = n["sales"] + w["sales"]
        ticket_n = n["sales"] - n["pax"] * old["extras_n"] / old["pax_n"]
        extras_w = w["pax"] * (old["extras"] - old["extras_n"]) / old["pax_w"]
        revenue = flight_rev + old["other"]
        ebit = revenue - costs
        finance = lag["pretax"] - lag["ebit"]

        def bottom_line(operating):
            pretax = operating + finance
            net = pretax * (1 - TAX)
            return {
                "ebit": operating,
                "pretax": pretax,
                "net": net,
                "eps": (net + lag["perpetual"]) / lag["shares"],
            }

        raw_fuel = (pn["market"] + gap_n) * nkt / 1000 + (
            pw["market"] + gap_w
        ) * wkt / 1000
        return dict(
            quarter=q,
            cutoff=self.cutoff,
            passengers=n["pax"] + w["pax"],
            pax_n=n["pax"],
            pax_w=w["pax"],
            fare=ticket_n / n["pax"],
            ticket_n=ticket_n,
            pax_rev=ticket_n + w["sales"] - extras_w,
            flight_rev=flight_rev,
            flight_n=n["sales"],
            flight_w=w["sales"],
            other=old["other"],
            revenue=revenue,
            kt_n=nkt,
            kt_w=wkt,
            kt=nkt + wkt,
            fuel_n=fuel_n,
            fuel_w=fuel_w,
            fuel=fuel,
            costs=costs,
            overhead=overhead,
            movement=movement,
            losses=self.charge,
            **bottom_line(ebit),
            sample_count=pn["quotes"],
            spot=pn["spot"],
            nok_usd=pn["usd"],
            spot_nok_t=pn["market"],
            covered_n=pn["fraction"],
            covered_w=pw["fraction"],
            hedge_nok_t_n=pn["hedged"],
            hedge_nok_t_w=pw["hedged"],
            gap_nok_t_n=gap_n,
            gap_nok_t_w=gap_w,
            unhedged_fuel=raw_fuel,
            old_rate_fuel=(nkt + wkt) * old["fuel"] / old["kt"],
            finance=finance,
            shares=lag["shares"],
            perpetual=lag["perpetual"],
        )

    def counts_only(self):
        oldq = offset(self.q, -4)
        old = self.history[oldq]
        rn, rw = [self.flights(self.q, o) / self.flights(oldq, o) for o in OPS]
        ratio = self.flights(self.q) / self.flights(oldq)
        sales_n = (old["ticket_n"] + old["extras_n"]) * rn
        sales_w = (
            old["pax_rev"] + old["extras"] - old["ticket_n"] - old["extras_n"]
        ) * rw
        rev = sales_n + sales_w + old["other"]
        fuel = old["fuel_n"] * rn + (old["fuel"] - old["fuel_n"]) * rw
        costs = fuel + (old["revenue"] - old["ebit"] - old["fuel"]) * ratio
        net = rev - costs + (old["net"] - old["ebit"])
        return {
            "quarter": self.q,
            "cutoff": self.cutoff,
            "revenue": rev,
            "flight_rev": sales_n + sales_w,
            "ticket_n": old["ticket_n"] * rn,
            "fare": old["ticket_n"] / old["pax_n"],
            "fuel": fuel,
            "fuel_n": old["fuel_n"] * rn,
            "kt": old["kt_n"] * rn + old["kt_w"] * rw,
            "costs": costs,
            "ebit": rev - costs,
            "pretax": rev - costs + old["pretax"] - old["ebit"],
            "net": net,
            "eps": (net + old["perpetual"]) / old["shares"],
        }


def outcomes(r):
    return dict(
        **r,
        flight_rev=r["pax_rev"] + r["extras"],
        flight_n=r["ticket_n"] + r["extras_n"],
        fare=r["ticket_n"] / r["pax_n"],
        costs=r["revenue"] - r["ebit"],
        fuel_w=r["fuel"] - r["fuel_n"],
    )


def predictions(archive, q):
    early = archive.snapshot(q, True)
    main = archive.snapshot(q, False)
    prev = offset(q, -4)
    base = outcomes(main.history[prev])
    return {
        "seasonal": dict(base, quarter=q, cutoff=archive.published(prev)),
        "counts": early.counts_only(),
        "early_no_counts": early.estimate(False),
        "early": early.estimate(),
        "no_counts": main.estimate(False),
        "model": main.estimate(),
    }


def timing_case(s, days=30):
    def delta(k):
        def last(period):
            return [r["nok_per_usd"] for r in s.fx if quarter(r["date"]) == period][-1]

        return last(k) - last(offset(k, -1))

    def physical(k, op, vol):
        p = s.proxy(k, op, vol)
        quotes = [
            r["usd_per_gallon"]
            for r in s.quotes
            if quarter(
                (date.fromisoformat(r["quote_date"]) + timedelta(days=days)).isoformat()
            )
            == k
        ]
        return p["blend"] + (mean(quotes) - p["spot"]) * GALLONS_PER_TONNE * p["usd"]

    q = s.q
    prior = [offset(q, -i) for i in range(1, 5)]

    def settled(k):
        return s.history[k]["losses"] - sum(
            e["loss_nok_m"] for e in s.disclosures if e["quarter"] == k
        )

    slope = sum(delta(k) * settled(k) for k in prior) / sum(
        delta(k) ** 2 for k in prior
    )
    fx_loss = slope * delta(q)
    base = s.estimate()
    fuel = {}
    for op in OPS:
        gaps = []
        key = "kt_" + op.lower()
        for k in prior:
            if k < "2024Q4":
                continue
            r = s.history[k]
            cost = r["fuel_n"] if op == "N" else r["fuel"] - r["fuel_n"]
            gaps.append(cost * 1000 / r[key] - physical(k, op, r[key]))
        fuel[op] = base[key] * (physical(q, op, base[key]) + median(gaps)) / 1000
    return {
        "fuel_n": fuel["N"],
        "fuel": fuel["N"] + fuel["W"],
        "fx_loss": fx_loss,
        "fx_slope": slope,
        "fx_change": delta(q),
    }


def revise(b, fuel, fuel_n, fx):
    cost = b["costs"] - b["fuel"] + fuel + fx
    ebit = b["revenue"] - cost
    pre = ebit + b["finance"]
    net = pre * (1 - TAX)
    return {
        "quarter": b["quarter"],
        "cutoff": b["cutoff"],
        "revenue": b["revenue"],
        "fuel_n": fuel_n,
        "fuel": fuel,
        "costs": cost,
        "ebit": ebit,
        "pretax": pre,
        "net": net,
        "eps": (net + b["perpetual"]) / b["shares"],
    }


def alternatives(archive, q, b):
    s = archive.snapshot(q, False)
    t = timing_case(s)
    return {
        "fx_only": revise(b, b["fuel"], b["fuel_n"], t["fx_loss"]),
        "lag_only": revise(b, t["fuel"], t["fuel_n"], 0),
        "lag_fx": dict(
            **revise(b, t["fuel"], t["fuel_n"], t["fx_loss"]),
            fx_loss=t["fx_loss"],
            fx_change=t["fx_change"],
            fx_slope=t["fx_slope"],
        ),
        "no_event": revise(b, b["fuel"], b["fuel_n"], -s.charge),
        "no_hedge": {"quarter": q, "cutoff": b["cutoff"], "fuel": b["unhedged_fuel"]},
        "prior_unit_fuel": {
            "quarter": q,
            "cutoff": b["cutoff"],
            "fuel": b["old_rate_fuel"],
        },
    }
