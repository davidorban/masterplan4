# Findings: energy and hardware model against report version 1

Model: `model/energy.py`. Inputs: `model/assumptions.yaml`. Compared with `latex_source/Final.tex`
at commit 030c59c. Run `python3 model/energy.py` to regenerate the comparison;
`python3 -m pytest tests/test_energy.py -q` to test it. No published figure was changed.

## Headline figures

| Figure | Printed | Model | Status |
|---|---|---|---|
| `gpu_count` | ~714 million | 714.29 million | reproduced |
| `peak_solar_capacity_tw` | ~2.18 TW (2.176 TW in the section IV table) | 2.1765 TW | reproduced |
| `storage_capacity_twh` | ~17 TWh | 14.50 TWh | not reproduced, gap -2.50 TWh (-14.7%) |
| `energy_from_storage_per_sol_twh` | ~14.5 TWh "deliverable energy per sol" | 12.325 TWh | not reproduced, gap -2.175 TWh (-15.0%) |

Also checked: `array_area_km2`, printed ~29,500 km2, model 29,511 km2, reproduced. The area is
derived from peak capacity and effective yield (590 x 0.25 x 0.50 = 73.75 W/m2); it is not an input.

## The storage gap

The report applies the 85% storage efficiency twice.

1. Section IV (line 2323 and the storage table at lines 2358 to 2359): 1 TW over 12.325 dark hours
   is 12.325 TWh delivered from storage per sol; at 85% that needs a capacity of 12.325 / 0.85 =
   14.5 TWh. The model reproduces both numbers.
2. The summary table (line 824) and line 757 call the same 14.5 TWh "deliverable energy per sol"
   and divide by 0.85 again: 14.5 / 0.85 = 17.06, printed as ~17 TWh.

So 14.5 TWh is printed with two meanings (capacity in section IV, deliverable energy in the summary
table), and ~17 TWh follows only from the second. The figure "~17 TWh" also appears at line 1818.
Ruling needed from the author: either the summary table should read ~14.5 TWh capacity for
12.325 TWh deliverable, or the 17 TWh carries a margin that the report does not state.

## Notes on the reproduced figures

- Peak solar capacity depends only on continuous power, the daylight share of a sol and storage
  efficiency: 1 TW + 1 TW x 12.325 h / (0.85 x 12.325 h) = 2.1765 TW. The footnote at line 822
  also cites irradiance, panel efficiency and derating; those affect the array area, not the peak
  capacity.
- "Peak" in the report is the average generation over the 12.325 daylight hours. The model follows
  the report. A true midday peak for a fixed array would be higher.
- 6 of the 8 inputs are the author's assumptions (the 1 TW target, GPU power, panel efficiency,
  derating, storage efficiency, daylight hours); irradiance and sol length cite Appelbaum and
  Flood (1989).
- `model/energy.py` needs PyYAML, which the repository does not declare anywhere.
