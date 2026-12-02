#!/usr/bin/env python3
"""
Mantis 2 -> China Infectious Disease Forecast Hub (monthly dengue cases).

Backtest-first variant of run_mantis2_forecast.py for the Hub target
`mo inc dengue cases` (monthly reported dengue cases, integer counts,
horizons -5..3 months, target_end_date = 1st of the month).

What this does
---------------
1. Read the Hub target data (target-data/time-series.csv), filter
   `mo inc dengue cases`, sort by target_end_date, take the last
   512 monthly observations (Mantis 2's context length; the series
   has ~274 months, so in practice all of it is used).
2. Run Mantis v2 (carsondudley1/Mantis, tag mantis-v2.0.0),
   Chronos-2 backbone, 16-step horizon, single target.
   Mantis 2 outputs 21 quantiles for 16 steps.
3. Map the first forecast steps to Hub horizons (months) and expand
   its 21 quantiles to the Hub's required 23 quantiles.
4. Write <reference_date>-GZNL-Mantis2.csv in Hub format (values are
   integer case counts).

Mapping (computed, not hard-coded)
----------------------------------
- target_end_date values in the Hub dengue task are the 1st of each
  month; reference_date is also a 1st-of-month.
- Mantis 2 step i (0-based) forecasts the month ending
  last_observed + (i+1) months.
- For a round with reference_date R (1st of a month),
  horizon h = months between R and target_end_date.
- Only horizons in [-5, 3] are emitted. With a ~2-month data lag
  (last observed = R - 2 months) that gives horizons -1..3.

Known limitations (do NOT hide these)
--------------------------------------
- SEASONAL CLOCK MISMATCH: Mantis 2's seasonal features assume
  weekly steps (52 steps = 1 year). Monthly steps make one year
  12 steps, so the model's seasonal expectations are misaligned
  with the data. Dengue in China is strongly seasonal (summer
  peak), so this may hurt. The backtest exists to measure it.
- Counts are Mantis 2's native input type (arcsinh transform),
  unlike positivity rates, which were off-label. On that axis this
  target fits the model better than the COVID-positivity use.
- Seasonal features are generated inside Mantis 2 from a fixed
  synthetic start date, anchored to the first supplied step.
  Truncating the series for a backtest therefore also shifts the
  seasonal phase anchor, by design of the upstream code.
- DO NOT SUBMIT dengue forecasts until the backtest has been
  reviewed by the user.

Usage
-----
  python3 run_mantis2_dengue.py \
      --target-data target-data/time-series.csv \
      --reference-date 2026-11-01 \
      --checkpoint-dir models/mantis2 \
      --mantis-dir mantis2 \
      --output model-output/GZNL-Mantis2/2026-11-01-GZNL-Mantis2.csv

  --mode dummy   # no torch / no Mantis 2: flat-median test output,
                 # ONLY to test the format conversion end to end.
                 # Never submit dummy output.

Requires: same stack as run_mantis2_forecast.py (numpy, pandas,
torch, chronos-forecasting==2.3.2, v2 checkpoint).
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

TEAM_ABBR = "GZNL"
MODEL_ABBR = "Mantis2"
MODEL_ID = f"{TEAM_ABBR}-{MODEL_ABBR}"
TARGET = "mo inc dengue cases"
LOCATION = "CN"

MANTIS2_QUANTILES = np.array(
    [0.01, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5,
     0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.99],
    dtype=float,
)
HUB_QUANTILES = np.array(
    [
        0.01, 0.025, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45,
        0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9, 0.95, 0.975, 0.99,
    ],
    dtype=float,
)
INTERPOLATED_QUANTILES = [0.025, 0.975]
INPUT_WINDOW = 512  # Mantis 2 context length; series has ~274 months
PREDICTION_LENGTH = 16  # Mantis 2 always forecasts 16 steps
MIN_HORIZON, MAX_HORIZON = -5, 3  # Hub dengue task horizons (months)


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target-data", required=True, help="Hub target-data/time-series.csv")
    p.add_argument("--reference-date", required=True, help="1st of a month, YYYY-MM-DD")
    p.add_argument("--checkpoint-dir", default="models/mantis2",
                   help="Dir with config.json + model.safetensors")
    p.add_argument("--mantis-dir", default="mantis2", help="Cloned Mantis repo dir (v2.0.0)")
    p.add_argument("--output", required=True, help="Output Hub CSV path")
    p.add_argument("--summary", default=None, help="Optional run-summary JSON path")
    p.add_argument("--mode", choices=["mantis2", "dummy"], default="mantis2")
    p.add_argument("--as-of-date", default=None,
                   help="Backtest only: pretend data ends on this date "
                        "(YYYY-MM-DD, a 1st-of-month in the series). The "
                        "input window is then the last months up to that "
                        "date, so no future information leaks in. "
                        "Omit for a live run.")
    return p.parse_args()


def add_months(d: date, n: int) -> date:
    """Add n months to a 1st-of-month date (stays on the 1st)."""
    total = (d.year * 12 + (d.month - 1)) + n
    return date(total // 12, total % 12 + 1, 1)


def months_between(a: date, b: date) -> int:
    """Whole months from a to b (both 1st-of-month dates)."""
    return (b.year - a.year) * 12 + (b.month - a.month)


def load_dengue_series(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, parse_dates=["target_end_date"])
    g = df[df["target"] == TARGET].copy()
    g = g.sort_values("target_end_date").drop_duplicates("target_end_date")
    if len(g) < 8:
        raise ValueError(
            f"Dengue series has only {len(g)} months, Mantis 2 needs at least 8"
        )
    # Monthly continuity check (consecutive 1st-of-month dates).
    dates = g["target_end_date"].dt.date.tolist()
    bad = [dates[i] for i in range(len(dates) - 1)
           if months_between(dates[i], dates[i + 1]) != 1]
    if bad:
        print(f"WARNING: {len(bad)} non-consecutive months in dengue "
              f"series, first at {bad[0]}", file=sys.stderr)
    return g


def expand_quantiles(mantis2_21: np.ndarray) -> np.ndarray:
    """[H, 21] -> [H, 23]: linear interpolation for the two missing
    interior quantiles, enforce monotonicity, clip to >= 0 counts."""
    out = np.empty((mantis2_21.shape[0], len(HUB_QUANTILES)), dtype=float)
    for i, row in enumerate(mantis2_21):
        row = np.maximum.accumulate(np.asarray(row, dtype=float))
        out[i] = np.interp(HUB_QUANTILES, MANTIS2_QUANTILES, row)
    out = np.maximum.accumulate(out, axis=1)
    return np.clip(out, 0.0, None)


def run_mantis2(series: np.ndarray, checkpoint_dir: str, mantis_dir: str) -> np.ndarray:
    sys.path.insert(0, mantis_dir)
    from mantis.v2 import Mantis2  # noqa: E402  (needs torch, heavy import)

    model = Mantis2(checkpoint_dir=checkpoint_dir, device="cpu")
    pred = model.predict(time_series=series)
    pred = np.asarray(pred, dtype=float)
    if pred.shape != (1, len(MANTIS2_QUANTILES), PREDICTION_LENGTH):
        raise ValueError(f"Unexpected Mantis 2 output shape {pred.shape}")
    return pred[0].T  # [16, 21]: step-major


def run_dummy(series: np.ndarray) -> np.ndarray:
    """Flat-median dummy, for format testing only. Never submit this."""
    last = float(series[-1])
    med = np.full(PREDICTION_LENGTH, last)
    # Spread grows with step, scaled to the count level (min 10 cases).
    spread = np.maximum(10.0, last * np.linspace(0.05, 0.30, PREDICTION_LENGTH))
    z = {0.01: -2.33, 0.05: -1.64, 0.1: -1.28, 0.15: -1.04, 0.2: -0.84,
         0.25: -0.67, 0.3: -0.52, 0.35: -0.39, 0.4: -0.25, 0.45: -0.13,
         0.5: 0.0, 0.55: 0.13, 0.6: 0.25, 0.65: 0.39, 0.7: 0.52,
         0.75: 0.67, 0.8: 0.84, 0.85: 1.04, 0.9: 1.28, 0.95: 1.64,
         0.99: 2.33}
    cols = [med + z[q] * spread for q in MANTIS2_QUANTILES]
    return np.clip(np.stack(cols, axis=1), 0.0, None)


def main() -> int:
    args = parse_args()
    ref = date.fromisoformat(args.reference_date)
    if ref.day != 1:
        raise ValueError(f"reference_date {ref} is not the 1st of a month")

    series_df = load_dengue_series(args.target_data)
    if args.as_of_date:
        cutoff = date.fromisoformat(args.as_of_date)
        series_df = series_df[series_df["target_end_date"].dt.date <= cutoff]
        if len(series_df) < 8:
            raise ValueError(
                f"Only {len(series_df)} months up to {cutoff}, "
                f"Mantis 2 needs at least 8")
        print(f"Backtest as-of {cutoff}: series truncated to "
              f"{len(series_df)} months (no future leakage)")
    window = series_df.tail(INPUT_WINDOW)
    values = window["observation"].to_numpy(dtype=float)
    last_date: date = window["target_end_date"].dt.date.iloc[-1]

    print(f"Dengue series: {len(series_df)} months, "
          f"{series_df['target_end_date'].min().date()} -> {last_date}")
    print(f"Input window: last {len(values)} months ending {last_date}, "
          f"last values {values[-6:].tolist()}")
    print("WARNING: Mantis 2's seasonal clock assumes weekly steps; "
          "monthly steps misalign it (see script header). Backtest "
          "first, do not submit.", file=sys.stderr)

    if args.mode == "mantis2":
        mantis2_21 = run_mantis2(values, args.checkpoint_dir, args.mantis_dir)
    else:
        print("DUMMY MODE: output is a flat test forecast, DO NOT SUBMIT.",
              file=sys.stderr)
        mantis2_21 = run_dummy(values)

    hub_23 = expand_quantiles(np.clip(mantis2_21, 0.0, None))
    # Integer case counts, monotonic after rounding.
    hub_23 = np.maximum.accumulate(np.rint(hub_23), axis=1)

    rows = []
    emitted = []
    emitted_idx = []
    for i in range(PREDICTION_LENGTH):
        target_end = add_months(last_date, i + 1)
        horizon = months_between(ref, target_end)
        if horizon < MIN_HORIZON or horizon > MAX_HORIZON:
            continue
        emitted.append(horizon)
        emitted_idx.append(i)
        for qi, q in enumerate(HUB_QUANTILES):
            rows.append({
                "reference_date": ref.isoformat(),
                "target": TARGET,
                "horizon": int(horizon),
                "target_end_date": target_end.isoformat(),
                "location": LOCATION,
                "output_type": "quantile",
                "output_type_id": float(q),
                "value": int(hub_23[i, qi]),
            })
    if not rows:
        raise ValueError("No Mantis 2 step mapped into Hub horizons "
                         f"{MIN_HORIZON}..{MAX_HORIZON}; check "
                         "reference_date vs last observed date.")

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows, columns=[
        "reference_date", "target", "horizon", "target_end_date",
        "location", "output_type", "output_type_id", "value",
    ]).to_csv(out, index=False, encoding="utf-8")

    medians = {
        int(h): int(hub_23[i, list(HUB_QUANTILES).index(0.5)])
        for i, h in zip(emitted_idx, emitted)
    }
    print(f"Wrote {out} ({len(rows)} rows, horizons {emitted})")
    print(f"Median forecast by horizon (cases): {medians}")
    print(f"Mantis 2 native steps used: {len(emitted)} of "
          f"{PREDICTION_LENGTH} (rest beyond Hub horizon +{MAX_HORIZON})")

    if args.summary:
        summary = {
            "model_id": MODEL_ID,
            "mode": args.mode,
            "target": TARGET,
            "reference_date": ref.isoformat(),
            "last_observed_date": last_date.isoformat(),
            "last_observed_value": float(values[-1]),
            "input_months": len(values),
            "horizons_emitted": emitted,
            "median_by_horizon": medians,
            "mantis_quantiles": MANTIS2_QUANTILES.tolist(),
            "hub_quantiles": HUB_QUANTILES.tolist(),
            "interpolated_quantiles": INTERPOLATED_QUANTILES,
            "output": str(out),
            "warnings": [
                "Mantis 2 seasonal features assume weekly steps; monthly "
                "steps misalign the seasonal clock (annual cycle 12 steps "
                "instead of 52). Backtest before any submission.",
                "Hub quantiles 0.025/0.975 interpolated between neighbours; "
                "0.01/0.99 tails are native Mantis 2 outputs.",
                "Values rounded to integer case counts.",
            ],
        }
        Path(args.summary).parent.mkdir(parents=True, exist_ok=True)
        Path(args.summary).write_text(json.dumps(summary, indent=2),
                                      encoding="utf-8")
        print(f"Wrote {args.summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
