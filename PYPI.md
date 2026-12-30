# 12V DC voltage drop calculator

Estimate the voltage at a DC load, the voltage lost in a copper cable pair and the power dissipated in the loop. Compare individual AWG sizes or find the smallest listed cross-section that meets a voltage drop target.

Use the [12V wire size calculator](https://awgtools.com/12v-wire-size-calculator/) for an interactive comparison. For AWG dimensions and metric conversions, visit [awgtools.com](https://awgtools.com/).

**This calculator checks voltage drop only.** It does not determine ampacity, fuse size, insulation limits or installation safety.

## Install

Python 3.9 or later is required. The package has no runtime dependencies.

```sh
python -m pip install awgtools-12v
awgtools-12v --help
```

## Compare wire sizes for a 12 V fan hub

Suppose a remote hub draws 1.2 A from a supply 4 m away. The matching copper return makes the loop 8 m long. The CLI accepts the **one-way distance** by default. Use `--loop` if your length already includes the return.

```sh
awgtools-12v --amps 1.2 --length 4 --unit m --awg 20 --temp-c 20
awgtools-12v --amps 1.2 --length 4 --unit m --awg 20 --temp-c 60
awgtools-12v --amps 1.2 --length 4 --unit m --awg 18 --temp-c 60
```

| Wire | Copper temperature | Drop | Drop (%) | Hub voltage | Loop loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20 AWG | 20 °C | 0.320 V | 2.66% | 11.680 V | 0.384 W |
| 20 AWG | 60 °C | 0.370 V | 3.08% | 11.630 V | 0.444 W |
| 18 AWG | 60 °C | 0.233 V | 1.94% | 11.767 V | 0.279 W |

A 3% design target allows 0.36 V of drop at 12 V. The 20 AWG pair exceeds that budget at the higher assumed copper temperature. These estimates assume constant current and exclude connectors, source sag, chassis returns and startup surges.

## Python API

The Python functions take the **total loop length in meters**. The following example uses the same 4 m run as above.

```python
from awgtools_12v import evaluate, smallest

wire = evaluate("20", amps=1.2, loop_m=8, volts=12, temp_c=60)
print(f"{wire.drop_v:.3f} V drop, {wire.load_v:.3f} V at the hub")
# 0.370 V drop, 11.630 V at the hub

match = smallest(amps=1.2, loop_m=8, volts=12, temp_c=60, target=3)
print(match.awg if match else "No match")  # 18
```

The default search uses common sizes. Pass `all_sizes=True` or `--all-sizes` to include all 44 gauges. With a fixed gauge, an estimated drop at or above the supply gives `load_v=None`.

## Reference data

The package includes [40 example calculations](https://github.com/wst2zy2wst-pixel/12v-dc-voltage-drop-calculator/blob/main/loads-12v.csv) covering ten loads and four distances. Export them as CSV with the same calculation code.

```python
from awgtools_12v import examples

with open("examples.csv", "w", encoding="utf-8", newline="") as output:
    examples(output)
```

See the [source, equations and tests](https://github.com/wst2zy2wst-pixel/12v-dc-voltage-drop-calculator) for model assumptions and limits. The code and example data are available under the MIT license.
