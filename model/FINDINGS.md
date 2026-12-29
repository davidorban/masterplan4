# Findings: energy and hardware model against report version 1

Model: `model/energy.py`. Inputs: `model/assumptions.yaml`. Compared with `latex_source/Final.tex`.
Install the one dependency with `python3 -m pip install -r model/requirements.txt`. Run
`python3 model/energy.py` to regenerate the comparison; `python3 -m pytest tests/test_energy.py -q`
to test it.

## Headline figures

| Figure | Printed | Model | Status |
|---|---|---|---|
| `gpu_count` | ~714 million | 714.29 million | reproduced |
| `peak_solar_capacity_tw` | ~2.18 TW (2.176 TW in the section IV table) | 2.1765 TW | reproduced |
| `storage_capacity_twh` | ~14.5 TWh (version 1.0 printed ~17 TWh, see Erratum) | 14.50 TWh | reproduced |
| `energy_from_storage_per_sol_twh` | 12.325 TWh (version 1.0 summary called 14.5 TWh "deliverable", see Erratum) | 12.325 TWh | reproduced |

Also checked: `array_area_km2`, printed ~29,500 km2, model 29,511 km2, reproduced. The area is
derived from peak capacity and effective yield (590 x 0.25 x 0.50 = 73.75 W/m2); it is not an input.

## Erratum, 2026-12-29: storage capacity is ~14.5 TWh, not ~17 TWh

Version 1.0 of the report printed "~17 TWh" of energy storage capacity in the summary table of
section II and in the Phase 2 diagram. The report's own inputs give ~14.5 TWh:

    dark hours per sol            24.65 h - 12.325 h          = 12.325 h
    energy delivered from storage 1 TW x 12.325 h             = 12.325 TWh per sol
    storage capacity              12.325 TWh / 0.85           = 14.50 TWh
    version 1.0 summary table     14.50 TWh / 0.85            = 17.06 TWh, printed as ~17 TWh

The 85% storage efficiency was applied twice. Section IV (line 2323 and the storage table at lines
2358 to 2359) states the chain correctly: 12.325 TWh from storage, ~14.5 TWh required capacity,
~3.7 million Megapack equivalents (14,500 GWh, which implies about 3.9 MWh each). The summary table took that
14.5 TWh, called it "deliverable energy per sol" and divided by 0.85 again.

Corrected in `latex_source/Final.tex`:

| Line | Version 1.0 | Corrected |
|---|---|---|
| 757 | "storing approximately 14.5 TWh of deliverable energy per sol" | "approximately 14.5 TWh of storage capacity to deliver about 12.3 TWh from storage per sol" |
| 824 | "~17 TWh", "Required to store ~14.5 TWh deliverable energy per sol" | "~14.5 TWh", "Required to deliver ~12.3 TWh from storage per sol" |
| 1818 | "~17 TWh" (source of the Phase 2 diagram) | "~14.5 TWh" |

No other figure depends on the 17 TWh: the Megapack count, peak solar capacity and array area were
already computed from the section IV chain. The site pages (`index.html`, `pages/`) never carried a
storage figure.

Regenerated on the same day from the corrected source, so they now carry ~14.5 TWh:

The title page of the rebuilt PDF carries an erratum that names the withdrawn ~17 TWh and the reason; it is
the only place where that figure still stands.

- `static/pdf/masterplan4.pdf`: rebuilt from `latex_source/Final.tex` with latexmk (pdfLaTeX). A word-by-word
  comparison with version 1.0 shows the three corrected passages, the erratum and no other change. It has 58 pages
  (version 1.0 had 59, from a different PDF producer) and keeps the date of version 1.0, May 26, 2025,
  now fixed in the source where `\today` stood.
- `latex_source/images/inline-diagram-5170859218.png` and its copy
  `static/images/diagrams/inline-diagram-5170859218.png`: rendered again with PlantUML 1.2026.10 from the
  diagram source kept in `Final.tex`.

Readings under which ~17 TWh could stand, and why the text does not support them:

- A depth-of-discharge margin on top of round-trip losses (12.325 / 0.85 / 0.85 = 17.06). The
  source note at line 2364 does mention "85% energy storage round-trip efficiency and usable
  capacity", but the table it annotates applies one factor and prints ~14.5 as "Required Storage
  Capacity (for 85% usable)", and the Megapack count follows from 14.5. Adopting 17 would mean
  changing section IV in three places and the Megapack count to about 4.4 million.
- A longer storage duration (17 TWh is 17 hours at 1 TW). The report mentions dust storms but
  states no duration other than the 12.325 dark hours.
- A larger load. Every storage passage uses the 1 TW continuous target.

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
- `model/energy.py` needs PyYAML, declared in `model/requirements.txt`.
