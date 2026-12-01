"""
Simulate every part file (validation/0*.py) and the full protocol across a
matrix of runtime-parameter scenarios, and flag problems the simulator won't.

Usage (from the repo root):
    .venv/bin/python validation/simulate_all.py                  # everything
    .venv/bin/python validation/simulate_all.py 04_qc_and_tn5    # one file
    .venv/bin/python validation/simulate_all.py -v         # print run logs too

Exit code is non-zero if any run fails unexpectedly, so it can gate commits/CI.

How parameters are set: the protocol's add_parameters() is run as normal, but
each parameter's default is swapped for the scenario value before it is
registered — exactly what choosing a value in the Opentrons App does.
"""

import argparse
import contextlib
import io
import logging
import re
import sys
from collections import Counter
from pathlib import Path

from opentrons import simulate
from opentrons.protocol_api import _parameter_context as pc

HERE = Path(__file__).resolve().parent
PROTOCOLS = (
    sorted(HERE.glob("0*.py"))
    + sorted((HERE.parent / "steps").glob("step*.py"))
    + [HERE.parent / "conjugation_protocol_from-doc.py"]
)

# name -> (parameter overrides, expected error substring or None)
SCENARIOS = {
    "defaults": ({}, None),
    "dry-run": ({"dry_run": True}, None),
    "1 sample, minimum amounts": (
        {"num_samples": 1, "antibody_ug": 1.0, "antibody_volume_ul": 1.0}, None
    ),
    "16 samples, max antibody": (
        {"num_samples": 16, "antibody_ug": 20.0, "antibody_volume_ul": 200.0, "dry_run": True},
        None,
    ),
    "small Tn5 batch volume": ({"tn5_1_volume_ul": 0.5}, None),
    "max overage, 16 samples": ({"num_samples": 16, "overage": 1.5, "dry_run": True}, None),
    "MWCO volume too small (must reject)": (
        {"antibody_volume_ul": 200.0, "antibody_ug": 20.0, "cleanup_total_ul": 200},
        "exceed",
    ),
}

PIPETTE_MIN_UL = {"P20": 1.0, "P1000": 100.0}


@contextlib.contextmanager
def overridden_defaults(overrides):
    names = ["add_int", "add_float", "add_bool", "add_str"]
    originals = {n: getattr(pc.ParameterContext, n) for n in names}

    def wrap(orig):
        def patched(self, *args, **kwargs):
            var = kwargs.get("variable_name")
            if var in overrides:
                kwargs["default"] = overrides[var]
            return orig(self, *args, **kwargs)
        return patched

    for n in names:
        setattr(pc.ParameterContext, n, wrap(originals[n]))
    try:
        yield
    finally:
        for n, f in originals.items():
            setattr(pc.ParameterContext, n, f)


def pipette_of(payload):
    inst = str(payload.get("instrument", ""))
    return "P1000" if "P1000" in inst else "P20" if "P20" in inst else None


def analyse(runlog):
    """Return (stats, warnings) for one run log."""
    stats = {"P20 tips": 0, "P1000 tips": 0, "pauses": 0, "timed delay (min)": 0.0}
    warnings = []
    low_vol = {}
    protocol_warnings = Counter()
    for entry in runlog:
        p = entry["payload"]
        text = p.get("text", "")
        pip = pipette_of(p)
        if text.startswith("Picking up tip") and pip:
            stats[f"{pip} tips"] += 1
        elif "userMessage" in p:
            stats["pauses"] += 1
        elif "minutes" in p and "seconds" in p:
            stats["timed delay (min)"] += float(p["minutes"]) + float(p["seconds"]) / 60
        elif text.startswith("WARNING"):
            protocol_warnings[text] += 1
        if pip and "volume" in p and text.startswith(("Aspirating", "Dispensing")):
            vmin = PIPETTE_MIN_UL[pip]
            vol = float(p["volume"])
            if 0 < vol < vmin:
                low_vol.setdefault((pip, round(vol, 2)), 0)
                low_vol[(pip, round(vol, 2))] += 1
    for text, count in protocol_warnings.items():
        warnings.append(f"{text} ({count}x)" if count > 1 else text)
    for (pip, vol), count in sorted(low_vol.items()):
        warnings.append(f"{pip} moves {vol} µL ({count}x) — below its {PIPETTE_MIN_UL[pip]} µL minimum")
    stats["timed delay (min)"] = round(stats["timed delay (min)"], 1)
    return stats, warnings


def run_one(protocol, params, expect_error):
    quiet = contextlib.ExitStack()
    quiet.enter_context(contextlib.redirect_stdout(io.StringIO()))
    quiet.enter_context(contextlib.redirect_stderr(io.StringIO()))
    logging.disable(logging.CRITICAL)  # the robot stack logs full tracebacks for expected errors
    with quiet, overridden_defaults(params), open(protocol) as f:
        try:
            runlog, _ = simulate.simulate(f, file_name=protocol.name, log_level="none")
        except Exception as e:  # noqa: BLE001 — any error is a result here
            # The engine wraps protocol errors; dig out the innermost "XxxError: message"
            inner = re.findall(r"\b(\w+Error): ([^'\"\n]+)", str(e))
            msg = (": ".join(inner[-1]) if inner else f"{type(e).__name__}: {e}")[:160]
            if expect_error and expect_error in str(e):
                return "PASS", f"rejected as expected ({msg})", None, []
            return "FAIL", msg, None, []
    if expect_error:
        return "FAIL", f"expected an error containing '{expect_error}', but it ran", None, []
    stats, warnings = analyse(runlog)
    if params.get("dry_run") and stats["timed delay (min)"] > 5:
        warnings.append(f"dry run still has {stats['timed delay (min)']} min of timed delays")
    return ("WARN" if warnings else "PASS"), "", stats, warnings, runlog


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="only these files (name without .py)")
    ap.add_argument("-v", "--verbose", action="store_true", help="print each run log")
    args = ap.parse_args()

    failures = 0
    for protocol in PROTOCOLS:
        if args.files and protocol.stem not in args.files:
            continue
        print(f"\n=== {protocol.name} " + "=" * max(0, 60 - len(protocol.name)))
        source = protocol.read_text()
        has = lambda var: f'variable_name="{var}"' in source  # noqa: E731
        seen = set()
        for name, (overrides, expect_error) in SCENARIOS.items():
            params = {k: v for k, v in overrides.items() if has(k)}
            # An error scenario only makes sense if the file has every parameter it sets;
            # skip other scenarios that collapse to a combination already run.
            if expect_error and len(params) < len(overrides):
                continue
            key = tuple(sorted(params.items()))
            if key in seen:
                continue
            seen.add(key)
            result = run_one(protocol, params, expect_error)
            status, msg, stats, warnings = result[:4]
            failures += status == "FAIL"
            line = f"  [{status}] {name}"
            if stats:
                line += "  — " + ", ".join(f"{k}: {v}" for k, v in stats.items())
            print(line)
            if msg:
                print(f"         {msg}")
            for w in warnings:
                print(f"         ! {w}")
            if args.verbose and len(result) > 4:
                for e in result[4]:
                    print("           " + e["payload"]["text"])

    print(f"\n{'ALL RUNS OK' if not failures else f'{failures} RUN(S) FAILED'}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
