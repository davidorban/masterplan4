"""Energy and hardware model for Master Plan 4.

Computes peak solar capacity, array area, storage capacity, energy delivered from
storage per sol and GPU count from the inputs in assumptions.yaml, and compares each
with the figure printed in latex_source/Final.tex.

Requires PyYAML.

Usage:
    python3 model/energy.py
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ASSUMPTIONS_PATH = Path(__file__).resolve().parent / "assumptions.yaml"

REQUIRED_INPUTS = (
    "continuous_power_w",
    "gpu_power_w",
    "solar_irradiance_w_per_m2",
    "panel_efficiency",
    "system_derating",
    "storage_round_trip_efficiency",
    "sol_hours",
    "daylight_hours_per_sol",
)

WH_PER_TWH = 1e12
W_PER_TW = 1e12
M2_PER_KM2 = 1e6


@dataclass(frozen=True)
class Finding:
    key: str
    unit: str
    printed: float
    modelled: float
    gap: float  # modelled minus printed
    reproduced: bool
    headline: bool
    location: str


def load_assumptions(path=ASSUMPTIONS_PATH):
    with open(path, "r", encoding="utf-8") as handle:
        assumptions = yaml.safe_load(handle)
    for section in ("inputs", "printed_figures"):
        if not isinstance(assumptions.get(section), dict):
            raise ValueError(f"{path}: missing section '{section}'")
    return assumptions


def input_values(assumptions):
    return {name: entry["value"] for name, entry in assumptions["inputs"].items()}


def gpu_count(power_w, gpu_power_w):
    return power_w / gpu_power_w


def energy_from_storage_per_sol_twh(power_w, sol_hours, daylight_hours):
    """Energy the load draws from storage during the dark part of one sol."""
    return power_w * (sol_hours - daylight_hours) / WH_PER_TWH


def storage_capacity_twh(deliverable_twh, round_trip_efficiency):
    """Capacity needed so that deliverable_twh comes out after storage losses."""
    return deliverable_twh / round_trip_efficiency


def peak_solar_capacity_w(power_w, sol_hours, daylight_hours, round_trip_efficiency):
    """Daylight generation that carries the load and charges storage for the dark hours."""
    dark_hours = sol_hours - daylight_hours
    charging_w = power_w * dark_hours / (round_trip_efficiency * daylight_hours)
    return power_w + charging_w


def effective_yield_w_per_m2(irradiance_w_per_m2, panel_efficiency, system_derating):
    return irradiance_w_per_m2 * panel_efficiency * system_derating


def array_area_km2(peak_w, yield_w_per_m2):
    return peak_w / yield_w_per_m2 / M2_PER_KM2


def _validated(inputs):
    missing = [name for name in REQUIRED_INPUTS if name not in inputs]
    if missing:
        raise ValueError(f"missing inputs: {', '.join(missing)}")
    not_positive = [name for name in REQUIRED_INPUTS if not inputs[name] > 0]
    if not_positive:
        raise ValueError(f"inputs must be positive: {', '.join(not_positive)}")
    if inputs["daylight_hours_per_sol"] >= inputs["sol_hours"]:
        raise ValueError("daylight_hours_per_sol must be less than sol_hours")
    return inputs


def compute(inputs):
    """Return every model output for a flat mapping of input name to value."""
    i = _validated(inputs)
    from_storage = energy_from_storage_per_sol_twh(
        i["continuous_power_w"], i["sol_hours"], i["daylight_hours_per_sol"]
    )
    peak_w = peak_solar_capacity_w(
        i["continuous_power_w"],
        i["sol_hours"],
        i["daylight_hours_per_sol"],
        i["storage_round_trip_efficiency"],
    )
    yield_w_per_m2 = effective_yield_w_per_m2(
        i["solar_irradiance_w_per_m2"], i["panel_efficiency"], i["system_derating"]
    )
    return {
        "gpu_count": gpu_count(i["continuous_power_w"], i["gpu_power_w"]),
        "energy_from_storage_per_sol_twh": from_storage,
        "storage_capacity_twh": storage_capacity_twh(
            from_storage, i["storage_round_trip_efficiency"]
        ),
        "peak_solar_capacity_tw": peak_w / W_PER_TW,
        "effective_yield_w_per_m2": yield_w_per_m2,
        "array_area_km2": array_area_km2(peak_w, yield_w_per_m2),
    }


def compare(outputs, assumptions):
    """Compare model outputs with the figures printed in the report."""
    findings = []
    for key, printed in assumptions["printed_figures"].items():
        modelled = outputs[key]
        gap = modelled - printed["value"]
        findings.append(
            Finding(
                key=key,
                unit=printed["unit"],
                printed=printed["value"],
                modelled=modelled,
                gap=gap,
                reproduced=abs(gap) <= printed["tolerance"] * abs(printed["value"]),
                headline=bool(printed.get("headline")),
                location=printed["location"],
            )
        )
    return findings


def main():
    assumptions = load_assumptions()
    outputs = compute(input_values(assumptions))
    for f in compare(outputs, assumptions):
        status = "reproduced" if f.reproduced else f"not reproduced, gap {f.gap:+.4g} {f.unit}"
        print(f"{f.key}: model {f.modelled:.5g} {f.unit}, printed {f.printed:.5g} | {status}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
