"""
modules/compressor.py

Compressor sizing for the CGH2 pathway of the hydrogen bunkering hub.

The compressor raises the hydrogen pressure from the assumed
electrolyser outlet pressure to the 350 bar storage pressure.

The current base case uses:

- 30 kg H2/day design demand
- 16 effective full-load operating hours per day
- 3.0 kWh/kg H2 electrical compression energy
- 20% design margin
- 350 bar outlet pressure

Pre-cooling is not included here. I calculate it separately in
conditioning.py.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import config


# ============================================================
# 1. RESULT CONTAINER
# ============================================================

@dataclass
class CompressorSizingResult:
    """Main outputs from the CGH2 compressor calculation."""

    daily_h2_demand_kg: float

    available_hours_per_day: float
    effective_full_load_hours_per_day: float
    h2_mass_flow_kg_per_h: float

    inlet_pressure_bar: float
    outlet_pressure_bar: float
    pressure_ratio: float

    compression_energy_kwh_per_kg: float
    daily_compression_energy_kwh: float
    annual_compression_energy_kwh: float

    calculated_compressor_power_kw: float
    design_margin_fraction: float
    compressor_power_with_margin_kw: float
    selected_compressor_power_kw: float

    annual_h2_throughput_kg: float
    compressor_utilisation_fraction: float


@dataclass
class CompressorSensitivityResult:
    """Compressor output for one specific-energy scenario."""

    scenario_name: str
    compression_energy_kwh_per_kg: float
    daily_compression_energy_kwh: float
    calculated_power_kw: float
    power_with_margin_kw: float
    selected_power_kw: float


# ============================================================
# 2. INPUT CHECKS
# ============================================================

def validate_positive(value: float, variable_name: str) -> None:
    """Check that a numerical input is greater than zero."""

    if value <= 0:
        raise ValueError(
            f"{variable_name} must be greater than zero."
        )


def validate_fraction(
    value: float,
    variable_name: str,
    allow_zero: bool = True,
) -> None:
    """Check that a value is a valid fraction."""

    lower_limit = 0.0 if allow_zero else 0.0

    if allow_zero:
        valid = lower_limit <= value < 1.0
    else:
        valid = lower_limit < value < 1.0

    if not valid:
        raise ValueError(
            f"{variable_name} must be between 0 and 1."
        )


# ============================================================
# 3. BASIC CALCULATIONS
# ============================================================

def calculate_h2_mass_flow_kg_per_h(
    daily_h2_demand_kg: float,
    effective_full_load_hours_per_day: float,
) -> float:
    """
    Calculate the required compressor hydrogen flow rate.

    Formula:
        mass flow =
            daily hydrogen demand / effective full-load hours
    """

    validate_positive(
        daily_h2_demand_kg,
        "daily_h2_demand_kg",
    )

    validate_positive(
        effective_full_load_hours_per_day,
        "effective_full_load_hours_per_day",
    )

    if effective_full_load_hours_per_day > config.HOURS_PER_DAY:
        raise ValueError(
            "effective_full_load_hours_per_day cannot exceed 24."
        )

    return (
        daily_h2_demand_kg
        / effective_full_load_hours_per_day
    )


def calculate_pressure_ratio(
    inlet_pressure_bar: float,
    outlet_pressure_bar: float,
) -> float:
    """
    Calculate the overall compressor pressure ratio.

    Formula:
        pressure ratio = outlet pressure / inlet pressure
    """

    validate_positive(
        inlet_pressure_bar,
        "inlet_pressure_bar",
    )

    validate_positive(
        outlet_pressure_bar,
        "outlet_pressure_bar",
    )

    if outlet_pressure_bar <= inlet_pressure_bar:
        raise ValueError(
            "outlet_pressure_bar must be greater than "
            "inlet_pressure_bar."
        )

    return outlet_pressure_bar / inlet_pressure_bar


def calculate_daily_compression_energy_kwh(
    daily_h2_demand_kg: float,
    compression_energy_kwh_per_kg: float,
) -> float:
    """
    Calculate daily electrical energy used by the compressor.

    Formula:
        daily compression electricity =
            daily hydrogen demand x specific compression electricity
    """

    validate_positive(
        daily_h2_demand_kg,
        "daily_h2_demand_kg",
    )

    validate_positive(
        compression_energy_kwh_per_kg,
        "compression_energy_kwh_per_kg",
    )

    return (
        daily_h2_demand_kg
        * compression_energy_kwh_per_kg
    )


def calculate_compressor_power_kw(
    daily_compression_energy_kwh: float,
    effective_full_load_hours_per_day: float,
) -> float:
    """
    Calculate average compressor electrical power.

    Formula:
        compressor power =
            daily electrical energy / effective full-load hours

    The selected specific energy is already an electrical-consumption
    value. I therefore do not divide this result by motor efficiency
    again.
    """

    validate_positive(
        daily_compression_energy_kwh,
        "daily_compression_energy_kwh",
    )

    validate_positive(
        effective_full_load_hours_per_day,
        "effective_full_load_hours_per_day",
    )

    return (
        daily_compression_energy_kwh
        / effective_full_load_hours_per_day
    )


def apply_design_margin(
    calculated_power_kw: float,
    design_margin_fraction: float,
) -> float:
    """
    Apply the selected engineering design margin.

    Formula:
        power with margin =
            calculated power x (1 + design margin)
    """

    validate_positive(
        calculated_power_kw,
        "calculated_power_kw",
    )

    validate_fraction(
        design_margin_fraction,
        "design_margin_fraction",
        allow_zero=True,
    )

    return (
        calculated_power_kw
        * (1.0 + design_margin_fraction)
    )


def round_up_to_step(
    value: float,
    step: float,
) -> float:
    """
    Round a calculated value upward to the selected equipment step.

    Example:
        6.75 kW rounded upward in 1 kW steps gives 7 kW.
    """

    validate_positive(value, "value")
    validate_positive(step, "step")

    return math.ceil(value / step) * step


def calculate_compressor_utilisation_fraction(
    effective_full_load_hours_per_day: float,
    available_hours_per_day: float,
) -> float:
    """
    Calculate the share of the available operating window used at
    equivalent full load.
    """

    validate_positive(
        effective_full_load_hours_per_day,
        "effective_full_load_hours_per_day",
    )

    validate_positive(
        available_hours_per_day,
        "available_hours_per_day",
    )

    if effective_full_load_hours_per_day > available_hours_per_day:
        raise ValueError(
            "Effective full-load hours cannot be greater than "
            "the available compressor operating hours."
        )

    return (
        effective_full_load_hours_per_day
        / available_hours_per_day
    )


# ============================================================
# 4. COMPLETE COMPRESSOR SIZING
# ============================================================

def size_compressor(
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
    available_hours_per_day: float = (
        config.COMPRESSOR_AVAILABLE_HOURS_PER_DAY
    ),
    effective_full_load_hours_per_day: float = (
        config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
    ),
    compression_energy_kwh_per_kg: float = (
        config.CGH2_COMPRESSION_ENERGY_KWH_PER_KG
    ),
    inlet_pressure_bar: float = (
        config.COMPRESSOR_INLET_PRESSURE_BAR
    ),
    outlet_pressure_bar: float = (
        config.COMPRESSOR_OUTLET_PRESSURE_BAR
    ),
    design_margin_fraction: float = (
        config.COMPRESSOR_DESIGN_MARGIN_FRACTION
    ),
    rounding_step_kw: float = (
        config.COMPRESSOR_ROUNDING_STEP_KW
    ),
) -> CompressorSizingResult:
    """
    Size the CGH2 compressor using the revised thesis assumptions.

    Base calculation:

        hydrogen demand = 30 kg/day
        effective operating time = 16 h/day
        compression electricity = 3.0 kWh/kg

        daily energy = 30 x 3.0 = 90 kWh/day
        calculated power = 90 / 16 = 5.625 kW
        power with margin = 5.625 x 1.20 = 6.75 kW
        selected model size = 7 kW
    """

    validate_positive(
        available_hours_per_day,
        "available_hours_per_day",
    )

    if available_hours_per_day > config.HOURS_PER_DAY:
        raise ValueError(
            "available_hours_per_day cannot exceed 24."
        )

    if effective_full_load_hours_per_day > available_hours_per_day:
        raise ValueError(
            "effective_full_load_hours_per_day cannot be greater "
            "than available_hours_per_day."
        )

    h2_mass_flow_kg_per_h = (
        calculate_h2_mass_flow_kg_per_h(
            daily_h2_demand_kg=daily_h2_demand_kg,
            effective_full_load_hours_per_day=(
                effective_full_load_hours_per_day
            ),
        )
    )

    pressure_ratio = calculate_pressure_ratio(
        inlet_pressure_bar=inlet_pressure_bar,
        outlet_pressure_bar=outlet_pressure_bar,
    )

    daily_compression_energy_kwh = (
        calculate_daily_compression_energy_kwh(
            daily_h2_demand_kg=daily_h2_demand_kg,
            compression_energy_kwh_per_kg=(
                compression_energy_kwh_per_kg
            ),
        )
    )

    annual_compression_energy_kwh = (
        daily_compression_energy_kwh
        * config.DAYS_PER_YEAR
    )

    calculated_compressor_power_kw = (
        calculate_compressor_power_kw(
            daily_compression_energy_kwh=(
                daily_compression_energy_kwh
            ),
            effective_full_load_hours_per_day=(
                effective_full_load_hours_per_day
            ),
        )
    )

    compressor_power_with_margin_kw = apply_design_margin(
        calculated_power_kw=calculated_compressor_power_kw,
        design_margin_fraction=design_margin_fraction,
    )

    selected_compressor_power_kw = round_up_to_step(
        value=compressor_power_with_margin_kw,
        step=rounding_step_kw,
    )

    annual_h2_throughput_kg = (
        daily_h2_demand_kg
        * config.DAYS_PER_YEAR
    )

    compressor_utilisation_fraction = (
        calculate_compressor_utilisation_fraction(
            effective_full_load_hours_per_day=(
                effective_full_load_hours_per_day
            ),
            available_hours_per_day=available_hours_per_day,
        )
    )

    return CompressorSizingResult(
        daily_h2_demand_kg=float(
            daily_h2_demand_kg
        ),
        available_hours_per_day=float(
            available_hours_per_day
        ),
        effective_full_load_hours_per_day=float(
            effective_full_load_hours_per_day
        ),
        h2_mass_flow_kg_per_h=float(
            h2_mass_flow_kg_per_h
        ),
        inlet_pressure_bar=float(
            inlet_pressure_bar
        ),
        outlet_pressure_bar=float(
            outlet_pressure_bar
        ),
        pressure_ratio=float(
            pressure_ratio
        ),
        compression_energy_kwh_per_kg=float(
            compression_energy_kwh_per_kg
        ),
        daily_compression_energy_kwh=float(
            daily_compression_energy_kwh
        ),
        annual_compression_energy_kwh=float(
            annual_compression_energy_kwh
        ),
        calculated_compressor_power_kw=float(
            calculated_compressor_power_kw
        ),
        design_margin_fraction=float(
            design_margin_fraction
        ),
        compressor_power_with_margin_kw=float(
            compressor_power_with_margin_kw
        ),
        selected_compressor_power_kw=float(
            selected_compressor_power_kw
        ),
        annual_h2_throughput_kg=float(
            annual_h2_throughput_kg
        ),
        compressor_utilisation_fraction=float(
            compressor_utilisation_fraction
        ),
    )


# ============================================================
# 5. COMPRESSION-ENERGY SENSITIVITY
# ============================================================

def size_compressor_sensitivity_case(
    scenario_name: str,
    compression_energy_kwh_per_kg: float,
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
    effective_full_load_hours_per_day: float = (
        config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
    ),
    design_margin_fraction: float = (
        config.COMPRESSOR_DESIGN_MARGIN_FRACTION
    ),
    rounding_step_kw: float = (
        config.COMPRESSOR_ROUNDING_STEP_KW
    ),
) -> CompressorSensitivityResult:
    """Calculate one compressor specific-energy scenario."""

    daily_energy_kwh = (
        calculate_daily_compression_energy_kwh(
            daily_h2_demand_kg=daily_h2_demand_kg,
            compression_energy_kwh_per_kg=(
                compression_energy_kwh_per_kg
            ),
        )
    )

    calculated_power_kw = calculate_compressor_power_kw(
        daily_compression_energy_kwh=daily_energy_kwh,
        effective_full_load_hours_per_day=(
            effective_full_load_hours_per_day
        ),
    )

    power_with_margin_kw = apply_design_margin(
        calculated_power_kw=calculated_power_kw,
        design_margin_fraction=design_margin_fraction,
    )

    selected_power_kw = round_up_to_step(
        value=power_with_margin_kw,
        step=rounding_step_kw,
    )

    return CompressorSensitivityResult(
        scenario_name=str(scenario_name),
        compression_energy_kwh_per_kg=float(
            compression_energy_kwh_per_kg
        ),
        daily_compression_energy_kwh=float(
            daily_energy_kwh
        ),
        calculated_power_kw=float(
            calculated_power_kw
        ),
        power_with_margin_kw=float(
            power_with_margin_kw
        ),
        selected_power_kw=float(
            selected_power_kw
        ),
    )


def run_compressor_energy_sensitivity(
) -> dict[str, CompressorSensitivityResult]:
    """
    Calculate low, base and high compression-energy cases.

    These cases are useful later for the sensitivity and cost models.
    """

    scenarios = {
        "Low": (
            config.CGH2_COMPRESSION_ENERGY_LOW_KWH_PER_KG
        ),
        "Base": (
            config.CGH2_COMPRESSION_ENERGY_BASE_KWH_PER_KG
        ),
        "High": (
            config.CGH2_COMPRESSION_ENERGY_HIGH_KWH_PER_KG
        ),
    }

    results: dict[str, CompressorSensitivityResult] = {}

    for scenario_name, energy_value in scenarios.items():
        results[scenario_name] = (
            size_compressor_sensitivity_case(
                scenario_name=scenario_name,
                compression_energy_kwh_per_kg=energy_value,
            )
        )

    return results


# ============================================================
# 6. PRINTING
# ============================================================

def print_compressor_summary(
    result: CompressorSizingResult,
) -> None:
    """Print the revised compressor sizing result."""

    print("\n============================================================")
    print("UPDATED CGH2 COMPRESSOR SIZING")
    print("============================================================")

    print(
        f"Design daily H2 demand:          "
        f"{result.daily_h2_demand_kg:.2f} kg H2/day"
    )

    print(
        f"Available operating window:      "
        f"{result.available_hours_per_day:.2f} h/day"
    )

    print(
        f"Effective full-load hours:       "
        f"{result.effective_full_load_hours_per_day:.2f} h/day"
    )

    print(
        f"Equivalent compressor use:       "
        f"{result.compressor_utilisation_fraction * 100:.2f} %"
    )

    print(
        f"Required H2 mass flow:           "
        f"{result.h2_mass_flow_kg_per_h:.3f} kg H2/h"
    )

    print("\nPressure basis")
    print("------------------------------------------------------------")

    print(
        f"Compressor inlet pressure:       "
        f"{result.inlet_pressure_bar:.1f} bar"
    )

    print(
        f"Compressor outlet pressure:      "
        f"{result.outlet_pressure_bar:.1f} bar"
    )

    print(
        f"Pressure ratio:                  "
        f"{result.pressure_ratio:.2f}"
    )

    print("\nCompression electricity")
    print("------------------------------------------------------------")

    print(
        f"Specific compression energy:     "
        f"{result.compression_energy_kwh_per_kg:.2f} kWh/kg H2"
    )

    print(
        f"Daily compression electricity:   "
        f"{result.daily_compression_energy_kwh:.2f} kWh/day"
    )

    print(
        f"Annual compression electricity:  "
        f"{result.annual_compression_energy_kwh:.2f} kWh/year"
    )

    print(
        f"Annual H2 throughput:            "
        f"{result.annual_h2_throughput_kg:.2f} kg/year"
    )

    print("\nCompressor power")
    print("------------------------------------------------------------")

    print(
        f"Calculated electrical power:     "
        f"{result.calculated_compressor_power_kw:.3f} kW"
    )

    print(
        f"Design margin:                   "
        f"{result.design_margin_fraction * 100:.1f} %"
    )

    print(
        f"Power with design margin:        "
        f"{result.compressor_power_with_margin_kw:.3f} kW"
    )

    print(
        f"Selected model compressor size:  "
        f"{result.selected_compressor_power_kw:.2f} kW"
    )

    print("============================================================")


def print_compressor_sensitivity_table(
    results: dict[str, CompressorSensitivityResult],
) -> None:
    """Print low, base and high compression-energy cases."""

    print("\nCOMPRESSOR ENERGY SENSITIVITY")
    print("-" * 88)

    print(
        f"{'Scenario':<12}"
        f"{'SEC kWh/kg':>14}"
        f"{'Energy kWh/day':>18}"
        f"{'Power kW':>14}"
        f"{'With margin':>15}"
        f"{'Selected kW':>15}"
    )

    print("-" * 88)

    for result in results.values():
        print(
            f"{result.scenario_name:<12}"
            f"{result.compression_energy_kwh_per_kg:>14.2f}"
            f"{result.daily_compression_energy_kwh:>18.2f}"
            f"{result.calculated_power_kw:>14.3f}"
            f"{result.power_with_margin_kw:>15.3f}"
            f"{result.selected_power_kw:>15.2f}"
        )

    print("-" * 88)


# ============================================================
# 7. VALIDATION
# ============================================================

def print_compressor_validation(
    result: CompressorSizingResult,
) -> None:
    """Compare the result with the revised config.py values."""

    print("\nCOMPRESSOR VALIDATION CHECK")
    print("-" * 72)

    checks = {
        "Hydrogen mass flow": math.isclose(
            result.h2_mass_flow_kg_per_h,
            config.EXPECTED_COMPRESSOR_MASS_FLOW_KG_PER_HOUR,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Daily compression energy": math.isclose(
            result.daily_compression_energy_kwh,
            config.EXPECTED_DAILY_COMPRESSION_ENERGY_KWH,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Calculated compressor power": math.isclose(
            result.calculated_compressor_power_kw,
            config.EXPECTED_BASE_COMPRESSOR_POWER_KW,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Power with margin": math.isclose(
            result.compressor_power_with_margin_kw,
            config.EXPECTED_COMPRESSOR_POWER_WITH_MARGIN_KW,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Selected compressor size": math.isclose(
            result.selected_compressor_power_kw,
            config.EXPECTED_ROUNDED_COMPRESSOR_POWER_KW,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
    }

    all_checks_passed = True

    for check_name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(f"{check_name:<42} {status}")

        if not passed:
            all_checks_passed = False

    print("-" * 72)

    if all_checks_passed:
        print("Compressor validation completed successfully.")
    else:
        print(
            "Compressor validation failed. "
            "Check config.py and compressor.py."
        )


# ============================================================
# 8. MODULE TEST
# ============================================================

def run_compressor_model() -> CompressorSizingResult:
    """Run the base compressor model and its validation checks."""

    compressor_result = size_compressor()
    sensitivity_results = run_compressor_energy_sensitivity()

    print_compressor_summary(compressor_result)
    print_compressor_sensitivity_table(sensitivity_results)
    print_compressor_validation(compressor_result)

    return compressor_result


if __name__ == "__main__":
    run_compressor_model()