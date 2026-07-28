"""
modules/cost_model.py

Two-pathway cost model for my green hydrogen bunkering hub study.

The model treats the alternatives as independent systems:

PATH A — CGH2
    Dedicated PEM electrolysis, gas cleaning, compression, 350-bar
    storage, pre-cooling and bunkering.

PATH B — LH2
    Dedicated PEM electrolysis, off-site liquefaction, cryogenic
    delivery, LH2 storage, pump transfer and bunkering.

No CAPEX or OPEX is shared between the pathways. The full levelized
cost of bunkering is calculated as:

    LCOB = (annualised CAPEX + total annual OPEX) / annual H2 throughput

Electrolyser electricity is included in both pathways. Straight-line
depreciation is reported for reference only and is not added to LCOB.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

from types import ModuleType
from typing import Any

import config as cfg


Number = int | float
ResultDict = dict[str, Any]


# ============================================================
# 1. BASIC VALIDATION AND FINANCIAL FUNCTIONS
# ============================================================


def _validate_non_negative(
    value: Number,
    name: str,
) -> None:
    """Check that a numerical input is zero or greater."""

    if value < 0:
        raise ValueError(f"{name} cannot be negative.")


def _validate_positive(
    value: Number,
    name: str,
) -> None:
    """Check that a numerical input is greater than zero."""

    if value <= 0:
        raise ValueError(f"{name} must be greater than zero.")


def calculate_annualised_capex(
    total_capex: float,
    crf: float,
) -> float:
    """Calculate annualised CAPEX as total CAPEX multiplied by CRF."""

    _validate_non_negative(total_capex, "total_capex")
    _validate_positive(crf, "crf")

    return total_capex * crf


def calculate_depreciation(
    total_capex: float,
    lifetime: int,
) -> float:
    """Calculate straight-line depreciation for reference reporting."""

    _validate_non_negative(total_capex, "total_capex")
    _validate_positive(lifetime, "lifetime")

    return total_capex / lifetime


def calculate_lcob(
    annualised_capex: float,
    total_opex: float,
    annual_h2_kg: float,
) -> float:
    """Calculate LCOB from annualised CAPEX, OPEX and H2 throughput."""

    _validate_non_negative(
        annualised_capex,
        "annualised_capex",
    )
    _validate_non_negative(
        total_opex,
        "total_opex",
    )
    _validate_positive(
        annual_h2_kg,
        "annual_h2_kg",
    )

    return (
        annualised_capex
        + total_opex
    ) / annual_h2_kg


# ============================================================
# 2. PATH A — CGH2 CAPEX
# ============================================================


def calculate_capex_cgh2(
    config_module: ModuleType = cfg,
) -> ResultDict:
    """
    Calculate total CAPEX for PATH A — CGH2.

    EPC and contingency are each applied once to the sum of equipment
    items A1-A6. I use the installed 440.8 kg storage capacity rather
    than the 420 kg design requirement.
    """

    equipment = dict(
        config_module.CAPEX_A
    )

    equipment_subtotal = sum(
        float(value)
        for value in equipment.values()
    )

    epc = (
        equipment_subtotal
        * config_module.EPC_RATE
    )

    contingency = (
        equipment_subtotal
        * config_module.CONTINGENCY_RATE
    )

    total_capex = (
        equipment_subtotal
        + epc
        + contingency
    )

    annualised_capex = calculate_annualised_capex(
        total_capex=total_capex,
        crf=config_module.CRF,
    )

    depreciation = calculate_depreciation(
        total_capex=total_capex,
        lifetime=config_module.LIFETIME_YEARS,
    )

    return {
        "pathway": "CGH2",
        "A1_electrolyser_eur": (
            equipment["A1_electrolyser_eur"]
        ),
        "A2_cgh2_storage_eur": (
            equipment["A2_cgh2_storage_eur"]
        ),
        "A3_compressor_eur": (
            equipment["A3_compressor_eur"]
        ),
        "A4_dispenser_eur": (
            equipment["A4_dispenser_eur"]
        ),
        "A5_gas_cleaning_eur": (
            equipment["A5_gas_cleaning_eur"]
        ),
        "A6_transformer_grid_eur": (
            equipment["A6_transformer_grid_eur"]
        ),
        "equipment_subtotal_eur": (
            equipment_subtotal
        ),
        "A7_epc_eur": epc,
        "A8_contingency_eur": contingency,
        "total_capex_eur": total_capex,
        "annualised_capex_eur_per_year": (
            annualised_capex
        ),
        "depreciation_eur_per_year": (
            depreciation
        ),
    }


# ============================================================
# 3. PATH B — LH2 CAPEX
# ============================================================


def calculate_capex_lh2(
    config_module: ModuleType = cfg,
) -> ResultDict:
    """
    Calculate total CAPEX for PATH B — LH2.

    EPC and contingency are each applied once to the sum of equipment
    items B1-B6. Path B owns a separate electrolyser, gas-cleaning
    unit, transformer and dispenser.
    """

    equipment = dict(
        config_module.CAPEX_B
    )

    equipment_subtotal = sum(
        float(value)
        for value in equipment.values()
    )

    epc = (
        equipment_subtotal
        * config_module.EPC_RATE
    )

    contingency = (
        equipment_subtotal
        * config_module.CONTINGENCY_RATE
    )

    total_capex = (
        equipment_subtotal
        + epc
        + contingency
    )

    annualised_capex = calculate_annualised_capex(
        total_capex=total_capex,
        crf=config_module.CRF,
    )

    depreciation = calculate_depreciation(
        total_capex=total_capex,
        lifetime=config_module.LIFETIME_YEARS,
    )

    return {
        "pathway": "LH2",
        "B1_electrolyser_eur": (
            equipment["B1_electrolyser_eur"]
        ),
        "B2_lh2_tank_eur": (
            equipment["B2_lh2_tank_eur"]
        ),
        "B3_cryogenic_pump_eur": (
            equipment["B3_cryogenic_pump_eur"]
        ),
        "B4_dispenser_eur": (
            equipment["B4_dispenser_eur"]
        ),
        "B5_gas_cleaning_eur": (
            equipment["B5_gas_cleaning_eur"]
        ),
        "B6_transformer_grid_eur": (
            equipment["B6_transformer_grid_eur"]
        ),
        "equipment_subtotal_eur": (
            equipment_subtotal
        ),
        "B7_epc_eur": epc,
        "B8_contingency_eur": contingency,
        "total_capex_eur": total_capex,
        "annualised_capex_eur_per_year": (
            annualised_capex
        ),
        "depreciation_eur_per_year": (
            depreciation
        ),
    }


# ============================================================
# 4. PATH A — CGH2 OPEX
# ============================================================


def calculate_opex_cgh2(
    config_module: ModuleType,
    capex_cgh2: ResultDict,
) -> ResultDict:
    """
    Calculate annual OPEX for PATH A — CGH2.

    The full LCOB boundary includes electrolyser electricity.
    All items A9-A18 are calculated separately.
    """

    annual_h2 = (
        config_module.ANNUAL_H2_KG
    )

    electricity_price = (
        config_module.ELECTRICITY_PRICE
    )

    electrolyser_electricity = (
        annual_h2
        * config_module.ELECTROLYSER_SPECIFIC_ENERGY
        * electricity_price
    )

    compression_electricity = (
        annual_h2
        * config_module.COMPRESSION_SPECIFIC_ENERGY
        * electricity_price
    )

    precooling_electricity = (
        annual_h2
        * config_module.PRECOOLING_SPECIFIC_ENERGY
        * electricity_price
    )

    electrolyser_om = (
        capex_cgh2["A1_electrolyser_eur"]
        * config_module.OM_ELECTROLYSER_RATE
    )

    storage_compressor_om = (
        capex_cgh2["A2_cgh2_storage_eur"]
        + capex_cgh2["A3_compressor_eur"]
    ) * config_module.OM_STORAGE_COMPRESSOR_RATE

    stack_replacement = (
        capex_cgh2["A1_electrolyser_eur"]
        * config_module.STACK_REPLACEMENT_FRACTION
        / config_module.LIFETIME_YEARS
    )

    water = (
        annual_h2
        * config_module.WATER_USE
        * config_module.WATER_PRICE
    )

    nitrogen = (
        config_module.NITROGEN_COST_FULL
    )

    boiloff = 0.0
    truck_logistics = 0.0

    opex_items = {
        "A9_electrolyser_electricity_eur_per_year": (
            electrolyser_electricity
        ),
        "A10_compression_electricity_eur_per_year": (
            compression_electricity
        ),
        "A11_precooling_electricity_eur_per_year": (
            precooling_electricity
        ),
        "A12_electrolyser_om_eur_per_year": (
            electrolyser_om
        ),
        "A13_storage_compressor_om_eur_per_year": (
            storage_compressor_om
        ),
        "A14_stack_replacement_eur_per_year": (
            stack_replacement
        ),
        "A15_water_eur_per_year": water,
        "A16_nitrogen_eur_per_year": nitrogen,
        "A17_boiloff_eur_per_year": boiloff,
        "A18_truck_logistics_eur_per_year": (
            truck_logistics
        ),
    }

    total_opex = sum(
        opex_items.values()
    )

    return {
        "pathway": "CGH2",
        **opex_items,
        "total_opex_eur_per_year": (
            total_opex
        ),
    }


# ============================================================
# 5. PATH B — LH2 OPEX
# ============================================================


def calculate_opex_lh2(
    config_module: ModuleType,
    capex_lh2: ResultDict,
) -> ResultDict:
    """
    Calculate annual OPEX for PATH B — LH2.

    The full LCOB boundary includes electrolyser electricity.
    Pumping, off-site liquefaction and truck delivery are kept as
    separate line items.
    """

    annual_h2 = (
        config_module.ANNUAL_H2_KG
    )

    electricity_price = (
        config_module.ELECTRICITY_PRICE
    )

    electrolyser_electricity = (
        annual_h2
        * config_module.ELECTROLYSER_SPECIFIC_ENERGY
        * electricity_price
    )

    pump_electricity = (
        annual_h2
        * config_module.PUMP_TRANSFER_SPECIFIC_ENERGY
        * electricity_price
    )

    liquefaction_electricity = (
        annual_h2
        * config_module.LIQUEFACTION_SPECIFIC_ENERGY
        * electricity_price
    )

    electrolyser_om = (
        capex_lh2["B1_electrolyser_eur"]
        * config_module.OM_ELECTROLYSER_RATE
    )

    tank_pump_om = (
        capex_lh2["B2_lh2_tank_eur"]
        + capex_lh2["B3_cryogenic_pump_eur"]
    ) * config_module.OM_TANK_PUMP_RATE

    stack_replacement = (
        capex_lh2["B1_electrolyser_eur"]
        * config_module.STACK_REPLACEMENT_FRACTION
        / config_module.LIFETIME_YEARS
    )

    water = (
        annual_h2
        * config_module.WATER_USE
        * config_module.WATER_PRICE
    )

    nitrogen = (
        config_module.NITROGEN_COST_FULL
    )

    boiloff = (
        config_module
        .LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
        * config_module.BOILOFF_RATE
        * config_module.DAYS_PER_YEAR
        * config_module.BOILOFF_REPLACEMENT_COST
    )

    truck_delivery = (
        annual_h2
        * config_module.LH2_TRANSPORT_COST
    )

    opex_items = {
        "B9_electrolyser_electricity_eur_per_year": (
            electrolyser_electricity
        ),
        "B10_pump_electricity_eur_per_year": (
            pump_electricity
        ),
        "B11_liquefaction_electricity_eur_per_year": (
            liquefaction_electricity
        ),
        "B12_electrolyser_om_eur_per_year": (
            electrolyser_om
        ),
        "B13_tank_pump_om_eur_per_year": (
            tank_pump_om
        ),
        "B14_stack_replacement_eur_per_year": (
            stack_replacement
        ),
        "B15_water_eur_per_year": water,
        "B16_nitrogen_eur_per_year": nitrogen,
        "B17_boiloff_eur_per_year": boiloff,
        "B18_truck_delivery_eur_per_year": (
            truck_delivery
        ),
    }

    total_opex = sum(
        opex_items.values()
    )

    return {
        "pathway": "LH2",
        **opex_items,
        "total_opex_eur_per_year": (
            total_opex
        ),
    }


# ============================================================
# 6. VALIDATION
# ============================================================


def validate_results(
    lcob_cgh2: float,
    lcob_lh2: float,
    config_module: ModuleType = cfg,
) -> ResultDict:
    """
    Validate calculated values against literature ranges and targets.

    I compare the calculated LCOB values to the plausible literature
    range and calculate the percentage deviation from the final targets.
    """

    cgh2_diff_pct = (
        (
            lcob_cgh2
            - config_module.LCOB_CGH2_TARGET
        )
        / config_module.LCOB_CGH2_TARGET
        * 100.0
    )

    lh2_diff_pct = (
        (
            lcob_lh2
            - config_module.LCOB_LH2_TARGET
        )
        / config_module.LCOB_LH2_TARGET
        * 100.0
    )

    cgh2_in_plausible_range = (
        config_module.LCOB_MIN_PLAUSIBLE
        <= lcob_cgh2
        <= config_module.LCOB_MAX_PLAUSIBLE
    )

    lh2_in_plausible_range = (
        config_module.LCOB_MIN_PLAUSIBLE
        <= lcob_lh2
        <= config_module.LCOB_MAX_PLAUSIBLE
    )

    cgh2_in_expected_range = (
        config_module.LCOB_PATHWAY_EXPECTED_MIN
        <= lcob_cgh2
        <= config_module.LCOB_PATHWAY_EXPECTED_MAX
    )

    lh2_in_expected_range = (
        config_module.LCOB_PATHWAY_EXPECTED_MIN
        <= lcob_lh2
        <= config_module.LCOB_PATHWAY_EXPECTED_MAX
    )

    cgh2_target_ok = (
        abs(cgh2_diff_pct)
        <= config_module.LCOB_TARGET_TOLERANCE_PCT
    )

    lh2_target_ok = (
        abs(lh2_diff_pct)
        <= config_module.LCOB_TARGET_TOLERANCE_PCT
    )

    warnings: list[str] = []

    if not cgh2_in_plausible_range:
        warnings.append(
            "Calculated CGH2 LCOB is outside "
            "the 15-40 EUR/kg plausible range."
        )

    if not lh2_in_plausible_range:
        warnings.append(
            "Calculated LH2 LCOB is outside "
            "the 15-40 EUR/kg plausible range."
        )

    if not cgh2_in_expected_range:
        warnings.append(
            "Calculated CGH2 LCOB is outside "
            "the 20-30 EUR/kg pathway range."
        )

    if not lh2_in_expected_range:
        warnings.append(
            "Calculated LH2 LCOB is outside "
            "the 20-30 EUR/kg pathway range."
        )

    if not cgh2_target_ok:
        warnings.append(
            "Calculated CGH2 LCOB differs from "
            "the target by more than 1%."
        )

    if not lh2_target_ok:
        warnings.append(
            "Calculated LH2 LCOB differs from "
            "the target by more than 1%."
        )

    return {
        "lcob_cgh2_ok": (
            cgh2_in_plausible_range
            and cgh2_in_expected_range
        ),
        "lcob_lh2_ok": (
            lh2_in_plausible_range
            and lh2_in_expected_range
        ),
        "lcob_cgh2_target_ok": (
            cgh2_target_ok
        ),
        "lcob_lh2_target_ok": (
            lh2_target_ok
        ),
        "lcob_cgh2_diff_pct": (
            cgh2_diff_pct
        ),
        "lcob_lh2_diff_pct": (
            lh2_diff_pct
        ),
        "warnings": warnings,
    }


# ============================================================
# 7. PRINTING
# ============================================================


def _money(
    value: float,
) -> str:
    """Format a monetary value for the result table."""

    return f"{value:,.2f}"


def _print_results_table(
    results: ResultDict,
) -> None:
    """Print both pathway results side by side."""

    cgh2_capex = (
        results["cgh2"]["capex"]
    )

    lh2_capex = (
        results["lh2"]["capex"]
    )

    cgh2_opex = (
        results["cgh2"]["opex"]
    )

    lh2_opex = (
        results["lh2"]["opex"]
    )

    validation = (
        results["validation"]
    )

    width_metric = 34
    width_value = 20

    line = (
        "+"
        + "-" * width_metric
        + "+"
        + "-" * width_value
        + "+"
        + "-" * width_value
        + "+"
    )

    def row(
        label: str,
        cgh2_value: str,
        lh2_value: str,
    ) -> None:
        """Print one row in the comparison table."""

        print(
            f"|{label:<{width_metric}}"
            f"|{cgh2_value:>{width_value}}"
            f"|{lh2_value:>{width_value}}|"
        )

    cgh2_lcob_text = (
        f"{results['cgh2']['lcob_eur_per_kg']:.2f}"
    )

    lh2_lcob_text = (
        f"{results['lh2']['lcob_eur_per_kg']:.2f}"
    )

    cgh2_target_text = (
        f"{cfg.LCOB_CGH2_TARGET:.2f}"
    )

    lh2_target_text = (
        f"{cfg.LCOB_LH2_TARGET:.2f}"
    )

    cgh2_deviation_text = (
        f"{validation['lcob_cgh2_diff_pct']:.2f}%"
    )

    lh2_deviation_text = (
        f"{validation['lcob_lh2_diff_pct']:.2f}%"
    )

    cgh2_range_text = (
        "YES"
        if validation["lcob_cgh2_ok"]
        else "NO"
    )

    lh2_range_text = (
        "YES"
        if validation["lcob_lh2_ok"]
        else "NO"
    )

    cgh2_target_status = (
        "PASS"
        if validation["lcob_cgh2_target_ok"]
        else "FAIL"
    )

    lh2_target_status = (
        "PASS"
        if validation["lcob_lh2_target_ok"]
        else "FAIL"
    )

    print(
        "\nGREEN H2 BUNKERING HUB "
        "— COST MODEL RESULTS (2026 EUR)"
    )

    print(line)

    row(
        "Metric",
        "CGH2 Pathway (A)",
        "LH2 Pathway (B)",
    )

    print(line)

    row(
        "Electrolyser CAPEX (EUR)",
        _money(
            cgh2_capex["A1_electrolyser_eur"]
        ),
        _money(
            lh2_capex["B1_electrolyser_eur"]
        ),
    )

    row(
        "Storage CAPEX (EUR)",
        _money(
            cgh2_capex["A2_cgh2_storage_eur"]
        ),
        _money(
            lh2_capex["B2_lh2_tank_eur"]
        ),
    )

    row(
        "Compressor/Pump CAPEX (EUR)",
        _money(
            cgh2_capex["A3_compressor_eur"]
        ),
        _money(
            lh2_capex["B3_cryogenic_pump_eur"]
        ),
    )

    row(
        "Dispenser CAPEX (EUR)",
        _money(
            cgh2_capex["A4_dispenser_eur"]
        ),
        _money(
            lh2_capex["B4_dispenser_eur"]
        ),
    )

    row(
        "Gas cleaning CAPEX (EUR)",
        _money(
            cgh2_capex["A5_gas_cleaning_eur"]
        ),
        _money(
            lh2_capex["B5_gas_cleaning_eur"]
        ),
    )

    row(
        "Transformer CAPEX (EUR)",
        _money(
            cgh2_capex["A6_transformer_grid_eur"]
        ),
        _money(
            lh2_capex["B6_transformer_grid_eur"]
        ),
    )

    row(
        "Equipment subtotal (EUR)",
        _money(
            cgh2_capex["equipment_subtotal_eur"]
        ),
        _money(
            lh2_capex["equipment_subtotal_eur"]
        ),
    )

    row(
        "EPC 15% (EUR)",
        _money(
            cgh2_capex["A7_epc_eur"]
        ),
        _money(
            lh2_capex["B7_epc_eur"]
        ),
    )

    row(
        "Contingency 15% (EUR)",
        _money(
            cgh2_capex["A8_contingency_eur"]
        ),
        _money(
            lh2_capex["B8_contingency_eur"]
        ),
    )

    row(
        "TOTAL CAPEX (EUR)",
        _money(
            cgh2_capex["total_capex_eur"]
        ),
        _money(
            lh2_capex["total_capex_eur"]
        ),
    )

    row(
        "Annualised CAPEX (EUR/yr)",
        _money(
            cgh2_capex[
                "annualised_capex_eur_per_year"
            ]
        ),
        _money(
            lh2_capex[
                "annualised_capex_eur_per_year"
            ]
        ),
    )

    row(
        "Depreciation (EUR/yr)",
        _money(
            cgh2_capex["depreciation_eur_per_year"]
        ),
        _money(
            lh2_capex["depreciation_eur_per_year"]
        ),
    )

    print(line)

    row(
        "Electrolyser electricity",
        _money(
            cgh2_opex[
                "A9_electrolyser_electricity_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B9_electrolyser_electricity_eur_per_year"
            ]
        ),
    )

    row(
        "Compression/Pump electricity",
        _money(
            cgh2_opex[
                "A10_compression_electricity_eur_per_year"
            ]
            + cgh2_opex[
                "A11_precooling_electricity_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B10_pump_electricity_eur_per_year"
            ]
        ),
    )

    row(
        "Liquefaction electricity",
        _money(0.0),
        _money(
            lh2_opex[
                "B11_liquefaction_electricity_eur_per_year"
            ]
        ),
    )

    row(
        "Electrolyser O&M",
        _money(
            cgh2_opex[
                "A12_electrolyser_om_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B12_electrolyser_om_eur_per_year"
            ]
        ),
    )

    row(
        "Storage/Tank O&M",
        _money(
            cgh2_opex[
                "A13_storage_compressor_om_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B13_tank_pump_om_eur_per_year"
            ]
        ),
    )

    row(
        "Stack replacement",
        _money(
            cgh2_opex[
                "A14_stack_replacement_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B14_stack_replacement_eur_per_year"
            ]
        ),
    )

    row(
        "Water",
        _money(
            cgh2_opex["A15_water_eur_per_year"]
        ),
        _money(
            lh2_opex["B15_water_eur_per_year"]
        ),
    )

    row(
        "Nitrogen",
        _money(
            cgh2_opex["A16_nitrogen_eur_per_year"]
        ),
        _money(
            lh2_opex["B16_nitrogen_eur_per_year"]
        ),
    )

    row(
        "Boil-off loss",
        _money(
            cgh2_opex["A17_boiloff_eur_per_year"]
        ),
        _money(
            lh2_opex["B17_boiloff_eur_per_year"]
        ),
    )

    row(
        "Truck delivery",
        _money(
            cgh2_opex[
                "A18_truck_logistics_eur_per_year"
            ]
        ),
        _money(
            lh2_opex[
                "B18_truck_delivery_eur_per_year"
            ]
        ),
    )

    row(
        "TOTAL OPEX (EUR/yr)",
        _money(
            cgh2_opex["total_opex_eur_per_year"]
        ),
        _money(
            lh2_opex["total_opex_eur_per_year"]
        ),
    )

    print(line)

    row(
        "TOTAL ANNUAL COST (EUR/yr)",
        _money(
            results["cgh2"][
                "total_annual_cost_eur_per_year"
            ]
        ),
        _money(
            results["lh2"][
                "total_annual_cost_eur_per_year"
            ]
        ),
    )

    row(
        "Annual H2 throughput (kg)",
        _money(
            results["annual_h2_kg"]
        ),
        _money(
            results["annual_h2_kg"]
        ),
    )

    row(
        "LCOB (EUR/kg H2)",
        cgh2_lcob_text,
        lh2_lcob_text,
    )

    print(line)

    row(
        "Target LCOB (EUR/kg)",
        cgh2_target_text,
        lh2_target_text,
    )

    row(
        "Deviation from target",
        cgh2_deviation_text,
        lh2_deviation_text,
    )

    row(
        "Within literature range",
        cgh2_range_text,
        lh2_range_text,
    )

    row(
        "Within target tolerance",
        cgh2_target_status,
        lh2_target_status,
    )

    print(line)


# ============================================================
# 8. FULL MODEL RUNNER
# ============================================================


def run_cost_model(
    config_module: ModuleType | None = None,
    print_summary: bool = True,
) -> ResultDict:
    """Run the complete independent two-pathway cost model."""

    active_config = (
        config_module
        or cfg
    )

    capex_cgh2 = calculate_capex_cgh2(
        active_config
    )

    capex_lh2 = calculate_capex_lh2(
        active_config
    )

    opex_cgh2 = calculate_opex_cgh2(
        active_config,
        capex_cgh2,
    )

    opex_lh2 = calculate_opex_lh2(
        active_config,
        capex_lh2,
    )

    lcob_cgh2 = calculate_lcob(
        annualised_capex=(
            capex_cgh2[
                "annualised_capex_eur_per_year"
            ]
        ),
        total_opex=(
            opex_cgh2[
                "total_opex_eur_per_year"
            ]
        ),
        annual_h2_kg=(
            active_config.ANNUAL_H2_KG
        ),
    )

    lcob_lh2 = calculate_lcob(
        annualised_capex=(
            capex_lh2[
                "annualised_capex_eur_per_year"
            ]
        ),
        total_opex=(
            opex_lh2[
                "total_opex_eur_per_year"
            ]
        ),
        annual_h2_kg=(
            active_config.ANNUAL_H2_KG
        ),
    )

    validation = validate_results(
        lcob_cgh2=lcob_cgh2,
        lcob_lh2=lcob_lh2,
        config_module=active_config,
    )

    results: ResultDict = {
        "cost_base_year": (
            active_config.COST_BASE_YEAR
        ),
        "currency": (
            active_config.CURRENCY
        ),
        "annual_h2_kg": (
            active_config.ANNUAL_H2_KG
        ),
        "electricity_price_eur_per_kwh": (
            active_config.ELECTRICITY_PRICE
        ),
        "discount_rate": (
            active_config.DISCOUNT_RATE
        ),
        "lifetime_years": (
            active_config.LIFETIME_YEARS
        ),
        "crf": (
            active_config.CRF
        ),
        "cgh2": {
            "capex": capex_cgh2,
            "opex": opex_cgh2,
            "total_annual_cost_eur_per_year": (
                capex_cgh2[
                    "annualised_capex_eur_per_year"
                ]
                + opex_cgh2[
                    "total_opex_eur_per_year"
                ]
            ),
            "lcob_eur_per_kg": (
                lcob_cgh2
            ),
        },
        "lh2": {
            "capex": capex_lh2,
            "opex": opex_lh2,
            "total_annual_cost_eur_per_year": (
                capex_lh2[
                    "annualised_capex_eur_per_year"
                ]
                + opex_lh2[
                    "total_opex_eur_per_year"
                ]
            ),
            "lcob_eur_per_kg": (
                lcob_lh2
            ),
        },
        "validation": validation,
    }

    if print_summary:
        _print_results_table(
            results
        )

        if validation["warnings"]:
            print(
                "\nVALIDATION WARNINGS"
            )

            for warning in validation["warnings"]:
                print(
                    f"- {warning}"
                )
        else:
            print(
                "\nValidation completed "
                "without warnings."
            )

    return results


if __name__ == "__main__":
    model_results = run_cost_model()

    all_checks_passed = (
        model_results[
            "validation"
        ][
            "lcob_cgh2_ok"
        ]
        and model_results[
            "validation"
        ][
            "lcob_lh2_ok"
        ]
        and model_results[
            "validation"
        ][
            "lcob_cgh2_target_ok"
        ]
        and model_results[
            "validation"
        ][
            "lcob_lh2_target_ok"
        ]
    )

    status_text = (
        "PASS"
        if all_checks_passed
        else "FAIL"
    )

    print(
        "\nCOST MODEL STATUS: "
        + status_text
    )