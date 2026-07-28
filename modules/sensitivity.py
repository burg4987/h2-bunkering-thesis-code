"""
modules/sensitivity.py

Sensitivity analysis for my Hamburg hydrogen bunkering hub model.
The validated base configuration is copied for every run, so config.py is
never changed during low, base, high, 2030 or break-even calculations.

Author: Chanuka Liyanage
"""

from __future__ import annotations

from copy import deepcopy
import csv
import json
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np

import config
from modules.cost_model import run_cost_model


Result = dict[str, Any]
Scenario = SimpleNamespace


PARAMETERS = [
    "electricity_price_eur_per_kwh",
    "electrolyser_capex_eur_per_kw",
    "cgh2_storage_capex_eur_per_kg",
    "lh2_tank_capex_eur_per_kg",
    "liquefaction_energy_kwh_per_kg",
    "truck_delivery_price_eur_per_kg",
    "discount_rate",
    "annual_h2_throughput_kg",
]


LABELS = {
    "electricity_price_eur_per_kwh": "Electricity price",
    "electrolyser_capex_eur_per_kw": "Electrolyser CAPEX",
    "cgh2_storage_capex_eur_per_kg": "CGH2 storage CAPEX",
    "lh2_tank_capex_eur_per_kg": "LH2 tank CAPEX",
    "liquefaction_energy_kwh_per_kg": "Liquefaction energy",
    "truck_delivery_price_eur_per_kg": "Truck delivery price",
    "discount_rate": "Discount rate",
    "annual_h2_throughput_kg": "Annual H2 throughput",
}


TARGET_ATTRIBUTE = {
    "electricity_price_eur_per_kwh": "ELECTRICITY_PRICE",
    "electrolyser_capex_eur_per_kw": (
        "ELECTROLYSER_CAPEX_EUR_PER_KW"
    ),
    "cgh2_storage_capex_eur_per_kg": (
        "CGH2_STORAGE_CAPEX_EUR_PER_KG"
    ),
    "lh2_tank_capex_eur_per_kg": (
        "LH2_TANK_CAPEX_EUR_PER_KG"
    ),
    "liquefaction_energy_kwh_per_kg": (
        "LIQUEFACTION_SPECIFIC_ENERGY"
    ),
    "truck_delivery_price_eur_per_kg": (
        "LH2_TRANSPORT_COST"
    ),
    "discount_rate": "DISCOUNT_RATE",
    "annual_h2_throughput_kg": "ANNUAL_H2_KG",
}


BREAK_EVEN_BOUNDS = {
    "electricity_price_eur_per_kwh": (0.001, 0.60),
    "electrolyser_capex_eur_per_kw": (100.0, 10_000.0),
    "cgh2_storage_capex_eur_per_kg": (0.0, 5_000.0),
    "lh2_tank_capex_eur_per_kg": (0.0, 5_000.0),
    "liquefaction_energy_kwh_per_kg": (0.0, 40.0),
    "truck_delivery_price_eur_per_kg": (0.0, 5.0),
    "discount_rate": (0.001, 0.25),
    "annual_h2_throughput_kg": (1_000.0, 100_000.0),
}


BASE_CGH2 = float(
    getattr(
        config,
        "LCOB_CGH2_TARGET",
        25.15,
    )
)

BASE_LH2 = float(
    getattr(
        config,
        "LCOB_LH2_TARGET",
        24.90,
    )
)


OUTPUT = config.OUTPUT_DIR
FIGURES = config.FIGURE_DIR


CSV_FILES = {
    "scenarios": (
        OUTPUT / "sensitivity_results.csv"
    ),
    "metrics": (
        OUTPUT / "sensitivity_metrics.csv"
    ),
    "ranking": (
        OUTPUT / "sensitivity_ranking.csv"
    ),
    "switching": (
        OUTPUT / "pathway_switching.csv"
    ),
    "break_even": (
        OUTPUT / "break_even_values.csv"
    ),
    "technology_2030": (
        OUTPUT / "technology_scenarios_2030.csv"
    ),
}


JSON_FILE = (
    OUTPUT / "sensitivity_summary.json"
)


FIGURE_FILES = {
    "cgh2_tornado": (
        FIGURES / "cgh2_sensitivity_tornado.png"
    ),
    "lh2_tornado": (
        FIGURES / "lh2_sensitivity_tornado.png"
    ),
    "span": (
        FIGURES / "sensitivity_span_comparison.png"
    ),
    "switching": (
        FIGURES / "pathway_switching_map.png"
    ),
    "technology_2030": (
        FIGURES / "technology_scenarios_2030.png"
    ),
}


CGH2_COLOR = "#1f77b4"
LH2_COLOR = "#ff7f0e"
LOW_COLOR = "#2ca02c"
HIGH_COLOR = "#d62728"
TIE_COLOR = "#bdbdbd"


# ============================================================
# 1. CONFIGURATION HANDLING
# ============================================================


def copy_config() -> Scenario:
    """Create one independent scenario configuration."""

    values = {
        name: deepcopy(
            getattr(
                config,
                name,
            )
        )
        for name in dir(config)
        if name.isupper()
    }

    return SimpleNamespace(
        **values
    )


def calculate_crf(
    rate: float,
    years: int,
) -> float:
    """Calculate the capital recovery factor."""

    if rate <= 0.0:
        raise ValueError(
            "Discount rate must be greater than zero."
        )

    if years <= 0:
        raise ValueError(
            "Project lifetime must be greater than zero."
        )

    factor = (
        1.0 + rate
    ) ** years

    return (
        rate
        * factor
        / (
            factor
            - 1.0
        )
    )


def refresh(
    scenario: Scenario,
) -> Scenario:
    """Recalculate all values affected by one changed input."""

    scenario.ELECTRICITY_PRICE_EUR_PER_KWH = (
        scenario.ELECTRICITY_PRICE
    )

    scenario.DISCOUNT_RATE_FRACTION = (
        scenario.DISCOUNT_RATE
    )

    scenario.PROJECT_LIFETIME_YEARS = (
        scenario.LIFETIME_YEARS
    )

    scenario.CRF = calculate_crf(
        scenario.DISCOUNT_RATE,
        scenario.LIFETIME_YEARS,
    )

    scenario.EXACT_CAPITAL_RECOVERY_FACTOR = (
        scenario.CRF
    )

    scenario.CAPITAL_RECOVERY_FACTOR = (
        scenario.CRF
    )

    scenario.ANNUAL_H2_THROUGHPUT_KG = (
        scenario.ANNUAL_H2_KG
    )

    scenario.ANNUAL_DESIGN_H2_THROUGHPUT_KG = (
        scenario.ANNUAL_H2_KG
    )

    scenario.EXPECTED_ANNUAL_H2_THROUGHPUT_KG = (
        scenario.ANNUAL_H2_KG
    )

    scenario.ELECTROLYSER_ANNUAL_PRODUCTION_ENERGY_KWH = (
        scenario.ANNUAL_H2_KG
        * scenario.ELECTROLYSER_SPECIFIC_ENERGY
    )

    scenario.CAPEX_ELECTROLYSER_A = (
        scenario.EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW
        * scenario.ELECTROLYSER_CAPEX_EUR_PER_KW
    )

    scenario.CAPEX_ELECTROLYSER_B = (
        scenario.CAPEX_ELECTROLYSER_A
    )

    scenario.CAPEX_CGH2_STORAGE = (
        scenario.CGH2_INSTALLED_STORAGE_CAPACITY_KG
        * scenario.CGH2_STORAGE_CAPEX_EUR_PER_KG
    )

    scenario.CAPEX_LH2_TANK = (
        scenario.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
        * scenario.LH2_TANK_CAPEX_EUR_PER_KG
    )

    scenario.CAPEX_A = dict(
        scenario.CAPEX_A
    )

    scenario.CAPEX_B = dict(
        scenario.CAPEX_B
    )

    scenario.CAPEX_A[
        "A1_electrolyser_eur"
    ] = scenario.CAPEX_ELECTROLYSER_A

    scenario.CAPEX_A[
        "A2_cgh2_storage_eur"
    ] = scenario.CAPEX_CGH2_STORAGE

    scenario.CAPEX_B[
        "B1_electrolyser_eur"
    ] = scenario.CAPEX_ELECTROLYSER_B

    scenario.CAPEX_B[
        "B2_lh2_tank_eur"
    ] = scenario.CAPEX_LH2_TANK

    scenario.ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG = (
        scenario.ELECTROLYSER_SPECIFIC_ENERGY
    )

    scenario.CGH2_COMPRESSION_ENERGY_KWH_PER_KG = (
        scenario.COMPRESSION_SPECIFIC_ENERGY
    )

    scenario.CGH2_PRECOOLING_ENERGY_KWH_PER_KG = (
        scenario.PRECOOLING_SPECIFIC_ENERGY
    )

    scenario.CGH2_TOTAL_CONDITIONING_ENERGY_KWH_PER_KG = (
        scenario.COMPRESSION_SPECIFIC_ENERGY
        + scenario.PRECOOLING_SPECIFIC_ENERGY
    )

    scenario.LH2_LIQUEFACTION_ENERGY_KWH_PER_KG = (
        scenario.LIQUEFACTION_SPECIFIC_ENERGY
    )

    scenario.LH2_PUMP_TRANSFER_ENERGY_KWH_PER_KG = (
        scenario.PUMP_TRANSFER_SPECIFIC_ENERGY
    )

    scenario.LH2_TOTAL_PATHWAY_ENERGY_KWH_PER_KG = (
        scenario.LIQUEFACTION_SPECIFIC_ENERGY
        + scenario.PUMP_TRANSFER_SPECIFIC_ENERGY
    )

    scenario.LH2_TRANSPORT_COST_EUR_PER_KG = (
        scenario.LH2_TRANSPORT_COST
    )

    scenario.LCOB_CGH2_TARGET = (
        BASE_CGH2
    )

    scenario.LCOB_LH2_TARGET = (
        BASE_LH2
    )

    return scenario


def scenario_config(
    parameter: str | None = None,
    value: float | None = None,
) -> Scenario:
    """Build a complete configuration for one scenario."""

    scenario = copy_config()

    if parameter is not None:
        if parameter not in TARGET_ATTRIBUTE:
            raise KeyError(
                f"Invalid sensitivity parameter: {parameter}"
            )

        if value is None:
            raise ValueError(
                "A scenario value must be supplied."
            )

        setattr(
            scenario,
            TARGET_ATTRIBUTE[
                parameter
            ],
            float(
                value
            ),
        )

    return refresh(
        scenario
    )


# ============================================================
# 2. COST MODEL EXECUTION
# ============================================================


def winner(
    cgh2: float,
    lh2: float,
    tolerance: float = 0.005,
) -> str:
    """Return the lower-cost pathway."""

    gap = (
        lh2
        - cgh2
    )

    if abs(
        gap
    ) <= tolerance:
        return "Tie"

    if gap < 0.0:
        return "LH2"

    return "CGH2"


def extract(
    model: Result,
) -> Result:
    """Extract the required model outputs."""

    cgh2 = float(
        model[
            "cgh2"
        ][
            "lcob_eur_per_kg"
        ]
    )

    lh2 = float(
        model[
            "lh2"
        ][
            "lcob_eur_per_kg"
        ]
    )

    return {
        "cgh2_lcob_eur_per_kg": (
            cgh2
        ),
        "lh2_lcob_eur_per_kg": (
            lh2
        ),
        "gap_lh2_minus_cgh2_eur_per_kg": (
            lh2
            - cgh2
        ),
        "winner": winner(
            cgh2,
            lh2,
        ),
        "cgh2_total_capex_eur": float(
            model[
                "cgh2"
            ][
                "capex"
            ][
                "total_capex_eur"
            ]
        ),
        "lh2_total_capex_eur": float(
            model[
                "lh2"
            ][
                "capex"
            ][
                "total_capex_eur"
            ]
        ),
        "cgh2_total_opex_eur_per_year": float(
            model[
                "cgh2"
            ][
                "opex"
            ][
                "total_opex_eur_per_year"
            ]
        ),
        "lh2_total_opex_eur_per_year": float(
            model[
                "lh2"
            ][
                "opex"
            ][
                "total_opex_eur_per_year"
            ]
        ),
    }


def run_case(
    parameter: str | None = None,
    value: float | None = None,
) -> Result:
    """Run the cost model for one scenario."""

    model = run_cost_model(
        config_module=scenario_config(
            parameter,
            value,
        ),
        print_summary=False,
    )

    return extract(
        model
    )


def validate_base_case() -> Result:
    """Confirm that the module reproduces the validated base case."""

    result = run_case()

    cgh2_matches = math.isclose(
        result[
            "cgh2_lcob_eur_per_kg"
        ],
        BASE_CGH2,
        rel_tol=0.0,
        abs_tol=0.01,
    )

    lh2_matches = math.isclose(
        result[
            "lh2_lcob_eur_per_kg"
        ],
        BASE_LH2,
        rel_tol=0.0,
        abs_tol=0.01,
    )

    if not cgh2_matches:
        raise RuntimeError(
            "CGH2 base LCOB does not match "
            "the validated model."
        )

    if not lh2_matches:
        raise RuntimeError(
            "LH2 base LCOB does not match "
            "the validated model."
        )

    return result


# ============================================================
# 3. ONE-AT-A-TIME SENSITIVITY
# ============================================================


def run_oat() -> list[Result]:
    """Run all low, base and high cases."""

    rows: list[Result] = []

    for parameter in PARAMETERS:
        data = (
            config.SENSITIVITY[
                parameter
            ]
        )

        for case_name in (
            "low",
            "base",
            "high",
        ):
            value = float(
                data[
                    case_name
                ]
            )

            result = run_case(
                parameter,
                value,
            )

            rows.append(
                {
                    "parameter_key": (
                        parameter
                    ),
                    "parameter_label": (
                        LABELS[
                            parameter
                        ]
                    ),
                    "scenario": (
                        case_name
                    ),
                    "parameter_value": (
                        value
                    ),
                    "unit": (
                        data[
                            "unit"
                        ]
                    ),
                    **result,
                }
            )

    return rows


def build_metrics(
    rows: list[Result],
) -> list[Result]:
    """Calculate OAT changes and impact spans."""

    grouped: dict[
        str,
        dict[
            str,
            Result,
        ],
    ] = {}

    for row in rows:
        grouped.setdefault(
            row[
                "parameter_key"
            ],
            {},
        )[
            row[
                "scenario"
            ]
        ] = row

    metrics: list[Result] = []

    for parameter in PARAMETERS:
        low = (
            grouped[
                parameter
            ][
                "low"
            ]
        )

        base = (
            grouped[
                parameter
            ][
                "base"
            ]
        )

        high = (
            grouped[
                parameter
            ][
                "high"
            ]
        )

        cgh2_values = [
            low[
                "cgh2_lcob_eur_per_kg"
            ],
            base[
                "cgh2_lcob_eur_per_kg"
            ],
            high[
                "cgh2_lcob_eur_per_kg"
            ],
        ]

        lh2_values = [
            low[
                "lh2_lcob_eur_per_kg"
            ],
            base[
                "lh2_lcob_eur_per_kg"
            ],
            high[
                "lh2_lcob_eur_per_kg"
            ],
        ]

        cgh2_low_delta = (
            cgh2_values[0]
            - cgh2_values[1]
        )

        cgh2_high_delta = (
            cgh2_values[2]
            - cgh2_values[1]
        )

        lh2_low_delta = (
            lh2_values[0]
            - lh2_values[1]
        )

        lh2_high_delta = (
            lh2_values[2]
            - lh2_values[1]
        )

        winners = {
            low[
                "winner"
            ],
            base[
                "winner"
            ],
            high[
                "winner"
            ],
        }

        metrics.append(
            {
                "parameter_key": (
                    parameter
                ),
                "parameter_label": (
                    LABELS[
                        parameter
                    ]
                ),
                "unit": (
                    low[
                        "unit"
                    ]
                ),
                "low_value": (
                    low[
                        "parameter_value"
                    ]
                ),
                "base_value": (
                    base[
                        "parameter_value"
                    ]
                ),
                "high_value": (
                    high[
                        "parameter_value"
                    ]
                ),
                "cgh2_low_lcob": (
                    cgh2_values[0]
                ),
                "cgh2_base_lcob": (
                    cgh2_values[1]
                ),
                "cgh2_high_lcob": (
                    cgh2_values[2]
                ),
                "cgh2_low_delta": (
                    cgh2_low_delta
                ),
                "cgh2_high_delta": (
                    cgh2_high_delta
                ),
                "cgh2_low_change_pct": (
                    cgh2_low_delta
                    / cgh2_values[1]
                    * 100.0
                ),
                "cgh2_high_change_pct": (
                    cgh2_high_delta
                    / cgh2_values[1]
                    * 100.0
                ),
                "cgh2_impact_span": (
                    max(
                        cgh2_values
                    )
                    - min(
                        cgh2_values
                    )
                ),
                "lh2_low_lcob": (
                    lh2_values[0]
                ),
                "lh2_base_lcob": (
                    lh2_values[1]
                ),
                "lh2_high_lcob": (
                    lh2_values[2]
                ),
                "lh2_low_delta": (
                    lh2_low_delta
                ),
                "lh2_high_delta": (
                    lh2_high_delta
                ),
                "lh2_low_change_pct": (
                    lh2_low_delta
                    / lh2_values[1]
                    * 100.0
                ),
                "lh2_high_change_pct": (
                    lh2_high_delta
                    / lh2_values[1]
                    * 100.0
                ),
                "lh2_impact_span": (
                    max(
                        lh2_values
                    )
                    - min(
                        lh2_values
                    )
                ),
                "low_winner": (
                    low[
                        "winner"
                    ]
                ),
                "base_winner": (
                    base[
                        "winner"
                    ]
                ),
                "high_winner": (
                    high[
                        "winner"
                    ]
                ),
                "pathway_switch_occurs": (
                    len(
                        winners
                    )
                    > 1
                ),
            }
        )

    return metrics


def build_ranking(
    metrics: list[Result],
) -> list[Result]:
    """Rank parameters by low-high LCOB span."""

    ranking: list[Result] = []

    for pathway in (
        "cgh2",
        "lh2",
    ):
        ordered = sorted(
            metrics,
            key=lambda row: row[
                f"{pathway}_impact_span"
            ],
            reverse=True,
        )

        for rank, row in enumerate(
            ordered,
            start=1,
        ):
            ranking.append(
                {
                    "pathway": (
                        pathway.upper()
                    ),
                    "rank": (
                        rank
                    ),
                    "parameter_key": (
                        row[
                            "parameter_key"
                        ]
                    ),
                    "parameter_label": (
                        row[
                            "parameter_label"
                        ]
                    ),
                    "impact_span_eur_per_kg": (
                        row[
                            f"{pathway}_impact_span"
                        ]
                    ),
                    "low_delta_eur_per_kg": (
                        row[
                            f"{pathway}_low_delta"
                        ]
                    ),
                    "high_delta_eur_per_kg": (
                        row[
                            f"{pathway}_high_delta"
                        ]
                    ),
                }
            )

    return ranking


def build_switching(
    metrics: list[Result],
) -> list[Result]:
    """Build the pathway-switching table."""

    return [
        {
            "parameter_key": (
                row[
                    "parameter_key"
                ]
            ),
            "parameter_label": (
                row[
                    "parameter_label"
                ]
            ),
            "low_winner": (
                row[
                    "low_winner"
                ]
            ),
            "base_winner": (
                row[
                    "base_winner"
                ]
            ),
            "high_winner": (
                row[
                    "high_winner"
                ]
            ),
            "pathway_switch_occurs": (
                row[
                    "pathway_switch_occurs"
                ]
            ),
        }
        for row in metrics
    ]


# ============================================================
# 4. OPTIMISTIC 2030 SCENARIOS
# ============================================================


def run_2030_scenarios() -> list[Result]:
    """Run the separate optimistic 2030 storage scenarios."""

    cgh2_future = float(
        config.SENSITIVITY[
            "cgh2_storage_optimistic_2030_eur_per_kg"
        ][
            "low"
        ]
    )

    lh2_future = float(
        config.SENSITIVITY[
            "lh2_tank_optimistic_2030_eur_per_kg"
        ][
            "low"
        ]
    )

    cases = [
        (
            "Base case",
            config.CGH2_STORAGE_CAPEX_EUR_PER_KG,
            config.LH2_TANK_CAPEX_EUR_PER_KG,
        ),
        (
            "2030 CGH2 storage only",
            cgh2_future,
            config.LH2_TANK_CAPEX_EUR_PER_KG,
        ),
        (
            "2030 LH2 tank only",
            config.CGH2_STORAGE_CAPEX_EUR_PER_KG,
            lh2_future,
        ),
        (
            "Combined 2030 storage learning",
            cgh2_future,
            lh2_future,
        ),
    ]

    results: list[Result] = []

    for (
        name,
        cgh2_cost,
        lh2_cost,
    ) in cases:
        scenario = scenario_config(
            "cgh2_storage_capex_eur_per_kg",
            cgh2_cost,
        )

        scenario.LH2_TANK_CAPEX_EUR_PER_KG = (
            float(
                lh2_cost
            )
        )

        refresh(
            scenario
        )

        result = extract(
            run_cost_model(
                config_module=scenario,
                print_summary=False,
            )
        )

        results.append(
            {
                "scenario": (
                    name
                ),
                "cgh2_storage_capex_eur_per_kg": (
                    cgh2_cost
                ),
                "lh2_tank_capex_eur_per_kg": (
                    lh2_cost
                ),
                **result,
            }
        )

    return results


# ============================================================
# 5. BREAK-EVEN ANALYSIS
# ============================================================


def pathway_gap(
    parameter: str,
    value: float,
) -> float:
    """Return LH2 LCOB minus CGH2 LCOB."""

    result = run_case(
        parameter,
        value,
    )

    return float(
        result[
            "gap_lh2_minus_cgh2_eur_per_kg"
        ]
    )


def find_break_even(
    parameter: str,
    lower: float,
    upper: float,
    scan_points: int = 81,
    tolerance: float = 1e-8,
) -> Result:
    """Find the input value where both pathway LCOBs are equal."""

    values = np.linspace(
        lower,
        upper,
        scan_points,
    )

    previous_value = float(
        values[0]
    )

    previous_gap = pathway_gap(
        parameter,
        previous_value,
    )

    bracket: tuple[
        float,
        float,
    ] | None = None

    for raw_value in values[1:]:
        current_value = float(
            raw_value
        )

        current_gap = pathway_gap(
            parameter,
            current_value,
        )

        if abs(
            previous_gap
        ) <= tolerance:
            bracket = (
                previous_value,
                previous_value,
            )
            break

        if abs(
            current_gap
        ) <= tolerance:
            bracket = (
                current_value,
                current_value,
            )
            break

        if (
            previous_gap
            * current_gap
            < 0.0
        ):
            bracket = (
                previous_value,
                current_value,
            )
            break

        previous_value = (
            current_value
        )

        previous_gap = (
            current_gap
        )

    common = {
        "parameter_key": (
            parameter
        ),
        "parameter_label": (
            LABELS[
                parameter
            ]
        ),
        "unit": (
            config.SENSITIVITY[
                parameter
            ][
                "unit"
            ]
        ),
        "search_lower_bound": (
            lower
        ),
        "search_upper_bound": (
            upper
        ),
    }

    if bracket is None:
        base_value = float(
            config.SENSITIVITY[
                parameter
            ][
                "base"
            ]
        )

        return {
            **common,
            "status": (
                "not found within search bounds"
            ),
            "break_even_value": (
                None
            ),
            "gap_eur_per_kg": pathway_gap(
                parameter,
                base_value,
            ),
        }

    left, right = (
        bracket
    )

    if left == right:
        return {
            **common,
            "status": (
                "found"
            ),
            "break_even_value": (
                left
            ),
            "gap_eur_per_kg": pathway_gap(
                parameter,
                left,
            ),
        }

    left_gap = pathway_gap(
        parameter,
        left,
    )

    midpoint = (
        left
        + right
    ) / 2.0

    midpoint_gap = pathway_gap(
        parameter,
        midpoint,
    )

    for _ in range(
        100
    ):
        midpoint = (
            left
            + right
        ) / 2.0

        midpoint_gap = pathway_gap(
            parameter,
            midpoint,
        )

        if abs(
            midpoint_gap
        ) <= tolerance:
            break

        if (
            left_gap
            * midpoint_gap
            <= 0.0
        ):
            right = (
                midpoint
            )
        else:
            left = (
                midpoint
            )

            left_gap = (
                midpoint_gap
            )

    return {
        **common,
        "status": (
            "found"
        ),
        "break_even_value": (
            midpoint
        ),
        "gap_eur_per_kg": (
            midpoint_gap
        ),
    }


def run_break_even() -> list[Result]:
    """Calculate break-even values for all eight parameters."""

    return [
        find_break_even(
            parameter,
            BREAK_EVEN_BOUNDS[
                parameter
            ][0],
            BREAK_EVEN_BOUNDS[
                parameter
            ][1],
        )
        for parameter in PARAMETERS
    ]


# ============================================================
# 6. FILE EXPORT
# ============================================================


def write_csv(
    rows: list[Result],
    path: Path,
) -> Path:
    """Write a list of result dictionaries to CSV."""

    if not rows:
        raise ValueError(
            "Cannot export an empty result table."
        )

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    fields: list[str] = []

    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(
                    key
                )

    with path.open(
        mode="w",
        newline="",
        encoding="utf-8",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()

        writer.writerows(
            rows
        )

    return path


def save_figure(
    figure: Any,
    path: Path,
) -> Path:
    """Save one figure at thesis-ready resolution."""

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    figure.tight_layout()

    figure.savefig(
        path,
        dpi=300,
        bbox_inches="tight",
    )

    plt.close(
        figure
    )

    return path


# ============================================================
# 7. MATPLOTLIB FIGURES
# ============================================================


def plot_tornado(
    metrics: list[Result],
    pathway: str,
    path: Path,
) -> Path:
    """Create a tornado chart for one pathway."""

    ordered = sorted(
        metrics,
        key=lambda row: row[
            f"{pathway}_impact_span"
        ],
        reverse=True,
    )

    labels = [
        row[
            "parameter_label"
        ]
        for row in ordered
    ]

    low_values = np.array(
        [
            row[
                f"{pathway}_low_delta"
            ]
            for row in ordered
        ],
        dtype=float,
    )

    high_values = np.array(
        [
            row[
                f"{pathway}_high_delta"
            ]
            for row in ordered
        ],
        dtype=float,
    )

    left = np.minimum(
        low_values,
        high_values,
    )

    right = np.maximum(
        low_values,
        high_values,
    )

    positions = np.arange(
        len(
            labels
        )
    )

    if pathway == "cgh2":
        color = (
            CGH2_COLOR
        )
    else:
        color = (
            LH2_COLOR
        )

    figure, axis = plt.subplots(
        figsize=(
            11,
            7,
        )
    )

    axis.barh(
        positions,
        right - left,
        left=left,
        color=color,
        alpha=0.65,
        edgecolor="black",
    )

    axis.scatter(
        low_values,
        positions,
        color=LOW_COLOR,
        label="Low input",
    )

    axis.scatter(
        high_values,
        positions,
        color=HIGH_COLOR,
        marker="s",
        label="High input",
    )

    axis.axvline(
        0.0,
        color="black",
        linewidth=1.2,
    )

    axis.set_yticks(
        positions,
        labels,
    )

    axis.invert_yaxis()

    axis.set_xlabel(
        "Change from base LCOB (EUR/kg H2)"
    )

    axis.set_title(
        f"{pathway.upper()} LCOB sensitivity tornado"
    )

    axis.grid(
        axis="x",
        alpha=0.30,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_span(
    metrics: list[Result],
    path: Path,
) -> Path:
    """Compare sensitivity spans for both pathways."""

    ordered = sorted(
        metrics,
        key=lambda row: max(
            row[
                "cgh2_impact_span"
            ],
            row[
                "lh2_impact_span"
            ],
        ),
        reverse=True,
    )

    labels = [
        row[
            "parameter_label"
        ]
        for row in ordered
    ]

    positions = np.arange(
        len(
            labels
        )
    )

    height = 0.36

    figure, axis = plt.subplots(
        figsize=(
            11,
            7,
        )
    )

    axis.barh(
        positions
        - height / 2.0,
        [
            row[
                "cgh2_impact_span"
            ]
            for row in ordered
        ],
        height=height,
        color=CGH2_COLOR,
        label="CGH2",
    )

    axis.barh(
        positions
        + height / 2.0,
        [
            row[
                "lh2_impact_span"
            ]
            for row in ordered
        ],
        height=height,
        color=LH2_COLOR,
        label="LH2",
    )

    axis.set_yticks(
        positions,
        labels,
    )

    axis.invert_yaxis()

    axis.set_xlabel(
        "Low-high LCOB impact span (EUR/kg H2)"
    )

    axis.set_title(
        "Sensitivity impact-span comparison"
    )

    axis.grid(
        axis="x",
        alpha=0.30,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_switching(
    metrics: list[Result],
    path: Path,
) -> Path:
    """Create a colour-coded pathway-switching chart."""

    codes = {
        "CGH2": 0,
        "Tie": 1,
        "LH2": 2,
    }

    texts = {
        0: "CGH2",
        1: "Tie",
        2: "LH2",
    }

    matrix = np.array(
        [
            [
                codes[
                    row[
                        "low_winner"
                    ]
                ],
                codes[
                    row[
                        "base_winner"
                    ]
                ],
                codes[
                    row[
                        "high_winner"
                    ]
                ],
            ]
            for row in metrics
        ],
        dtype=int,
    )

    figure, axis = plt.subplots(
        figsize=(
            8,
            7,
        )
    )

    axis.imshow(
        matrix,
        cmap=ListedColormap(
            [
                CGH2_COLOR,
                TIE_COLOR,
                LH2_COLOR,
            ]
        ),
        vmin=0,
        vmax=2,
        aspect="auto",
    )

    axis.set_xticks(
        np.arange(
            3
        ),
        [
            "Low",
            "Base",
            "High",
        ],
    )

    axis.set_yticks(
        np.arange(
            len(
                metrics
            )
        ),
        [
            row[
                "parameter_label"
            ]
            for row in metrics
        ],
    )

    axis.set_title(
        "Lower-cost pathway across sensitivity cases"
    )

    for row_index in range(
        matrix.shape[0]
    ):
        for column_index in range(
            matrix.shape[1]
        ):
            value = int(
                matrix[
                    row_index,
                    column_index,
                ]
            )

            if value == 1:
                text_color = (
                    "black"
                )
            else:
                text_color = (
                    "white"
                )

            axis.text(
                column_index,
                row_index,
                texts[
                    value
                ],
                ha="center",
                va="center",
                color=text_color,
                fontweight="bold",
            )

    return save_figure(
        figure,
        path,
    )


def plot_2030(
    results: list[Result],
    path: Path,
) -> Path:
    """Plot the separate optimistic 2030 scenarios."""

    labels = [
        row[
            "scenario"
        ]
        for row in results
    ]

    cgh2_values = [
        row[
            "cgh2_lcob_eur_per_kg"
        ]
        for row in results
    ]

    lh2_values = [
        row[
            "lh2_lcob_eur_per_kg"
        ]
        for row in results
    ]

    positions = np.arange(
        len(
            labels
        )
    )

    width = 0.36

    figure, axis = plt.subplots(
        figsize=(
            12,
            7,
        )
    )

    axis.bar(
        positions
        - width / 2.0,
        cgh2_values,
        width,
        color=CGH2_COLOR,
        label="CGH2",
    )

    axis.bar(
        positions
        + width / 2.0,
        lh2_values,
        width,
        color=LH2_COLOR,
        label="LH2",
    )

    axis.set_xticks(
        positions,
        labels,
        rotation=15,
        ha="right",
    )

    axis.set_ylabel(
        "LCOB (EUR/kg H2)"
    )

    axis.set_title(
        "Base case and optimistic 2030 storage scenarios"
    )

    axis.grid(
        axis="y",
        alpha=0.30,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )


# ============================================================
# 8. COMPLETE EXPORT
# ============================================================


def export_all(
    scenarios: list[Result],
    metrics: list[Result],
    ranking: list[Result],
    switching: list[Result],
    break_even: list[Result],
    technology_2030: list[Result],
    summary: Result,
) -> Result:
    """Export all tables, charts and the JSON summary."""

    paths = {
        "scenario_results_csv": write_csv(
            scenarios,
            CSV_FILES[
                "scenarios"
            ],
        ),
        "metrics_csv": write_csv(
            metrics,
            CSV_FILES[
                "metrics"
            ],
        ),
        "ranking_csv": write_csv(
            ranking,
            CSV_FILES[
                "ranking"
            ],
        ),
        "switching_csv": write_csv(
            switching,
            CSV_FILES[
                "switching"
            ],
        ),
        "break_even_csv": write_csv(
            break_even,
            CSV_FILES[
                "break_even"
            ],
        ),
        "technology_2030_csv": write_csv(
            technology_2030,
            CSV_FILES[
                "technology_2030"
            ],
        ),
        "cgh2_tornado": plot_tornado(
            metrics,
            "cgh2",
            FIGURE_FILES[
                "cgh2_tornado"
            ],
        ),
        "lh2_tornado": plot_tornado(
            metrics,
            "lh2",
            FIGURE_FILES[
                "lh2_tornado"
            ],
        ),
        "span_chart": plot_span(
            metrics,
            FIGURE_FILES[
                "span"
            ],
        ),
        "switching_chart": plot_switching(
            metrics,
            FIGURE_FILES[
                "switching"
            ],
        ),
        "technology_2030_chart": plot_2030(
            technology_2030,
            FIGURE_FILES[
                "technology_2030"
            ],
        ),
    }

    JSON_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with JSON_FILE.open(
        mode="w",
        encoding="utf-8",
    ) as file:
        json.dump(
            summary,
            file,
            indent=4,
            ensure_ascii=False,
            default=str,
        )

    paths[
        "summary_json"
    ] = JSON_FILE

    return paths


# ============================================================
# 9. TERMINAL REPORTING
# ============================================================


def print_results(
    base: Result,
    metrics: list[Result],
    ranking: list[Result],
    switching: list[Result],
    break_even: list[Result],
    technology_2030: list[Result],
    paths: Result,
) -> None:
    """Print the principal results and output locations."""

    print(
        "\n"
        + "=" * 88
    )

    print(
        "SENSITIVITY ANALYSIS - VALIDATED BASE CASE"
    )

    print(
        "=" * 88
    )

    print(
        f"CGH2 LCOB: "
        f"{base['cgh2_lcob_eur_per_kg']:.4f} "
        f"EUR/kg H2"
    )

    print(
        f"LH2 LCOB:  "
        f"{base['lh2_lcob_eur_per_kg']:.4f} "
        f"EUR/kg H2"
    )

    print(
        f"Base winner: "
        f"{base['winner']}"
    )

    print(
        "\nONE-AT-A-TIME RESULTS"
    )

    print(
        "-" * 118
    )

    print(
        f"{'Parameter':<28}"
        f"{'CGH2 low':>12}"
        f"{'CGH2 base':>12}"
        f"{'CGH2 high':>12}"
        f"{'LH2 low':>12}"
        f"{'LH2 base':>12}"
        f"{'LH2 high':>12}"
        f"{'Switch':>10}"
    )

    for row in metrics:
        if row[
            "pathway_switch_occurs"
        ]:
            switch_text = (
                "YES"
            )
        else:
            switch_text = (
                "NO"
            )

        print(
            f"{row['parameter_label']:<28}"
            f"{row['cgh2_low_lcob']:>12.2f}"
            f"{row['cgh2_base_lcob']:>12.2f}"
            f"{row['cgh2_high_lcob']:>12.2f}"
            f"{row['lh2_low_lcob']:>12.2f}"
            f"{row['lh2_base_lcob']:>12.2f}"
            f"{row['lh2_high_lcob']:>12.2f}"
            f"{switch_text:>10}"
        )

    print(
        "\nSENSITIVITY RANKING"
    )

    for pathway in (
        "CGH2",
        "LH2",
    ):
        print(
            f"\n{pathway}"
        )

        for row in ranking:
            if row[
                "pathway"
            ] == pathway:
                print(
                    f"{row['rank']:>2}. "
                    f"{row['parameter_label']:<30} "
                    f"{row['impact_span_eur_per_kg']:.4f} "
                    f"EUR/kg"
                )

    print(
        "\nPATHWAY SWITCHING"
    )

    switched = [
        row
        for row in switching
        if row[
            "pathway_switch_occurs"
        ]
    ]

    if not switched:
        print(
            "No pathway switch occurred within the tested ranges."
        )

    for row in switched:
        print(
            f"{row['parameter_label']:<28} "
            f"Low={row['low_winner']}  "
            f"Base={row['base_winner']}  "
            f"High={row['high_winner']}"
        )

    print(
        "\nBREAK-EVEN VALUES"
    )

    for row in break_even:
        value = (
            row[
                "break_even_value"
            ]
        )

        if value is None:
            value_text = (
                "not found"
            )
        else:
            value_text = (
                f"{value:.6f}"
            )

        print(
            f"{row['parameter_label']:<30} "
            f"{value_text} "
            f"{row['unit']}"
        )

    print(
        "\nOPTIMISTIC 2030 SCENARIOS"
    )

    for row in technology_2030:
        print(
            f"{row['scenario']:<36} "
            f"CGH2={row['cgh2_lcob_eur_per_kg']:.2f}  "
            f"LH2={row['lh2_lcob_eur_per_kg']:.2f}  "
            f"Winner={row['winner']}"
        )

    print(
        "\nOUTPUT FILES"
    )

    for (
        name,
        path,
    ) in paths.items():
        print(
            f"{name:<28} "
            f"{path}"
        )

    print(
        "\nSENSITIVITY ANALYSIS STATUS: PASS"
    )


# ============================================================
# 10. COMPLETE ANALYSIS RUNNER
# ============================================================


def run_sensitivity_analysis() -> Result:
    """Run the complete sensitivity study."""

    base = validate_base_case()

    scenarios = run_oat()

    metrics = build_metrics(
        scenarios
    )

    ranking = build_ranking(
        metrics
    )

    switching = build_switching(
        metrics
    )

    technology_2030 = run_2030_scenarios()

    break_even = run_break_even()

    summary = {
        "base_case": (
            base
        ),
        "scenario_results": (
            scenarios
        ),
        "metrics": (
            metrics
        ),
        "ranking": (
            ranking
        ),
        "pathway_switching": (
            switching
        ),
        "technology_2030": (
            technology_2030
        ),
        "break_even": (
            break_even
        ),
    }

    paths = export_all(
        scenarios,
        metrics,
        ranking,
        switching,
        break_even,
        technology_2030,
        summary,
    )

    # I check the base case again to confirm that no scenario changed config.py.
    final_base = validate_base_case()

    cgh2_unchanged = math.isclose(
        final_base[
            "cgh2_lcob_eur_per_kg"
        ],
        base[
            "cgh2_lcob_eur_per_kg"
        ],
        rel_tol=0.0,
        abs_tol=1e-12,
    )

    lh2_unchanged = math.isclose(
        final_base[
            "lh2_lcob_eur_per_kg"
        ],
        base[
            "lh2_lcob_eur_per_kg"
        ],
        rel_tol=0.0,
        abs_tol=1e-12,
    )

    if not cgh2_unchanged:
        raise RuntimeError(
            "The CGH2 base case changed during the analysis."
        )

    if not lh2_unchanged:
        raise RuntimeError(
            "The LH2 base case changed during the analysis."
        )

    summary[
        "output_paths"
    ] = {
        name: str(
            path
        )
        for (
            name,
            path,
        ) in paths.items()
    }

    print_results(
        base,
        metrics,
        ranking,
        switching,
        break_even,
        technology_2030,
        paths,
    )

    return summary


if __name__ == "__main__":
    run_sensitivity_analysis()