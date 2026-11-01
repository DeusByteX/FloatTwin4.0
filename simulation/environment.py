"""
FloatTwin 4.0 - Environmental Simulation Module.
Generates synthetic diurnal environmental profiles for solar irradiance,
ambient temperature, water temperature, relative humidity, and wind speed.
"""
from dataclasses import dataclass
import math
import numpy as np
from config.loader import EnvironmentalConfig


@dataclass
class EnvironmentalState:
    timestamp_offset_s: float
    solar_irradiance_w_m2: float
    ambient_temperature_c: float
    water_temperature_c: float
    relative_humidity_pct: float
    wind_speed_m_s: float
    is_daylight: bool


class EnvironmentalModel:
    """Simulates realistic microclimatic conditions on and around a freshwater reservoir."""

    def __init__(self, config: EnvironmentalConfig, random_seed: int = 42):
        self.config = config
        self.rng = np.random.default_rng(random_seed)

    def calculate_conditions(
        self,
        time_seconds: float,
        cloud_factor: float = 0.0,
        temp_anomaly_c: float = 0.0,
        water_temp_anomaly_c: float = 0.0,
    ) -> EnvironmentalState:
        """
        Computes environmental parameters at a given simulation timestamp offset.
        
        :param time_seconds: Elapsed simulation time in seconds from 00:00:00 (midnight).
        :param cloud_factor: 0.0 (clear sky) to 1.0 (heavy cloud cover shading).
        :param temp_anomaly_c: Induced ambient temperature offset (°C).
        :param water_temp_anomaly_c: Induced water temperature offset (°C).
        """
        # Time of day in hours [0.0, 24.0)
        hour = (time_seconds / 3600.0) % 24.0

        # Solar Irradiance Model
        # Sunrise at ~06:00, Solar Noon at 12:00, Sunset at ~18:00
        if 6.0 <= hour <= 18.0:
            # Solar elevation angle representation via half-sine
            solar_phase = (hour - 6.0) / 12.0 * math.pi
            base_irradiance = self.config.peak_irradiance_w_m2 * math.sin(solar_phase)
            
            # Apply cloud attenuation: irradiance diminishes with cloud_factor
            attenuated = base_irradiance * (1.0 - 0.85 * min(max(cloud_factor, 0.0), 1.0))
            
            # Gaussian micro-turbulent noise
            noise = self.rng.normal(0, self.config.irradiance_noise_std)
            irradiance = max(0.0, attenuated + noise)
            is_daylight = irradiance > 5.0
        else:
            irradiance = 0.0
            is_daylight = False

        # Ambient Temperature Model
        # Diurnal peak occurs ~2.5 hours after solar noon (around 14:30)
        temp_phase = (hour - 14.5) / 24.0 * 2.0 * math.pi
        temp_range = self.config.ambient_temp_max_c - self.config.ambient_temp_min_c
        t_ambient = (
            self.config.ambient_temp_min_c
            + (temp_range / 2.0) * (1.0 + math.cos(temp_phase))
            + temp_anomaly_c
            + self.rng.normal(0, 0.2)
        )

        # Water Temperature Model
        # Higher thermal mass: smaller amplitude, phase lagged by ~4 hours
        water_phase = (hour - 16.0) / 24.0 * 2.0 * math.pi
        water_range = self.config.water_temp_max_c - self.config.water_temp_min_c
        t_water = (
            self.config.water_temp_min_c
            + (water_range / 2.0) * (1.0 + math.cos(water_phase))
            + water_temp_anomaly_c
            + self.rng.normal(0, 0.1)
        )

        # Relative Humidity (inversely correlated with ambient temperature)
        hum_phase = (hour - 2.5) / 24.0 * 2.0 * math.pi
        hum_range = self.config.humidity_max_pct - self.config.humidity_min_pct
        humidity = (
            self.config.humidity_min_pct
            + (hum_range / 2.0) * (1.0 + math.cos(hum_phase))
            + self.rng.normal(0, 1.0)
        )
        humidity = min(100.0, max(15.0, humidity))

        # Wind Speed (Rayleigh-like or clipped Gaussian around mean)
        wind = max(0.1, self.rng.normal(self.config.wind_speed_mean_m_s, self.config.wind_speed_std_m_s))

        return EnvironmentalState(
            timestamp_offset_s=time_seconds,
            solar_irradiance_w_m2=round(irradiance, 2),
            ambient_temperature_c=round(t_ambient, 2),
            water_temperature_c=round(t_water, 2),
            relative_humidity_pct=round(humidity, 2),
            wind_speed_m_s=round(wind, 2),
            is_daylight=is_daylight,
        )
