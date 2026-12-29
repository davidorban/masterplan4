"""Tests for the energy and hardware model (model/energy.py)."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "model"))

import energy  # noqa: E402


@pytest.fixture(scope="module")
def assumptions():
    return energy.load_assumptions()


@pytest.fixture(scope="module")
def inputs(assumptions):
    return energy.input_values(assumptions)


@pytest.fixture(scope="module")
def outputs(inputs):
    return energy.compute(inputs)


def test_gpu_count_from_power_budget(outputs):
    assert energy.gpu_count(1.0e12, 1400) == pytest.approx(714.3e6, rel=1e-3)
    assert outputs["gpu_count"] == pytest.approx(714e6, rel=5e-3)


def test_storage_capacity_from_deliverable_energy(assumptions, outputs):
    # From the report's own inputs: 1 TW x 12.325 dark hours = 12.325 TWh delivered per sol,
    # and 12.325 / 0.85 = 14.5 TWh of capacity (section IV of the report).
    assert outputs["energy_from_storage_per_sol_twh"] == pytest.approx(12.325)
    assert outputs["storage_capacity_twh"] == pytest.approx(14.5, abs=0.01)
    # Version 1.0 printed ~17 TWh in the summary table: 14.5 / 0.85, the efficiency applied
    # a second time. Corrected to ~14.5 TWh on 2026-12-29, so both figures now reproduce.
    assert energy.storage_capacity_twh(14.5, 0.85) == pytest.approx(17.06, abs=0.01)
    findings = {f.key: f for f in energy.compare(outputs, assumptions)}
    assert findings["storage_capacity_twh"].printed == 14.5
    assert findings["storage_capacity_twh"].reproduced
    assert findings["energy_from_storage_per_sol_twh"].printed == 12.325
    assert findings["energy_from_storage_per_sol_twh"].reproduced


def test_report_source_prints_one_storage_capacity():
    tex = (ROOT / "latex_source" / "Final.tex").read_text(encoding="utf-8")
    # The erratum on the title page names the withdrawn figure once; nowhere else may it stand.
    with_figure = [line for line in tex.splitlines() if "17 TWh" in line]
    assert len(with_figure) == 1 and with_figure[0].startswith("\\textbf{Erratum, 29 December 2026.}")
    assert "14.5 TWh of deliverable" not in tex
    assert "14.5 TWh deliverable" not in tex
    summary_row = next(
        line for line in tex.splitlines() if line.startswith("Energy Storage Capacity &")
    )
    assert "$\\sim$14.5 TWh" in summary_row
    assert "12.3 TWh" in summary_row


def test_pyyaml_is_declared_and_caches_are_ignored():
    requirements = (ROOT / "model" / "requirements.txt").read_text(encoding="utf-8")
    assert any(line.strip().lower().startswith("pyyaml") for line in requirements.splitlines())
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "__pycache__/" in ignored


def test_peak_solar_capacity_matches_report(assumptions, outputs):
    assert outputs["peak_solar_capacity_tw"] == pytest.approx(2.18, rel=5e-3)
    finding = {f.key: f for f in energy.compare(outputs, assumptions)}["peak_solar_capacity_tw"]
    assert finding.reproduced


def test_array_area_follows_from_peak_capacity(assumptions, inputs, outputs):
    assert not any("area" in name for name in assumptions["inputs"])
    effective_yield = (
        inputs["solar_irradiance_w_per_m2"]
        * inputs["panel_efficiency"]
        * inputs["system_derating"]
    )
    assert effective_yield == pytest.approx(73.75)
    expected_km2 = outputs["peak_solar_capacity_tw"] * 1e12 / effective_yield / 1e6
    assert outputs["array_area_km2"] == pytest.approx(expected_km2)
    assert outputs["array_area_km2"] == pytest.approx(29_500, rel=5e-3)

    better_panels = energy.compute({**inputs, "panel_efficiency": inputs["panel_efficiency"] * 2})
    assert better_panels["array_area_km2"] == pytest.approx(outputs["array_area_km2"] / 2)
    assert better_panels["peak_solar_capacity_tw"] == pytest.approx(
        outputs["peak_solar_capacity_tw"]
    )


def test_every_assumption_has_source_and_unit(assumptions):
    assert assumptions["inputs"]
    for name, entry in assumptions["inputs"].items():
        assert isinstance(entry["value"], (int, float)), name
        for field in ("unit", "source", "location", "as_of"):
            assert str(entry.get(field, "")).strip(), f"{name} is missing {field}"
        assert "Final.tex" in entry["location"], name


def test_changing_an_input_changes_dependent_outputs(inputs, outputs):
    halved = energy.compute({**inputs, "gpu_power_w": inputs["gpu_power_w"] / 2})
    assert halved["gpu_count"] == pytest.approx(outputs["gpu_count"] * 2)
    assert halved["peak_solar_capacity_tw"] == outputs["peak_solar_capacity_tw"]
    assert halved["storage_capacity_twh"] == outputs["storage_capacity_twh"]

    worse_storage = energy.compute({**inputs, "storage_round_trip_efficiency": 0.70})
    assert worse_storage["peak_solar_capacity_tw"] > outputs["peak_solar_capacity_tw"]
    assert worse_storage["storage_capacity_twh"] > outputs["storage_capacity_twh"]
    assert worse_storage["gpu_count"] == outputs["gpu_count"]


def test_compute_rejects_missing_or_invalid_inputs(inputs):
    with pytest.raises(ValueError, match="gpu_power_w"):
        energy.compute({k: v for k, v in inputs.items() if k != "gpu_power_w"})
    with pytest.raises(ValueError, match="storage_round_trip_efficiency"):
        energy.compute({**inputs, "storage_round_trip_efficiency": 0})


def test_findings_file_states_each_headline_figure(assumptions, outputs):
    text = (ROOT / "model" / "FINDINGS.md").read_text(encoding="utf-8")
    findings = energy.compare(outputs, assumptions)
    headline = [f for f in findings if f.headline]
    assert len(headline) == 4
    for finding in headline:
        row = next(line for line in text.splitlines() if f"`{finding.key}`" in line)
        assert "reproduced" in row
        assert ("not reproduced" in row) == (not finding.reproduced)
    assert all(f.reproduced for f in findings)
    assert "Erratum" in text and "2026-12-29" in text
