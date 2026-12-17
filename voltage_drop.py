"""DC voltage drop across two equal copper conductors. No ampacity checks."""
import argparse
import csv
import math
import sys
from typing import NamedTuple, Optional

SCOPE = "Voltage drop only. Ampacity, fuse protection and installation limits are not checked."
GAUGES = {f"{1 - g}/0" if g <= 0 else str(g): g for g in range(40, -4, -1)}
COMMON = tuple(k for k, g in GAUGES.items() if g <= 1 or g % 2 == 0)


class Result(NamedTuple):
    awg: str
    loop_ohms: float
    drop_v: float
    drop_pct: float
    load_v: Optional[float]
    loss_w: float


def _check(name, value, low, high):
    if not math.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")


def evaluate(awg, amps, loop_m, *, volts=12, temp_c=20):
    """Calculate the drop from the TOTAL length of the outgoing and return wires."""
    _check("current (A)", amps, 1e-9, 1e6)
    _check("loop length (m)", loop_m, 0.001, 200000)
    _check("supply (V)", volts, 1, 60)
    _check("conductor temperature (C)", temp_c, 0, 100)
    label = str(awg).strip()
    if label == "0":
        label = "1/0"
    if label not in GAUGES:
        raise ValueError("use AWG 40 through 1, 0, or 1/0 through 4/0")
    diameter = 0.127 * 92 ** ((36 - GAUGES[label]) / 39)
    area = math.pi * diameter ** 2 / 4
    rho = (1 + 0.00393 * (temp_c - 20)) / 58
    resistance = rho * loop_m / area
    drop = amps * resistance
    load = volts - drop if drop < volts else None
    return Result(label, resistance, drop, 100 * drop / volts, load, amps * drop)


def smallest(amps, loop_m, *, volts=12, temp_c=20, target=3, all_sizes=False):
    """First listed cross-section meeting the drop target alone, or None."""
    if not 0 < target < 100:
        raise ValueError("target must be greater than 0 and below 100 percent")
    for label in GAUGES if all_sizes else COMMON:
        result = evaluate(label, amps, loop_m, volts=volts, temp_c=temp_c)
        if result.drop_v <= volts * target / 100:
            return result
    return None


def examples(stream):
    """Generate reference cases, not device specifications or current limits."""
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(["supply_v", "nominal_w", "amps", "one_way_ft", "copper_c",
                  "target_pct", "smallest_awg_drop_only", "drop_v", "drop_pct",
                  "load_v", "loop_loss_w", "ampacity_checked"])
    for watts in (6, 12, 24, 36, 60, 120, 180, 240, 360, 600):
        amps = watts / 12
        for feet in (5, 10, 15, 25):
            r = smallest(amps, 2 * feet * 0.3048)
            out.writerow([12, watts, f"{amps:g}", feet, 20, 3, r.awg,
                          *(f"{x:.6f}" for x in r[2:]), "no"])


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=SCOPE)
    load = parser.add_mutually_exclusive_group(required=True)
    load.add_argument("--amps", type=float, help="fixed DC current")
    load.add_argument("--watts", type=float, help="nominal watts at supply voltage")
    parser.add_argument("--length", type=float, required=True, help="one way by default")
    parser.add_argument("--unit", choices=("ft", "m"), default="ft")
    parser.add_argument("--loop", action="store_true", help="length already includes return")
    parser.add_argument("--volts", type=float, default=12)
    parser.add_argument("--temp-c", type=float, default=20, help="conductor temperature")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--awg", help="evaluate one gauge instead of searching")
    mode.add_argument("--all-sizes", action="store_true", help="include odd AWG sizes above 1")
    parser.add_argument("--target", type=float, help="drop limit in percent for search (default 3)")
    args = parser.parse_args()
    if args.awg is not None and args.target is not None:
        parser.error("--target applies only to the gauge search")
    try:
        _check("supply (V)", args.volts, 1, 60)
        amps = args.amps if args.amps is not None else args.watts / args.volts
        loop_m = args.length * (0.3048 if args.unit == "ft" else 1) * (1 if args.loop else 2)
        kwargs = dict(volts=args.volts, temp_c=args.temp_c)
        if args.awg is not None:
            row = evaluate(args.awg, amps, loop_m, **kwargs)
            heading = "Selected"
        else:
            target = 3 if args.target is None else args.target
            row = smallest(amps, loop_m, target=target, all_sizes=args.all_sizes, **kwargs)
            heading = f"Smallest listed area at or below {target:g}% drop"
    except ValueError as exc:
        parser.error(str(exc))
    print(SCOPE)
    print(f"{args.volts:g} V DC, {amps:g} A, {loop_m:g} m copper loop at {args.temp_c:g} C")
    if row is None:
        print("No listed size meets the target, including 4/0 AWG.")
        return 1
    print(f"{heading}: {row.awg} AWG")
    print(f"Loop resistance: {row.loop_ohms:.6g} ohm")
    print(f"Drop: {row.drop_v:.6g} V ({row.drop_pct:.6g}%)")
    if row.load_v is None:
        print("Drop reaches or exceeds the supply. The assumed current is infeasible.")
        return 1
    print(f"Load voltage: {row.load_v:.6g} V")
    print(f"Loop loss: {row.loss_w:.6g} W")
    return 0


if __name__ == "__main__":
    sys.exit(main())
