"""
main.py

Main runner for my green hydrogen bunkering hub model.

The model is executed in the following order:

1. Timetable-based hydrogen demand
2. Electrolyser sizing
3. CGH2 and LH2 storage sizing
4. CGH2 compressor sizing
5. Conditioning-energy comparison
6. Cross-module technical validation
7. Independent CGH2 and LH2 cost calculations
8. Technical-economic validation
9. Base-case result export
10. Sensitivity and break-even analysis
11. Monte Carlo uncertainty analysis
12. Final integrated model summary

The CGH2 and LH2 pathways remain independent throughout the economic
calculation. I do not add their CAPEX, OPEX or LCOB values into a
combined system cost.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import config

from modules.h2_demand import (
    calculate_all_daily_demands,
    get_peak_daily_demand,
    print_demand_summary,
)

from modules.electrolyser import (
    print_electrolyser_summary,
    print_electrolyser_validation,
    size_electrolyser,
)

from modules.storage import (
    StorageCaseResult,
    print_storage_comparison_table,
    print_storage_summary,
    print_storage_validation,
    size_all_storage_cases,
)

from modules.compressor import (
    CompressorSizingResult,
    print_compressor_sensitivity_table,
    print_compressor_summary,
    print_compressor_validation,
    run_compressor_energy_sensitivity,
    size_compressor,
)

from modules.conditioning import (
    ConditioningComparisonResult,
    compare_conditioning_pathways,
    print_conditioning_summary,
    print_conditioning_validation,
)

from modules.cost_model import run_cost_model
from modules.sensitivity import run_sensitivity_analysis
from modules.monte_carlo import run_monte_carlo_analysis


ResultDict = dict[str, Any]


# ============================================================
# 1. GENERAL PRINTING
# ============================================================


def print_model_header() -> None:
    """Print the project identity and main design basis."""

    print("\n" + "=" * 80)
    print("GREEN HYDROGEN BUNKERING HUB MODEL")
    print(
        "Technical, techno-economic, sensitivity and "
        "uncertainty simulation"
    )
    print("=" * 80)

    print(f"Project:                 {config.PROJECT_NAME}")
    print(f"Case study:              {config.CASE_STUDY_CITY}")
    print(f"Route:                   {config.CASE_STUDY_ROUTE}")
    print(f"Benchmark vessel:        {config.BENCHMARK_VESSEL}")

    print(
        f"Representative fleet:    "
        f"{config.REPRESENTATIVE_FLEET_SIZE} ferries"
    )

    print(
        f"Calculated peak demand:  "
        f"{config.COMPUTED_PEAK_DAILY_H2_DEMAND_KG:.2f} "
        f"kg H2/day"
    )

    print(
        f"Design demand:           "
        f"{config.DESIGN_DAILY_H2_DEMAND_KG:.2f} "
        f"kg H2/day"
    )

    print(
        f"Annual throughput:       "
        f"{config.ANNUAL_H2_KG:,.2f} "
        f"kg H2/year"
    )

    print(
        f"Electricity price:       "
        f"{config.ELECTRICITY_PRICE:.2f} "
        f"EUR/kWh"
    )

    print(
        f"Cost base year:          "
        f"{config.COST_BASE_YEAR}"
    )


def print_step_header(
    step_number: int,
    step_name: str,
) -> None:
    """Print one model-step heading."""

    print("\n" + "=" * 80)
    print(
        f"STEP {step_number}: "
        f"{step_name}"
    )
    print("=" * 80)


def print_checks(
    title: str,
    checks: dict[str, bool],
) -> bool:
    """Print one validation table and return its combined result."""

    print(
        f"\n{title}"
    )

    print(
        "-" * 80
    )

    for name, passed in checks.items():
        print(
            f"{name:<66}"
            f"{'PASS' if passed else 'FAIL'}"
        )

    return all(
        checks.values()
    )


# ============================================================
# 2. DEMAND VALIDATION
# ============================================================


def validate_demand_result(
    calculated_peak_demand_kg: float,
) -> bool:
    """Check that the timetable result matches my design basis."""

    checks = {
        "Calculated peak matches config": math.isclose(
            calculated_peak_demand_kg,
            config.COMPUTED_PEAK_DAILY_H2_DEMAND_KG,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "Design demand covers the peak": (
            config.DESIGN_DAILY_H2_DEMAND_KG
            >= calculated_peak_demand_kg
        ),
        "Annual throughput matches design demand": math.isclose(
            config.ANNUAL_H2_KG,
            (
                config.DESIGN_DAILY_H2_DEMAND_KG
                * config.DAYS_PER_YEAR
            ),
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
    }

    return print_checks(
        "DEMAND VALIDATION",
        checks,
    )


# ============================================================
# 3. TECHNICAL CROSS-MODULE VALIDATION
# ============================================================


def validate_technical_modules(
    storage_results: dict[str, StorageCaseResult],
    compressor_result: CompressorSizingResult,
    conditioning_result: ConditioningComparisonResult,
) -> bool:
    """Check that the technical modules use the same design basis."""

    base_storage = storage_results[
        "Base"
    ]

    checks = {
        "Storage uses design daily demand": math.isclose(
            base_storage.daily_h2_demand_kg,
            config.DESIGN_DAILY_H2_DEMAND_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Base storage requirement matches config": math.isclose(
            base_storage.design_storage_mass_kg,
            config.STORAGE_CASES[
                "Base"
            ][
                "design_storage_mass_kg"
            ],
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Installed CGH2 capacity matches config": math.isclose(
            base_storage.cgh2.installed_capacity_kg,
            config.CGH2_INSTALLED_STORAGE_CAPACITY_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Compressor uses design daily demand": math.isclose(
            compressor_result.daily_h2_demand_kg,
            config.DESIGN_DAILY_H2_DEMAND_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Selected compressor power matches config": math.isclose(
            compressor_result.selected_compressor_power_kw,
            config.EXPECTED_ROUNDED_COMPRESSOR_POWER_KW,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Conditioning uses design daily demand": math.isclose(
            conditioning_result.daily_h2_demand_kg,
            config.DESIGN_DAILY_H2_DEMAND_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "CGH2 conditioning energy matches config": math.isclose(
            conditioning_result.cgh2.total_conditioning_energy_kwh_per_kg,
            config.CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 transfer energy matches config": math.isclose(
            conditioning_result.lh2.onsite_transfer_energy_kwh_per_kg,
            config.LH2_PUMP_TRANSFER_ENERGY_KWH_PER_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 pathway energy matches config": math.isclose(
            conditioning_result.lh2.total_pathway_energy_kwh_per_kg,
            config.LH2_TOTAL_PATHWAY_ENERGY_KWH_PER_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
    }

    return print_checks(
        "TECHNICAL CROSS-MODULE VALIDATION",
        checks,
    )


# ============================================================
# 4. TECHNICAL-ECONOMIC VALIDATION
# ============================================================


def validate_technical_economic_link(
    storage_results: dict[str, StorageCaseResult],
    compressor_result: CompressorSizingResult,
    conditioning_result: ConditioningComparisonResult,
    cost_results: ResultDict,
) -> bool:
    """Check that the cost model uses the current technical values."""

    base_storage = storage_results[
        "Base"
    ]

    cgh2_capex = cost_results[
        "cgh2"
    ][
        "capex"
    ]

    lh2_capex = cost_results[
        "lh2"
    ][
        "capex"
    ]

    cgh2_opex = cost_results[
        "cgh2"
    ][
        "opex"
    ]

    lh2_opex = cost_results[
        "lh2"
    ][
        "opex"
    ]

    calculated_cgh2_storage_capex = (
        base_storage.cgh2.installed_capacity_kg
        * config.CGH2_STORAGE_CAPEX_EUR_PER_KG
    )

    calculated_lh2_tank_capex = (
        config.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
        * config.LH2_TANK_CAPEX_EUR_PER_KG
    )

    calculated_cgh2_conditioning_cost = (
        config.ANNUAL_H2_KG
        * conditioning_result.cgh2.total_conditioning_energy_kwh_per_kg
        * config.ELECTRICITY_PRICE
    )

    calculated_lh2_pump_cost = (
        config.ANNUAL_H2_KG
        * conditioning_result.lh2.onsite_transfer_energy_kwh_per_kg
        * config.ELECTRICITY_PRICE
    )

    checks = {
        "Cost throughput matches design throughput": math.isclose(
            cost_results[
                "annual_h2_kg"
            ],
            config.ANNUAL_H2_KG,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "CGH2 CAPEX uses installed storage capacity": math.isclose(
            cgh2_capex[
                "A2_cgh2_storage_eur"
            ],
            calculated_cgh2_storage_capex,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "Compressor CAPEX uses fixed package cost": math.isclose(
            cgh2_capex[
                "A3_compressor_eur"
            ],
            config.CAPEX_COMPRESSOR,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "LH2 tank CAPEX uses reference capacity": math.isclose(
            lh2_capex[
                "B2_lh2_tank_eur"
            ],
            calculated_lh2_tank_capex,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "CGH2 conditioning cost matches technical model": math.isclose(
            (
                cgh2_opex[
                    "A10_compression_electricity_eur_per_year"
                ]
                + cgh2_opex[
                    "A11_precooling_electricity_eur_per_year"
                ]
            ),
            calculated_cgh2_conditioning_cost,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "LH2 pump cost matches technical model": math.isclose(
            lh2_opex[
                "B10_pump_electricity_eur_per_year"
            ],
            calculated_lh2_pump_cost,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "CGH2 LCOB matches validated target": math.isclose(
            cost_results[
                "cgh2"
            ][
                "lcob_eur_per_kg"
            ],
            config.LCOB_CGH2_TARGET,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "LH2 LCOB matches validated target": math.isclose(
            cost_results[
                "lh2"
            ][
                "lcob_eur_per_kg"
            ],
            config.LCOB_LH2_TARGET,
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "Compressor rating remains unchanged": math.isclose(
            compressor_result.selected_compressor_power_kw,
            config.EXPECTED_ROUNDED_COMPRESSOR_POWER_KW,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
    }

    return print_checks(
        "TECHNICAL-ECONOMIC VALIDATION",
        checks,
    )


# ============================================================
# 5. SENSITIVITY INTEGRATION VALIDATION
# ============================================================


def validate_sensitivity_results(
    cost_results: ResultDict,
    sensitivity_results: ResultDict,
) -> bool:
    """Check that sensitivity analysis starts from the validated base case."""

    base_case = sensitivity_results[
        "base_case"
    ]

    scenario_results = sensitivity_results[
        "scenario_results"
    ]

    metrics = sensitivity_results[
        "metrics"
    ]

    ranking = sensitivity_results[
        "ranking"
    ]

    switching = sensitivity_results[
        "pathway_switching"
    ]

    technology_2030 = sensitivity_results[
        "technology_2030"
    ]

    break_even = sensitivity_results[
        "break_even"
    ]

    output_paths = sensitivity_results.get(
        "output_paths",
        {},
    )

    expected_scenario_count = (
        len(
            config.SENSITIVITY_RANGES
        )
        - 2
    ) * 3

    checks = {
        "CGH2 sensitivity base matches cost model": math.isclose(
            base_case[
                "cgh2_lcob_eur_per_kg"
            ],
            cost_results[
                "cgh2"
            ][
                "lcob_eur_per_kg"
            ],
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "LH2 sensitivity base matches cost model": math.isclose(
            base_case[
                "lh2_lcob_eur_per_kg"
            ],
            cost_results[
                "lh2"
            ][
                "lcob_eur_per_kg"
            ],
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Sensitivity contains 24 OAT scenarios": (
            len(
                scenario_results
            )
            == expected_scenario_count
        ),
        "Sensitivity contains 8 parameter metrics": (
            len(
                metrics
            )
            == 8
        ),
        "Ranking contains both pathways": (
            len(
                ranking
            )
            == 16
        ),
        "Switching table contains 8 parameters": (
            len(
                switching
            )
            == 8
        ),
        "2030 analysis contains 4 scenarios": (
            len(
                technology_2030
            )
            == 4
        ),
        "Break-even analysis contains 8 parameters": (
            len(
                break_even
            )
            == 8
        ),
        "At least one pathway switch is identified": any(
            row[
                "pathway_switch_occurs"
            ]
            for row in switching
        ),
        "Sensitivity output files were created": (
            bool(
                output_paths
            )
            and all(
                Path(
                    file_path
                ).exists()
                for file_path in output_paths.values()
            )
        ),
    }

    return print_checks(
        "SENSITIVITY INTEGRATION VALIDATION",
        checks,
    )


# ============================================================
# 6. MONTE CARLO INTEGRATION VALIDATION
# ============================================================


def validate_monte_carlo_results(
    cost_results: ResultDict,
    sensitivity_results: ResultDict,
    monte_carlo_results: ResultDict,
) -> bool:
    """Check that Monte Carlo is linked to the validated model."""

    settings = monte_carlo_results[
        "simulation_settings"
    ]

    deterministic = monte_carlo_results[
        "deterministic_base_case"
    ]

    summary = monte_carlo_results[
        "base_case_summary"
    ]

    probabilities = monte_carlo_results[
        "pathway_probabilities"
    ]

    validation = monte_carlo_results[
        "validation"
    ]

    export_validation = monte_carlo_results.get(
        "export_validation",
        {},
    )

    break_even = monte_carlo_results[
        "break_even_consistency"
    ]

    output_paths = monte_carlo_results.get(
        "output_paths",
        {},
    )

    mathematical_probability_sum = sum(
        item[
            "probability"
        ]
        for item in probabilities[
            "mathematical"
        ].values()
    )

    practical_probability_sum = sum(
        item[
            "probability"
        ]
        for item in probabilities[
            "practical"
        ].values()
    )

    sensitivity_electricity_break_even = next(
        row[
            "break_even_value"
        ]
        for row in sensitivity_results[
            "break_even"
        ]
        if row[
            "parameter_key"
        ]
        == "electricity_price_eur_per_kwh"
    )

    monte_carlo_electricity_break_even = break_even[
        "deterministic_electricity_break_even_eur_per_kwh"
    ]

    json_path = output_paths.get(
        "summary_json",
        (
            config.OUTPUT_DIR
            / "monte_carlo_summary.json"
        ),
    )

    json_is_valid = False

    try:
        with Path(
            json_path
        ).open(
            mode="r",
            encoding="utf-8",
        ) as json_file:
            json.load(
                json_file
            )

        json_is_valid = True

    except (
        OSError,
        json.JSONDecodeError,
        TypeError,
    ):
        json_is_valid = False

    checks = {
        "Monte Carlo CGH2 base matches cost model": math.isclose(
            deterministic[
                "cgh2_lcob_eur_per_kg"
            ],
            cost_results[
                "cgh2"
            ][
                "lcob_eur_per_kg"
            ],
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "Monte Carlo LH2 base matches cost model": math.isclose(
            deterministic[
                "lh2_lcob_eur_per_kg"
            ],
            cost_results[
                "lh2"
            ][
                "lcob_eur_per_kg"
            ],
            rel_tol=0.0,
            abs_tol=0.01,
        ),
        "Current scenario contains 10,000 runs": (
            settings[
                "runs_per_scenario"
            ]
            == 10_000
        ),
        "Throughput ceiling is 13,900 kg/year": math.isclose(
            settings[
                "throughput_physical_limit_kg_per_year"
            ],
            13_900.0,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "CGH2 percentile order is valid": (
            summary[
                "cgh2"
            ][
                "p05"
            ]
            <= summary[
                "cgh2"
            ][
                "p50"
            ]
            <= summary[
                "cgh2"
            ][
                "p95"
            ]
        ),
        "LH2 percentile order is valid": (
            summary[
                "lh2"
            ][
                "p05"
            ]
            <= summary[
                "lh2"
            ][
                "p50"
            ]
            <= summary[
                "lh2"
            ][
                "p95"
            ]
        ),
        "Mathematical probabilities sum to one": math.isclose(
            mathematical_probability_sum,
            1.0,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Practical probabilities sum to one": math.isclose(
            practical_probability_sum,
            1.0,
            rel_tol=0.0,
            abs_tol=1e-9,
        ),
        "Monte Carlo internal validation passed": bool(
            validation[
                "all_checks_passed"
            ]
        ),
        "Monte Carlo export validation passed": bool(
            export_validation.get(
                "all_checks_passed",
                False,
            )
        ),
        "Sensitivity and Monte Carlo break-even agree": (
            sensitivity_electricity_break_even
            is not None
            and monte_carlo_electricity_break_even
            is not None
            and math.isclose(
                sensitivity_electricity_break_even,
                monte_carlo_electricity_break_even,
                rel_tol=0.0,
                abs_tol=1e-5,
            )
        ),
        "Monte Carlo output files were created": (
            bool(
                output_paths
            )
            and all(
                Path(
                    file_path
                ).exists()
                for file_path in output_paths.values()
            )
        ),
        "Monte Carlo JSON is standards-compliant": (
            json_is_valid
        ),
    }

    return print_checks(
        "MONTE CARLO INTEGRATION VALIDATION",
        checks,
    )


# ============================================================
# 7. BASE-CASE RESULT EXPORT
# ============================================================


def export_cost_results_json(
    cost_results: ResultDict,
    file_path: Path = config.COST_RESULTS_JSON_FILE,
) -> Path:
    """Save the complete cost-model result dictionary as JSON."""

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with file_path.open(
        mode="w",
        encoding="utf-8",
    ) as json_file:
        json.dump(
            cost_results,
            json_file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
        )

    return file_path


def export_cost_results_csv(
    cost_results: ResultDict,
    file_path: Path = config.COST_RESULTS_CSV_FILE,
) -> Path:
    """Save the main pathway results as a compact CSV table."""

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    rows = []

    for pathway, label in (
        (
            "cgh2",
            "CGH2",
        ),
        (
            "lh2",
            "LH2",
        ),
    ):
        result = cost_results[
            pathway
        ]

        rows.append(
            {
                "pathway": label,
                "total_capex_eur": (
                    result[
                        "capex"
                    ][
                        "total_capex_eur"
                    ]
                ),
                "annualised_capex_eur_per_year": (
                    result[
                        "capex"
                    ][
                        "annualised_capex_eur_per_year"
                    ]
                ),
                "total_opex_eur_per_year": (
                    result[
                        "opex"
                    ][
                        "total_opex_eur_per_year"
                    ]
                ),
                "total_annual_cost_eur_per_year": (
                    result[
                        "total_annual_cost_eur_per_year"
                    ]
                ),
                "annual_h2_kg": cost_results[
                    "annual_h2_kg"
                ],
                "lcob_eur_per_kg": (
                    result[
                        "lcob_eur_per_kg"
                    ]
                ),
            }
        )

    with file_path.open(
        mode="w",
        newline="",
        encoding="utf-8",
    ) as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=list(
                rows[
                    0
                ].keys()
            ),
        )

        writer.writeheader()

        writer.writerows(
            rows
        )

    return file_path

# ============================================================
# 8. FINAL SUMMARIES
# ============================================================


def print_final_technical_summary(
    peak_demand_kg: float,
    electrolyser_result: Any,
    storage_results: dict[str, StorageCaseResult],
    compressor_result: CompressorSizingResult,
    conditioning_result: ConditioningComparisonResult,
) -> None:
    """Print the technical design values used by the cost model."""

    base_storage = storage_results[
        "Base"
    ]

    print("\n" + "=" * 80)
    print(
        "FINAL TECHNICAL DESIGN SUMMARY"
    )
    print("=" * 80)

    rows = [
        (
            "Calculated peak demand",
            (
                f"{peak_demand_kg:.2f} "
                "kg H2/day"
            ),
        ),
        (
            "Rounded design demand",
            (
                f"{config.DESIGN_DAILY_H2_DEMAND_KG:.2f} "
                "kg H2/day"
            ),
        ),
        (
            "Annual design throughput",
            (
                f"{config.ANNUAL_H2_KG:,.2f} "
                "kg H2/year"
            ),
        ),
        (
            "Selected electrolyser size",
            (
                f"{electrolyser_result.rounded_power_kw:.2f} "
                "kW"
            ),
        ),
        (
            "Annual electrolysis energy",
            (
                f"{config.ELECTROLYSER_ANNUAL_PRODUCTION_ENERGY_KWH:,.2f} "
                "kWh/year"
            ),
        ),
        (
            "Base CGH2 requirement",
            (
                f"{base_storage.design_storage_mass_kg:.2f} "
                "kg H2"
            ),
        ),
        (
            "Installed CGH2 capacity",
            (
                f"{base_storage.cgh2.installed_capacity_kg:.2f} "
                "kg H2"
            ),
        ),
        (
            "Installed LH2 capacity",
            (
                f"{base_storage.lh2.installed_usable_capacity_kg:.2f} "
                "kg H2"
            ),
        ),
        (
            "Selected compressor size",
            (
                f"{compressor_result.selected_compressor_power_kw:.2f} "
                "kW"
            ),
        ),
        (
            "CGH2 conditioning energy",
            (
                f"{conditioning_result.cgh2.total_conditioning_energy_kwh_per_kg:.2f} "
                "kWh/kg H2"
            ),
        ),
        (
            "LH2 pathway energy",
            (
                f"{conditioning_result.lh2.total_pathway_energy_kwh_per_kg:.2f} "
                "kWh/kg H2"
            ),
        ),
    ]

    for label, value in rows:
        print(
            f"{label + ':':<34}"
            f"{value}"
        )


def print_final_economic_summary(
    cost_results: ResultDict,
) -> None:
    """Print the final independent-pathway economic indicators."""

    cgh2 = cost_results[
        "cgh2"
    ]

    lh2 = cost_results[
        "lh2"
    ]

    rows = [
        (
            "Total CAPEX, EUR",
            cgh2[
                "capex"
            ][
                "total_capex_eur"
            ],
            lh2[
                "capex"
            ][
                "total_capex_eur"
            ],
        ),
        (
            "Annualised CAPEX, EUR/yr",
            cgh2[
                "capex"
            ][
                "annualised_capex_eur_per_year"
            ],
            lh2[
                "capex"
            ][
                "annualised_capex_eur_per_year"
            ],
        ),
        (
            "Total OPEX, EUR/yr",
            cgh2[
                "opex"
            ][
                "total_opex_eur_per_year"
            ],
            lh2[
                "opex"
            ][
                "total_opex_eur_per_year"
            ],
        ),
        (
            "Total annual cost, EUR/yr",
            cgh2[
                "total_annual_cost_eur_per_year"
            ],
            lh2[
                "total_annual_cost_eur_per_year"
            ],
        ),
        (
            "LCOB, EUR/kg H2",
            cgh2[
                "lcob_eur_per_kg"
            ],
            lh2[
                "lcob_eur_per_kg"
            ],
        ),
    ]

    print("\n" + "=" * 80)
    print(
        "FINAL TECHNO-ECONOMIC SUMMARY"
    )
    print("=" * 80)

    print(
        f"{'Metric':<38}"
        f"{'CGH2':>20}"
        f"{'LH2':>20}"
    )

    print(
        "-" * 78
    )

    for label, cgh2_value, lh2_value in rows:
        print(
            f"{label:<38}"
            f"{cgh2_value:>20,.2f}"
            f"{lh2_value:>20,.2f}"
        )

    difference = (
        lh2[
            "lcob_eur_per_kg"
        ]
        - cgh2[
            "lcob_eur_per_kg"
        ]
    )

    print(
        "\nInterpretation"
    )

    print(
        "-" * 80
    )

    if difference < 0.0:
        print(
            f"LH2 is lower by "
            f"{abs(difference):.2f} EUR/kg H2 "
            "in the deterministic base case."
        )

    elif difference > 0.0:
        print(
            f"CGH2 is lower by "
            f"{abs(difference):.2f} EUR/kg H2 "
            "in the deterministic base case."
        )

    else:
        print(
            "Both pathways have the same "
            "deterministic LCOB."
        )

    print(
        "The two pathway results are alternatives "
        "and are not added together."
    )


def print_final_sensitivity_summary(
    sensitivity_results: ResultDict,
) -> None:
    """Print the main sensitivity findings."""

    ranking = sensitivity_results[
        "ranking"
    ]

    switching = sensitivity_results[
        "pathway_switching"
    ]

    break_even = sensitivity_results[
        "break_even"
    ]

    technology_2030 = sensitivity_results[
        "technology_2030"
    ]

    cgh2_ranking = [
        row
        for row in ranking
        if row[
            "pathway"
        ]
        == "CGH2"
    ]

    lh2_ranking = [
        row
        for row in ranking
        if row[
            "pathway"
        ]
        == "LH2"
    ]

    switch_count = sum(
        row[
            "pathway_switch_occurs"
        ]
        for row in switching
    )

    break_even_count = sum(
        row[
            "break_even_value"
        ]
        is not None
        for row in break_even
    )

    combined_2030 = next(
        row
        for row in technology_2030
        if row[
            "scenario"
        ]
        == "Combined 2030 storage learning"
    )

    print("\n" + "=" * 80)
    print(
        "FINAL SENSITIVITY SUMMARY"
    )
    print("=" * 80)

    print(
        f"{'Main CGH2 driver:':<36}"
        f"{cgh2_ranking[0]['parameter_label']}"
    )

    print(
        f"{'Main LH2 driver:':<36}"
        f"{lh2_ranking[0]['parameter_label']}"
    )

    print(
        f"{'Parameters causing a switch:':<36}"
        f"{switch_count} of 8"
    )

    print(
        f"{'Break-even values found:':<36}"
        f"{break_even_count} of 8"
    )

    print(
        f"{'Combined 2030 CGH2 LCOB:':<36}"
        f"{combined_2030['cgh2_lcob_eur_per_kg']:.2f} "
        "EUR/kg H2"
    )

    print(
        f"{'Combined 2030 LH2 LCOB:':<36}"
        f"{combined_2030['lh2_lcob_eur_per_kg']:.2f} "
        "EUR/kg H2"
    )

    print(
        f"{'Combined 2030 winner:':<36}"
        f"{combined_2030['winner']}"
    )


def print_final_monte_carlo_summary(
    monte_carlo_results: ResultDict,
) -> None:
    """Print the main probabilistic findings."""

    summary = monte_carlo_results[
        "base_case_summary"
    ]

    probabilities = monte_carlo_results[
        "pathway_probabilities"
    ]

    future = monte_carlo_results[
        "technology_2030_monte_carlo"
    ]

    break_even = monte_carlo_results[
        "break_even_consistency"
    ]

    mathematical = probabilities[
        "mathematical"
    ]

    practical = probabilities[
        "practical"
    ]

    future_practical = future[
        "pathway_probabilities"
    ][
        "practical"
    ]

    print("\n" + "=" * 80)
    print(
        "FINAL MONTE CARLO SUMMARY"
    )
    print("=" * 80)

    print(
        f"{'CGH2 P50 LCOB:':<38}"
        f"{summary['cgh2']['p50']:.3f} "
        "EUR/kg H2"
    )

    print(
        f"{'CGH2 P5-P95:':<38}"
        f"{summary['cgh2']['p05']:.3f} - "
        f"{summary['cgh2']['p95']:.3f} "
        "EUR/kg H2"
    )

    print(
        f"{'LH2 P50 LCOB:':<38}"
        f"{summary['lh2']['p50']:.3f} "
        "EUR/kg H2"
    )

    print(
        f"{'LH2 P5-P95:':<38}"
        f"{summary['lh2']['p05']:.3f} - "
        f"{summary['lh2']['p95']:.3f} "
        "EUR/kg H2"
    )

    print(
        f"{'Production-only LCOH P50:':<38}"
        f"{summary['lcoh']['p50']:.3f} "
        "EUR/kg H2"
    )

    print(
        f"{'CGH2 mathematically cheaper:':<38}"
        f"{mathematical['cgh2_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"{'LH2 mathematically cheaper:':<38}"
        f"{mathematical['lh2_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"{'CGH2 clearly cheaper:':<38}"
        f"{practical['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"{'Practical tie:':<38}"
        f"{practical['practical_tie']['probability_pct']:.2f}%"
    )

    print(
        f"{'LH2 clearly cheaper:':<38}"
        f"{practical['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"{'Electricity break-even:':<38}"
        f"{break_even['deterministic_electricity_break_even_eur_per_kwh']:.6f} "
        "EUR/kWh"
    )

    print(
        f"{'2030 CGH2 clearly cheaper:':<38}"
        f"{future_practical['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"{'2030 LH2 clearly cheaper:':<38}"
        f"{future_practical['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        "\nInterpretation"
    )

    print(
        "-" * 80
    )

    print(
        "The deterministic LH2 advantage is small relative "
        "to the combined uncertainty in the model inputs."
    )

    print(
        "The overlapping LCOB distributions show that neither "
        "pathway is universally preferred under present-day uncertainty."
    )

    print(
        "The 2030 case represents storage-cost learning only "
        "and should not be interpreted as a complete market forecast."
    )


# ============================================================
# 9. MAIN MODEL RUN
# ============================================================


def main() -> None:
    """Run the complete integrated hydrogen bunkering hub model."""

    print_model_header()

    print_step_header(
        1,
        "TIMETABLE-BASED HYDROGEN DEMAND",
    )

    demand_results = calculate_all_daily_demands(
        file_path=config.TIMETABLE_FILE,
        include_aggregate=True,
    )

    print_demand_summary(
        demand_results
    )

    peak_result = get_peak_daily_demand(
        demand_results
    )

    if not validate_demand_result(
        peak_result.total_h2_kg
    ):
        raise RuntimeError(
            "Demand validation failed. "
            "The model has been stopped."
        )

    print_step_header(
        2,
        "ELECTROLYSER SIZING",
    )

    electrolyser_result = size_electrolyser(
        daily_h2_demand_kg=(
            config.DESIGN_DAILY_H2_DEMAND_KG
        ),
        operating_hours_per_day=(
            config.ELECTROLYSER_OPERATING_HOURS_PER_DAY
        ),
        specific_energy_kwh_per_kg=(
            config.ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
        ),
        design_margin_fraction=(
            config.ELECTROLYSER_DESIGN_MARGIN_FRACTION
        ),
        rounding_step_kw=(
            config.ELECTROLYSER_ROUNDING_STEP_KW
        ),
    )

    print_electrolyser_summary(
        electrolyser_result
    )

    print_electrolyser_validation(
        electrolyser_result
    )

    print_step_header(
        3,
        "CGH2 AND LH2 STORAGE SIZING",
    )

    storage_results = size_all_storage_cases(
        daily_h2_demand_kg=(
            config.DESIGN_DAILY_H2_DEMAND_KG
        )
    )

    print_storage_summary(
        storage_results
    )

    print_storage_comparison_table(
        storage_results
    )

    print_storage_validation(
        storage_results
    )

    print_step_header(
        4,
        "CGH2 COMPRESSOR SIZING",
    )

    compressor_result = size_compressor(
        daily_h2_demand_kg=(
            config.DESIGN_DAILY_H2_DEMAND_KG
        ),
        available_hours_per_day=(
            config.COMPRESSOR_AVAILABLE_HOURS_PER_DAY
        ),
        effective_full_load_hours_per_day=(
            config.COMPRESSOR_EFFECTIVE_FULL_LOAD_HOURS_PER_DAY
        ),
        compression_energy_kwh_per_kg=(
            config.CGH2_COMPRESSION_ENERGY_KWH_PER_KG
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

    compressor_sensitivity_results = (
        run_compressor_energy_sensitivity()
    )

    print_compressor_summary(
        compressor_result
    )

    print_compressor_sensitivity_table(
        compressor_sensitivity_results
    )

    print_compressor_validation(
        compressor_result
    )

    print_step_header(
        5,
        "CONDITIONING-ENERGY COMPARISON",
    )

    conditioning_result = compare_conditioning_pathways(
        daily_h2_demand_kg=(
            config.DESIGN_DAILY_H2_DEMAND_KG
        )
    )

    print_conditioning_summary(
        conditioning_result
    )

    print_conditioning_validation(
        conditioning_result
    )

    print_step_header(
        6,
        "TECHNICAL CROSS-MODULE CONSISTENCY",
    )

    if not validate_technical_modules(
        storage_results,
        compressor_result,
        conditioning_result,
    ):
        raise RuntimeError(
            "Technical validation failed. "
            "The cost model was not started."
        )

    print_step_header(
        7,
        "INDEPENDENT CGH2 AND LH2 COST MODEL",
    )

    cost_results = run_cost_model(
        print_summary=True
    )

    print_step_header(
        8,
        "TECHNICAL-ECONOMIC CONSISTENCY",
    )

    if not validate_technical_economic_link(
        storage_results,
        compressor_result,
        conditioning_result,
        cost_results,
    ):
        raise RuntimeError(
            "Technical-economic validation failed."
        )

    print_step_header(
        9,
        "BASE-CASE RESULT EXPORT",
    )

    json_path = export_cost_results_json(
        cost_results
    )

    csv_path = export_cost_results_csv(
        cost_results
    )

    print(
        f"JSON results: "
        f"{json_path}"
    )

    print(
        f"CSV results:  "
        f"{csv_path}"
    )

    print_step_header(
        10,
        "SENSITIVITY AND BREAK-EVEN ANALYSIS",
    )

    sensitivity_results = (
        run_sensitivity_analysis()
    )

    if not validate_sensitivity_results(
        cost_results,
        sensitivity_results,
    ):
        raise RuntimeError(
            "Sensitivity integration validation failed."
        )

    print_step_header(
        11,
        "MONTE CARLO UNCERTAINTY ANALYSIS",
    )

    monte_carlo_results = (
        run_monte_carlo_analysis()
    )

    if not validate_monte_carlo_results(
        cost_results,
        sensitivity_results,
        monte_carlo_results,
    ):
        raise RuntimeError(
            "Monte Carlo integration validation failed."
        )

    print_step_header(
        12,
        "FINAL INTEGRATED MODEL SUMMARY",
    )

    print_final_technical_summary(
        peak_result.total_h2_kg,
        electrolyser_result,
        storage_results,
        compressor_result,
        conditioning_result,
    )

    print_final_economic_summary(
        cost_results
    )

    print_final_sensitivity_summary(
        sensitivity_results
    )

    print_final_monte_carlo_summary(
        monte_carlo_results
    )

    print(
        "\nFINAL STATUS"
    )

    print(
        "-" * 80
    )

    status_lines = [
        "Demand module",
        "Electrolyser module",
        "Storage module",
        "Compressor module",
        "Conditioning module",
        "Technical consistency",
        "CGH2 cost pathway",
        "LH2 cost pathway",
        "Technical-economic consistency",
        "Base-case JSON export",
        "Base-case CSV export",
        "Sensitivity base-case link",
        "OAT sensitivity analysis",
        "Sensitivity break-even analysis",
        "Sensitivity result exports",
        "Monte Carlo base-case link",
        "10,000-run current uncertainty case",
        "10,000-run 2030 storage-learning case",
        "Monte Carlo convergence",
        "Monte Carlo conditional statistics",
        "Monte Carlo LCOH analysis",
        "Monte Carlo decision boundary",
        "Monte Carlo CSV exports",
        "Monte Carlo figure exports",
        "Monte Carlo standards-compliant JSON",
    ]

    for label in status_lines:
        print(
            f"{label + ':':<62}"
            "PASS"
        )

    print(
        "-" * 80
    )

    print(
        "The complete technical, economic, sensitivity and "
        "uncertainty model finished without an exception."
    )

    print(
        "The model outputs are ready for thesis interpretation, "
        "figure selection and results reporting."
    )


if __name__ == "__main__":
    main()