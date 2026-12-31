"""Refresh the offline dashboard data from the committed study or a new results directory."""

import json
from argparse import ArgumentParser
from pathlib import Path

from leonardo.experiment import UNIVERSE

ROOT = Path(__file__).resolve().parents[1]
START = '<script type="application/json" id="research">'
END = "</script>"


def render(template, directory):
    def load(name):
        return json.loads((directory / (name + ".json")).read_text(encoding="utf-8"))

    summary = load("summary")
    control = load("grid")
    main = summary["events"]["0.005"]["Fibonacci"]
    ties_or_better = sum(row["higher"] * main["n"] >= row["n"] * main["higher"] for row in control)
    payload = {
        "names": UNIVERSE,
        "cases": load("cases"),
        "events": summary["events"],
        "scores": summary["scores"],
        "pairs": len(control),
        "matched": ties_or_better,
    }
    before, contents = template.split(START, 1)
    _, after = contents.split(END, 1)
    data = json.dumps(payload, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    return before + START + data + END + after


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=Path(__file__).with_name("results"))
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = ROOT / "index.html"
    original = path.read_text(encoding="utf-8")
    new = render(original, args.results)
    if args.check:
        if original != new:
            raise SystemExit("Outdated dashboard. Run python -m leonardo.dashboard.")
        print("Dashboard matches the saved results.")
    else:
        path.write_text(new, encoding="utf-8")


if __name__ == "__main__":
    main()
