# Leonardo's Ledger

Can you spot a rebound before you see the rest of the chart? Replay a historical pullback, make a prediction and compare it with the next five trading sessions. Then test whether Fibonacci levels add anything to ordinary price information.

This is a research and teaching project. It has no trading connection and issues no orders. The estimates were calculated retrospectively. They have no demonstrated advantage for live investing.

## Run from the repository root

Extract the ZIP. Open the **LeonardosLedger** folder in VS Code and open a terminal in that folder. Use Python 3.10 or later. On Windows you can substitute `py` for `python`. The saved study and all nine replays run offline using only Python's standard library.

```sh
python ledger.py --case TSLA 2026-06-10
python ledger.py --case MSFT 2026-06-10
python ledger.py --list
python ledger.py
```

Before pressing Enter, write down your own probabilities for two questions.

1. Will the fifth close be above the observation close?
2. Will any of the next five closes be at least 3% below the observation close?

Both can happen. The percentages do not need to add to 100. Try `python ledger.py --case NVDA 2026-10-14` to see why. Append `--reveal` to skip the pause.

## Create a new forecast

Install NumPy and scikit-learn in a virtual environment for new model fits. Python handles the entire workflow by default. C is an optional equivalent calculation of the numerical inputs.

```sh
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in Windows PowerShell or `source .venv/bin/activate` on Linux or macOS. Then run the following commands.

```sh
python -m pip install -r requirements.txt
python ledger.py --ticker TSLA --end 2026-06-10 --out tesla-june.json
python ledger.py --ticker TSLA --score tesla-june.json
```

This is a historical demonstration. Remove `--end` and use a fresh output filename to record a paper forecast after the latest available completed close. Run `--score` against the same stock after five more sessions. The scorer checks the original date and price and uses the next five supplied closes, even if more are available. It never changes the forecast. A single score says little. Average many dated estimates and compare them with the simpler models.

### Use a local data file

```sh
python ledger.py --csv prices.csv --end 2026-06-10 --out my-entry.json
python ledger.py --csv prices.csv --score my-entry.json
```

Use a CSV with headers `Date,Close`, ISO dates such as `2026-06-10` and one positive close per completed session. Include at least 315 sessions for a forecast and enough variation to have both outcomes in each training set. Scoring requires at least 66 rows including the observation and the next five trading sessions. Keep the same CSV filename when scoring a saved entry. The CSV reader sorts the dates, rejects duplicates, skips missing price markers and cannot detect missing trading sessions. Check the calendar, ticker, currency and split adjustments yourself. Use a consistent date range to compare replays. A price revision can change the levels or invalidate an old entry.

The online option uses Stock Analysis, excludes the current UTC day and keeps data from January 2022 onward within the provider's rolling five-year history. External availability, data revisions and terms can change. A local file lets you control the time period and reproduce historical calculations when old observations disappear from the online range. No credentials are needed to run the included examples.

## The experiment

**Sample** The same 1,252 US trading dates for eight stocks, January 3, 2022 through December 29, 2026. The 10,016 prices are USD closes on US listings. Toyota and TSMC are represented by their US depositary receipts. No dividends are reinvested. The sample consists of large companies chosen for illustration. It does not represent all world markets.

**Why these two levels?** Consecutive Fibonacci numbers approach a ratio of 1.618 when the larger is divided by the smaller. The inverse and its square are about 0.618 and 0.382. After a rise from L to H, a pullback of fraction r gives a level of `H - r * (H - L)`. After a decline the screen can also display `L + r * (H - L)`. The event study below looks only at pullbacks after rises.

### A. What happened after a first approach?

1. For each date, find the high and low of the last 60 closes including that date. Use the most recent high and low in the event of ties.
2. Require a rise of at least 5% with the low before the high and the high before today. Calculate the two levels from this window.
3. A first approach occurs if today's close is within 0.5% of the level's price and every close from the high through yesterday exceeded the upper edge of that band. A gap that skips the band is excluded. Intraday prices are ignored.
4. Keep only dates with five later closes. Within a stock and a rule, the next selected observation can be on or after the previous outcome date. Outcomes do not overlap. Events can overlap across stocks and rules.
5. Compare the fifth subsequent close with the observation close. A separate check requires both of the next two closes to be above the observation close. Neither test establishes a cause for the price move.

| First approach | Higher on day 5 | Both next closes higher than entry |
| --- | ---: | ---: |
| 38.2% and 61.8% | 45/93 (48.4%) | 30/93 (32.3%) |
| 40% and 60% | 39/89 (43.8%) | 27/89 (30.3%) |

The two rules share 56 stock-date observations. The recovery rates cannot be treated as independent. With 41 alternative pairs from 25/75 through 45/55, stepping by half a percentage point, 26 beat and two tied the Fibonacci recovery rate. Some pairs pick almost the same dates. This is a sensitivity check, with no statistical significance attached to the ranking. Two additional band widths are included in the results.

### B. Did the features help predict future prices?

Each stock has separate logistic regressions for the two questions. Predictions use a standardized linear combination of the inputs, mapped to a probability by `1 / (1 + exp(-z))`. The model learns the weights from past labeled examples. It can learn that a level helps, hurts or adds very little.

- **History** uses each stock's training-period frequency of the outcome.
- **Trend** uses 5- and 20-session returns, 20-session volatility of daily returns, position within the 60-session range and the direction of the last swing.
- **Fibonacci** adds proximity to 38.2% and 61.8%. **Round** adds the same inputs at 40% and 60%. Each extra input is `direction * max(0, 1 - abs(depth - ratio) / 0.05)`, with direction +1 after a rise and -1 after a decline. Depth measures the retracement as a fraction of the prior range. This smooth model input differs from the event study's price band.

Training includes every daily window whose five-session outcome finished strictly before the first test date. In the main test, the standardizer and models are refitted at the beginning of each test year from 2024 through 2026. Starting with the first trading day of each year, forecasts are spaced five sessions apart. Only windows that finish in that year qualify. They do not require an approach to any level. Each target has 148 dates across eight stocks, or 1,184 scored stock-date observations. Shared market returns make these observations correlated.

| Mean squared probability error | Higher | Drop of 3% or more |
| --- | ---: | ---: |
| Historical frequency | 0.2479 | 0.2004 |
| Trend | 0.2536 | 0.2022 |
| Trend + Fibonacci | 0.2564 | 0.2032 |
| Trend + 40% and 60% | 0.2570 | 0.2033 |

The Brier score averages `(probability - outcome)^2` where outcome is 0 or 1. Lower is better. Here, the simplest forecast had the smallest errors for both questions. The optional classification diagnostics in the JSON use 50% for a higher close and 20% for a decline, solely for illustration. The Brier comparison needs no cutoff.

The nine 2026 teaching cases include all qualifying first approaches for Apple, Microsoft, NVIDIA and Tesla before the spacing filter. Each replay refits on outcomes finished before its selected date. It is a different exercise from the fixed annual test. The observed results helped shape the questions, so new data are needed for independent confirmation.

## Audit or reproduce the study

```sh
python -m unittest -v
python ledger.py --rebuild new-results --prices historical
```

The second command expects eight split-consistent daily close files in a directory named `historical`. Use `AAPL.csv`, `MSFT.csv`, `NVDA.csv`, `TSLA.csv`, `JPM.csv`, `XOM.csv`, `TM.csv` and `TSM.csv`, with all 1,252 matching trading dates. Extra dates outside the fixed study are ignored. You can omit `--prices historical` to try the online service while it still covers the full range. The program declines partial histories and existing output directories. The package includes derived records and case extracts. It omits the provider's full daily price histories. To check the reported totals and scores from the saved records, run the tests without downloading prices.

- `ledger.py` runs the study summary, case replay, forecast journal and scorer.
- `companies.py` and `prices.py` handle data and the approach rules.
- `features.py` and `levels.c` implement matching numerical calculations. `model.py` fits the models and `experiment.py` defines the sample and tests.
- `leonardo/results/cases.json` contains the nine replays. `events.json` contains the qualifying observations at three band widths. `grid.json` contains the 41 comparisons. `forecasts.json` stores the dated predictions and labels. `summary.json` holds the aggregate results.
- `diagnostics.py` resamples 36 calendar months 10,000 times, keeping all stocks from each month together. This examines the sensitivity of the difference in errors between the Fibonacci and trend models. It assumes exchangeable months and does not refit the models. The resulting percentiles are descriptive.
- `test_ledger.py` and `test_companies.py` check the dates, price math, targets, sensitivity results, forecast scoring and isolation from future observations.

### Optional C calculations

Run the appropriate command from the project root. Use the source checkout when trying C.

| Platform | Command |
| --- | --- |
| Windows with MinGW-w64 | `gcc -O2 -std=c11 -shared leonardo/levels.c -o leonardo/levels.dll -lm` |
| Linux | `gcc -O2 -std=c11 -fPIC -shared leonardo/levels.c -o leonardo/levels.so -lm` |
| macOS | `cc -O2 -std=c11 -dynamiclib leonardo/levels.c -o leonardo/levels.dylib` |

Append `--c` to a new prediction or rebuild. Set the environment variable `LEDGER_NATIVE=1` before running the tests to include the optional C comparison. In PowerShell use `$env:LEDGER_NATIVE="1"`. The full saved results matched across both implementations on Linux with Python 3.12, NumPy 2.3.5 and scikit-learn 1.8.0. Other library versions may produce small numerical differences.

## Where to take it next

Use the Replay screen to download a record for each of the nine cases. Keep a row for every forecast, including misses. Freeze the settings before accumulating new observations. Test a broader sample that includes companies that disappeared, then compare calibration and errors by year and market. Any trading study would also need realistic entry timing, costs and risk limits. Closing-price changes here are descriptive and do not represent executable profits.

## Data and reading

- Stock Analysis daily closes for [Apple](https://stockanalysis.com/stocks/aapl/history/), [Microsoft](https://stockanalysis.com/stocks/msft/history/), [NVIDIA](https://stockanalysis.com/stocks/nvda/history/), [Tesla](https://stockanalysis.com/stocks/tsla/history/), [JPMorgan](https://stockanalysis.com/stocks/jpm/history/), [ExxonMobil](https://stockanalysis.com/stocks/xom/history/), [Toyota](https://stockanalysis.com/stocks/tm/history/) and [TSMC](https://stockanalysis.com/stocks/tsm/history/).
- [CME Group on retracements](https://www.cmegroup.com/education/courses/technical-analysis/fibonacci-retracements-and-extensions) and [Swinton and colleagues on sunflower spirals](https://doi.org/10.1098/rsos.160091).
- [Tsinaslanidis, Guijarro and Voukelatos on testing other levels](https://doi.org/10.1016/j.eswa.2021.115893).
- [Forecasting with a rolling origin](https://otexts.com/fpp3/tscv.html) and [Brier scores](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.brier_score_loss.html).
