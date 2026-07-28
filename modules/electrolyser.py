"""
modules/electrolyser.py

Electrolyser sizing module for the green hydrogen bunkering hub model.

Purpose:
This module calculates the electrolyser size required to produce the
daily hydrogen demand for the ferry bunkering case.

The module calculates:
- required hydrogen production rate in kg/h
- base electrolyser power in kW
- design-margin electrolyser power in kW
- rounded electrolyser size for practical design reporting

Important:
All input assumptions are imported from config.py.
No thesis assumptions should be hard-coded inside this module.
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import config


# ============================================================
# 1. DATA STRUCTURE
# ============================================================

@dataclass
class ElectrolyserSizingResult:
    """
    Stores electrolyser sizing results.

    Attributes:
        daily_h2_demand_kg:
            Daily hydrogen demand used for sizing.

        operating_hours_per_day:
            Electrolyser operating hours per day.

        maintenance_hours_per_day:
            Remaining hours per day reserved for downtime, maintenance,
            off-peak operation, or operational flexibility.

        electrolyser_utilisation_fraction:
            Daily operating fraction based on operating hours / 24.

        h2_production_rate_kg_per_h:
            Required average hydrogen production rate.

        specific_energy_kwh_per_kg:
            Electricity consumption per kg of hydrogen produced.

        base_power_kw:
            Direct calculated electrolyser power without design margin.

        design_margin_fraction:
            Additional margin added for operational flexibility.

        power_with_margin_kw:
            Electrolyser power after applying design margin.

        rounded_power_kw:
            Practical rounded electrolyser size.

        rounded_power_mw:
            Practical rounded electrolyser size in MW.
    """

    daily_h2_demand_kg: float
    operating_hours_per_day: float
    maintenance_hours_per_day: float
    electrolyser_utilisation_fraction: float
    h2_production_rate_kg_per_h: float
    specific_energy_kwh_per_kg: float
    base_power_kw: float
    design_margin_fraction: float
    power_with_margin_kw: float
    rounded_power_kw: float
    rounded_power_mw: float


# ============================================================
# 2. BASIC CALCULATION FUNCTIONS
# ============================================================

def calculate_production_rate_kg_per_h(
    daily_h2_demand_kg: float,
    operating_hours_per_day: float,
) -> float:
    """
    Calculate the required average hydrogen production rate.

    Formula:
        production rate = daily H2 demand / operating hours per day

    Example:
        30 kg/day / 20 h/day = 1.5 kg/h

    Parameters:
        daily_h2_demand_kg:
            Hydrogen demand in kg/day.

        operating_hours_per_day:
            Electrolyser operating hours per day.

    Returns:
        Hydrogen production rate in kg/h.
    """

    if daily_h2_demand_kg <= 0:
        raise ValueError("daily_h2_demand_kg must be greater than zero.")

    if operating_hours_per_day <= 0 or operating_hours_per_day > 24:
        raise ValueError("operating_hours_per_day must be between 0 and 24.")

    return daily_h2_demand_kg / operating_hours_per_day


def calculate_base_power_kw(
    h2_production_rate_kg_per_h: float,
    specific_energy_kwh_per_kg: float,
) -> float:
    """
    Calculate base electrolyser electrical power.

    Formula:
        power = H2 production rate × specific electricity consumption

    Example:
        1.5 kg/h × 52.5 kWh/kg = 78.75 kW

    Parameters:
        h2_production_rate_kg_per_h:
            Hydrogen production rate in kg/h.

        specific_energy_kwh_per_kg:
            Electrolyser electricity use in kWh/kg H2.

    Returns:
        Electrolyser power in kW.
    """

    if h2_production_rate_kg_per_h <= 0:
        raise ValueError("h2_production_rate_kg_per_h must be greater than zero.")

    if specific_energy_kwh_per_kg <= 0:
        raise ValueError("specific_energy_kwh_per_kg must be greater than zero.")

    return h2_production_rate_kg_per_h * specific_energy_kwh_per_kg


def apply_design_margin(
    base_power_kw: float,
    design_margin_fraction: float,
) -> float:
    """
    Apply design margin to the base electrolyser power.

    Formula:
        power with margin = base power × (1 + design margin)

    Example:
        78.75 kW × 1.20 = 94.50 kW

    Parameters:
        base_power_kw:
            Base electrolyser power in kW.

        design_margin_fraction:
            Margin as a fraction.
            Example: 0.20 = 20%

    Returns:
        Electrolyser power in kW after margin.
    """

    if base_power_kw <= 0:
        raise ValueError("base_power_kw must be greater than zero.")

    if design_margin_fraction < 0:
        raise ValueError("design_margin_fraction cannot be negative.")

    return base_power_kw * (1.0 + design_margin_fraction)


def round_up_to_step(
    value_kw: float,
    step_kw: float,
) -> float:
    """
    Round a power value upward to the nearest selected step.

    Formula:
        rounded value = ceil(value / step) × step

    Example:
        94.5 kW rounded up to nearest 10 kW = 100 kW

    Parameters:
        value_kw:
            Power value in kW.

        step_kw:
            Rounding step in kW.

    Returns:
        Rounded-up power value in kW.
    """

    if value_kw <= 0:
        raise ValueError("value_kw must be greater than zero.")

    if step_kw <= 0:
        raise ValueError("step_kw must be greater than zero.")

    return math.ceil(value_kw / step_kw) * step_kw


# ============================================================
# 3. COMPLETE ELECTROLYSER SIZING FUNCTION
# ============================================================

def size_electrolyser(
    daily_h2_demand_kg: float = config.PEAK_DAILY_H2_DEMAND_KG,
    operating_hours_per_day: float = config.ELECTROLYSER_OPERATING_HOURS_PER_DAY,
    specific_energy_kwh_per_kg: float = config.ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG,
    design_margin_fraction: float = config.ELECTROLYSER_DESIGN_MARGIN_FRACTION,
    rounding_step_kw: float = config.ELECTROLYSER_ROUNDING_STEP_KW,
) -> ElectrolyserSizingResult:
    """
    Run the complete electrolyser sizing calculation.

    Default case:
        daily H2 demand = 30 kg/day
        operating hours = 20 h/day
        specific energy = 52.5 kWh/kg
        design margin = 20%
        rounding step = 10 kW

    Returns:
        ElectrolyserSizingResult object.
    """

    production_rate = calculate_production_rate_kg_per_h(
        daily_h2_demand_kg=daily_h2_demand_kg,
        operating_hours_per_day=operating_hours_per_day,
    )

    base_power_kw = calculate_base_power_kw(
        h2_production_rate_kg_per_h=production_rate,
        specific_energy_kwh_per_kg=specific_energy_kwh_per_kg,
    )

    power_with_margin_kw = apply_design_margin(
        base_power_kw=base_power_kw,
        design_margin_fraction=design_margin_fraction,
    )

    rounded_power_kw = round_up_to_step(
        value_kw=power_with_margin_kw,
        step_kw=rounding_step_kw,
    )

    maintenance_hours_per_day = 24.0 - operating_hours_per_day
    utilisation_fraction = operating_hours_per_day / 24.0

    return ElectrolyserSizingResult(
        daily_h2_demand_kg=float(daily_h2_demand_kg),
        operating_hours_per_day=float(operating_hours_per_day),
        maintenance_hours_per_day=float(maintenance_hours_per_day),
        electrolyser_utilisation_fraction=float(utilisation_fraction),
        h2_production_rate_kg_per_h=float(production_rate),
        specific_energy_kwh_per_kg=float(specific_energy_kwh_per_kg),
        base_power_kw=float(base_power_kw),
        design_margin_fraction=float(design_margin_fraction),
        power_with_margin_kw=float(power_with_margin_kw),
        rounded_power_kw=float(rounded_power_kw),
        rounded_power_mw=float(rounded_power_kw / 1000.0),
    )


# ============================================================
# 4. PRINTING FUNCTION
# ============================================================

def print_electrolyser_summary(result: ElectrolyserSizingResult) -> None:
    """
    Print electrolyser sizing results in a thesis-friendly format.
    """

    print("\n============================================================")
    print("ELECTROLYSER SIZING SUMMARY")
    print("============================================================")

    print(f"Design daily H2 demand:          {result.daily_h2_demand_kg:.2f} kg H2/day")
    print(f"Operating hours per day:         {result.operating_hours_per_day:.2f} h/day")
    print(f"Maintenance/flexibility window:  {result.maintenance_hours_per_day:.2f} h/day")
    print(
        "Daily utilisation:              "
        f"{result.electrolyser_utilisation_fraction * 100:.2f} %"
    )

    print(f"\nRequired H2 production rate:     {result.h2_production_rate_kg_per_h:.2f} kg H2/h")
    print(f"Specific electricity use:        {result.specific_energy_kwh_per_kg:.2f} kWh/kg H2")
    print(f"Base electrolyser power:         {result.base_power_kw:.2f} kW")

    print(f"\nDesign margin:                   {result.design_margin_fraction * 100:.2f} %")
    print(f"Power with design margin:        {result.power_with_margin_kw:.2f} kW")
    print(f"Rounded electrolyser size:       {result.rounded_power_kw:.2f} kW")
    print(f"Rounded electrolyser size:       {result.rounded_power_mw:.3f} MW")

    print("============================================================\n")


# ============================================================
# 5. VALIDATION FUNCTION
# ============================================================

def print_electrolyser_validation(result: ElectrolyserSizingResult) -> None:
    """
    Compare calculated electrolyser sizing with thesis-progress reference values.
    """

    print("ELECTROLYSER VALIDATION CHECK")
    print("------------------------------------------------------------")

    print(f"Calculated base power:       {result.base_power_kw:.2f} kW")
    print(f"Reference base power:        {config.EXPECTED_BASE_ELECTROLYSER_POWER_KW:.2f} kW")
    print(
        "Difference:                  "
        f"{result.base_power_kw - config.EXPECTED_BASE_ELECTROLYSER_POWER_KW:.2f} kW"
    )

    print(f"\nCalculated rounded size:     {result.rounded_power_kw:.2f} kW")
    print(
        "Reference rounded size:      "
        f"{config.EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW:.2f} kW"
    )
    print(
        "Difference:                  "
        f"{result.rounded_power_kw - config.EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW:.2f} kW"
    )

    print("------------------------------------------------------------\n")