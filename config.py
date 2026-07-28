"""
config.py

Central configuration for the Hamburg green-hydrogen bunkering-hub model.

The techno-economic model compares two fully independent alternatives:

PATH A — CGH2
    Dedicated PEM electrolysis, gas cleaning, compression, 350-bar storage,
    pre-cooling and bunkering.

PATH B — LH2
    Dedicated PEM electrolysis, off-site liquefaction, cryogenic delivery,
    LH2 storage, pump transfer and bunkering.

No CAPEX or OPEX is shared between the pathways. Each pathway owns its own
100 kW electrolyser, gas-cleaning unit, transformer/grid connection and
dispenser. The model uses the full levelized cost of bunkering boundary:

    LCOB = (annualised CAPEX + all annual OPEX) / annual H2 throughput

Electrolyser electricity is included in both pathways. The capital recovery
factor is calculated directly from the discount rate and project lifetime.

Author:
Chanuka Liyanage
"""

from pathlib import Path


# ============================================================
# 1. PROJECT PATHS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "outputs"
FIGURE_DIR = OUTPUT_DIR / "figures"
TABLE_DIR = OUTPUT_DIR / "tables"

TIMETABLE_FILE = DATA_DIR / "timetable.csv"
COST_RESULTS_JSON_FILE = OUTPUT_DIR / "cost_results.json"
COST_RESULTS_CSV_FILE = OUTPUT_DIR / "cost_results.csv"
COST_BREAKDOWN_FILE = TABLE_DIR / "cost_breakdown.csv"
COST_RESULTS_FILE = COST_RESULTS_CSV_FILE


# ============================================================
# 2. PROJECT IDENTITY AND MODEL BOUNDARY
# ============================================================

PROJECT_NAME = (
    "Simulation-Based Techno-Economic Analysis of a Green Hydrogen "
    "Bunkering Hub for Short-Sea and Inland Ferries"
)
CASE_STUDY_CITY = "Hamburg"
CASE_STUDY_ROUTE = "HADAG Line 62"
CASE_STUDY_ROUTE_DESCRIPTION = (
    "Landungsbruecken - Finkenwerder harbour ferry route"
)
REPRESENTATIVE_FLEET_SIZE = 3  # Source: final thesis case definition.
BENCHMARK_VESSEL = "FCS Alsterwasser"  # Source: Alsterwasser project data.
FLEET_SCENARIO_DESCRIPTION = (
    "Modeled future hydrogen fuel-cell operation of three Type 2030 ferries"
)

SYSTEM_BOUNDARY = [
    "ferry hydrogen demand",
    "hydrogen production",
    "hydrogen conditioning",
    "port-side storage",
    "bunkering interface",
]

PATHWAY_A_NAME = "CGH2"
PATHWAY_B_NAME = "LH2"
CGH2_SUPPLY_MODE = "on_site_electrolysis_and_compression"
LH2_SUPPLY_MODE = "dedicated_electrolysis_off_site_liquefaction_and_delivery"
STORAGE_TECHNOLOGIES = [PATHWAY_A_NAME, PATHWAY_B_NAME]


# ============================================================
# 3. GENERAL TECHNICAL CONSTANTS
# ============================================================

DAYS_PER_YEAR = 365
HOURS_PER_DAY = 24.0
H2_LHV_KWH_PER_KG = 33.3  # Source: standard H2 lower heating value.
LH2_DENSITY_KG_PER_M3 = 70.8  # Source: LH2 physical-property data.
LH2_STORAGE_TEMPERATURE_C = -253.0  # Source: LH2 boiling temperature.
CURRENCY = "EUR"
COST_BASE_YEAR = 2026


# ============================================================
# 4. FCS ALSTERWASSER BENCHMARK
# ============================================================

ALSTERWASSER_ONBOARD_H2_STORAGE_KG = 50.0
ALSTERWASSER_ONBOARD_STORAGE_PRESSURE_BAR = 350.0
ALSTERWASSER_REFUEL_INTERVAL_MIN_DAYS = 2.0
ALSTERWASSER_REFUEL_INTERVAL_MAX_DAYS = 3.0
ALSTERWASSER_ELECTRIC_MOTOR_KW = 100.0
ALSTERWASSER_NUMBER_OF_FUEL_CELL_SYSTEMS = 2
ALSTERWASSER_SINGLE_FUEL_CELL_PEAK_POWER_KW = 48.0
ALSTERWASSER_ANNUAL_H2_CONSUMPTION_KG = 1_400.0

# Scenario assumption documented in the demand methodology.
ASSUMED_ALSTERWASSER_OPERATING_HOURS_PER_DAY = 4.0

ALSTERWASSER_H2_INTENSITY_KG_PER_HOUR = (
    ALSTERWASSER_ANNUAL_H2_CONSUMPTION_KG
    / DAYS_PER_YEAR
    / ASSUMED_ALSTERWASSER_OPERATING_HOURS_PER_DAY
)


# ============================================================
# 5. HADAG LINE 62 OPERATION AND H2 DEMAND
# ============================================================

LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_MIN = 28.0  # Source: HVV timetable.
LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_HOURS = (
    LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_MIN / 60.0
)
H2_PER_ONE_WAY_TRIP_KG = (
    ALSTERWASSER_H2_INTENSITY_KG_PER_HOUR
    * LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_HOURS
)

WEEKEND_SEASONAL_SERVICE_START_HOUR = 11
WEEKEND_SEASONAL_SERVICE_END_HOUR = 18
WEEKEND_SEASONAL_HEADWAY_MIN = 10
WEEKEND_SEASONAL_UTILISATION_FACTOR = 0.50

DAILY_H2_DEMAND_WEEKDAY_KG = 8.95
DAILY_H2_DEMAND_SATURDAY_SEASONAL_KG = 28.64
DAILY_H2_DEMAND_SUNDAY_SEASONAL_KG = 27.74
COMPUTED_PEAK_DAILY_H2_DEMAND_KG = 28.64
DESIGN_DAILY_H2_DEMAND_KG = 30.0
PEAK_DAILY_H2_DEMAND_KG = DESIGN_DAILY_H2_DEMAND_KG

# Source: final cost basis, 30 kg/day at full design utilisation.
ANNUAL_H2_KG = DESIGN_DAILY_H2_DEMAND_KG * DAYS_PER_YEAR
ANNUAL_H2_THROUGHPUT_KG = ANNUAL_H2_KG
ANNUAL_DESIGN_H2_THROUGHPUT_KG = ANNUAL_H2_KG
EXPECTED_ANNUAL_H2_THROUGHPUT_KG = 10_950.0


# ============================================================
# 6. ELECTROLYSER TECHNICAL BASIS
# ============================================================

ELECTROLYSER_TECHNOLOGY = "PEM"
ELECTROLYSER_SPECIFIC_ENERGY = 52.5  # kWh/kg; final technical basis.
ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG = ELECTROLYSER_SPECIFIC_ENERGY
ELECTROLYSER_OPERATING_HOURS_PER_DAY = 20.0
ELECTROLYSER_DESIGN_MARGIN_FRACTION = 0.20
ELECTROLYSER_MIN_LOAD_FRACTION = 0.25
ELECTROLYSER_ROUNDING_STEP_KW = 10.0

EXPECTED_BASE_ELECTROLYSER_POWER_KW = (
    DESIGN_DAILY_H2_DEMAND_KG
    * ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
    / ELECTROLYSER_OPERATING_HOURS_PER_DAY
)
EXPECTED_POWER_WITH_MARGIN_KW = (
    EXPECTED_BASE_ELECTROLYSER_POWER_KW
    * (1.0 + ELECTROLYSER_DESIGN_MARGIN_FRACTION)
)
EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW = 100.0
ELECTROLYSER_ANNUAL_PRODUCTION_ENERGY_KWH = (
    ANNUAL_H2_KG * ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
)


# ============================================================
# 7. STORAGE SCENARIOS
# ============================================================

STORAGE_CASES = {
    "Low": {
        "description": "Minimum logistics buffer",
        "days_of_design_demand": 7.0,
        "design_storage_mass_kg": 210.0,
    },
    "Base": {
        "description": "Two-week logistics buffer",
        "days_of_design_demand": 14.0,
        "design_storage_mass_kg": 420.0,
    },
    "High": {
        "description": "Extended logistics buffer",
        "days_of_design_demand": 21.0,
        "design_storage_mass_kg": 630.0,
    },
}

for storage_case in STORAGE_CASES.values():
    storage_case["calculated_storage_mass_kg"] = (
        DESIGN_DAILY_H2_DEMAND_KG
        * storage_case["days_of_design_demand"]
    )
    storage_case["storage_energy_kwh_lhv"] = (
        storage_case["design_storage_mass_kg"] * H2_LHV_KWH_PER_KG
    )


# ============================================================
# 8. CGH2 STORAGE TECHNICAL BASIS
# ============================================================

CGH2_STORAGE_PRESSURE_BAR = 350.0
CGH2_USABLE_DENSITY_KG_PER_M3 = 23.2
CGH2_MODULE_INTERNAL_VOLUME_M3 = 1.0
CGH2_MODULE_USABLE_CAPACITY_KG = (
    CGH2_USABLE_DENSITY_KG_PER_M3 * CGH2_MODULE_INTERNAL_VOLUME_M3
)

EXPECTED_CGH2_STORAGE = {
    "Low": {
        "required_mass_kg": 210.0,
        "required_volume_m3": 210.0 / CGH2_USABLE_DENSITY_KG_PER_M3,
        "module_count": 10,
        "installed_capacity_kg": 10 * CGH2_MODULE_USABLE_CAPACITY_KG,
        "installed_volume_m3": 10.0,
    },
    "Base": {
        "required_mass_kg": 420.0,
        "required_volume_m3": 420.0 / CGH2_USABLE_DENSITY_KG_PER_M3,
        "module_count": 19,
        "installed_capacity_kg": 19 * CGH2_MODULE_USABLE_CAPACITY_KG,
        "installed_volume_m3": 19.0,
    },
    "High": {
        "required_mass_kg": 630.0,
        "required_volume_m3": 630.0 / CGH2_USABLE_DENSITY_KG_PER_M3,
        "module_count": 28,
        "installed_capacity_kg": 28 * CGH2_MODULE_USABLE_CAPACITY_KG,
        "installed_volume_m3": 28.0,
    },
}

# Final cost basis: installed capacity, not the 420 kg design requirement.
CGH2_INSTALLED_STORAGE_CAPACITY_KG = (
    EXPECTED_CGH2_STORAGE["Base"]["installed_capacity_kg"]
)
CGH2_COST_MODEL_STORAGE_CAPACITY_KG = CGH2_INSTALLED_STORAGE_CAPACITY_KG


# ============================================================
# 9. LH2 STORAGE TECHNICAL BASIS
# ============================================================

LH2_REFERENCE_TANK_USABLE_CAPACITY_KG = 500.0
LH2_TANK_USABLE_FILL_FRACTION = 0.90
LH2_REFERENCE_TANK_INTERNAL_VOLUME_M3 = (
    LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
    / LH2_DENSITY_KG_PER_M3
    / LH2_TANK_USABLE_FILL_FRACTION
)

BOILOFF_RATE = 0.002  # 0.20%/day; final thesis cost basis.
LH2_BOIL_OFF_RATE_PER_DAY = BOILOFF_RATE

EXPECTED_LH2_STORAGE = {
    "Low": {
        "required_mass_kg": 210.0,
        "theoretical_liquid_volume_m3": 210.0 / LH2_DENSITY_KG_PER_M3,
        "tank_count": 1,
        "installed_capacity_kg": 500.0,
    },
    "Base": {
        "required_mass_kg": 420.0,
        "theoretical_liquid_volume_m3": 420.0 / LH2_DENSITY_KG_PER_M3,
        "tank_count": 1,
        "installed_capacity_kg": 500.0,
    },
    "High": {
        "required_mass_kg": 630.0,
        "theoretical_liquid_volume_m3": 630.0 / LH2_DENSITY_KG_PER_M3,
        "tank_count": 2,
        "installed_capacity_kg": 1_000.0,
    },
}

LH2_COST_MODEL_STORAGE_CAPACITY_KG = LH2_REFERENCE_TANK_USABLE_CAPACITY_KG


# ============================================================
# 10. COMPRESSOR AND CONDITIONING ENERGY
# ============================================================

COMPRESSOR_INLET_PRESSURE_BAR = 30.0
COMPRESSOR_OUTLET_PRESSURE_BAR = 350.0
COMPRESSOR_PRESSURE_RATIO = (
    COMPRESSOR_OUTLET_PRESSURE_BAR / COMPRESSOR_INLET_PRESSURE_BAR
)

CGH2_COMPRESSION_ENERGY_LOW_KWH_PER_KG = 2.0
CGH2_COMPRESSION_ENERGY_BASE_KWH_PER_KG = 3.0
CGH2_COMPRESSION_ENERGY_HIGH_KWH_PER_KG = 4.0
CGH2_COMPRESSION_ENERGY_KWH_PER_KG = (
    CGH2_COMPRESSION_ENERGY_BASE_KWH_PER_KG
)
COMPRESSION_SPECIFIC_ENERGY = CGH2_COMPRESSION_ENERGY_KWH_PER_KG

COMPRESSOR_AVAILABLE_HOURS_PER_DAY = 20.0
COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY = 16.0
COMPRESSOR_MOTOR_EFFICIENCY = 0.92
COMPRESSOR_DESIGN_MARGIN_FRACTION = 0.20
COMPRESSOR_ROUNDING_STEP_KW = 1.0

EXPECTED_COMPRESSOR_MASS_FLOW_KG_PER_HOUR = (
    DESIGN_DAILY_H2_DEMAND_KG
    / COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
)
EXPECTED_DAILY_COMPRESSION_ENERGY_KWH = (
    DESIGN_DAILY_H2_DEMAND_KG * COMPRESSION_SPECIFIC_ENERGY
)
EXPECTED_BASE_COMPRESSOR_POWER_KW = (
    EXPECTED_DAILY_COMPRESSION_ENERGY_KWH
    / COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
)
EXPECTED_COMPRESSOR_POWER_WITH_MARGIN_KW = (
    EXPECTED_BASE_COMPRESSOR_POWER_KW
    * (1.0 + COMPRESSOR_DESIGN_MARGIN_FRACTION)
)
EXPECTED_ROUNDED_COMPRESSOR_POWER_KW = 7.0

PRECOOLING_SPECIFIC_ENERGY = 0.30
CGH2_PRECOOLING_ENERGY_KWH_PER_KG = PRECOOLING_SPECIFIC_ENERGY
CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG = (
    COMPRESSION_SPECIFIC_ENERGY + PRECOOLING_SPECIFIC_ENERGY
)
EXPECTED_CGH2_DAILY_CONDITIONING_ENERGY_KWH = (
    DESIGN_DAILY_H2_DEMAND_KG
    * CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG
)
EXPECTED_CGH2_ANNUAL_CONDITIONING_ENERGY_KWH = (
    ANNUAL_H2_KG * CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG
)

PUMP_TRANSFER_SPECIFIC_ENERGY = 0.30
LIQUEFACTION_SPECIFIC_ENERGY = 11.0
LH2_PUMP_TRANSFER_ENERGY_KWH_PER_KG = PUMP_TRANSFER_SPECIFIC_ENERGY
LH2_LIQUEFACTION_ENERGY_KWH_PER_KG = LIQUEFACTION_SPECIFIC_ENERGY
LH2_TOTAL_PATHWAY_ENERGY_KWH_PER_KG = (
    PUMP_TRANSFER_SPECIFIC_ENERGY + LIQUEFACTION_SPECIFIC_ENERGY
)
EXPECTED_LH2_ONSITE_ENERGY_KWH_PER_DAY = (
    DESIGN_DAILY_H2_DEMAND_KG * PUMP_TRANSFER_SPECIFIC_ENERGY
)
EXPECTED_LH2_UPSTREAM_ENERGY_KWH_PER_DAY = (
    DESIGN_DAILY_H2_DEMAND_KG * LIQUEFACTION_SPECIFIC_ENERGY
)
EXPECTED_LH2_TOTAL_PATHWAY_ENERGY_KWH_PER_DAY = (
    EXPECTED_LH2_ONSITE_ENERGY_KWH_PER_DAY
    + EXPECTED_LH2_UPSTREAM_ENERGY_KWH_PER_DAY
)
EXPECTED_LH2_ANNUAL_ONSITE_ENERGY_KWH = (
    ANNUAL_H2_KG * PUMP_TRANSFER_SPECIFIC_ENERGY
)
EXPECTED_LH2_ANNUAL_UPSTREAM_ENERGY_KWH = (
    ANNUAL_H2_KG * LIQUEFACTION_SPECIFIC_ENERGY
)


# ============================================================
# 11. FINANCIAL AND OPEX PARAMETERS
# ============================================================

ELECTRICITY_PRICE = 0.15  # EUR/kWh; fixed everywhere in the model.
ELECTRICITY_PRICE_EUR_PER_KWH = ELECTRICITY_PRICE
DISCOUNT_RATE = 0.07
LIFETIME_YEARS = 20

CRF = (
    DISCOUNT_RATE
    * (1.0 + DISCOUNT_RATE) ** LIFETIME_YEARS
    / ((1.0 + DISCOUNT_RATE) ** LIFETIME_YEARS - 1.0)
)

DISCOUNT_RATE_FRACTION = DISCOUNT_RATE
PROJECT_LIFETIME_YEARS = LIFETIME_YEARS
EXACT_CAPITAL_RECOVERY_FACTOR = CRF
CAPITAL_RECOVERY_FACTOR = CRF

WATER_PRICE = 2.00  # EUR/m3; final thesis operating-cost basis.
WATER_USE = 0.009  # m3/kg H2; equivalent to 9 L/kg.
NITROGEN_COST_FULL = 2_400.0  # EUR/year for each independent pathway.
BOILOFF_REPLACEMENT_COST = 0.50  # EUR/kg lost LH2.
LH2_TRANSPORT_COST = 0.50  # EUR/kg delivered.
EPC_RATE = 0.15
CONTINGENCY_RATE = 0.15
STACK_REPLACEMENT_FRACTION = 0.11
STACK_REPLACEMENT_YEAR = 7
OM_ELECTROLYSER_RATE = 0.018
OM_STORAGE_COMPRESSOR_RATE = 0.03
OM_TANK_PUMP_RATE = 0.03

WATER_PRICE_EUR_PER_M3 = WATER_PRICE
WATER_USE_M3_PER_KG_H2 = WATER_USE
NITROGEN_COST_FULL_EUR_PER_YEAR = NITROGEN_COST_FULL
BOILOFF_REPLACEMENT_COST_EUR_PER_KG = BOILOFF_REPLACEMENT_COST
LH2_TRANSPORT_COST_EUR_PER_KG = LH2_TRANSPORT_COST


# ============================================================
# 12. PATH A — CGH2 EQUIPMENT CAPEX
# ============================================================

ELECTROLYSER_CAPEX_EUR_PER_KW = 2_200.0
CAPEX_ELECTROLYSER_A = (
    EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW
    * ELECTROLYSER_CAPEX_EUR_PER_KW
)
CGH2_STORAGE_CAPEX_EUR_PER_KG = 1_000.0
CAPEX_CGH2_STORAGE = (
    CGH2_INSTALLED_STORAGE_CAPACITY_KG
    * CGH2_STORAGE_CAPEX_EUR_PER_KG
)
CAPEX_COMPRESSOR = 80_000.0
CAPEX_DISPENSER_A = 30_000.0
CAPEX_GAS_CLEANING_A = 356_000.0
CAPEX_TRANSFORMER_A = 180_000.0

CAPEX_A = {
    "A1_electrolyser_eur": CAPEX_ELECTROLYSER_A,
    "A2_cgh2_storage_eur": CAPEX_CGH2_STORAGE,
    "A3_compressor_eur": CAPEX_COMPRESSOR,
    "A4_dispenser_eur": CAPEX_DISPENSER_A,
    "A5_gas_cleaning_eur": CAPEX_GAS_CLEANING_A,
    "A6_transformer_grid_eur": CAPEX_TRANSFORMER_A,
}


# ============================================================
# 13. PATH B — LH2 EQUIPMENT CAPEX
# ============================================================

CAPEX_ELECTROLYSER_B = (
    EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW
    * ELECTROLYSER_CAPEX_EUR_PER_KW
)
LH2_TANK_CAPEX_EUR_PER_KG = 600.0
CAPEX_LH2_TANK = (
    LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
    * LH2_TANK_CAPEX_EUR_PER_KG
)
CAPEX_CRYO_PUMP = 80_000.0
CAPEX_DISPENSER_B = 30_000.0
CAPEX_GAS_CLEANING_B = 356_000.0
CAPEX_TRANSFORMER_B = 180_000.0

CAPEX_B = {
    "B1_electrolyser_eur": CAPEX_ELECTROLYSER_B,
    "B2_lh2_tank_eur": CAPEX_LH2_TANK,
    "B3_cryogenic_pump_eur": CAPEX_CRYO_PUMP,
    "B4_dispenser_eur": CAPEX_DISPENSER_B,
    "B5_gas_cleaning_eur": CAPEX_GAS_CLEANING_B,
    "B6_transformer_grid_eur": CAPEX_TRANSFORMER_B,
}


# ============================================================
# 14. VALIDATION TARGETS
# ============================================================

LCOB_CGH2_TARGET = 25.15
LCOB_LH2_TARGET = 24.90
LCOB_MIN_PLAUSIBLE = 15.0
LCOB_MAX_PLAUSIBLE = 40.0
LCOB_PATHWAY_EXPECTED_MIN = 20.0
LCOB_PATHWAY_EXPECTED_MAX = 30.0
LCOB_TARGET_TOLERANCE_PCT = 1.0


# ============================================================
# 15. DELIVERY SCHEDULE
# ============================================================

LH2_TRUCK_CAPACITY_KG = 1_000.0

DELIVERY_SCHEDULE = {
    "Low": {
        "buffer_days": 7,
        "interval": "Weekly",
        "design_inventory_kg": 210.0,
        "boiloff_allowance_kg": 7.0,
        "kg_per_delivery": 217.0,
        "deliveries_per_year": 52,
        "trucks_per_delivery": 1,
        "truck_capacity_kg": LH2_TRUCK_CAPACITY_KG,
    },
    "Base": {
        "buffer_days": 14,
        "interval": "Bi-weekly",
        "design_inventory_kg": 420.0,
        "boiloff_allowance_kg": 14.0,
        "kg_per_delivery": 434.0,
        "deliveries_per_year": 26,
        "trucks_per_delivery": 1,
        "truck_capacity_kg": LH2_TRUCK_CAPACITY_KG,
    },
    "High": {
        "buffer_days": 21,
        "interval": "Every 3 weeks",
        "design_inventory_kg": 630.0,
        "boiloff_allowance_kg": 42.0,
        "kg_per_delivery": 672.0,
        "deliveries_per_year": 17,
        "trucks_per_delivery": 1,
        "truck_capacity_kg": LH2_TRUCK_CAPACITY_KG,
    },
}


# ============================================================
# 16. SENSITIVITY RANGES
# ============================================================

SENSITIVITY = {
    "electricity_price_eur_per_kwh": {
        "base": 0.15,
        "low": 0.05,
        "high": 0.25,
        "unit": "EUR/kWh",
    },
    "electrolyser_capex_eur_per_kw": {
        "base": 2_200.0,
        "low": 1_540.0,
        "high": 3_080.0,
        "unit": "EUR/kW",
    },
    "cgh2_storage_capex_eur_per_kg": {
        "base": 1_000.0,
        "low": 700.0,
        "high": 1_300.0,
        "unit": "EUR/kg H2",
    },
    "lh2_tank_capex_eur_per_kg": {
        "base": 600.0,
        "low": 420.0,
        "high": 780.0,
        "unit": "EUR/kg H2",
    },
    "liquefaction_energy_kwh_per_kg": {
        "base": 11.0,
        "low": 8.0,
        "high": 14.0,
        "unit": "kWh/kg H2",
    },
    "truck_delivery_price_eur_per_kg": {
        "base": 0.50,
        "low": 0.30,
        "high": 0.80,
        "unit": "EUR/kg H2",
    },
    "discount_rate": {
        "base": 0.07,
        "low": 0.04,
        "high": 0.10,
        "unit": "fraction",
    },
    "annual_h2_throughput_kg": {
        "base": 10_950.0,
        "low": 7_665.0,
        "high": 14_235.0,
        "unit": "kg H2/year",
    },
    "cgh2_storage_optimistic_2030_eur_per_kg": {
        "base": None,
        "low": 300.0,
        "high": None,
        "unit": "EUR/kg H2",
    },
    "lh2_tank_optimistic_2030_eur_per_kg": {
        "base": None,
        "low": 245.0,
        "high": None,
        "unit": "EUR/kg H2",
    },
}

SENSITIVITY_RANGES = SENSITIVITY


# ============================================================
# 17. MODEL CONTROL
# ============================================================

RANDOM_SEED = 42
MONTE_CARLO_RUNS = 10_000
ROUND_DIGITS = 2
MASS_UNIT = "kg H2"
ENERGY_UNIT = "kWh"
POWER_UNIT = "kW"
VOLUME_UNIT_L = "L"
VOLUME_UNIT_M3 = "m3"