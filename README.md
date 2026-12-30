# Leonardo’s Ledger

**Can the pattern in a sunflower help you predict a stock rebound?** Pick a historical date, make a forecast, then reveal the next five closes. The same project tests whether Fibonacci levels add information beyond trend and volatility.

[Case study](#tesla-and-microsoft-on-the-same-day) · [Run locally](#run-locally) · [Run in the cloud](#run-in-the-cloud) · [Methods and data](docs/Methods.md) · [Original research brief](docs/Brief.pdf)

![A mathematical sunflower next to the Fibonacci ratio calculator for Tesla](docs/Sunflower.png)

## Run locally

**The fastest way to start** is to download the project ZIP from GitHub, extract it and open `index.html` in a modern browser. All four views work offline. No account, key, server or installation is required for the browser demo.

1. **The pattern** shows how 34, 55 and 89 lead to the two ratios. Change the high or low and watch the level update.
2. **Case study** compares Tesla and Microsoft in dollars or percentage terms.
3. **Replay** hides future prices until you enter your own estimates. Score yourself against four models and download your results.
4. **Evidence** lets you change the width around each level and inspect the broader test.

For the terminal version, use Python 3.10 or later. On Windows you can substitute `py` for `python`. Run the commands below in the project folder. The first three need only the Python standard library.

```sh
python ledger.py --explain
python ledger.py --case TSLA 2026-06-10
python ledger.py --list
```

To launch the browser dashboard through a local server, run `python app.py` and open [localhost on port 8000](http://127.0.0.1:8000/). Add `--port 8081` to select a different port.

## The algorithm inside the project

A sunflower can have a Fibonacci number of visible spirals. A stock chart is different. The analyst chooses where to draw the lines, so the useful question is whether those lines improve future forecasts. [Swinton and colleagues](https://doi.org/10.1098/rsos.160091) measured both Fibonacci and other spiral counts in real flowers.

The following calculation runs with the [Python implementation](leonardo/fibonacci.py). Start with 1 and 1, then repeatedly add the previous two numbers.

```python
from leonardo.fibonacci import sequence, ratios, pullback_level

print(sequence())  # (1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89)
print(ratios())  # (0.382, 0.618) from 34 / 89 and 55 / 89

low, high = 343.25, 445.27
for fraction in ratios():
    print(f"{fraction:.1%} gives ${pullback_level(low, high, fraction):.2f}")
```

After a rise, **level = high − fraction × (high − low)**. Tesla rose by $102.02 from its lowest close to its highest close within a 60 session window. Subtracting 61.8% of that gain from $445.27 gives **$382.22**. Tesla closed at **$381.59** on June 10, 2026.

A price level alone gives no probability. The project fits logistic regression models with earlier observations, using price changes, volatility, range position and swing direction. One version includes proximity to the Fibonacci levels. Each forecast answers two separate questions.

* Will the fifth trading session close above the observation close?
* Will any of the next five closes be at least 3% below that starting close?

A company can satisfy both conditions. Try `python ledger.py --case NVDA 2026-10-14` for an example.

## Tesla and Microsoft on the same day

On June 10, 2026, both stocks closed within 0.25% of their own 61.8% retracement. The retrospective estimates below use training outcomes that finished before that date.

| Company | 61.8% level | June 10 close | Chance of a higher fifth close | June 17 close | Change |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Tesla](https://chartexchange.com/symbol/nasdaq-tsla/historical/) | $382.22 | $381.59 | 58.0% | $396.38 | +3.88% |
| [Microsoft](https://chartexchange.com/symbol/nasdaq-msft/historical/) | $396.40 | $397.36 | 41.8% | $378.91 | −4.64% |

![The Tesla and Microsoft chart follows the next five trading sessions from June 10 through June 17](docs/CaseStudy.png)

## What happened across eight companies?

The study used 10,016 closes from January 3, 2022 through December 29, 2026 for Apple, Microsoft, NVIDIA, Tesla, JPMorgan Chase, ExxonMobil, Toyota and TSMC. All are US listings.

**Event study.** Require a rise of 5% or more over a window of 60 closes. Flag the first close from above within 0.5% of a retracement price. Avoid overlapping outcomes within the same stock and rule. Compare the close five sessions later.

* Fibonacci levels gave 45 higher closes in 93 observations. The 40% and 60% levels gave 39 in 89. The rules shared 56 stock dates.
* Of 41 comparison pairs, 28 matched or beat the Fibonacci recovery rate. The pairs often select overlapping dates, so this ranking is descriptive.

**Forecast test.** Separately, refit each January and forecast every fifth eligible session from 2024 through 2026, including dates away from any selected level. Each outcome has 1,184 forecasts. A lower Brier score means a smaller average squared probability error.

| Model | Higher on day five | Any 3% decline |
| --- | ---: | ---: |
| Historical frequency | **0.2479** | **0.2004** |
| Trend and volatility | 0.2536 | 0.2022 |
| Trend plus Fibonacci | 0.2564 | 0.2032 |
| Trend plus 40% and 60% | 0.2570 | 0.2033 |

Adding Fibonacci slightly increased errors for both questions. These are historical tests on a selected group of companies. They establish no trading advantage. The project places no trades.

## Create and score a new forecast

From the project directory, activate a Python virtual environment and run the following commands.

```sh
python -m pip install ".[model]"
leonardos-ledger --ticker TSLA --end 2026-06-10 --out example.json
leonardos-ledger --ticker TSLA --score example.json
```

The installed command works from other directories. Omit `--end` for the latest available completed close and choose a fresh output name. Wait for five new sessions before scoring. The online source has a rolling history and may change. For a local data file, replace `--ticker TSLA` with `--csv TSLA.csv`. Include at least 315 complete daily observations with columns `Date,Close`. See [setup, data rules, C compiler commands and reproducibility](docs/Methods.md).

## Run in the cloud

| Environment | Start here |
| --- | --- |
| Google Colab or Jupyter | Open [Quickstart.ipynb](Quickstart.ipynb) or upload it to [Colab](https://colab.research.google.com/). Run all cells for a self contained two company example. |
| GitHub Codespaces | Open the repository in a codespace. Run `python app.py` in its terminal and open the forwarded port 8000. Run the Python commands there for the full study. |
| Static hosting | Publish only `index.html` on a static web host. All the dashboard data are embedded. |
| Docker | Run `docker build -t ledger-web .` and `docker run --rm -p 8000:8080 ledger-web`. The image serves the dashboard on port 8080 internally. |

The dashboard uses saved results. New model training and the full rebuild run through Python. The browser never uploads your estimates. The terminal contacts the market data provider only when you request online data.

## Project map and checks

| Location | Purpose |
| --- | --- |
| [leonardo](leonardo/) | Fibonacci calculations, price input, features, model fitting, study design, CLI and optional C implementation |
| [leonardo/results](leonardo/results/) | Nine replays, signal dates, control pairs, probabilities, outcomes and summary scores |
| [tests](tests/) | Offline unit tests, timing checks, Python and C agreement, browser checks |
| [docs](docs/) | Methods, sources, original brief and screenshots |

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python -m leonardo.dashboard --check
```

The optional C check requires a compiler and `LEDGER_NATIVE=1`. To check both browser layouts, install Playwright with `python -m pip install playwright` and `python -m playwright install chromium`, then run `python tests/browser_check.py`.

For a full rebuild, put eight daily CSV files in `prices/` and run `python ledger.py --rebuild runs/study --prices prices`. Use `python -m leonardo.dashboard --results runs/study` to refresh the local page from equivalent data. The repository includes derived study results and case extracts. Full provider price histories are excluded.

Data and research references are in [Methods](docs/Methods.md). The [original project brief](docs/Brief.pdf) describes the initial research. The interactive replay in its roadmap is included here.
