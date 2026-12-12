import csv
import json

import xlsxwriter
from model import CO2_FACTOR, DATA, GALLONS_PER_TONNE, OUT, TAX, numeric, quarter
from xlsxwriter.utility import xl_col_to_name

FIELDS = [
    (
        "Norwegian flights",
        "norwegian",
        "=SUMIF('Flight counts'!D5:D1008,@4,'Flight counts'!B5:B1008)",
    ),
    (
        "Widerøe flights",
        "wideroe",
        "=SUMIF('Flight counts'!D5:D1008,@4,'Flight counts'!C5:C1008)",
    ),
    ("Total tracked flights", "total", "=SUM(@5:@6)"),
    (
        "Norwegian passengers, millions",
        "pax_n",
        '=SUMIFS(Traffic!E5:E70,Traffic!K5:K70,@4,Traffic!B5:B70,"N")/1000000',
    ),
    (
        "Widerøe passengers, millions",
        "pax_w",
        '=SUMIFS(Traffic!E5:E70,Traffic!K5:K70,@4,Traffic!B5:B70,"W")/1000000',
    ),
    (
        "Norwegian passenger income",
        "flight_n",
        '=SUMIFS(Traffic!L5:L70,Traffic!K5:K70,@4,Traffic!B5:B70,"N")',
    ),
    (
        "Widerøe passenger income incl. PSO",
        "flight_w",
        '=SUMIFS(Traffic!L5:L70,Traffic!K5:K70,@4,Traffic!B5:B70,"W")',
    ),
    ("Passenger income incl. extras", "flight_rev", "=SUM(@10:@11)"),
    ("Other income", "other", None),
    ("Operating revenue", "revenue", "=SUM(@12:@13)"),
    ("Norwegian extras per passenger, NOK", "extra_rate", None),
    ("Norwegian ticket sales", "ticket_n", "=@10-@8*@15"),
    ("Norwegian mean ticket, NOK", "fare", "=@16/@8"),
    ("Jet price, USD per US gallon", "spot", None),
    ("NOK per USD", "nok_usd", None),
    ("Gallon conversion, US gallons per tonne", "conversion", None),
    ("Market rate, NOK per tonne", "spot_nok_t", "=@18*@19*@20"),
    (
        "Norwegian fuel, thousand tonnes",
        "kt_n",
        '=SUMIFS(Traffic!M5:M70,Traffic!K5:K70,@4,Traffic!B5:B70,"N")',
    ),
    ("Widerøe fuel, thousand tonnes", "kt_w", "=@48*@6/1000"),
    ("Norwegian hedged share", "covered_n", None),
    ("Widerøe hedged share", "covered_w", None),
    ("Norwegian hedge rate, NOK per tonne", "hedge_nok_t_n", None),
    ("Widerøe hedge rate, NOK per tonne", "hedge_nok_t_w", None),
    ("Norwegian prior gap, NOK per tonne", "gap_nok_t_n", None),
    ("Widerøe prior gap, NOK per tonne", "gap_nok_t_w", None),
    ("Norwegian fuel expense", "fuel_n", "=@22*(@21*(1-@24)+@24*@26+@28)/1000"),
    ("Widerøe fuel expense", "fuel_w", "=@23*(@21*(1-@25)+@25*@27+@29)/1000"),
    ("Fuel expense", "fuel", "=SUM(@30:@31)"),
    ("Airport, handling and maintenance", "movement", "=@49*@7/1000000"),
    ("Staff, aircraft and other overhead", "overhead", None),
    ("Announced charge", "losses", None),
    ("Operating costs", "costs", "=SUM(@32:@35)"),
    ("Operating profit", "ebit", "=@14-@36"),
    ("Net finance and joint ventures", "finance", None),
    ("Profit before tax", "pretax", "=@37+@38"),
    ("Tax rate", "tax", None),
    ("Net income", "net", "=@39*(1-@40)"),
    ("Perpetual bond deduction, signed", "perpetual", None),
    ("Basic shares, millions", "shares", None),
    ("Basic EPS, NOK", "eps", "=(@41+@42)/@43"),
    (
        "Passenger income per flight, NOK",
        "forecast_flight_rev_per_flight",
        "=@12*1000000/@7",
    ),
    ("Fuel per flight, NOK", "forecast_fuel_per_flight", "=@32*1000000/@7"),
    ("Operating profit per flight, NOK", "forecast_ebit_per_flight", "=@37*1000000/@7"),
    ("Widerøe tonnes per flight last year", "w_tpf", None),
    ("Movement cost per flight last year, NOK", "cost_rate", None),
]
MEASURES = [
    ("Ticket, NOK", "fare"),
    ("Passenger income", "flight_rev"),
    ("Revenue", "revenue"),
    ("Fuel expense", "fuel"),
    ("Operating costs", "costs"),
    ("Operating profit", "ebit"),
    ("Net income", "net"),
    ("Basic EPS, NOK", "eps"),
]


def build(data):
    path = OUT / "NAS.xlsx"
    with xlsxwriter.Workbook(path, {"strings_to_formulas": False}) as book:

        def fmt(**kwargs):
            return book.add_format(
                dict(font_name="Calibri", font_size=11, valign="vcenter", **kwargs)
            )

        title = fmt(bold=True, bg_color="#12253B", font_color="white")
        header = fmt(
            bold=True, bg_color="#E3EAF1", font_color="#12253B", text_wrap=True
        )
        helptext = fmt(font_color="#455970", text_wrap=True)
        bold = fmt(bold=True, font_color="#12253B", bg_color="#EFF3F6")
        cell = fmt(font_color="#12253B")

        def valuefmt(code, source=False):
            return fmt(num_format=code, font_color="#1554AA" if source else "#12253B")

        cash = "#,##0.0;[Red](#,##0.0);0.0"
        qty = "#,##0"
        dec = "0.000;[Red](0.000);0.000"
        pc = "0.00%;[Red](0.00%);0.00%"
        num = {
            (k, b): valuefmt(k, b)
            for k in (cash, qty, dec, pc, "0.0000")
            for b in (True, False)
        }

        def sheet(name, description, hint, heads, widths):
            w = book.add_worksheet(name)
            w.hide_gridlines(2)
            w.set_zoom(90)
            w.set_landscape()
            w.fit_to_pages(1, 0)
            w.set_default_row(19)
            w.set_row(0, 30)
            w.set_row(1, 32)
            w.set_row(3, 34)
            w.set_tab_color(
                "#1250BE" if name in ("Accuracy", "Bridge", "Market") else "#8395AC"
            )
            cols = max(1, min(7, len(heads) - 1))
            w.merge_range(0, 0, 0, cols, description, title)
            w.merge_range(1, 0, 1, cols, hint, helptext)
            w.write_row(3, 0, heads, header)
            for i, width in enumerate(widths):
                w.set_column(i, i, width)
            w.freeze_panes(4, 1)
            w.repeat_rows(0, 3)
            return w

        panel = data["panel"]
        w = sheet(
            "Accuracy",
            "01     /     Norwegian Air Shuttle • first published results versus estimates",
            "NOK million unless marked. Errors are absolute. Model values link to Bridge, Traffic and Flight counts. Market and scenario tables are fixed snapshots.",
            [
                "Quarter",
                "Measure",
                "Model",
                "Reported",
                "Analysts",
                "Model error",
                "Analyst error",
                "Model abs. % error",
                "Closer",
            ],
            [14, 24, 16, 16, 16, 15, 15, 16, 17],
        )
        bridge = sheet(
            "Bridge",
            "02     /     Independent model • reconstructed after the final monthly report",
            "NOK million unless marked. Blue inputs come from the historical model. Black numbers are calculated here. Edit a blue amount to see the effect on earnings and the Accuracy sheet.",
            ["Driver"] + list(panel),
            [43] + [15] * len(panel),
        )
        idx = {key: i for i, (_, key, _) in enumerate(FIELDS, 5)}
        for i, (label, key, formula) in enumerate(FIELDS, 5):
            bridge.write(i - 1, 0, label, bold if formula else cell)
            for j, d in enumerate(panel.values(), 1):
                b = d["models"]["model"]
                inputs = dict(
                    d["units"],
                    **{k: v for k, v in b.items() if k != "quarter"},
                    extra_rate=(b["flight_n"] - b["ticket_n"]) / b["pax_n"],
                    conversion=GALLONS_PER_TONNE,
                    tax=TAX,
                    w_tpf=b["kt_w"] * 1000 / d["units"]["wideroe"],
                    cost_rate=b["movement"] * 1e6 / d["units"]["total"],
                )
                value = inputs[key]
                code = (
                    pc
                    if i in (24, 25, 40)
                    else qty
                    if i < 8
                    else dec
                    if i in (8, 9, 18, 19, 44, 48)
                    else cash
                )
                if formula:
                    bridge.write_formula(
                        i - 1,
                        j,
                        formula.replace("@", xl_col_to_name(j)),
                        num[code, False],
                        value,
                    )
                else:
                    bridge.write_number(i - 1, j, value, num[code, True])
        pos = 4
        for label, key in MEASURES:
            for j, (q, d) in enumerate(panel.items(), 1):
                m = d["models"]["model"][key]
                a = d["actual"][key]
                c = d["models"]["consensus"].get(key)
                code = dec if key == "eps" else cash
                t = pos + 1
                w.write_row(pos, 0, [q, label], cell)
                w.write_formula(
                    pos,
                    2,
                    f"=Bridge!{xl_col_to_name(j)}{idx[key]}",
                    num[code, False],
                    m,
                )
                w.write_number(pos, 3, a, num[code, True])
                w.write_formula(
                    pos, 5, f"=ABS(C{t}-D{t})", num[code, False], abs(m - a)
                )
                if key not in ("eps", "ebit", "net"):
                    w.write_formula(
                        pos, 7, f"=F{t}/ABS(D{t})", num[pc, False], abs(m - a) / abs(a)
                    )
                if c is not None:
                    w.write_number(pos, 4, c, num[code, True])
                    w.write_formula(
                        pos, 6, f"=ABS(E{t}-D{t})", num[code, False], abs(c - a)
                    )
                    w.write_formula(
                        pos,
                        8,
                        f'=IF(F{t}<G{t},"Model",IF(F{t}=G{t},"Tie","Analysts"))',
                        cell,
                        "Model" if abs(m - a) < abs(c - a) else "Analysts",
                    )
                pos += 1
        w.autofilter(3, 0, pos - 1, 8)
        m = sheet(
            "Market",
            "03     /     Surprise and share price response",
            "The surprise is relative to basic analyst EPS. Returns run from the final close before release to the next open or close. No option prices or returns are assumed.",
            [
                "Period",
                "Earnings",
                "Consensus date",
                "Prior date",
                "Open move",
                "Close move",
                "Model surprise",
                "Actual surprise",
            ],
            [14, 16, 16, 16, 14, 14, 16, 16],
        )
        for i, (q, r) in enumerate(panel.items(), 4):
            ev = r["market"]
            m.write_row(
                i,
                0,
                [q, ev["release"], ev["consensus_date"], ev["prior_close_date"]],
                cell,
            )
            for j, k in enumerate(
                [
                    "open_gap_pct",
                    "return_pct",
                    "model_eps_spread",
                    "surprise_eps",
                ],
                4,
            ):
                m.write_number(
                    i,
                    j,
                    ev[k] / 100 if j in (4, 5) else ev[k],
                    num[pc if j in (4, 5) else dec, True],
                )
        for folder, name, stem, hint in [
            (
                OUT,
                "Methods",
                "metrics",
                "MAE is mean absolute error. MAPE and WAPE are in percentage points. Positive MAE saved favours the named method.",
            ),
            (
                OUT,
                "Scenarios",
                "estimates",
                "One row per quarter, method and measure. See the README for definitions.",
            ),
            (
                OUT,
                "Per flight",
                "per_flight",
                "NOK per IFR flight. The suffix n denotes Norwegian alone. Per-flight actuals divide group or segment amounts by tracked flights.",
            ),
            (
                OUT,
                "Signals",
                "signals",
                "Counts over seven reports. A perfect surprise call is an after-the-fact illustration.",
            ),
            (
                OUT,
                "Cutoffs",
                "cutoffs",
                "Oslo dates. Every main forecast uses information through the third monthly traffic report.",
            ),
            (
                DATA,
                "Traffic",
                "monthly",
                "N is Norwegian and W is Widerøe. CO2 is grams per passenger km for N and kg per seat for W. Hedge prices are USD per tonne for N and NOK per tonne for W.",
            ),
            (
                DATA,
                "Flight counts",
                "flights",
                "Daily IFR movements by EUROCONTROL operator.",
            ),
            (
                DATA,
                "Route prices",
                "routes",
                "Independent Widerøe net ticket income per paying passenger. Annual government data for context only.",
            ),
            (
                DATA,
                "Fuel",
                "jet",
                "Sampled European jet prices from dated EUROCONTROL reports.",
            ),
            (DATA, "FX", "fx", "Business day rates from Norges Bank."),
            (
                DATA,
                "Results",
                "actuals",
                "Quarterly reported values in NOK million, passengers and shares in millions, basic EPS in NOK. kt means thousand tonnes.",
            ),
            (
                DATA,
                "Analysts",
                "consensus",
                "Issuer-compiled consensus before release. n_ indicates the number of analysts contributing to a line.",
            ),
            (
                DATA,
                "Documents",
                "filings",
                "Dated reports and original PDFs for both airlines.",
            ),
            (
                DATA,
                "Sources",
                "sources",
                "Public inputs. See Documents, Analysts and Fuel for report-specific links.",
            ),
            (
                DATA,
                "Events",
                "events",
                "Special charge quantified before the earnings release.",
            ),
            (
                DATA,
                "Stock reactions",
                "reactions",
                "Calculated percentage changes from the previous close to the open and close on the reporting date. Source is Euronext Oslo.",
            ),
            (
                OUT,
                "Lag sensitivity",
                "fuel_timing",
                "Post-hoc shifts in physical fuel price timing. No currency adjustment here.",
            ),
            (
                OUT,
                "Timing by year",
                "timing_by_year",
                "Fuel error in percent, operating profit error in NOK million and EPS error in NOK. 2026 covers three quarters.",
            ),
            (
                OUT,
                "Timing by quarter",
                "timing_cases",
                "Model estimates for each fuel price lag. Each scenario uses the same hedge terms and current quarter exchange rate.",
            ),
        ]:
            with (folder / (stem + ".csv")).open() as fp:
                heads, *rows = csv.reader(fp)
            if stem in ("monthly", "flights"):
                heads.append("quarter")
                for row in rows:
                    row.append(quarter(row[0]))
            if stem == "monthly":
                heads.extend(["passenger income m", "Norwegian fuel kt"])
                for row in rows:
                    row.extend(["", ""])
            widths = [
                max(16, min(35, max([len(h) + 2] + [len(r[j]) + 2 for r in rows])))
                for j, h in enumerate(heads)
            ]
            widths[0] = max(widths[0], 22)
            if len(widths) < 5:
                widths = [max(width, 30) for width in widths]
            s = sheet(
                name,
                name + "    /    NAS",
                hint,
                [h.replace("_", " ") for h in heads],
                widths,
            )
            for i, row in enumerate(rows, 4):
                for j, v in enumerate(row):
                    if stem == "monthly" and j == 11:
                        s.write_formula(
                            i,
                            j,
                            f"=D{i + 1}*F{i + 1}",
                            num[cash, False],
                            float(row[3]) * float(row[5]),
                        )
                    elif stem == "monthly" and j == 12 and row[1] == "N":
                        s.write_formula(
                            i,
                            j,
                            f"=D{i + 1}*G{i + 1}/{CO2_FACTOR * 1000}",
                            num[dec, False],
                            float(row[3]) * float(row[6]) / (CO2_FACTOR * 1000),
                        )
                    elif v.startswith("https://"):
                        s.write_url(i, j, v, string="Open source")
                    else:
                        value = numeric(v)
                        s.write(
                            i,
                            j,
                            value,
                            num["0.0000", False]
                            if isinstance(value, float) and not value.is_integer()
                            else cell,
                        )
            s.autofilter(3, 0, len(rows) + 3, len(heads) - 1)
    return path


if __name__ == "__main__":
    build(json.loads((OUT / "results.json").read_text()))
