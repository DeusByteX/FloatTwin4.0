"""
Unit Tests for FloatTwin 4.0 Solar Simulation Engine (Version 0.2).
Validates PV mathematical model, thermal mechanics, inverter clipping,
energy integration, and deterministic reproducibility.
"""
import pytest
from pathlib import Path
from config.loader import load_simulation_config
from simulation.solar_model import SolarPVModel
from simulation.inverter import InverterModel
from simulation.environment import EnvironmentalModel
from simulation.simulator import FloatTwinSimulator
from simulation.scenarios import ScenarioType


@pytest.fixture
def config():
    return load_simulation_config()


@pytest.fixture
def pv_model(config):
    return SolarPVModel(config.photovoltaic, config.thermal_model)


@pytest.fixture
def inv_model(config):
    return InverterModel(config.inverter)


def test_zero_irradiance_produces_zero_power(pv_model, inv_model):
    """Zero solar irradiance must produce zero DC and AC power."""
    pv_out = pv_model.calculate_dc_output(g_irradiance=0.0, t_ambient=25.0)
    assert pv_out.dc_power_kw == 0.0
    assert pv_out.dc_current_a == 0.0
    assert pv_out.is_operational is False

    inv_out = inv_model.convert_dc_to_ac(pv_out.dc_power_kw)
    assert inv_out.ac_output_power_kw == 0.0
    assert inv_out.is_operating is False


def test_higher_irradiance_increases_dc_power(pv_model):
    """Under identical temperatures, higher irradiance must yield higher power."""
    out_low = pv_model.calculate_dc_output(g_irradiance=400.0, t_ambient=25.0)
    out_high = pv_model.calculate_dc_output(g_irradiance=800.0, t_ambient=25.0)
    assert out_high.dc_power_kw > out_low.dc_power_kw
    assert out_high.dc_power_kw > 60.0  # Approx 80 kW theoretical derated


def test_temperature_coefficient_behavior(pv_model):
    """Negative temperature coefficient must reduce power as cell temperature increases."""
    # Constant irradiance of 1000 W/m²
    out_cool = pv_model.calculate_dc_output(g_irradiance=1000.0, t_ambient=15.0)
    out_hot = pv_model.calculate_dc_output(g_irradiance=1000.0, t_ambient=45.0)

    assert out_hot.cell_temperature_c > out_cool.cell_temperature_c
    assert out_cool.dc_power_kw > out_hot.dc_power_kw


def test_floating_cooling_advantage(pv_model):
    """Floating PV should have lower cell temperature and higher DC power than reference ground-mount."""
    g = 900.0
    t_amb = 30.0

    out_floating = pv_model.calculate_dc_output(
        g_irradiance=g, t_ambient=t_amb, override_cooling_mode="floating", override_delta_t=5.0
    )
    out_ground = pv_model.calculate_dc_output(
        g_irradiance=g, t_ambient=t_amb, override_cooling_mode="ground_reference", override_delta_t=0.0
    )

    # Floating cell temp must be lower by ~5°C
    assert out_floating.cell_temperature_c < out_ground.cell_temperature_c
    assert out_floating.cooling_offset_c >= 5.0
    # Consequently, floating DC power must be greater
    assert out_floating.dc_power_kw > out_ground.dc_power_kw


def test_inverter_clipping_at_rated_capacity(inv_model):
    """Inverter output AC must not exceed rated capacity (100 kW) even under oversizing."""
    # Inject 120 kW DC into a 100 kW inverter
    out = inv_model.convert_dc_to_ac(dc_power_kw=120.0)
    assert out.ac_output_power_kw == 100.0
    assert out.is_clipping is True
    assert out.clipped_power_kw > 0.0


def test_energy_numerical_integration_units(config):
    """Energy calculation must integrate power over time into correct kWh units."""
    sim = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY)
    # Run 1 hour of simulation (3600 seconds with dt = 5)
    points = sim.run_simulation(duration_hours=1.0)
    assert len(points) == 720
    assert sim.cumulative_energy_kwh >= 0.0
    # Last point should record the cumulative kWh
    assert points[-1].cumulative_energy_kwh == round(sim.cumulative_energy_kwh, 4)


def test_deterministic_reproducibility(config):
    """Identical random seeds must yield exact identical simulation output."""
    sim1 = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY)
    sim2 = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY)

    pts1 = sim1.run_simulation(duration_hours=0.5)
    pts2 = sim2.run_simulation(duration_hours=0.5)

    assert len(pts1) == len(pts2)
    for p1, p2 in zip(pts1, pts2):
        assert p1.solar_irradiance_w_m2 == p2.solar_irradiance_w_m2
        assert p1.dc_power_kw == p2.dc_power_kw
        assert p1.ac_output_power_kw == p2.ac_output_power_kw


def test_csv_export(tmp_path, config):
    """CSV export must successfully write structured telemetry dataset."""
    sim = FloatTwinSimulator(config=config, scenario_type=ScenarioType.EXP01_NORMAL_SUNNY)
    pts = sim.run_simulation(duration_hours=0.1)  # 6 minutes
    export_file = tmp_path / "test_telemetry.csv"
    sim.export_to_csv(pts, export_file)

    assert export_file.exists()
    assert export_file.stat().st_size > 500
