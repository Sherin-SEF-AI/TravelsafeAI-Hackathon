"""
TravelSafe AI - Environmental Integrations Package

Environmental and natural disaster data integrations.
"""

from .base import (
    EnvironmentalDataSourceBase,
    EnvironmentalAlert,
    HazardType,
    HazardSeverity,
    AlertStatus
)
from .usgs import USGSEarthquakeIntegration
from .noaa import NOAAWeatherIntegration
from .gdacs import GDACSIntegration
from .air_quality import AirQualityIntegration

__all__ = [
    # Base types
    "EnvironmentalDataSourceBase",
    "EnvironmentalAlert",
    "HazardType",
    "HazardSeverity",
    "AlertStatus",
    # Integrations
    "USGSEarthquakeIntegration",
    "NOAAWeatherIntegration",
    "GDACSIntegration",
    "AirQualityIntegration"
]
