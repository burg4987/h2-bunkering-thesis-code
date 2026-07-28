"""
modules/conditioning.py

Conditioning-energy model for my hydrogen bunkering hub study.

I compare two independent hydrogen pathways:

PATH A — CGH2
    Hydrogen is compressed to 350 bar and pre-cooled before bunkering.

PATH B — LH2
    Hydrogen is liquefied off-site, delivered to the hub and transferred
    through a cryogenic pump before bunkering.

For CGH2, I include:
    - compression electricity
    - pre-cooling electricity

For LH2, I report:
    - upstream liquefaction electricity
    - local pump and transfer electricity

The energy terms remain separate so that each value can be traced
directly into the techno-economic model.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import config

from modules.compressor import (
    CompressorSizingResult,
    size_compressor,
)


# ============================================================
# 1. RESULT CONTAINERS
# ============================================================


@dataclass
class CGH2ConditioningResult:
    """Energy and power results for the CGH2 pathway."""

    daily_h2_demand_kg: float

    compression_energy_kwh_per_kg: float
    precooling_energy_kwh_per_kg: float
    total_conditioning_energy_kwh_per_kg: float

    daily_compression_energy_kwh: float
    daily_precooling_energy_kwh: float
    daily_total_conditioning_energy_kwh: float

    annual_compression_energy_kwh: float
    annual_precooling_energy_kwh: float
    annual_total_conditioning_energy_kwh: float

    calculated_compressor_power_kw: float
    compressor_power_with_margin_kw: float
    selected_compressor_power_kw: float

    precooling_operating_hours_per_day: float
    precooling_power_kw: float

    combined_calculated_power_kw: float
    combined_selected_power_kw: float

    compressor_result: CompressorSizingResult


@dataclass
class LH2ConditioningResult:
    """Energy and power results for the LH2 pathway."""

    daily_h2_demand_kg: float
    supply_mode: str

    upstream_liquefaction_energy_kwh_per_kg: float
    onsite_transfer_energy_kwh_per_kg: float
    total_pathway_energy_kwh_per_kg: float

    daily_upstream_liquefaction_energy_kwh: float
    daily_onsite_transfer_energy_kwh: float
    daily_total_pathway_energy_kwh: float

    annual_upstream_liquefaction_energy_kwh: float
    annual_onsite_transfer_energy_kwh: float
    annual_total_pathway_energy_kwh: float

    onsite_transfer_operating_hours_per_day: float
    onsite_transfer_power_kw: float

    upstream_equivalent_power_kw: float
    total_pathway_equivalent_power_kw: float


@dataclass
class ConditioningComparisonResult:
    """Combined comparison of CGH2 and LH2 conditioning."""

    daily_h2_demand_kg: float

    cgh2: CGH2ConditioningResult
    lh2: LH2ConditioningResult

    onsite_cgh2_energy_kwh_per_kg: float
    onsite_lh2_energy_kwh_per_kg: float

    daily_onsite_cgh2_energy_kwh: float
    daily_onsite_lh2_energy_kwh: float

    upstream_pathway_cgh2_energy_kwh_per_kg: float
    upstream_pathway_lh2_energy_kwh_per_kg: float

    daily_upstream_pathway_cgh2_energy_kwh: float
    daily_upstream_pathway_lh2_energy_kwh: float

    upstream_energy_penalty_lh2_vs_cgh2_kwh_per_kg: float
    daily_upstream_energy_penalty_lh2_vs_cgh2_kwh: float


# ============================================================
# 2. INPUT VALIDATION
# ============================================================


def validate_positive(
    value: float,
    variable_name: str,
) -> None:
    """Check that an input is greater than zero."""

    if value <= 0:
        raise ValueError(
            f"{variable_name} must be greater than zero."
        )


def validate_non_negative(
    value: float,
    variable_name: str,
) -> None:
    """Check that an input is zero or greater."""

    if value < 0:
        raise ValueError(
            f"{variable_name} cannot be negative."
        )


def validate_operating_hours(
    operating_hours_per_day: float,
    variable_name: str,
) -> None:
    """Check that daily operating hours are physically valid."""

    validate_positive(
        operating_hours_per_day,
        variable_name,
    )

    if operating_hours_per_day > config.HOURS_PER_DAY:
        raise ValueError(
            f"{variable_name} cannot exceed "
            f"{config.HOURS_PER_DAY:.0f} hours per day."
        )


# ============================================================
# 3. GENERAL ENERGY FUNCTIONS
# ============================================================


def calculate_daily_energy_kwh(
    daily_h2_demand_kg: float,
    specific_energy_kwh_per_kg: float,
) -> float:
    """Calculate daily energy from hydrogen demand and specific energy."""

    validate_positive(
        daily_h2_demand_kg,
        "daily_h2_demand_kg",
    )

    validate_non_negative(
        specific_energy_kwh_per_kg,
        "specific_energy_kwh_per_kg",
    )

    return (
        daily_h2_demand_kg
        * specific_energy_kwh_per_kg
    )


def calculate_annual_energy_kwh(
    daily_energy_kwh: float,
) -> float:
    """Convert daily electricity use into annual electricity use."""

    validate_non_negative(
        daily_energy_kwh,
        "daily_energy_kwh",
    )

    return (
        daily_energy_kwh
        * config.DAYS_PER_YEAR
    )


def calculate_average_power_kw(
    daily_energy_kwh: float,
    operating_hours_per_day: float,
) -> float:
    """Calculate average electrical power over the operating window."""

    validate_non_negative(
        daily_energy_kwh,
        "daily_energy_kwh",
    )

    validate_operating_hours(
        operating_hours_per_day,
        "operating_hours_per_day",
    )

    return (
        daily_energy_kwh
        / operating_hours_per_day
    )


def round_up_to_step(
    value: float,
    step: float,
) -> float:
    """Round an equipment rating upward to the selected step."""

    validate_positive(
        value,
        "value",
    )

    validate_positive(
        step,
        "step",
    )

    return (
        math.ceil(value / step)
        * step
    )


# ============================================================
# 4. SUPPLY-MODE HANDLING
# ============================================================


def validate_lh2_supply_mode(
    supply_mode: str,
) -> None:
    """
    Check that the selected supply mode represents delivered LH2.

    I accept both the short technical identifier and the descriptive
    identifier used in the updated independent-pathway configuration.
    """

    accepted_modes = {
        "off_site_liquefied_delivery",
        (
            "dedicated_electrolysis_"
            "off_site_liquefaction_and_delivery"
        ),
    }

    if supply_mode not in accepted_modes:
        accepted_text = ", ".join(
            sorted(accepted_modes)
        )

        raise ValueError(
            "Unsupported LH2_SUPPLY_MODE. "
            f"Use one of the following values: {accepted_text}."
        )


# ============================================================
# 5. CGH2 CONDITIONING
# ============================================================


def calculate_cgh2_conditioning(
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
    compression_energy_kwh_per_kg: float = (
        config.CGH2_COMPRESSION_ENERGY_KWH_PER_KG
    ),
    precooling_energy_kwh_per_kg: float = (
        config.CGH2_PRECOOLING_ENERGY_KWH_PER_KG
    ),
    compressor_available_hours_per_day: float = (
        config.COMPRESSOR_AVAILABLE_HOURS_PER_DAY
    ),
    compressor_effective_hours_per_day: float = (
        config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
    ),
    precooling_operating_hours_per_day: float = (
        config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
    ),
) -> CGH2ConditioningResult:
    """
    Calculate CGH2 compression and pre-cooling energy.

    Base case:
        compression = 3.00 kWh/kg
        pre-cooling = 0.30 kWh/kg
        total = 3.30 kWh/kg
    """

    validate_positive(
        daily_h2_demand_kg,
        "daily_h2_demand_kg",
    )

    validate_non_negative(
        compression_energy_kwh_per_kg,
        "compression_energy_kwh_per_kg",
    )

    validate_non_negative(
        precooling_energy_kwh_per_kg,
        "precooling_energy_kwh_per_kg",
    )

    validate_operating_hours(
        precooling_operating_hours_per_day,
        "precooling_operating_hours_per_day",
    )

    compressor_result = size_compressor(
        daily_h2_demand_kg=(
            daily_h2_demand_kg
        ),
        available_hours_per_day=(
            compressor_available_hours_per_day
        ),
        effective_full_load_hours_per_day=(
            compressor_effective_hours_per_day
        ),
        compression_energy_kwh_per_kg=(
            compression_energy_kwh_per_kg
        ),
        inlet_pressure_bar=(
            config.COMPRESSOR_INLET_PRESSURE_BAR
        ),
        outlet_pressure_bar=(
            config.COMPRESSOR_OUTLET_PRESSURE_BAR
        ),
        design_margin_fraction=(
            config.COMPRESSOR_DESIGN_MARGIN_FRACTION
        ),
        rounding_step_kw=(
            config.COMPRESSOR_ROUNDING_STEP_KW
        ),
    )

    total_specific_energy = (
        compression_energy_kwh_per_kg
        + precooling_energy_kwh_per_kg
    )

    daily_compression_energy = (
        compressor_result.daily_compression_energy_kwh
    )

    daily_precooling_energy = (
        calculate_daily_energy_kwh(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            ),
            specific_energy_kwh_per_kg=(
                precooling_energy_kwh_per_kg
            ),
        )
    )

    daily_total_energy = (
        daily_compression_energy
        + daily_precooling_energy
    )

    annual_compression_energy = (
        compressor_result.annual_compression_energy_kwh
    )

    annual_precooling_energy = (
        calculate_annual_energy_kwh(
            daily_precooling_energy
        )
    )

    annual_total_energy = (
        calculate_annual_energy_kwh(
            daily_total_energy
        )
    )

    precooling_power = (
        calculate_average_power_kw(
            daily_energy_kwh=(
                daily_precooling_energy
            ),
            operating_hours_per_day=(
                precooling_operating_hours_per_day
            ),
        )
    )

    combined_calculated_power = (
        compressor_result.calculated_compressor_power_kw
        + precooling_power
    )

    combined_selected_power = (
        round_up_to_step(
            value=(
                compressor_result.selected_compressor_power_kw
                + precooling_power
            ),
            step=1.0,
        )
    )

    return CGH2ConditioningResult(
        daily_h2_demand_kg=float(
            daily_h2_demand_kg
        ),
        compression_energy_kwh_per_kg=float(
            compression_energy_kwh_per_kg
        ),
        precooling_energy_kwh_per_kg=float(
            precooling_energy_kwh_per_kg
        ),
        total_conditioning_energy_kwh_per_kg=float(
            total_specific_energy
        ),
        daily_compression_energy_kwh=float(
            daily_compression_energy
        ),
        daily_precooling_energy_kwh=float(
            daily_precooling_energy
        ),
        daily_total_conditioning_energy_kwh=float(
            daily_total_energy
        ),
        annual_compression_energy_kwh=float(
            annual_compression_energy
        ),
        annual_precooling_energy_kwh=float(
            annual_precooling_energy
        ),
        annual_total_conditioning_energy_kwh=float(
            annual_total_energy
        ),
        calculated_compressor_power_kw=float(
            compressor_result.calculated_compressor_power_kw
        ),
        compressor_power_with_margin_kw=float(
            compressor_result.compressor_power_with_margin_kw
        ),
        selected_compressor_power_kw=float(
            compressor_result.selected_compressor_power_kw
        ),
        precooling_operating_hours_per_day=float(
            precooling_operating_hours_per_day
        ),
        precooling_power_kw=float(
            precooling_power
        ),
        combined_calculated_power_kw=float(
            combined_calculated_power
        ),
        combined_selected_power_kw=float(
            combined_selected_power
        ),
        compressor_result=compressor_result,
    )


# ============================================================
# 6. LH2 CONDITIONING
# ============================================================


def calculate_lh2_conditioning(
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
    liquefaction_energy_kwh_per_kg: float = (
        config.LH2_LIQUEFACTION_ENERGY_KWH_PER_KG
    ),
    pump_transfer_energy_kwh_per_kg: float = (
        config.LH2_PUMP_TRANSFER_ENERGY_KWH_PER_KG
    ),
    onsite_transfer_operating_hours_per_day: float = (
        config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
    ),
    upstream_equivalent_hours_per_day: float = (
        config.HOURS_PER_DAY
    ),
) -> LH2ConditioningResult:
    """
    Calculate liquefaction and cryogenic transfer energy.

    Base case:
        upstream liquefaction = 11.00 kWh/kg
        local pump transfer = 0.30 kWh/kg
        total pathway = 11.30 kWh/kg
    """

    validate_lh2_supply_mode(
        config.LH2_SUPPLY_MODE
    )

    validate_positive(
        daily_h2_demand_kg,
        "daily_h2_demand_kg",
    )

    validate_non_negative(
        liquefaction_energy_kwh_per_kg,
        "liquefaction_energy_kwh_per_kg",
    )

    validate_non_negative(
        pump_transfer_energy_kwh_per_kg,
        "pump_transfer_energy_kwh_per_kg",
    )

    validate_operating_hours(
        onsite_transfer_operating_hours_per_day,
        "onsite_transfer_operating_hours_per_day",
    )

    validate_operating_hours(
        upstream_equivalent_hours_per_day,
        "upstream_equivalent_hours_per_day",
    )

    total_specific_energy = (
        liquefaction_energy_kwh_per_kg
        + pump_transfer_energy_kwh_per_kg
    )

    daily_liquefaction_energy = (
        calculate_daily_energy_kwh(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            ),
            specific_energy_kwh_per_kg=(
                liquefaction_energy_kwh_per_kg
            ),
        )
    )

    daily_transfer_energy = (
        calculate_daily_energy_kwh(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            ),
            specific_energy_kwh_per_kg=(
                pump_transfer_energy_kwh_per_kg
            ),
        )
    )

    daily_total_energy = (
        daily_liquefaction_energy
        + daily_transfer_energy
    )

    annual_liquefaction_energy = (
        calculate_annual_energy_kwh(
            daily_liquefaction_energy
        )
    )

    annual_transfer_energy = (
        calculate_annual_energy_kwh(
            daily_transfer_energy
        )
    )

    annual_total_energy = (
        calculate_annual_energy_kwh(
            daily_total_energy
        )
    )

    transfer_power = (
        calculate_average_power_kw(
            daily_energy_kwh=(
                daily_transfer_energy
            ),
            operating_hours_per_day=(
                onsite_transfer_operating_hours_per_day
            ),
        )
    )

    liquefaction_equivalent_power = (
        calculate_average_power_kw(
            daily_energy_kwh=(
                daily_liquefaction_energy
            ),
            operating_hours_per_day=(
                upstream_equivalent_hours_per_day
            ),
        )
    )

    total_equivalent_power = (
        calculate_average_power_kw(
            daily_energy_kwh=(
                daily_total_energy
            ),
            operating_hours_per_day=(
                upstream_equivalent_hours_per_day
            ),
        )
    )

    return LH2ConditioningResult(
        daily_h2_demand_kg=float(
            daily_h2_demand_kg
        ),
        supply_mode=str(
            config.LH2_SUPPLY_MODE
        ),
        upstream_liquefaction_energy_kwh_per_kg=float(
            liquefaction_energy_kwh_per_kg
        ),
        onsite_transfer_energy_kwh_per_kg=float(
            pump_transfer_energy_kwh_per_kg
        ),
        total_pathway_energy_kwh_per_kg=float(
            total_specific_energy
        ),
        daily_upstream_liquefaction_energy_kwh=float(
            daily_liquefaction_energy
        ),
        daily_onsite_transfer_energy_kwh=float(
            daily_transfer_energy
        ),
        daily_total_pathway_energy_kwh=float(
            daily_total_energy
        ),
        annual_upstream_liquefaction_energy_kwh=float(
            annual_liquefaction_energy
        ),
        annual_onsite_transfer_energy_kwh=float(
            annual_transfer_energy
        ),
        annual_total_pathway_energy_kwh=float(
            annual_total_energy
        ),
        onsite_transfer_operating_hours_per_day=float(
            onsite_transfer_operating_hours_per_day
        ),
        onsite_transfer_power_kw=float(
            transfer_power
        ),
        upstream_equivalent_power_kw=float(
            liquefaction_equivalent_power
        ),
        total_pathway_equivalent_power_kw=float(
            total_equivalent_power
        ),
    )


# ============================================================
# 7. PATHWAY COMPARISON
# ============================================================


def compare_conditioning_pathways(
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
) -> ConditioningComparisonResult:
    """Compare CGH2 and LH2 using local and full-pathway boundaries."""

    cgh2_result = (
        calculate_cgh2_conditioning(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            )
        )
    )

    lh2_result = (
        calculate_lh2_conditioning(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            )
        )
    )

    onsite_cgh2_specific = (
        cgh2_result
        .total_conditioning_energy_kwh_per_kg
    )

    onsite_lh2_specific = (
        lh2_result
        .onsite_transfer_energy_kwh_per_kg
    )

    daily_onsite_cgh2 = (
        cgh2_result
        .daily_total_conditioning_energy_kwh
    )

    daily_onsite_lh2 = (
        lh2_result
        .daily_onsite_transfer_energy_kwh
    )

    full_cgh2_specific = (
        config.ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
        + cgh2_result
        .total_conditioning_energy_kwh_per_kg
    )

    full_lh2_specific = (
        config.ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
        + lh2_result
        .total_pathway_energy_kwh_per_kg
    )

    daily_full_cgh2 = (
        calculate_daily_energy_kwh(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            ),
            specific_energy_kwh_per_kg=(
                full_cgh2_specific
            ),
        )
    )

    daily_full_lh2 = (
        calculate_daily_energy_kwh(
            daily_h2_demand_kg=(
                daily_h2_demand_kg
            ),
            specific_energy_kwh_per_kg=(
                full_lh2_specific
            ),
        )
    )

    specific_penalty = (
        full_lh2_specific
        - full_cgh2_specific
    )

    daily_penalty = (
        daily_full_lh2
        - daily_full_cgh2
    )

    return ConditioningComparisonResult(
        daily_h2_demand_kg=float(
            daily_h2_demand_kg
        ),
        cgh2=cgh2_result,
        lh2=lh2_result,
        onsite_cgh2_energy_kwh_per_kg=float(
            onsite_cgh2_specific
        ),
        onsite_lh2_energy_kwh_per_kg=float(
            onsite_lh2_specific
        ),
        daily_onsite_cgh2_energy_kwh=float(
            daily_onsite_cgh2
        ),
        daily_onsite_lh2_energy_kwh=float(
            daily_onsite_lh2
        ),
        upstream_pathway_cgh2_energy_kwh_per_kg=float(
            full_cgh2_specific
        ),
        upstream_pathway_lh2_energy_kwh_per_kg=float(
            full_lh2_specific
        ),
        daily_upstream_pathway_cgh2_energy_kwh=float(
            daily_full_cgh2
        ),
        daily_upstream_pathway_lh2_energy_kwh=float(
            daily_full_lh2
        ),
        upstream_energy_penalty_lh2_vs_cgh2_kwh_per_kg=float(
            specific_penalty
        ),
        daily_upstream_energy_penalty_lh2_vs_cgh2_kwh=float(
            daily_penalty
        ),
    )


# ============================================================
# 8. PRINTING
# ============================================================


def print_conditioning_summary(
    result: ConditioningComparisonResult,
) -> None:
    """Print the conditioning-energy results."""

    print("\n" + "=" * 72)
    print("HYDROGEN CONDITIONING MODEL")
    print("CGH2 versus LH2")
    print("=" * 72)

    print(
        f"Design daily H2 demand:          "
        f"{result.daily_h2_demand_kg:.2f} kg H2/day"
    )

    print("\nCGH2 pathway")
    print("-" * 72)

    print(
        f"Compression electricity:         "
        f"{result.cgh2.compression_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Pre-cooling electricity:         "
        f"{result.cgh2.precooling_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Total conditioning energy:       "
        f"{result.cgh2.total_conditioning_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Daily conditioning energy:       "
        f"{result.cgh2.daily_total_conditioning_energy_kwh:.2f} "
        f"kWh/day"
    )

    print(
        f"Annual conditioning energy:      "
        f"{result.cgh2.annual_total_conditioning_energy_kwh:,.2f} "
        f"kWh/year"
    )

    print(
        f"Selected compressor power:       "
        f"{result.cgh2.selected_compressor_power_kw:.2f} kW"
    )

    print(
        f"Pre-cooling power:               "
        f"{result.cgh2.precooling_power_kw:.3f} kW"
    )

    print("\nLH2 pathway")
    print("-" * 72)

    print(
        f"Supply mode:                     "
        f"{result.lh2.supply_mode}"
    )

    print(
        f"Liquefaction electricity:        "
        f"{result.lh2.upstream_liquefaction_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Pump and transfer electricity:   "
        f"{result.lh2.onsite_transfer_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Total pathway energy:            "
        f"{result.lh2.total_pathway_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"Daily pathway energy:            "
        f"{result.lh2.daily_total_pathway_energy_kwh:.2f} "
        f"kWh/day"
    )

    print(
        f"Annual pathway energy:           "
        f"{result.lh2.annual_total_pathway_energy_kwh:,.2f} "
        f"kWh/year"
    )

    print(
        f"Pump and transfer power:         "
        f"{result.lh2.onsite_transfer_power_kw:.3f} kW"
    )

    print("\nEnergy comparison")
    print("-" * 72)

    print(
        f"CGH2 local conditioning:         "
        f"{result.onsite_cgh2_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"LH2 local conditioning:          "
        f"{result.onsite_lh2_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"CGH2 full-pathway benchmark:     "
        f"{result.upstream_pathway_cgh2_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"LH2 full-pathway benchmark:      "
        f"{result.upstream_pathway_lh2_energy_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )

    print(
        f"LH2 energy penalty:              "
        f"{result.upstream_energy_penalty_lh2_vs_cgh2_kwh_per_kg:.2f} "
        f"kWh/kg H2"
    )


# ============================================================
# 9. VALIDATION
# ============================================================


def print_conditioning_validation(
    result: ConditioningComparisonResult,
) -> bool:
    """Check the calculated results against config.py."""

    checks = {
        "CGH2 specific conditioning energy": math.isclose(
            result.cgh2
            .total_conditioning_energy_kwh_per_kg,
            config
            .CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "CGH2 daily conditioning energy": math.isclose(
            result.cgh2
            .daily_total_conditioning_energy_kwh,
            config
            .EXPECTED_CGH2_DAILY_CONDITIONING_ENERGY_KWH,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "CGH2 annual conditioning energy": math.isclose(
            result.cgh2
            .annual_total_conditioning_energy_kwh,
            config
            .EXPECTED_CGH2_ANNUAL_CONDITIONING_ENERGY_KWH,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 daily liquefaction energy": math.isclose(
            result.lh2
            .daily_upstream_liquefaction_energy_kwh,
            config
            .EXPECTED_LH2_UPSTREAM_ENERGY_KWH_PER_DAY,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 daily transfer energy": math.isclose(
            result.lh2
            .daily_onsite_transfer_energy_kwh,
            config
            .EXPECTED_LH2_ONSITE_ENERGY_KWH_PER_DAY,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 total daily pathway energy": math.isclose(
            result.lh2
            .daily_total_pathway_energy_kwh,
            config
            .EXPECTED_LH2_TOTAL_PATHWAY_ENERGY_KWH_PER_DAY,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
    }

    print("\nCONDITIONING VALIDATION")
    print("-" * 72)

    for check_name, passed in checks.items():
        status = "PASS" if passed else "FAIL"
        print(
            f"{check_name:<56}"
            f"{status}"
        )

    all_checks_passed = all(
        checks.values()
    )

    print("-" * 72)

    if all_checks_passed:
        print(
            "Conditioning validation completed successfully."
        )
    else:
        print(
            "Conditioning validation failed. "
            "Check config.py, compressor.py and conditioning.py."
        )

    return all_checks_passed


# ============================================================
# 10. MODULE RUNNER
# ============================================================


def run_conditioning_model() -> ConditioningComparisonResult:
    """Run the conditioning model and print the validation results."""

    result = compare_conditioning_pathways()

    print_conditioning_summary(
        result
    )

    validation_passed = (
        print_conditioning_validation(
            result
        )
    )

    if not validation_passed:
        raise RuntimeError(
            "Conditioning-model validation failed."
        )

    return result


if __name__ == "__main__":
    run_conditioning_model()