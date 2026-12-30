# 12V DC voltage drop calculator

Estimate how much voltage reaches a DC load and how much power the copper wiring dissipates. Compare gauges in the [12V wire size calculator on awgtools.com](https://awgtools.com/12v-wire-size-calculator/) or run the Python CLI offline with Python 3.9+ and the standard library.

[40 example loads and runs (CSV)](loads-12v.csv) · [Printable AWG chart](https://awgtools.com/actual-size-wire-gauge-chart/)

**Voltage drop is only one sizing constraint.** The smallest area meeting a drop target can still overheat. Independently check ampacity, insulation, installation conditions, connections, overcurrent protection and applicable requirements before choosing a wire. This tool does not specify a safe wire or fuse size.

## A 12 V supply feeding four rack fans

A rack has four [Noctua NF-F12 industrialPPC-3000 PWM fans](https://www.noctua.at/en/products/nf-f12-industrialppc-3000-pwm/specifications) on a shared DC supply. Noctua lists a maximum input current of 0.30 A per fan at a rated 12 V. For this example, assume all four draw that current at once, giving **1.20 A** through the shared feed.

The supply is 4 m from the fan hub. The positive wire and a matching copper return make an **8 m loop**. With an illustrative 3% drop budget, the pair can lose up to **0.36 V**. How much does the copper temperature change the estimate?

```sh
python3 voltage_drop.py --amps 1.2 --length 4 --unit m --awg 20 --temp-c 20
python3 voltage_drop.py --amps 1.2 --length 4 --unit m --awg 20 --temp-c 60
python3 voltage_drop.py --amps 1.2 --length 4 --unit m --awg 18 --temp-c 60
```

| Shared feed | Copper temperature | Loop drop | Drop (%) | Hub voltage | Loop loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 AWG | 20 °C | 0.320 V | 2.66% | 11.680 V | 0.384 W |
| 20 AWG | 60 °C | 0.370 V | 3.08% | 11.630 V | 0.444 W |
| 18 AWG | 60 °C | 0.233 V | 1.94% | 11.767 V | 0.279 W |

At 60 °C, the 20 AWG pair exceeds this budget by about 10 mV. The 18 AWG pair leaves about 127 mV for other losses. These are calculated values at the hub. The two copper temperatures are assumptions. The calculation excludes startup current, connectors, the hub electronics and individual fan leads.

## Try a 15 ft run

From this directory, run the following commands. They describe the same load and path.

```sh
python3 voltage_drop.py --amps 10 --length 15
python3 voltage_drop.py --watts 120 --length 30 --loop
python3 voltage_drop.py --amps 10 --length 4.572 --unit m
```

The default 12 V supply and 3% target allow a 0.36 V drop. At 20 °C, the first qualifying size in the default list is 10 AWG. The estimated drop is 0.299659 V (2.497%), leaving 11.7003 V at the load. The pair dissipates about 3 W.

To evaluate a specific gauge or change the temperature and limit, run

```sh
python3 voltage_drop.py --amps 10 --length 15 --awg 12
python3 voltage_drop.py --amps 10 --length 15 --temp-c 60 --target 2 --all-sizes
```

The first command gives 0.476476 V of drop for 12 AWG. A fixed-gauge check reports the estimate without applying a pass/fail target.

## Input conventions

| Option | Meaning |
| --- | --- |
| `--amps` or `--watts` | Supply exactly one. Watts are divided by the source voltage once to estimate current. The model then holds current constant. |
| `--length` | One-way distance by default. Use `--loop` for the total length of both conductors. |
| `--unit` | Feet (`ft`, default) or meters (`m`). The total loop must be between 0.001 and 200,000 m. |
| `--volts` | Supply voltage from 1 to 60 V DC, default 12. |
| `--temp-c` | Assumed copper temperature from 0 to 100 °C, default 20. This is not an ambient temperature or an allowable rating. |
| `--target` | Maximum percentage drop in search mode, strictly between 0 and 100. The default 3% is an example design goal. |
| `--awg` | Evaluate one size from 40 through 4/0. Use 0 or 1/0 for the same gauge. |
| `--all-sizes` | Search all 44 sizes. The default list uses even gauges from 40 to 2 plus 1 and 1/0 through 4/0. |

A search compares unrounded voltage drops in order of increasing cross-sectional area. Exit code 0 indicates a result, 1 indicates no match or an infeasible fixed current, and 2 indicates invalid input.

## Example loads at 12 V

These are arithmetic examples at 15 ft one way with a matching return conductor, 20 °C copper and a 3% target. The load values are illustrative. Check the actual current of your equipment.

| Nominal watts | Amps | Smallest listed AWG by drop alone | Drop (V) | Loop loss (W) |
| ---: | ---: | ---: | ---: | ---: |
| 6 | 0.5 | 22 | 0.2421 | 0.121 |
| 12 | 1 | 20 | 0.3046 | 0.305 |
| 24 | 2 | 16 | 0.2409 | 0.482 |
| 36 | 3 | 14 | 0.2273 | 0.682 |
| 60 | 5 | 12 | 0.2382 | 1.191 |
| 120 | 10 | 10 | 0.2997 | 2.997 |
| 180 | 15 | 8 | 0.2827 | 4.240 |
| 240 | 20 | 6 | 0.2370 | 4.741 |
| 360 | 30 | 6 | 0.3556 | 10.667 |
| 600 | 50 | 2 | 0.2344 | 11.720 |

The [complete CSV](loads-12v.csv) includes 5, 10, 15 and 25 ft one-way distances. The `ampacity_checked` column is always `no`.

## Python API

The API takes **total loop meters**. The command line doubles a one-way distance for you.

```python
from voltage_drop import evaluate, smallest

wire = evaluate("12", 10, 9.144)
print(round(wire.drop_v, 3))  # 0.476
match = smallest(10, 9.144, target=3)
print(match.awg if match else "No match")  # 10
```

## Model and limitations

For gauge index `g` (0 for 1/0 through −3 for 4/0), nominal diameter is `0.127 × 92^((36 − g)/39)` mm and area is `π × diameter² / 4` mm². With total length `L` in meters and copper temperature `T` in °C, the estimates use

- Copper resistivity in Ω·mm²/m, `ρ = (1 + 0.00393 × (T − 20)) / 58`
- Loop resistance in ohms, `R = ρ × L / area`
- Voltage drop in volts, `I × R`
- Loop loss in watts, `I² × R`

The model assumes uniform copper, a dedicated return of the same gauge, and a fixed current. It excludes chassis returns, connector losses, source sag, startup surges and changes in current from regulated loads. A calculated drop at or above the supply means the assumed operating point is infeasible.

See [NBS Handbook 100, Copper Wire Tables](https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nbshandbook100.pdf) for copper properties and gauge geometry, and [Victron Wiring Unlimited, Chapter 2](https://www.victronenergy.com/media/pg/The_Wiring_Unlimited_book/en/theory.html) for the circuit model.

## Verify and regenerate

```sh
python3 -m unittest -v
python3 -c "import sys, voltage_drop as dc; dc.examples(sys.stdout)" > generated.csv
```

The tests check all 44 gauges, input validation, units, temperature scaling, search boundaries, CLI behavior and CSV reproducibility.

## License

The [MIT license](LICENSE) covers the code and generated data in this repository. It does not cover the linked website implementation or branding.

See also: [AWG Wire Gauge Chart & Converter](https://github.com/wst2zy2wst-pixel/awg-wire-gauge) to look up the nominal diameter and cross-sectional area of each gauge.
