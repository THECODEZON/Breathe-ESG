# Emissions Factors Reference

This document lists the carbon intensity emission factors and coefficients used in the Breathe ESG prototype calculation engines, along with their regulatory publication sources.

---

## 1. Scope 1 - Direct Emissions (Stationary & Mobile Combustion)
Scope 1 emissions result from fuel combustion occurring within owned or controlled assets.

| Fuel Type | Emission Factor | Unit | Source |
| :--- | :--- | :--- | :--- |
| **Diesel** | `2.68` | kg CO₂e per Liter | US EPA Greenhouse Gas Hub (2023) / DEFRA (2023) |
| **Natural Gas** | `2.02` | kg CO₂e per Cubic Meter (M3) | US EPA Greenhouse Gas Hub (2023) |
| **Gasoline** | `2.31` | kg CO₂e per Liter | US EPA Greenhouse Gas Hub (2023) |

---

## 2. Scope 2 - Indirect Grid Emissions (Electricity Consumption)
Scope 2 emissions account for electricity purchased and consumed by the reporting company. Factors vary heavily by geographical grid mix.

| Region Code | Grid Factor | Unit | Source |
| :--- | :--- | :--- | :--- |
| **US-EAST** | `0.380` | kg CO₂e per kWh | US EPA eGRID (2023) |
| **DE** (Germany) | `0.350` | kg CO₂e per kWh | German Federal Environment Agency (2023) |
| **IN** (India) | `0.710` | kg CO₂e per kWh | Central Electricity Authority of India (2023) |
| *Global Fallback* | `0.500` | kg CO₂e per kWh | WRI/WBCSD GHG Protocol default coefficient |

---

## 3. Scope 3 - Corporate Travel & Business Feeds
Scope 3 emissions cover upstream activities, including business flights, ground transportation, and hotel room nights.

### A. Flight Travel (by Cabin Class & Flight Length)
*Source: DEFRA Greenhouse Gas Reporting Conversion Factors (2023) — including radiative forcing.*

*   **Long-Haul Flights (> 3,700 km)**:
    *   Economy: `0.18` kg CO₂e / km
    *   Business: `0.52` kg CO₂e / km
    *   First Class: `0.74` kg CO₂e / km
*   **Short-Haul Flights (< 3,700 km)**:
    *   Economy: `0.24` kg CO₂e / km
    *   Business: `0.36` kg CO₂e / km

### B. Ground Transport
*Source: DEFRA Greenhouse Gas Reporting Conversion Factors (2023).*

*   **Taxi**: `0.21` kg CO₂e / km
*   **Train**: `0.04` kg CO₂e / km

### C. Hotel Accommodations
*Source: Cornell Hotel Sustainability Benchmarking (CHSB) Index / DEFRA (2023).*

*   **United Kingdom (GB)**: `15.2` kg CO₂e per room-night
*   **Germany (DE)**: `13.5` kg CO₂e per room-night
*   **USA (US)**: `18.6` kg CO₂e per room-night
*   *Default Fallback*: `15.0` kg CO₂e per room-night
