# Can flight data predict Norwegian Air Shuttle earnings?

**Revenue was close. The evidence does not justify an options trade.** The model estimated group sales more accurately than the later analyst consensus in six of seven quarters. It was closer on basic earnings per share (EPS) twice. Its predicted EPS surprise matched the direction of the stock at the close three times.

[Interactive report](https://smakosh.github.io/airline-money/) · [Browse the workbook](https://smakosh.github.io/airline-money/output/workbook.html) · [Excel download](https://smakosh.github.io/airline-money/output/NAS.xlsx) · [All study files](https://smakosh.github.io/airline-money/output/index.html) · [Audit](output/audit.txt)

The study covers Oslo-listed Norwegian Air Shuttle ASA (NAS), including Widerøe. I chose NAS because it publishes monthly traffic and preliminary yields, dated analyst estimates, and segment costs. [Euronext lists equity options in Oslo](https://live.euronext.com/en/markets/oslo/stock-options/list). This study checks the information needed for a trading hypothesis. It contains no trade, live forecast or simulated option profit.

## The seven quarters

The study uses 2024 as seasonal history, the first year with Widerøe in the group. The test period runs from Q1 2025 through the most recent earnings release available on 12 December 2026. [EUROCONTROL](https://www.eurocontrol.int/Economics/DailyTrafficVariation-AOs.html) counts 274,357 Norwegian and 210,476 Widerøe flights in these seven quarters. These are flights tracked under instrument flight rules (IFR). They can include non-passenger operations and coverage may differ from the airline's scheduled flights.

Each pair is **model / reported**. Fare means NOK of Norwegian ticket income per passenger, excluding extras. Passenger income includes extras and Widerøe public service payments. It, fuel expense and operating profit (EBIT) are group amounts in millions of NOK. Basic EPS is in NOK per share. Days measure the lead from the last monthly traffic release to earnings.

| Period | Flights | Days | Fare | Passenger income | Fuel | EBIT | EPS |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025 Q1 | 57,884 | 34 | 971 / 948 | 6,312 / 6,302 | 1,845 / 1,968 | -919 / -611 | -0.887 / -0.82 |
| 2025 Q2 | 73,024 | 7 | 1,074 / 1,066 | 10,017 / 10,034 | 2,490 / 2,576 | 1,625 / 1,250 | 1.160 / 0.91 |
| 2025 Q3 | 76,851 | 16 | 1,180 / 1,183 | 12,015 / 11,993 | 2,844 / 2,918 | 2,954 / 3,071 | 2.128 / 2.42 |
| 2025 Q4 | 64,827 | 37 | 1,052 / 1,047 | 8,192 / 8,206 | 2,060 / 2,112 | 587 / 21 | 0.301 / -0.02 |
| 2026 Q1 | 56,697 | 19 | 992 / 987 | 6,634 / 6,644 | 1,950 / 1,533 | -1,021 / -220 | -0.899 / -0.34 |
| 2026 Q2 | 76,446 | 8 | 1,041 / 1,035 | 10,186 / 10,161 | 3,131 / 3,434 | -88 / -603 | -0.242 / -0.53 |
| 2026 Q3 | 79,104 | 22 | 1,177 / 1,159 | 12,497 / 12,474 | 3,565 / 3,134 | 2,308 / 2,728 | 1.595 / 1.75 |

For [Q3 2026](https://www.norwegian.com/globalassets/ip/documents/about-us/company/investor-relations/reports-and-presentations/quarterly-results/2026/norwegian-q3-2026-report.pdf), the estimate was high by NOK 16.9m on total revenue, NOK 430.5m on fuel and NOK 6.8m on other costs. That put EBIT NOK 420.5m too low. Passenger income per tracked flight was NOK 157,981 estimated and NOK 157,691 reported. Fuel per flight was NOK 45,061 estimated and NOK 39,619 reported. These ratios divide group totals by tracked movements. They do not measure profitability on individual routes.

## Accuracy against published expectations

The benchmarks are Norwegian's [first published results](https://www.norwegian.com/en/about/company/investor-relations/reports-and-presentations/) and [pre-release analyst estimates](https://www.norwegian.com/en/about/company/investor-relations/analysts/). The analyst sheets give a Norwegian segment fuel estimate only. Operating costs equal revenue less EBIT in both benchmarks. Each quarter has equal weight. Percentages are mean absolute percentage errors. Earnings measures use mean absolute errors because their signs change and some results are near zero.

| Measure | Model error | Consensus error | Model closer |
|---|---:|---:|---:|
| Norwegian mean fare | 0.94% | Unavailable | |
| Norwegian ticket revenue | 0.99% | 1.35% | 5/7 |
| Group passenger income with extras | 0.18% | Unavailable | |
| Group revenue | 0.22% | 0.83% | 6/7 |
| Group fuel tonnes | 0.33% | Unavailable | |
| Group fuel expense | 9.19% | Unavailable | |
| Norwegian fuel expense | 9.67% | 7.91% | 4/7 |
| Operating costs | 5.36% | 4.09% | 2/7 |
| Operating profit | NOK 443.1m | NOK 320.9m | 2/7 |
| Profit before tax | NOK 427.1m | NOK 289.3m | 1/7 |
| Net income | NOK 294.5m | NOK 192.9m | 3/7 |
| Basic EPS | NOK 0.276 | NOK 0.177 | 2/7 |

**What did flights add?** Repeating last year's revenue gave 4.89% error. Updating flight counts alone gave 4.43%. Two calendar days after quarter end, combining counts with the first two monthly reports reduced revenue error from 2.19% to 1.92%. EPS error rose from NOK 0.290 to 0.297. Once all three reports arrived, revenue error was 0.22% with or without counts. Substituting model revenue into consensus costs reduced EBIT error only from NOK 320.9m to NOK 311.7m.

**What did the market do?** For each release, predict an upside surprise if model EPS exceeds consensus. Compare that call with actual EPS minus consensus and with the sign of the [Euronext](https://live.euronext.com/en/popout-page/getHistoricalPrice/NO0010196140-XOSL) move from the prior trading close to the release-day open and close. The call got 4/7 EPS surprises, 2/7 opens and 3/7 closes right. Simply expecting a beat got 6/7 surprises right. Even knowing the actual EPS surprise would have called only four closes correctly. In Q3 2025, EPS beat by NOK 0.18 and NAS opened up 3.55% but closed down 4.89%. Revenue surprise direction was correct 6/7 times and matched 4/7 closes.

These are unadjusted share price changes. Other news and market moves can affect them. There is no matched historical option chain in this study. Without dated strike, expiry, bid, ask, liquidity, implied volatility and execution costs, neither returns nor an exploitable edge have been established. Seven reports from one company are too few to establish reliability. Future validation would require frozen forecasts and quotes before releases and untouched outcomes.

## Timing and assumptions

This is a **retrospective reconstruction**. The design was developed with results visible. Source files were gathered after the events. Their dates constrain the calculations, but later revisions to traffic, FX, share prices or consensus cannot be ruled out. The analyst date is the one printed on the PDF. Exact time of first public access is unverified. Daily counts are assumed available by day two. The historical archive cannot prove that assumption.

- The [date ledger](output/cutoffs.csv) records each cutoff, prior earnings, latest fuel issue, analyst date and reference close. The main model uses all three traffic releases. The early model has only the first two. Both omit the current financial results and later disclosures. Fuel publications, events and exchange rates must predate the cutoff. Same-day traffic is included once released. The forecast never takes consensus or market prices as inputs. Comparing it to consensus starts only once consensus is available.
- For the missing third month, scale the same month last year by each operator's flight growth. Adjust its yield by growth in the first two months' average yields and retain the prior emissions intensity. The comparison without flight counts instead uses available seat kilometres (ASK) to scale traffic, Widerøe fuel and movement expenses.
- [Monthly yields](https://www.norwegian.com/globalassets/ip/documents/about-us/company/investor-relations/reports-and-presentations/monthly-traffic-figures/2026/traffic-report-september-2026.pdf#page=3) multiplied by revenue passenger kilometres (RPK) estimate income including extras. Add the previous year's same-quarter other revenue. Estimate Norwegian's fare by subtracting last year's same-quarter extras per passenger. For comparison, divide segment ticket revenue by reported passenger count, which is rounded. This is airline income per passenger. Retail quotes and individual bookings were unavailable. For Widerøe, [government table 2-4](https://www.regjeringen.no/contentassets/f716b48aa109461487144d6129ca1778/oe-rapport-2025-62-statens-kjop-av-flyruter-i-sor-norge-2558666.pdf#page=16) gives 14 directional route averages of NOK 734 to 939 for the year to March 2025, excluding taxes and specified fees. Those prices are an independent check only.
- Multiply Norwegian's reported grams of CO₂ per RPK by RPK, then convert to fuel using [3.16 kg of CO₂ per kg of fuel](https://www.eurocontrol.int/sites/default/files/2023-08/eurocontrol-think-paper-21-long-haul-decarb.pdf#page=18). For Widerøe use same-quarter tonnes per flight a year ago. Use simple averages of [sampled jet fuel prices](data/jet.csv) from EUROCONTROL and [Norges Bank](https://www.norges-bank.no/en/topics/Statistics/exchange_rates/?tab=api) daily NOK per USD. Convert with [325.33 US gallons per tonne](https://www.eurocontrol.int/sites/default/files/2024-05/eurocontrol-standard-inputs-economic-analyses-ed-10.pdf#page=13). Blend each operator's latest disclosed hedge share and price with the market price. When coverage is in tonnes, divide by estimated usage. Add the median prior gap between booked cost per tonne and this blend, over up to four quarters starting Q4 2024. The gap absorbs charges and differences between sampled and paid prices.
- Apply same-quarter prior-year airport, handling and maintenance costs per flight. Carry payroll, other operating expenses, below-EBIT financing and joint venture effects, signed perpetual bond charges and share count from the last quarter. Use trailing four-quarter mean aircraft leases, depreciation and amortisation. Assume zero other losses except the [NOK 730m charge announced on 25 June 2026](https://www.mfn.se/ob/a/norwegian-air-shuttle/nas-supreme-court-decide-not-to-admit-eu-ets-appeal-b4e77596). Apply a simplified [22% tax rate](https://www.skatteetaten.no/en/rates/general-income/?year=2026) to profits and losses. Actual tax recognition and currency revaluations can differ materially.

### Sensitivity after seeing the results

The [timing cases](output/timing_cases.csv) move the physical fuel price window earlier by 0, 15, 30 or 45 days, while keeping hedge settlement tied to the current quarter and recomputing prior cost gaps. At 30 days, fuel error fell from 9.19% to 3.21% and EPS error fell to NOK 0.175 versus NOK 0.177 for analysts. Omitting one quarter at a time changes the EPS advantage from a loss of NOK 0.050 to a gain of NOK 0.051. The 45-day case had the lowest overall EPS error at NOK 0.172.

The [year split](output/timing_by_year.csv) shows why the sample matters. The 15-day case had the lowest fuel error in 2025 at 3.63%, narrowly ahead of 3.65% with no lag. Applying 15 days to the three 2026 quarters gave 8.56% fuel error and EPS error of NOK 0.187 versus NOK 0.260 for analysts. All three 2026 reports beat consensus. This split was chosen after inspection.

A separate scenario estimates the effect of currency moves on operating losses using a regression through zero on the four preceding quarter-end changes in NOK per USD. It removes the quantified legal charge from historical losses. With a 30-day fuel lag, EBIT error fell to NOK 237.2m, while EPS error rose to NOK 0.208. These are exploratory sensitivities. The actual contract terms are unknown.

## Reproduce the study

For an offline copy, [download the study](https://smakosh.github.io/airline-money/output/NAS-study.zip), unpack it and open `index.html`. The Excel workbook links the Traffic and Flight counts sheets to Bridge and Accuracy. Blue input values on Bridge can be edited. The other tables, including the scenario summaries, are snapshots. The Python calculation is authoritative for changing all assumptions.

Run the following from the project directory with Python 3.11 or later. Building the interactive report and CSV results uses only the standard library and the included cleaned data.

```sh
python3 scripts/study.py
```

To rebuild the workbook and check the report with a local Chrome installation, use the optional dependencies. The formula verifier uses Node and HyperFormula 3.5.0.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python scripts/study.py --excel
.venv/bin/python scripts/previews.py
.venv/bin/python design_system/tools/review.py
npm install --prefix raw/verify --no-fund --no-audit --ignore-scripts --save-exact hyperformula@3.5.0
NODE_PATH="$PWD/raw/verify/node_modules" .venv/bin/python scripts/check_book.py
```

GitHub Pages serves the static files at the root of `main`. The report, workbook preview, methods and archive are generated from the same inputs. Share price comparisons use [seven calculated changes](data/reactions.csv) from the previous close to the open and close on earnings day. The underlying [Euronext market data](https://www.euronext.com/en/terms-use) stay in the local archive. Source documents and data remain subject to the respective providers’ terms.

[Estimates](output/estimates.csv) hold the individual predictions, results and signed errors. [Metrics](output/metrics.csv) hold equal-weight absolute errors, bias, percentage errors, wins and ranges after omitting one quarter. [Inputs](output/drivers.csv), [market reactions](output/market.csv), [signal counts](output/signals.csv) and [full precision data](output/results.json) support the report. Money is in NOK million, except per-passenger, per-flight and per-share figures in NOK. Fuel volume is in thousands of tonnes. The suffixes `_n` and `_w` refer to Norwegian and Widerøe respectively.

### Source checks and handoff

The [source manifest](data/archive.csv) covers 156 archived originals with SHA-256 checksums. The large raw cache stays in the original workspace. The portable ZIP contains the cleaned inputs, scripts, report and workbook. The following extra checks require the original cache and Poppler's pdftotext.

```sh
.venv/bin/python scripts/archive.py --verify
.venv/bin/python scripts/extract.py
.venv/bin/python scripts/study.py --excel
.venv/bin/python scripts/audit.py
```

- [Filing timestamps and attachments](data/filings.csv) come from Norwegian's media pages. All seven result sets match the investor-relations copies. The August 2025 traffic figures were read visually from the PDF. Q1 2024 fuel tonnes come from the Q2 half-year total less Q2, available before the first test.
- The Q2 and Q3 2024 statements include joint venture losses above EBIT. Q3 2024 shows NOK 1,443.8m for leases and depreciation on the statement and NOK 1,444.6m in the segment and quarterly notes. The former feeds the model. The latter reconciles reported EBIT. Preserve the original releases instead of replacing them with later comparative figures.
- The archive uses [EUROCONTROL operator data, central bank rates and exchange prices](data/sources.csv). The 1,420 overlapping prior-year operator-day comparisons match. Jet price observations were transcribed from 47 dated issues using the publication date separately from the price observation. The September 25, 2026 quote is dated October 2 for availability, excluding it from the early estimate on October 2. The Euronext table was captured with the unadjusted setting starting 1 January 2025. The cleaned series ends 30 October 2026.
- The program reruns with unavailable observations removed and verifies that the forecast remains identical. It also reruns the count-free model after removing every count. The workbook verifier recalculates 498 formulas independently and checks that raising the jet price lowers EPS. The browser check covers both system themes and widths from 320 to 3,440 pixels.
