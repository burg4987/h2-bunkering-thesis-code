"""
modules/monte_carlo.py

Monte Carlo uncertainty analysis for my Hamburg hydrogen bunkering hub model.
The module uses the same eight uncertain inputs and the same dependent-value
refresh logic as sensitivity.py. Every run uses an independent configuration,
so config.py is not changed.

Author: Chanuka Liyanage
"""

from __future__ import annotations

import json
import math
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
import pandas as pd

import config
from modules.cost_model import run_cost_model


Result = dict[str, Any]


# ============================================================
# 1. SETTINGS
# ============================================================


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
    "electrolyser_capex_eur_per_kw": "ELECTROLYSER_CAPEX_EUR_PER_KW",
    "cgh2_storage_capex_eur_per_kg": "CGH2_STORAGE_CAPEX_EUR_PER_KG",
    "lh2_tank_capex_eur_per_kg": "LH2_TANK_CAPEX_EUR_PER_KG",
    "liquefaction_energy_kwh_per_kg": "LIQUEFACTION_SPECIFIC_ENERGY",
    "truck_delivery_price_eur_per_kg": "LH2_TRANSPORT_COST",
    "discount_rate": "DISCOUNT_RATE",
    "annual_h2_throughput_kg": "ANNUAL_H2_KG",
}

RUNS = int(getattr(config, "MONTE_CARLO_RUNS", 10_000))
SEED = int(getattr(config, "RANDOM_SEED", 42))
TIE_TOLERANCE = 0.25
THRESHOLDS = [20.0, 25.0, 30.0, 35.0]
THROUGHPUT_MAX = 13_900.0
CONVERGENCE_STEP = 100
BASE_CGH2 = float(getattr(config, "LCOB_CGH2_TARGET", 25.15))
BASE_LH2 = float(getattr(config, "LCOB_LH2_TARGET", 24.90))

OUTPUT_DIR = config.OUTPUT_DIR
FIGURE_DIR = config.FIGURE_DIR
JSON_FILE = OUTPUT_DIR / "monte_carlo_summary.json"

CGH2_COLOR = "#1f77b4"
LH2_COLOR = "#ff7f0e"
TIE_COLOR = "#9e9e9e"
LCOH_COLOR = "#2ca02c"
DARK_COLOR = "#222222"

LCOH_BOUNDARY = [
    "electrolyser",
    "gas cleaning",
    "transformer and grid connection",
    "electrolysis electricity",
    "electrolyser O&M",
    "stack replacement",
    "water",
    "nitrogen",
]

CSV_FILES = {
    "samples": OUTPUT_DIR / "monte_carlo_samples.csv",
    "summary": OUTPUT_DIR / "monte_carlo_summary.csv",
    "percentiles": OUTPUT_DIR / "monte_carlo_percentiles.csv",
    "probabilities": OUTPUT_DIR / "monte_carlo_pathway_probabilities.csv",
    "thresholds": OUTPUT_DIR / "monte_carlo_thresholds.csv",
    "correlations": OUTPUT_DIR / "monte_carlo_correlations.csv",
    "input_statistics": OUTPUT_DIR / "monte_carlo_input_statistics.csv",
    "convergence": OUTPUT_DIR / "monte_carlo_convergence.csv",
    "decision_boundary": OUTPUT_DIR / "monte_carlo_decision_boundary.csv",
    "conditional_statistics": OUTPUT_DIR / "monte_carlo_conditional_statistics.csv",
    "lcoh_summary": OUTPUT_DIR / "monte_carlo_lcoh_summary.csv",
    "lcoh_percentiles": OUTPUT_DIR / "monte_carlo_lcoh_percentiles.csv",
    "samples_2030": OUTPUT_DIR / "monte_carlo_2030_samples.csv",
    "summary_2030": OUTPUT_DIR / "monte_carlo_2030_summary.csv",
    "percentiles_2030": OUTPUT_DIR / "monte_carlo_2030_percentiles.csv",
    "probabilities_2030": OUTPUT_DIR / "monte_carlo_2030_pathway_probabilities.csv",
}

FIGURE_FILES = {
    "distributions": FIGURE_DIR / "monte_carlo_lcob_distributions.png",
    "ecdf": FIGURE_DIR / "monte_carlo_lcob_ecdf.png",
    "difference": FIGURE_DIR / "monte_carlo_pathway_difference.png",
    "probability": FIGURE_DIR / "monte_carlo_pathway_probability.png",
    "thresholds": FIGURE_DIR / "monte_carlo_threshold_exceedance.png",
    "cgh2_correlation": FIGURE_DIR / "monte_carlo_cgh2_rank_correlation.png",
    "lh2_correlation": FIGURE_DIR / "monte_carlo_lh2_rank_correlation.png",
    "heatmap": FIGURE_DIR / "monte_carlo_correlation_heatmap.png",
    "convergence": FIGURE_DIR / "monte_carlo_convergence.png",
    "boxplot": FIGURE_DIR / "monte_carlo_lcob_boxplot.png",
    "electricity_scatter": FIGURE_DIR / "mc_electricity_price_vs_lcob.png",
    "throughput_scatter": FIGURE_DIR / "mc_throughput_vs_lcob.png",
    "discount_scatter": FIGURE_DIR / "mc_discount_rate_vs_lcob.png",
    "decision_map": FIGURE_DIR / "monte_carlo_2d_decision_map.png",
    "conditional_inputs": FIGURE_DIR / "monte_carlo_conditional_inputs.png",
    "lcoh_distribution": FIGURE_DIR / "monte_carlo_lcoh_distribution.png",
    "lcoh_vs_lcob": FIGURE_DIR / "monte_carlo_lcoh_vs_lcob.png",
    "scenario_2030": FIGURE_DIR / "monte_carlo_2030_scenario.png",
    "base_vs_2030": FIGURE_DIR / "monte_carlo_base_vs_2030_probability.png",
}


# ============================================================
# 2. CONFIGURATION HANDLING
# ============================================================


def copy_config() -> SimpleNamespace:
    """Create one independent configuration for a sampled scenario."""

    values = {
        name: deepcopy(getattr(config, name))
        for name in dir(config)
        if name.isupper()
    }
    return SimpleNamespace(**values)


def calculate_crf(rate: float, years: int) -> float:
    """Calculate the capital recovery factor."""

    if rate <= 0.0 or years <= 0:
        raise ValueError("Discount rate and lifetime must be positive.")
    factor = (1.0 + rate) ** years
    return rate * factor / (factor - 1.0)


def refresh(scenario: SimpleNamespace) -> SimpleNamespace:
    """Recalculate all values affected by the sampled inputs."""

    scenario.ELECTRICITY_PRICE_EUR_PER_KWH = scenario.ELECTRICITY_PRICE
    scenario.DISCOUNT_RATE_FRACTION = scenario.DISCOUNT_RATE
    scenario.PROJECT_LIFETIME_YEARS = scenario.LIFETIME_YEARS
    scenario.CRF = calculate_crf(
        scenario.DISCOUNT_RATE,
        scenario.LIFETIME_YEARS,
    )
    scenario.EXACT_CAPITAL_RECOVERY_FACTOR = scenario.CRF
    scenario.CAPITAL_RECOVERY_FACTOR = scenario.CRF

    scenario.ANNUAL_H2_THROUGHPUT_KG = scenario.ANNUAL_H2_KG
    scenario.ANNUAL_DESIGN_H2_THROUGHPUT_KG = scenario.ANNUAL_H2_KG
    scenario.EXPECTED_ANNUAL_H2_THROUGHPUT_KG = scenario.ANNUAL_H2_KG
    scenario.ELECTROLYSER_ANNUAL_PRODUCTION_ENERGY_KWH = (
        scenario.ANNUAL_H2_KG
        * scenario.ELECTROLYSER_SPECIFIC_ENERGY
    )

    scenario.CAPEX_ELECTROLYSER_A = (
        scenario.EXPECTED_ROUNDED_ELECTROLYSER_POWER_KW
        * scenario.ELECTROLYSER_CAPEX_EUR_PER_KW
    )
    scenario.CAPEX_ELECTROLYSER_B = scenario.CAPEX_ELECTROLYSER_A

    scenario.CAPEX_CGH2_STORAGE = (
        scenario.CGH2_INSTALLED_STORAGE_CAPACITY_KG
        * scenario.CGH2_STORAGE_CAPEX_EUR_PER_KG
    )

    scenario.CAPEX_LH2_TANK = (
        scenario.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
        * scenario.LH2_TANK_CAPEX_EUR_PER_KG
    )

    scenario.CAPEX_A = dict(scenario.CAPEX_A)
    scenario.CAPEX_B = dict(scenario.CAPEX_B)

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

    scenario.LCOB_CGH2_TARGET = BASE_CGH2
    scenario.LCOB_LH2_TARGET = BASE_LH2

    return scenario


def scenario_from_row(
    row: pd.Series | dict[str, float],
) -> SimpleNamespace:
    """Build one complete scenario from sampled values."""

    scenario = copy_config()

    for parameter in PARAMETERS:
        setattr(
            scenario,
            TARGET_ATTRIBUTE[parameter],
            float(row[parameter]),
        )

    return refresh(scenario)


def validate_base_case() -> Result:
    """Confirm that the Monte Carlo module reproduces the validated model."""

    model = run_cost_model(
        config_module=refresh(copy_config()),
        print_summary=False,
    )

    cgh2 = float(
        model["cgh2"]["lcob_eur_per_kg"]
    )

    lh2 = float(
        model["lh2"]["lcob_eur_per_kg"]
    )

    if not math.isclose(
        cgh2,
        BASE_CGH2,
        abs_tol=0.01,
    ):
        raise RuntimeError(
            "CGH2 base LCOB does not match the validated model."
        )

    if not math.isclose(
        lh2,
        BASE_LH2,
        abs_tol=0.01,
    ):
        raise RuntimeError(
            "LH2 base LCOB does not match the validated model."
        )

    return {
        "cgh2_lcob_eur_per_kg": cgh2,
        "lh2_lcob_eur_per_kg": lh2,
        "gap_lh2_minus_cgh2_eur_per_kg": lh2 - cgh2,
    }


# ============================================================
# 3. DISTRIBUTIONS AND SAMPLING
# ============================================================


def distributions_2026() -> Result:
    """Return the triangular input distributions for the current case."""

    result: Result = {}

    for parameter in PARAMETERS:
        source = config.SENSITIVITY[parameter]
        high = float(source["high"])

        if parameter == "annual_h2_throughput_kg":
            high = min(
                high,
                THROUGHPUT_MAX,
            )

        result[parameter] = {
            "label": LABELS[parameter],
            "distribution": "triangular",
            "low": float(source["low"]),
            "mode": float(source["base"]),
            "high": high,
            "unit": source["unit"],
        }

    return result


def distributions_2030(base: Result) -> Result:
    """Return the storage-learning distributions for the 2030 case."""

    result = {
        key: dict(value)
        for key, value in base.items()
    }

    result[
        "cgh2_storage_capex_eur_per_kg"
    ].update(
        low=200.0,
        mode=300.0,
        high=400.0,
    )

    result[
        "lh2_tank_capex_eur_per_kg"
    ].update(
        low=180.0,
        mode=245.0,
        high=320.0,
    )

    return result


def sample_inputs(
    distributions: Result,
    seed: int,
) -> pd.DataFrame:
    """Draw all uncertain inputs with reproducible triangular sampling."""

    rng = np.random.default_rng(seed)
    data: Result = {}

    for parameter, values in distributions.items():
        low = float(values["low"])
        mode = float(values["mode"])
        high = float(values["high"])

        if not low <= mode <= high:
            raise ValueError(
                f"Invalid distribution for {parameter}."
            )

        data[parameter] = rng.triangular(
            low,
            mode,
            high,
            RUNS,
        )

    frame = pd.DataFrame(data)

    frame.insert(
        0,
        "simulation_id",
        np.arange(1, RUNS + 1),
    )

    return frame


def triangular_mean(
    low: float,
    mode: float,
    high: float,
) -> float:
    """Return the theoretical triangular mean."""

    return (
        low
        + mode
        + high
    ) / 3.0


def triangular_std(
    low: float,
    mode: float,
    high: float,
) -> float:
    """Return the theoretical triangular standard deviation."""

    variance = (
        low**2
        + mode**2
        + high**2
        - low * mode
        - low * high
        - mode * high
    ) / 18.0

    return math.sqrt(variance)


# ============================================================
# 4. COST MODEL AND LCOH
# ============================================================


def calculate_lcoh(
    model: Result,
    scenario: SimpleNamespace,
) -> float:
    """Calculate production-only LCOH using a stated system boundary."""

    capex = model["cgh2"]["capex"]
    opex = model["cgh2"]["opex"]

    equipment = (
        float(capex["A1_electrolyser_eur"])
        + float(capex["A5_gas_cleaning_eur"])
        + float(capex["A6_transformer_grid_eur"])
    )

    total_capex = equipment * (
        1.0
        + float(scenario.EPC_RATE)
        + float(scenario.CONTINGENCY_RATE)
    )

    annualised_capex = (
        total_capex
        * float(scenario.CRF)
    )

    production_opex = sum(
        float(opex[key])
        for key in (
            "A9_electrolyser_electricity_eur_per_year",
            "A12_electrolyser_om_eur_per_year",
            "A14_stack_replacement_eur_per_year",
            "A15_water_eur_per_year",
            "A16_nitrogen_eur_per_year",
        )
    )

    return (
        annualised_capex
        + production_opex
    ) / float(
        scenario.ANNUAL_H2_KG
    )


def run_one(
    row: pd.Series,
) -> Result:
    """Calculate LCOB and LCOH for one sampled scenario."""

    scenario = scenario_from_row(row)

    model = run_cost_model(
        config_module=scenario,
        print_summary=False,
    )

    cgh2 = float(
        model["cgh2"]["lcob_eur_per_kg"]
    )

    lh2 = float(
        model["lh2"]["lcob_eur_per_kg"]
    )

    gap = lh2 - cgh2
    lcoh = calculate_lcoh(
        model,
        scenario,
    )

    if gap > TIE_TOLERANCE:
        preference = "CGH2"
    elif gap < -TIE_TOLERANCE:
        preference = "LH2"
    else:
        preference = "Practical tie"

    if gap > 0.0:
        mathematical_winner = "CGH2"
    elif gap < 0.0:
        mathematical_winner = "LH2"
    else:
        mathematical_winner = "Exact tie"

    return {
        "cgh2_lcob_eur_per_kg": cgh2,
        "lh2_lcob_eur_per_kg": lh2,
        "gap_lh2_minus_cgh2_eur_per_kg": gap,
        "lcoh_eur_per_kg": lcoh,
        "cgh2_infrastructure_adder_eur_per_kg": (
            cgh2 - lcoh
        ),
        "lh2_infrastructure_adder_eur_per_kg": (
            lh2 - lcoh
        ),
        "preferred_pathway": preference,
        "mathematical_winner": mathematical_winner,
    }


def run_simulation(
    inputs: pd.DataFrame,
    name: str,
) -> pd.DataFrame:
    """Run the full cost model for every sampled row."""

    print(
        f"\nRunning {name}: "
        f"{len(inputs):,} simulations"
    )

    rows: list[Result] = []

    for index, (_, row) in enumerate(
        inputs.iterrows(),
        start=1,
    ):
        rows.append(
            run_one(row)
        )

        if (
            index % 1_000 == 0
            or index == len(inputs)
        ):
            print(
                f"  Completed {index:,} "
                f"of {len(inputs):,}"
            )

    result = pd.concat(
        [
            inputs.reset_index(drop=True),
            pd.DataFrame(rows),
        ],
        axis=1,
    )

    result.insert(
        1,
        "scenario",
        name,
    )

    return result


# ============================================================
# 5. STATISTICS AND TABLES
# ============================================================


def describe(
    series: pd.Series,
    base: float | None = None,
) -> Result:
    """Return the full statistical summary for one output."""

    values = series.to_numpy(float)
    mean = float(np.mean(values))
    std = float(
        np.std(
            values,
            ddof=1,
        )
    )

    result = {
        "base_value": base,
        "mean": mean,
        "median": float(np.percentile(values, 50)),
        "standard_deviation": std,
        "minimum": float(np.min(values)),
        "p05": float(np.percentile(values, 5)),
        "p25": float(np.percentile(values, 25)),
        "p50": float(np.percentile(values, 50)),
        "p75": float(np.percentile(values, 75)),
        "p95": float(np.percentile(values, 95)),
        "maximum": float(np.max(values)),
        "coefficient_of_variation_pct": (
            std / mean * 100.0
        ),
    }

    result["uncertainty_interval_90"] = {
        "lower": result["p05"],
        "upper": result["p95"],
    }

    if base is not None:
        result["p50_deviation_from_base_pct"] = (
            (
                result["p50"]
                - base
            )
            / base
            * 100.0
        )

    return result


def build_summary(
    samples: pd.DataFrame,
) -> Result:
    """Summarize LCOB, pathway difference, LCOH and infrastructure adders."""

    return {
        "cgh2": describe(
            samples["cgh2_lcob_eur_per_kg"],
            BASE_CGH2,
        ),
        "lh2": describe(
            samples["lh2_lcob_eur_per_kg"],
            BASE_LH2,
        ),
        "pathway_difference": describe(
            samples[
                "gap_lh2_minus_cgh2_eur_per_kg"
            ],
            BASE_LH2 - BASE_CGH2,
        ),
        "lcoh": describe(
            samples["lcoh_eur_per_kg"]
        ),
        "cgh2_infrastructure_adder": describe(
            samples[
                "cgh2_infrastructure_adder_eur_per_kg"
            ]
        ),
        "lh2_infrastructure_adder": describe(
            samples[
                "lh2_infrastructure_adder_eur_per_kg"
            ]
        ),
    }


def summary_frame(
    summary: Result,
) -> pd.DataFrame:
    """Create the full thesis-ready summary table."""

    labels = {
        "cgh2": "CGH2 LCOB",
        "lh2": "LH2 LCOB",
        "pathway_difference": "LH2 minus CGH2",
        "lcoh": "Production-only LCOH",
        "cgh2_infrastructure_adder": (
            "CGH2 infrastructure adder"
        ),
        "lh2_infrastructure_adder": (
            "LH2 infrastructure adder"
        ),
    }

    rows = []

    for key, label in labels.items():
        row = {
            "output": key,
            "label": label,
            "unit": "EUR/kg H2",
            **{
                name: value
                for name, value in summary[key].items()
                if not isinstance(value, dict)
            },
            "uncertainty_interval_90_lower": (
                summary[key]["p05"]
            ),
            "uncertainty_interval_90_upper": (
                summary[key]["p95"]
            ),
        }

        rows.append(row)

    return pd.DataFrame(rows)


def percentile_frame(
    summary: Result,
    include_lcoh: bool = False,
) -> pd.DataFrame:
    """Create a compact P5/P25/P50/P75/P95 table."""

    items = [
        ("cgh2", "CGH2 LCOB"),
        ("lh2", "LH2 LCOB"),
        (
            "pathway_difference",
            "LH2 minus CGH2",
        ),
    ]

    if include_lcoh:
        items = [
            (
                "lcoh",
                "Production-only LCOH",
            ),
            (
                "cgh2_infrastructure_adder",
                "CGH2 infrastructure adder",
            ),
            (
                "lh2_infrastructure_adder",
                "LH2 infrastructure adder",
            ),
        ]

    return pd.DataFrame(
        [
            {
                "output": key,
                "label": label,
                "unit": "EUR/kg H2",
                **{
                    name: summary[key][name]
                    for name in (
                        "p05",
                        "p25",
                        "p50",
                        "p75",
                        "p95",
                    )
                },
            }
            for key, label in items
        ]
    )
def probability_summary(
    samples: pd.DataFrame,
) -> Result:
    """Calculate mathematical and practical pathway probabilities."""

    gap = samples[
        "gap_lh2_minus_cgh2_eur_per_kg"
    ]

    total = len(samples)

    def item(
        mask: pd.Series,
    ) -> Result:
        count = int(mask.sum())

        return {
            "simulation_count": count,
            "probability": count / total,
            "probability_pct": (
                count / total * 100.0
            ),
        }

    return {
        "number_of_runs": total,
        "tie_tolerance_eur_per_kg": TIE_TOLERANCE,
        "mathematical": {
            "cgh2_cheaper": item(
                gap > 0.0
            ),
            "lh2_cheaper": item(
                gap < 0.0
            ),
            "exact_tie": item(
                gap == 0.0
            ),
        },
        "practical": {
            "cgh2_clearly_cheaper": item(
                gap > TIE_TOLERANCE
            ),
            "lh2_clearly_cheaper": item(
                gap < -TIE_TOLERANCE
            ),
            "practical_tie": item(
                gap.abs()
                <= TIE_TOLERANCE
            ),
        },
    }


def probability_frame(
    probabilities: Result,
) -> pd.DataFrame:
    """Convert pathway probabilities to a CSV table."""

    rows = []

    for definition in (
        "mathematical",
        "practical",
    ):
        for outcome, values in probabilities[
            definition
        ].items():
            rows.append(
                {
                    "definition": definition,
                    "outcome": outcome,
                    **values,
                    "tie_tolerance_eur_per_kg": (
                        TIE_TOLERANCE
                        if definition == "practical"
                        else 0.0
                    ),
                }
            )

    return pd.DataFrame(rows)


def threshold_frame(
    samples: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate LCOB exceedance probabilities for selected thresholds."""

    rows = []

    for threshold in THRESHOLDS:
        for pathway, column in (
            (
                "CGH2",
                "cgh2_lcob_eur_per_kg",
            ),
            (
                "LH2",
                "lh2_lcob_eur_per_kg",
            ),
        ):
            above = int(
                (
                    samples[column]
                    > threshold
                ).sum()
            )

            below = (
                len(samples)
                - above
            )

            rows.append(
                {
                    "pathway": pathway,
                    "threshold_eur_per_kg": threshold,
                    "count_above": above,
                    "probability_above": (
                        above / len(samples)
                    ),
                    "probability_above_pct": (
                        above
                        / len(samples)
                        * 100.0
                    ),
                    "count_at_or_below": below,
                    "probability_at_or_below": (
                        below / len(samples)
                    ),
                    "probability_at_or_below_pct": (
                        below
                        / len(samples)
                        * 100.0
                    ),
                }
            )

    return pd.DataFrame(rows)


def input_statistics_frame(
    samples: pd.DataFrame,
    distributions: Result,
) -> pd.DataFrame:
    """Verify the sampled values against triangular theory."""

    rows = []

    for parameter in PARAMETERS:
        values = samples[parameter]
        item = distributions[parameter]

        low = item["low"]
        mode = item["mode"]
        high = item["high"]

        expected_mean = triangular_mean(
            low,
            mode,
            high,
        )

        sampled_mean = float(
            values.mean()
        )

        error = (
            abs(
                sampled_mean
                - expected_mean
            )
            / expected_mean
            * 100.0
        )

        rows.append(
            {
                "parameter_key": parameter,
                "parameter_label": LABELS[parameter],
                "distribution": "triangular",
                "unit": item["unit"],
                "low": low,
                "mode": mode,
                "high": high,
                "theoretical_mean": expected_mean,
                "sampled_mean": sampled_mean,
                "relative_mean_error_pct": error,
                "theoretical_standard_deviation": triangular_std(
                    low,
                    mode,
                    high,
                ),
                "sampled_standard_deviation": float(
                    values.std(ddof=1)
                ),
                "sampled_minimum": float(
                    values.min()
                ),
                "sampled_maximum": float(
                    values.max()
                ),
                "mean_validation_passed": (
                    error <= 2.0
                ),
                "bounds_validation_passed": (
                    float(values.min())
                    >= low
                    and float(values.max())
                    <= high
                ),
            }
        )

    return pd.DataFrame(rows)


def correlation_frame(
    samples: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate Spearman correlations using ranked values."""

    outputs = [
        "cgh2_lcob_eur_per_kg",
        "lh2_lcob_eur_per_kg",
        "gap_lh2_minus_cgh2_eur_per_kg",
    ]

    ranked = samples[
        PARAMETERS + outputs
    ].rank(
        method="average"
    )

    matrix = ranked.corr(
        method="pearson"
    )

    rows = []

    for parameter in PARAMETERS:
        rows.append(
            {
                "parameter_key": parameter,
                "parameter_label": LABELS[parameter],
                "cgh2_spearman_rho": float(
                    matrix.loc[
                        parameter,
                        outputs[0],
                    ]
                ),
                "lh2_spearman_rho": float(
                    matrix.loc[
                        parameter,
                        outputs[1],
                    ]
                ),
                "gap_spearman_rho": float(
                    matrix.loc[
                        parameter,
                        outputs[2],
                    ]
                ),
            }
        )

    frame = pd.DataFrame(rows)

    for column, rank_column in (
        (
            "cgh2_spearman_rho",
            "cgh2_absolute_rank",
        ),
        (
            "lh2_spearman_rho",
            "lh2_absolute_rank",
        ),
        (
            "gap_spearman_rho",
            "gap_absolute_rank",
        ),
    ):
        frame[rank_column] = (
            frame[column]
            .abs()
            .rank(
                method="min",
                ascending=False,
            )
            .astype(int)
        )

    return frame


def convergence_frame(
    samples: pd.DataFrame,
) -> pd.DataFrame:
    """Calculate running means and mathematical winner probabilities."""

    cgh2 = samples[
        "cgh2_lcob_eur_per_kg"
    ].to_numpy(float)

    lh2 = samples[
        "lh2_lcob_eur_per_kg"
    ].to_numpy(float)

    gap = samples[
        "gap_lh2_minus_cgh2_eur_per_kg"
    ].to_numpy(float)

    checkpoints = list(
        range(
            CONVERGENCE_STEP,
            len(samples) + 1,
            CONVERGENCE_STEP,
        )
    )

    if checkpoints[-1] != len(samples):
        checkpoints.append(
            len(samples)
        )

    cgh2_sum = np.cumsum(cgh2)
    lh2_sum = np.cumsum(lh2)
    cgh2_wins = np.cumsum(
        gap > 0.0
    )
    lh2_wins = np.cumsum(
        gap < 0.0
    )

    return pd.DataFrame(
        [
            {
                "simulation_count": count,
                "running_mean_cgh2_lcob": (
                    cgh2_sum[count - 1]
                    / count
                ),
                "running_mean_lh2_lcob": (
                    lh2_sum[count - 1]
                    / count
                ),
                "running_probability_cgh2_cheaper": (
                    cgh2_wins[count - 1]
                    / count
                ),
                "running_probability_lh2_cheaper": (
                    lh2_wins[count - 1]
                    / count
                ),
            }
            for count in checkpoints
        ]
    )


def convergence_validation(
    frame: pd.DataFrame,
) -> Result:
    """Compare the 90% checkpoint with the final result."""

    final = frame.iloc[-1]

    target = int(
        final["simulation_count"]
        * 0.90
    )

    previous = frame.iloc[
        (
            frame["simulation_count"]
            - target
        )
        .abs()
        .argmin()
    ]

    cgh2_mean_change = (
        abs(
            final[
                "running_mean_cgh2_lcob"
            ]
            - previous[
                "running_mean_cgh2_lcob"
            ]
        )
        / final[
            "running_mean_cgh2_lcob"
        ]
        * 100.0
    )

    lh2_mean_change = (
        abs(
            final[
                "running_mean_lh2_lcob"
            ]
            - previous[
                "running_mean_lh2_lcob"
            ]
        )
        / final[
            "running_mean_lh2_lcob"
        ]
        * 100.0
    )

    cgh2_probability_change = abs(
        final[
            "running_probability_cgh2_cheaper"
        ]
        - previous[
            "running_probability_cgh2_cheaper"
        ]
    )

    lh2_probability_change = abs(
        final[
            "running_probability_lh2_cheaper"
        ]
        - previous[
            "running_probability_lh2_cheaper"
        ]
    )

    return {
        "comparison_checkpoint": int(
            previous["simulation_count"]
        ),
        "final_checkpoint": int(
            final["simulation_count"]
        ),
        "cgh2_running_mean_change_pct": float(
            cgh2_mean_change
        ),
        "lh2_running_mean_change_pct": float(
            lh2_mean_change
        ),
        "cgh2_probability_change": float(
            cgh2_probability_change
        ),
        "lh2_probability_change": float(
            lh2_probability_change
        ),
        "mean_stability_passed": (
            cgh2_mean_change <= 1.0
            and lh2_mean_change <= 1.0
        ),
        "probability_stability_passed": (
            cgh2_probability_change <= 0.02
            and lh2_probability_change <= 0.02
        ),
    }


# ============================================================
# 6. CONDITIONAL WINNING CONDITIONS
# ============================================================


def conditional_statistics(
    samples: pd.DataFrame,
) -> tuple[pd.DataFrame, Result]:
    """Describe typical inputs for every mathematical and practical outcome."""

    gap = samples[
        "gap_lh2_minus_cgh2_eur_per_kg"
    ]

    groups = {
        "cgh2_mathematically_cheaper": (
            gap > 0.0
        ),
        "lh2_mathematically_cheaper": (
            gap < 0.0
        ),
        "cgh2_clearly_cheaper": (
            gap > TIE_TOLERANCE
        ),
        "lh2_clearly_cheaper": (
            gap < -TIE_TOLERANCE
        ),
        "practical_tie": (
            gap.abs()
            <= TIE_TOLERANCE
        ),
    }

    rows = []
    nested: Result = {}

    for group, mask in groups.items():
        selected = samples.loc[
            mask,
            PARAMETERS,
        ]

        nested[group] = {
            "simulation_count": int(mask.sum()),
            "probability": float(mask.mean()),
            "input_means": {},
            "input_medians": {},
            "input_standard_deviations": {},
            "input_p25": {},
            "input_p75": {},
        }

        for parameter in PARAMETERS:
            values = selected[parameter]

            stats = {
                "mean": (
                    float(values.mean())
                    if len(values)
                    else None
                ),
                "median": (
                    float(values.median())
                    if len(values)
                    else None
                ),
                "standard_deviation": (
                    float(values.std(ddof=1))
                    if len(values) > 1
                    else 0.0
                    if len(values)
                    else None
                ),
                "p25": (
                    float(values.quantile(0.25))
                    if len(values)
                    else None
                ),
                "p75": (
                    float(values.quantile(0.75))
                    if len(values)
                    else None
                ),
            }

            nested[group][
                "input_means"
            ][parameter] = stats["mean"]

            nested[group][
                "input_medians"
            ][parameter] = stats["median"]

            nested[group][
                "input_standard_deviations"
            ][parameter] = stats[
                "standard_deviation"
            ]

            nested[group][
                "input_p25"
            ][parameter] = stats["p25"]

            nested[group][
                "input_p75"
            ][parameter] = stats["p75"]

            rows.append(
                {
                    "outcome_group": group,
                    "parameter_key": parameter,
                    "parameter_label": LABELS[parameter],
                    "unit": config.SENSITIVITY[
                        parameter
                    ]["unit"],
                    "simulation_count": int(
                        mask.sum()
                    ),
                    "group_probability": float(
                        mask.mean()
                    ),
                    "group_probability_pct": float(
                        mask.mean()
                        * 100.0
                    ),
                    **stats,
                }
            )

    return (
        pd.DataFrame(rows),
        nested,
    )


def gap_for_values(
    electricity_price: float,
    throughput: float,
) -> float:
    """Return LH2 minus CGH2 LCOB with the other six inputs at base values."""

    row = {
        parameter: float(
            config.SENSITIVITY[
                parameter
            ]["base"]
        )
        for parameter in PARAMETERS
    }

    row[
        "electricity_price_eur_per_kwh"
    ] = electricity_price

    row[
        "annual_h2_throughput_kg"
    ] = throughput

    series = pd.Series(row)

    return float(
        run_one(
            series
        )[
            "gap_lh2_minus_cgh2_eur_per_kg"
        ]
    )


def electricity_break_even() -> float | None:
    """Reproduce the one-at-a-time electricity-price break-even."""

    left = 0.001
    right = 0.60

    base_throughput = float(
        config.SENSITIVITY[
            "annual_h2_throughput_kg"
        ]["base"]
    )

    left_gap = gap_for_values(
        left,
        base_throughput,
    )

    right_gap = gap_for_values(
        right,
        base_throughput,
    )

    if left_gap * right_gap > 0.0:
        return None

    midpoint = (
        left + right
    ) / 2.0

    for _ in range(120):
        midpoint = (
            left + right
        ) / 2.0

        midpoint_gap = gap_for_values(
            midpoint,
            base_throughput,
        )

        if abs(midpoint_gap) <= 1e-9:
            return midpoint

        if left_gap * midpoint_gap <= 0.0:
            right = midpoint
        else:
            left = midpoint
            left_gap = midpoint_gap

    return midpoint
# ============================================================
# 7. DECISION BOUNDARY
# ============================================================


def throughput_break_even(
    electricity_price: float,
) -> Result:
    """Find break-even throughput for one electricity price."""

    left = float(
        config.SENSITIVITY[
            "annual_h2_throughput_kg"
        ]["low"]
    )

    right = THROUGHPUT_MAX

    left_gap = gap_for_values(
        electricity_price,
        left,
    )

    right_gap = gap_for_values(
        electricity_price,
        right,
    )

    if left_gap * right_gap > 0.0:
        return {
            "status": (
                "outside tested throughput range"
            ),
            "break_even_throughput_kg_per_year": None,
            "gap_eur_per_kg": None,
        }

    midpoint = (
        left + right
    ) / 2.0

    midpoint_gap = gap_for_values(
        electricity_price,
        midpoint,
    )

    for _ in range(100):
        midpoint = (
            left + right
        ) / 2.0

        midpoint_gap = gap_for_values(
            electricity_price,
            midpoint,
        )

        if abs(midpoint_gap) <= 1e-7:
            break

        if left_gap * midpoint_gap <= 0.0:
            right = midpoint
        else:
            left = midpoint
            left_gap = midpoint_gap

    return {
        "status": "found",
        "break_even_throughput_kg_per_year": midpoint,
        "gap_eur_per_kg": midpoint_gap,
    }


def decision_boundary() -> tuple[
    pd.DataFrame,
    Result,
]:
    """Calculate the boundary table and the two-dimensional decision grid."""

    electricity = np.linspace(
        0.05,
        0.25,
        41,
    )

    throughput = np.linspace(
        float(
            config.SENSITIVITY[
                "annual_h2_throughput_kg"
            ]["low"]
        ),
        THROUGHPUT_MAX,
        51,
    )

    rows = []

    for price in electricity:
        result = throughput_break_even(
            float(price)
        )

        rows.append(
            {
                "electricity_price_eur_per_kwh": float(
                    price
                ),
                **result,
            }
        )

    print(
        "\nCalculating the electricity-price/"
        "throughput decision map"
    )

    gap_grid = np.empty(
        (
            len(throughput),
            len(electricity),
        )
    )

    for row_index, annual_h2 in enumerate(
        throughput
    ):
        for column_index, price in enumerate(
            electricity
        ):
            gap_grid[
                row_index,
                column_index,
            ] = gap_for_values(
                float(price),
                float(annual_h2),
            )

    return (
        pd.DataFrame(rows),
        {
            "electricity": electricity,
            "throughput": throughput,
            "gap": gap_grid,
        },
    )


# ============================================================
# 8. FIGURES
# ============================================================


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

    plt.close(figure)

    return path


def plot_distributions(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot the overlaid CGH2 and LH2 LCOB distributions."""

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    axis.hist(
        samples[
            "cgh2_lcob_eur_per_kg"
        ],
        bins=60,
        density=True,
        alpha=0.55,
        color=CGH2_COLOR,
        label="CGH2",
    )

    axis.hist(
        samples[
            "lh2_lcob_eur_per_kg"
        ],
        bins=60,
        density=True,
        alpha=0.55,
        color=LH2_COLOR,
        label="LH2",
    )

    axis.axvline(
        BASE_CGH2,
        color=CGH2_COLOR,
        linestyle="--",
        label="CGH2 base",
    )

    axis.axvline(
        BASE_LH2,
        color=LH2_COLOR,
        linestyle="--",
        label="LH2 base",
    )

    axis.axvline(
        samples[
            "cgh2_lcob_eur_per_kg"
        ].median(),
        color=CGH2_COLOR,
        linestyle=":",
        linewidth=2,
        label="CGH2 P50",
    )

    axis.axvline(
        samples[
            "lh2_lcob_eur_per_kg"
        ].median(),
        color=LH2_COLOR,
        linestyle=":",
        linewidth=2,
        label="LH2 P50",
    )

    axis.set(
        xlabel="LCOB (EUR/kg H2)",
        ylabel="Probability density",
        title="Monte Carlo LCOB distributions",
    )

    axis.grid(alpha=0.25)
    axis.legend(ncol=2)

    return save_figure(
        figure,
        path,
    )


def plot_ecdf(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot empirical cumulative distributions for both pathways."""

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    for column, label, color in (
        (
            "cgh2_lcob_eur_per_kg",
            "CGH2",
            CGH2_COLOR,
        ),
        (
            "lh2_lcob_eur_per_kg",
            "LH2",
            LH2_COLOR,
        ),
    ):
        values = np.sort(
            samples[column].to_numpy(float)
        )

        probability = (
            np.arange(
                1,
                len(values) + 1,
            )
            / len(values)
        )

        axis.plot(
            values,
            probability,
            color=color,
            linewidth=2,
            label=label,
        )

    axis.set(
        xlabel="LCOB (EUR/kg H2)",
        ylabel="Cumulative probability",
        title=(
            "Empirical cumulative "
            "LCOB distributions"
        ),
    )

    axis.set_ylim(0, 1)
    axis.grid(alpha=0.3)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_difference(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot the distribution of LH2 minus CGH2 LCOB."""

    gap = samples[
        "gap_lh2_minus_cgh2_eur_per_kg"
    ]

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    axis.hist(
        gap,
        bins=65,
        density=True,
        alpha=0.72,
        color="#6a5acd",
        edgecolor="white",
    )

    axis.axvline(
        0,
        color=DARK_COLOR,
        linewidth=2,
        label="Equal LCOB",
    )

    axis.axvspan(
        -TIE_TOLERANCE,
        TIE_TOLERANCE,
        color=TIE_COLOR,
        alpha=0.25,
        label="Practical tie",
    )

    axis.axvline(
        gap.median(),
        color="#6a5acd",
        linestyle="--",
        linewidth=2,
        label="Median difference",
    )

    axis.set(
        xlabel=(
            "LH2 LCOB minus CGH2 LCOB "
            "(EUR/kg H2)"
        ),
        ylabel="Probability density",
        title="Monte Carlo pathway cost difference",
    )

    axis.text(
        0.02,
        0.95,
        "LH2 cheaper",
        transform=axis.transAxes,
        va="top",
    )

    axis.text(
        0.98,
        0.95,
        "CGH2 cheaper",
        transform=axis.transAxes,
        ha="right",
        va="top",
    )

    axis.grid(alpha=0.25)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_probability(
    probabilities: Result,
    path: Path,
) -> Path:
    """Plot practical pathway outcome probabilities."""

    practical = probabilities["practical"]

    labels = [
        "CGH2 cheaper",
        "Practical tie",
        "LH2 cheaper",
    ]

    values = [
        practical[
            "cgh2_clearly_cheaper"
        ]["probability_pct"],
        practical[
            "practical_tie"
        ]["probability_pct"],
        practical[
            "lh2_clearly_cheaper"
        ]["probability_pct"],
    ]

    figure, axis = plt.subplots(
        figsize=(9, 6)
    )

    bars = axis.bar(
        labels,
        values,
        color=[
            CGH2_COLOR,
            TIE_COLOR,
            LH2_COLOR,
        ],
    )

    axis.set(
        ylabel="Probability (%)",
        title=(
            "Pathway probability "
            f"(practical tie = +/-"
            f"{TIE_TOLERANCE:.2f} EUR/kg)"
        ),
    )

    axis.set_ylim(
        0,
        max(values) * 1.18
        if max(values)
        else 1,
    )

    axis.grid(
        axis="y",
        alpha=0.3,
    )

    for bar, value in zip(
        bars,
        values,
    ):
        axis.text(
            bar.get_x()
            + bar.get_width() / 2,
            value,
            f"{value:.1f}%",
            ha="center",
            va="bottom",
        )

    return save_figure(
        figure,
        path,
    )


def plot_thresholds(
    frame: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot threshold-exceedance probabilities."""

    cgh2 = (
        frame[
            frame["pathway"] == "CGH2"
        ]
        .set_index(
            "threshold_eur_per_kg"
        )[
            "probability_above_pct"
        ]
    )

    lh2 = (
        frame[
            frame["pathway"] == "LH2"
        ]
        .set_index(
            "threshold_eur_per_kg"
        )[
            "probability_above_pct"
        ]
    )

    positions = np.arange(
        len(THRESHOLDS)
    )

    figure, axis = plt.subplots(
        figsize=(10, 6)
    )

    axis.barh(
        positions - 0.18,
        [
            cgh2[value]
            for value in THRESHOLDS
        ],
        0.36,
        color=CGH2_COLOR,
        label="CGH2",
    )

    axis.barh(
        positions + 0.18,
        [
            lh2[value]
            for value in THRESHOLDS
        ],
        0.36,
        color=LH2_COLOR,
        label="LH2",
    )

    axis.set_yticks(
        positions,
        [
            f"> {value:.0f} EUR/kg"
            for value in THRESHOLDS
        ],
    )

    axis.set(
        xlabel=(
            "Probability of threshold "
            "exceedance (%)"
        ),
        title=(
            "Monte Carlo LCOB "
            "threshold exceedance"
        ),
        xlim=(0, 100),
    )

    axis.grid(
        axis="x",
        alpha=0.3,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_correlation(
    frame: pd.DataFrame,
    column: str,
    title: str,
    path: Path,
) -> Path:
    """Plot one Spearman rank-correlation chart."""

    ordered = (
        frame.assign(
            abs_value=frame[column].abs()
        )
        .sort_values("abs_value")
    )

    values = ordered[column]

    colors = [
        CGH2_COLOR
        if value >= 0
        else LH2_COLOR
        for value in values
    ]

    figure, axis = plt.subplots(
        figsize=(10, 7)
    )

    axis.barh(
        ordered["parameter_label"],
        values,
        color=colors,
        alpha=0.82,
    )

    axis.axvline(
        0,
        color=DARK_COLOR,
        linewidth=1.2,
    )

    axis.set(
        xlabel="Spearman rank correlation",
        title=title,
        xlim=(-1, 1),
    )

    axis.grid(
        axis="x",
        alpha=0.3,
    )

    return save_figure(
        figure,
        path,
    )


def plot_heatmap(
    frame: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot all Spearman correlations as a heatmap."""

    columns = [
        "cgh2_spearman_rho",
        "lh2_spearman_rho",
        "gap_spearman_rho",
    ]

    matrix = frame[
        columns
    ].to_numpy(float)

    figure, axis = plt.subplots(
        figsize=(8, 8)
    )

    image = axis.imshow(
        matrix,
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        aspect="auto",
    )

    axis.set_xticks(
        np.arange(3),
        [
            "CGH2 LCOB",
            "LH2 LCOB",
            "LH2-CGH2 gap",
        ],
    )

    axis.set_yticks(
        np.arange(len(frame)),
        frame["parameter_label"],
    )

    axis.set_title(
        "Spearman correlation heatmap"
    )

    for row_index in range(
        matrix.shape[0]
    ):
        for column_index in range(
            matrix.shape[1]
        ):
            value = matrix[
                row_index,
                column_index,
            ]

            axis.text(
                column_index,
                row_index,
                f"{value:.2f}",
                ha="center",
                va="center",
                color=(
                    "white"
                    if abs(value) >= 0.5
                    else "black"
                ),
            )

    figure.colorbar(
        image,
        ax=axis,
        label="Spearman rho",
    )

    return save_figure(
        figure,
        path,
    )


def plot_convergence(
    frame: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot running LCOB means and pathway probability."""

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    axis.plot(
        frame["simulation_count"],
        frame[
            "running_mean_cgh2_lcob"
        ],
        color=CGH2_COLOR,
        linewidth=2,
        label="CGH2 running mean",
    )

    axis.plot(
        frame["simulation_count"],
        frame[
            "running_mean_lh2_lcob"
        ],
        color=LH2_COLOR,
        linewidth=2,
        label="LH2 running mean",
    )

    axis.set(
        xlabel="Number of simulations",
        ylabel=(
            "Running mean LCOB "
            "(EUR/kg H2)"
        ),
        title="Monte Carlo convergence",
    )

    axis.grid(alpha=0.3)

    second = axis.twinx()

    second.plot(
        frame["simulation_count"],
        frame[
            "running_probability_cgh2_cheaper"
        ]
        * 100,
        color="#6a5acd",
        linestyle="--",
        label="P(CGH2 cheaper)",
    )

    second.set_ylabel(
        "Running probability "
        "CGH2 cheaper (%)"
    )

    lines1, labels1 = (
        axis.get_legend_handles_labels()
    )

    lines2, labels2 = (
        second.get_legend_handles_labels()
    )

    axis.legend(
        lines1 + lines2,
        labels1 + labels2,
    )

    return save_figure(
        figure,
        path,
    )


def plot_boxplot(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot a compact LCOB box plot."""

    figure, axis = plt.subplots(
        figsize=(8, 6)
    )

    box = axis.boxplot(
        [
            samples[
                "cgh2_lcob_eur_per_kg"
            ],
            samples[
                "lh2_lcob_eur_per_kg"
            ],
        ],
        tick_labels=[
            "CGH2",
            "LH2",
        ],
        patch_artist=True,
        showfliers=False,
    )

    for patch, color in zip(
        box["boxes"],
        [
            CGH2_COLOR,
            LH2_COLOR,
        ],
    ):
        patch.set_facecolor(color)
        patch.set_alpha(0.65)

    axis.set(
        ylabel="LCOB (EUR/kg H2)",
        title="Monte Carlo LCOB box plot",
    )

    axis.grid(
        axis="y",
        alpha=0.3,
    )

    return save_figure(
        figure,
        path,
    )


def plot_scatter(
    samples: pd.DataFrame,
    parameter: str,
    path: Path,
) -> Path:
    """Plot one sampled input against both pathway LCOBs."""

    selected = samples.sample(
        n=min(
            3_000,
            len(samples),
        ),
        random_state=SEED + 100,
    )

    figure, axis = plt.subplots(
        figsize=(10, 7)
    )

    axis.scatter(
        selected[parameter],
        selected[
            "cgh2_lcob_eur_per_kg"
        ],
        s=10,
        alpha=0.3,
        color=CGH2_COLOR,
        label="CGH2",
    )

    axis.scatter(
        selected[parameter],
        selected[
            "lh2_lcob_eur_per_kg"
        ],
        s=10,
        alpha=0.3,
        color=LH2_COLOR,
        label="LH2",
    )

    axis.set(
        xlabel=(
            f"{LABELS[parameter]} "
            f"({config.SENSITIVITY[parameter]['unit']})"
        ),
        ylabel="LCOB (EUR/kg H2)",
        title=(
            f"{LABELS[parameter]} "
            "versus LCOB"
        ),
    )

    axis.grid(alpha=0.25)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_decision_map(
    grid: Result,
    boundary: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot the electricity-price and throughput decision map."""

    preference = np.where(
        grid["gap"] > 0,
        1,
        0,
    )

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    axis.contourf(
        grid["electricity"],
        grid["throughput"],
        preference,
        levels=[
            -0.5,
            0.5,
            1.5,
        ],
        cmap=ListedColormap(
            [
                LH2_COLOR,
                CGH2_COLOR,
            ]
        ),
        alpha=0.45,
    )

    axis.contour(
        grid["electricity"],
        grid["throughput"],
        grid["gap"],
        levels=[0],
        colors=[DARK_COLOR],
        linewidths=2,
    )

    valid = boundary.dropna(
        subset=[
            "break_even_throughput_kg_per_year"
        ]
    )

    if not valid.empty:
        axis.plot(
            valid[
                "electricity_price_eur_per_kwh"
            ],
            valid[
                "break_even_throughput_kg_per_year"
            ],
            color=DARK_COLOR,
            linewidth=2,
            label="Equal-LCOB boundary",
        )

    axis.scatter(
        [
            config.SENSITIVITY[
                "electricity_price_eur_per_kwh"
            ]["base"]
        ],
        [
            config.SENSITIVITY[
                "annual_h2_throughput_kg"
            ]["base"]
        ],
        color="black",
        marker="*",
        s=150,
        label="Deterministic base case",
        zorder=5,
    )

    axis.set(
        xlabel="Electricity price (EUR/kWh)",
        ylabel=(
            "Annual H2 throughput "
            "(kg/year)"
        ),
        title="CGH2-LH2 decision map",
    )

    axis.grid(alpha=0.2)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_conditional_inputs(
    conditional: Result,
    distributions: Result,
    path: Path,
) -> Path:
    """Plot normalized conditional input medians."""

    groups = [
        (
            "cgh2_clearly_cheaper",
            "CGH2 cheaper",
            CGH2_COLOR,
        ),
        (
            "practical_tie",
            "Practical tie",
            TIE_COLOR,
        ),
        (
            "lh2_clearly_cheaper",
            "LH2 cheaper",
            LH2_COLOR,
        ),
    ]

    positions = np.arange(
        len(PARAMETERS)
    )

    figure, axis = plt.subplots(
        figsize=(12, 8)
    )

    for index, (
        key,
        label,
        color,
    ) in enumerate(groups):
        medians = conditional[
            key
        ]["input_medians"]

        normalized = []

        for parameter in PARAMETERS:
            low = distributions[
                parameter
            ]["low"]

            high = distributions[
                parameter
            ]["high"]

            value = medians[
                parameter
            ]

            normalized.append(
                (
                    value - low
                )
                / (
                    high - low
                )
                if value is not None
                else 0.0
            )

        axis.bar(
            positions
            + (
                index - 1
            )
            * 0.25,
            normalized,
            0.25,
            color=color,
            alpha=0.82,
            label=label,
        )

    axis.set_xticks(
        positions,
        [
            LABELS[parameter]
            for parameter in PARAMETERS
        ],
        rotation=30,
        ha="right",
    )

    axis.set(
        ylabel=(
            "Conditional median within range "
            "(0 = low, 1 = high)"
        ),
        title=(
            "Typical inputs under each "
            "practical pathway outcome"
        ),
        ylim=(0, 1),
    )

    axis.grid(
        axis="y",
        alpha=0.3,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_lcoh(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot the production-only LCOH distribution."""

    values = samples[
        "lcoh_eur_per_kg"
    ]

    figure, axis = plt.subplots(
        figsize=(10, 6)
    )

    axis.hist(
        values,
        bins=60,
        density=True,
        color=LCOH_COLOR,
        alpha=0.72,
        edgecolor="white",
    )

    axis.axvline(
        values.median(),
        color=DARK_COLOR,
        linestyle="--",
        linewidth=2,
        label="LCOH P50",
    )

    axis.axvspan(
        values.quantile(0.05),
        values.quantile(0.95),
        color=LCOH_COLOR,
        alpha=0.15,
        label="P5-P95",
    )

    axis.set(
        xlabel=(
            "Production-only LCOH "
            "(EUR/kg H2)"
        ),
        ylabel="Probability density",
        title=(
            "Monte Carlo production-cost "
            "distribution"
        ),
    )

    axis.grid(alpha=0.25)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_lcoh_vs_lcob(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot LCOH beside full pathway LCOB."""

    figure, axis = plt.subplots(
        figsize=(9, 6)
    )

    box = axis.boxplot(
        [
            samples["lcoh_eur_per_kg"],
            samples[
                "cgh2_lcob_eur_per_kg"
            ],
            samples[
                "lh2_lcob_eur_per_kg"
            ],
        ],
        tick_labels=[
            "LCOH",
            "CGH2 LCOB",
            "LH2 LCOB",
        ],
        patch_artist=True,
        showfliers=False,
    )

    for patch, color in zip(
        box["boxes"],
        [
            LCOH_COLOR,
            CGH2_COLOR,
            LH2_COLOR,
        ],
    ):
        patch.set_facecolor(color)
        patch.set_alpha(0.65)

    axis.set(
        ylabel="Cost (EUR/kg H2)",
        title=(
            "Production-only LCOH "
            "compared with full LCOB"
        ),
    )

    axis.grid(
        axis="y",
        alpha=0.3,
    )

    return save_figure(
        figure,
        path,
    )


def plot_2030(
    samples: pd.DataFrame,
    path: Path,
) -> Path:
    """Plot the 2030 storage-learning LCOB distributions."""

    figure, axis = plt.subplots(
        figsize=(11, 7)
    )

    axis.hist(
        samples[
            "cgh2_lcob_eur_per_kg"
        ],
        bins=60,
        density=True,
        alpha=0.55,
        color=CGH2_COLOR,
        label="2030 CGH2",
    )

    axis.hist(
        samples[
            "lh2_lcob_eur_per_kg"
        ],
        bins=60,
        density=True,
        alpha=0.55,
        color=LH2_COLOR,
        label="2030 LH2",
    )

    axis.axvline(
        samples[
            "cgh2_lcob_eur_per_kg"
        ].median(),
        color=CGH2_COLOR,
        linestyle="--",
    )

    axis.axvline(
        samples[
            "lh2_lcob_eur_per_kg"
        ].median(),
        color=LH2_COLOR,
        linestyle="--",
    )

    axis.set(
        xlabel="LCOB (EUR/kg H2)",
        ylabel="Probability density",
        title=(
            "2030 storage-learning "
            "Monte Carlo scenario"
        ),
    )

    axis.grid(alpha=0.25)
    axis.legend()

    return save_figure(
        figure,
        path,
    )


def plot_base_vs_2030(
    base: Result,
    future: Result,
    path: Path,
) -> Path:
    """Compare practical pathway probabilities in 2026 and 2030."""

    categories = [
        "CGH2 cheaper",
        "Practical tie",
        "LH2 cheaper",
    ]

    probability_keys = (
        "cgh2_clearly_cheaper",
        "practical_tie",
        "lh2_clearly_cheaper",
    )

    base_values = [
        base[
            "practical"
        ][key][
            "probability_pct"
        ]
        for key in probability_keys
    ]

    future_values = [
        future[
            "practical"
        ][key][
            "probability_pct"
        ]
        for key in probability_keys
    ]

    positions = np.arange(3)

    figure, axis = plt.subplots(
        figsize=(10, 6)
    )

    axis.bar(
        positions - 0.18,
        base_values,
        0.36,
        color="#4c78a8",
        label="2026 case",
    )

    axis.bar(
        positions + 0.18,
        future_values,
        0.36,
        color="#59a14f",
        label="2030 storage learning",
    )

    axis.set_xticks(
        positions,
        categories,
    )

    axis.set(
        ylabel="Probability (%)",
        title=(
            "Base-case versus 2030 "
            "pathway probabilities"
        ),
        ylim=(0, 100),
    )

    axis.grid(
        axis="y",
        alpha=0.3,
    )

    axis.legend()

    return save_figure(
        figure,
        path,
    )
# ============================================================
# 9. EXPORT AND VALIDATION
# ============================================================


def json_default(
    value: Any,
) -> Any:
    """Convert remaining non-standard values to JSON-safe values."""

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    if isinstance(value, np.bool_):
        return bool(value)

    if isinstance(value, float):
        if not math.isfinite(value):
            return None

        return value

    if value is pd.NA:
        return None

    raise TypeError(
        f"Object of type {type(value).__name__} "
        "is not JSON serializable"
    )

def make_json_safe(
    value: Any,
) -> Any:
    """Replace NaN and infinite values before writing the JSON file."""

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, Path):
        return str(value)

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.floating):
        number = float(value)

        if not math.isfinite(number):
            return None

        return number

    if isinstance(value, np.bool_):
        return bool(value)

    if isinstance(value, float):
        if not math.isfinite(value):
            return None

        return value

    if value is pd.NA:
        return None

    return value


def save_json(
    data: Result,
) -> Path:
    """Write a standards-compliant machine-readable JSON summary."""

    JSON_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    clean_data = make_json_safe(
        data
    )

    with JSON_FILE.open(
        mode="w",
        encoding="utf-8",
    ) as file:
        json.dump(
            clean_data,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False,
            default=json_default,
        )

    return JSON_FILE


def validate_results(
    base_case: Result,
    samples: pd.DataFrame,
    summary: Result,
    input_stats: pd.DataFrame,
    convergence: Result,
    samples_2030: pd.DataFrame,
) -> Result:
    """Run the final numerical checks before export."""

    checks = {
        "base_cgh2_matches_validated_model": math.isclose(
            base_case[
                "cgh2_lcob_eur_per_kg"
            ],
            BASE_CGH2,
            abs_tol=0.01,
        ),
        "base_lh2_matches_validated_model": math.isclose(
            base_case[
                "lh2_lcob_eur_per_kg"
            ],
            BASE_LH2,
            abs_tol=0.01,
        ),
        "expected_number_of_base_runs": (
            len(samples) == RUNS
        ),
        "expected_number_of_2030_runs": (
            len(samples_2030) == RUNS
        ),
        "all_outputs_are_finite": bool(
            np.isfinite(
                samples.select_dtypes(
                    include=[np.number]
                )
            )
            .all()
            .all()
        ),
        "all_input_means_match_triangular_theory": bool(
            input_stats[
                "mean_validation_passed"
            ].all()
        ),
        "all_input_bounds_are_respected": bool(
            input_stats[
                "bounds_validation_passed"
            ].all()
        ),
        "throughput_respects_physical_limit": (
            float(
                samples[
                    "annual_h2_throughput_kg"
                ].max()
            )
            <= THROUGHPUT_MAX
        ),
        "cgh2_p50_is_close_to_base": (
            abs(
                summary[
                    "cgh2"
                ][
                    "p50_deviation_from_base_pct"
                ]
            )
            <= 10.0
        ),
        "lh2_p50_is_close_to_base": (
            abs(
                summary[
                    "lh2"
                ][
                    "p50_deviation_from_base_pct"
                ]
            )
            <= 10.0
        ),
        "lcoh_is_positive": bool(
            (
                samples[
                    "lcoh_eur_per_kg"
                ]
                > 0
            ).all()
        ),
        "cgh2_infrastructure_adder_is_non_negative": bool(
            (
                samples[
                    "cgh2_infrastructure_adder_eur_per_kg"
                ]
                >= -1e-9
            ).all()
        ),
        "lh2_infrastructure_adder_is_non_negative": bool(
            (
                samples[
                    "lh2_infrastructure_adder_eur_per_kg"
                ]
                >= -1e-9
            ).all()
        ),
        "running_means_are_stable": bool(
            convergence[
                "mean_stability_passed"
            ]
        ),
        "winner_probabilities_are_stable": bool(
            convergence[
                "probability_stability_passed"
            ]
        ),
    }

    return {
        "checks": checks,
        "all_checks_passed": all(
            checks.values()
        ),
    }


def export_all(
    samples: pd.DataFrame,
    summary: Result,
    probabilities: Result,
    thresholds: pd.DataFrame,
    correlations: pd.DataFrame,
    input_stats: pd.DataFrame,
    convergence: pd.DataFrame,
    boundary: pd.DataFrame,
    grid: Result,
    conditional_frame: pd.DataFrame,
    conditional: Result,
    samples_2030: pd.DataFrame,
    summary_2030: Result,
    probabilities_2030: Result,
) -> Result:
    """Export the complete CSV and figure package."""

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    FIGURE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary_table = summary_frame(
        summary
    )

    lcoh_table = summary_table[
        summary_table["output"].isin(
            [
                "lcoh",
                "cgh2_infrastructure_adder",
                "lh2_infrastructure_adder",
            ]
        )
    ]

    csv_frames = {
        "samples_csv": (
            samples,
            CSV_FILES["samples"],
        ),
        "summary_csv": (
            summary_table,
            CSV_FILES["summary"],
        ),
        "percentiles_csv": (
            percentile_frame(summary),
            CSV_FILES["percentiles"],
        ),
        "probabilities_csv": (
            probability_frame(probabilities),
            CSV_FILES["probabilities"],
        ),
        "thresholds_csv": (
            thresholds,
            CSV_FILES["thresholds"],
        ),
        "correlations_csv": (
            correlations,
            CSV_FILES["correlations"],
        ),
        "input_statistics_csv": (
            input_stats,
            CSV_FILES["input_statistics"],
        ),
        "convergence_csv": (
            convergence,
            CSV_FILES["convergence"],
        ),
        "decision_boundary_csv": (
            boundary,
            CSV_FILES["decision_boundary"],
        ),
        "conditional_statistics_csv": (
            conditional_frame,
            CSV_FILES["conditional_statistics"],
        ),
        "lcoh_summary_csv": (
            lcoh_table,
            CSV_FILES["lcoh_summary"],
        ),
        "lcoh_percentiles_csv": (
            percentile_frame(
                summary,
                include_lcoh=True,
            ),
            CSV_FILES["lcoh_percentiles"],
        ),
        "samples_2030_csv": (
            samples_2030,
            CSV_FILES["samples_2030"],
        ),
        "summary_2030_csv": (
            summary_frame(summary_2030),
            CSV_FILES["summary_2030"],
        ),
        "percentiles_2030_csv": (
            percentile_frame(summary_2030),
            CSV_FILES["percentiles_2030"],
        ),
        "probabilities_2030_csv": (
            probability_frame(
                probabilities_2030
            ),
            CSV_FILES["probabilities_2030"],
        ),
    }

    paths: Result = {}

    for name, (
        frame,
        path,
    ) in csv_frames.items():
        frame.to_csv(
            path,
            index=False,
        )

        paths[name] = path

    figure_jobs = {
        "lcob_distributions_figure": lambda: plot_distributions(
            samples,
            FIGURE_FILES["distributions"],
        ),
        "ecdf_figure": lambda: plot_ecdf(
            samples,
            FIGURE_FILES["ecdf"],
        ),
        "pathway_difference_figure": lambda: plot_difference(
            samples,
            FIGURE_FILES["difference"],
        ),
        "pathway_probability_figure": lambda: plot_probability(
            probabilities,
            FIGURE_FILES["probability"],
        ),
        "threshold_figure": lambda: plot_thresholds(
            thresholds,
            FIGURE_FILES["thresholds"],
        ),
        "cgh2_correlation_figure": lambda: plot_correlation(
            correlations,
            "cgh2_spearman_rho",
            "CGH2 LCOB uncertainty drivers",
            FIGURE_FILES[
                "cgh2_correlation"
            ],
        ),
        "lh2_correlation_figure": lambda: plot_correlation(
            correlations,
            "lh2_spearman_rho",
            "LH2 LCOB uncertainty drivers",
            FIGURE_FILES[
                "lh2_correlation"
            ],
        ),
        "correlation_heatmap_figure": lambda: plot_heatmap(
            correlations,
            FIGURE_FILES["heatmap"],
        ),
        "convergence_figure": lambda: plot_convergence(
            convergence,
            FIGURE_FILES["convergence"],
        ),
        "boxplot_figure": lambda: plot_boxplot(
            samples,
            FIGURE_FILES["boxplot"],
        ),
        "electricity_scatter_figure": lambda: plot_scatter(
            samples,
            "electricity_price_eur_per_kwh",
            FIGURE_FILES[
                "electricity_scatter"
            ],
        ),
        "throughput_scatter_figure": lambda: plot_scatter(
            samples,
            "annual_h2_throughput_kg",
            FIGURE_FILES[
                "throughput_scatter"
            ],
        ),
        "discount_scatter_figure": lambda: plot_scatter(
            samples,
            "discount_rate",
            FIGURE_FILES[
                "discount_scatter"
            ],
        ),
        "decision_map_figure": lambda: plot_decision_map(
            grid,
            boundary,
            FIGURE_FILES["decision_map"],
        ),
        "conditional_inputs_figure": lambda: plot_conditional_inputs(
            conditional,
            distributions_2026(),
            FIGURE_FILES[
                "conditional_inputs"
            ],
        ),
        "lcoh_distribution_figure": lambda: plot_lcoh(
            samples,
            FIGURE_FILES[
                "lcoh_distribution"
            ],
        ),
        "lcoh_vs_lcob_figure": lambda: plot_lcoh_vs_lcob(
            samples,
            FIGURE_FILES[
                "lcoh_vs_lcob"
            ],
        ),
        "scenario_2030_figure": lambda: plot_2030(
            samples_2030,
            FIGURE_FILES[
                "scenario_2030"
            ],
        ),
        "base_vs_2030_figure": lambda: plot_base_vs_2030(
            probabilities,
            probabilities_2030,
            FIGURE_FILES[
                "base_vs_2030"
            ],
        ),
    }

    for name, job in figure_jobs.items():
        paths[name] = job()

    return paths


# ============================================================
# 10. TERMINAL REPORT
# ============================================================


def print_report(
    summary: Result,
    probabilities: Result,
    thresholds: pd.DataFrame,
    correlations: pd.DataFrame,
    conditional: Result,
    break_even: Result,
    summary_2030: Result,
    probabilities_2030: Result,
    validation: Result,
    export_passed: bool,
    paths: Result,
) -> None:
    """Print the principal uncertainty results and validation checks."""

    print(
        "\n"
        + "=" * 96
    )

    print(
        "MONTE CARLO UNCERTAINTY ANALYSIS"
    )

    print(
        "=" * 96
    )

    print(
        f"Simulations per scenario:          "
        f"{RUNS:,}"
    )

    print(
        f"Random seed:                       "
        f"{SEED}"
    )

    print(
        "Sampling method:                   "
        "Triangular"
    )

    print(
        f"Practical tie tolerance:           "
        f"+/-{TIE_TOLERANCE:.2f} EUR/kg H2"
    )

    print(
        f"Throughput sampling maximum:       "
        f"{THROUGHPUT_MAX:,.0f} kg H2/year"
    )

    print(
        "\nLCOB DISTRIBUTION SUMMARY"
    )

    print(
        "-" * 96
    )

    print(
        f"{'Metric':<30}"
        f"{'CGH2':>18}"
        f"{'LH2':>18}"
        f"{'LCOH':>18}"
    )

    for label, key in (
        (
            "Mean",
            "mean",
        ),
        (
            "Median / P50",
            "p50",
        ),
        (
            "Standard deviation",
            "standard_deviation",
        ),
        (
            "P5",
            "p05",
        ),
        (
            "P95",
            "p95",
        ),
        (
            "CV (%)",
            "coefficient_of_variation_pct",
        ),
    ):
        print(
            f"{label:<30}"
            f"{summary['cgh2'][key]:>18.3f}"
            f"{summary['lh2'][key]:>18.3f}"
            f"{summary['lcoh'][key]:>18.3f}"
        )

    practical = probabilities[
        "practical"
    ]

    mathematical = probabilities[
        "mathematical"
    ]

    print(
        "\nPATHWAY PROBABILITIES"
    )

    print(
        "-" * 96
    )

    print(
        f"CGH2 mathematically cheaper: "
        f"{mathematical['cgh2_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"LH2 mathematically cheaper:  "
        f"{mathematical['lh2_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"CGH2 clearly cheaper:        "
        f"{practical['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"Practical tie:               "
        f"{practical['practical_tie']['probability_pct']:.2f}%"
    )

    print(
        f"LH2 clearly cheaper:         "
        f"{practical['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        "\nTHRESHOLD EXCEEDANCE"
    )

    print(
        "-" * 96
    )

    for threshold in THRESHOLDS:
        cgh2 = thresholds[
            (
                thresholds["pathway"]
                == "CGH2"
            )
            & (
                thresholds[
                    "threshold_eur_per_kg"
                ]
                == threshold
            )
        ].iloc[0]

        lh2 = thresholds[
            (
                thresholds["pathway"]
                == "LH2"
            )
            & (
                thresholds[
                    "threshold_eur_per_kg"
                ]
                == threshold
            )
        ].iloc[0]

        print(
            f"P(LCOB > {threshold:.0f} EUR/kg): "
            f"CGH2={cgh2['probability_above_pct']:.2f}%  "
            f"LH2={lh2['probability_above_pct']:.2f}%"
        )

    print(
        "\nMAIN UNCERTAINTY DRIVERS"
    )

    print(
        "-" * 96
    )

    for pathway, column in (
        (
            "CGH2",
            "cgh2_spearman_rho",
        ),
        (
            "LH2",
            "lh2_spearman_rho",
        ),
    ):
        print(pathway)

        top = (
            correlations.assign(
                abs_value=correlations[
                    column
                ].abs()
            )
            .nlargest(
                3,
                "abs_value",
            )
        )

        for rank, (_, row) in enumerate(
            top.iterrows(),
            start=1,
        ):
            print(
                f"  {rank}. "
                f"{row['parameter_label']:<30} "
                f"rho={row[column]:+.3f}"
            )

    cgh2_conditions = conditional[
        "cgh2_mathematically_cheaper"
    ]["input_medians"]

    lh2_conditions = conditional[
        "lh2_mathematically_cheaper"
    ]["input_medians"]

    print(
        "\nCONDITIONAL WINNING CONDITIONS"
    )

    print(
        "-" * 96
    )

    print(
        f"Median electricity price when CGH2 wins: "
        f"{cgh2_conditions['electricity_price_eur_per_kwh']:.4f} "
        "EUR/kWh"
    )

    print(
        f"Median throughput when CGH2 wins:         "
        f"{cgh2_conditions['annual_h2_throughput_kg']:,.0f} "
        "kg/year"
    )

    print(
        f"Median electricity price when LH2 wins:  "
        f"{lh2_conditions['electricity_price_eur_per_kwh']:.4f} "
        "EUR/kWh"
    )

    print(
        f"Deterministic electricity break-even:    "
        f"{break_even['deterministic_electricity_break_even_eur_per_kwh']:.6f} "
        "EUR/kWh"
    )

    print(
        "\n2030 STORAGE-LEARNING SCENARIO"
    )

    print(
        "-" * 96
    )

    print(
        f"CGH2 P50: "
        f"{summary_2030['cgh2']['p50']:.2f} "
        "EUR/kg H2"
    )

    print(
        f"LH2 P50:  "
        f"{summary_2030['lh2']['p50']:.2f} "
        "EUR/kg H2"
    )

    print(
        f"P(CGH2 clearly cheaper): "
        f"{probabilities_2030['practical']['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        f"P(LH2 clearly cheaper):  "
        f"{probabilities_2030['practical']['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    )

    print(
        "\nVALIDATION"
    )

    print(
        "-" * 96
    )

    for name, passed in validation[
        "checks"
    ].items():
        print(
            f"{name:<68}"
            f"{'PASS' if passed else 'FAIL'}"
        )

    print(
        f"{'all requested output files were created':<68}"
        f"{'PASS' if export_passed else 'FAIL'}"
    )

    print(
        "\nOUTPUT FILES"
    )

    print(
        "-" * 96
    )

    for name, path in paths.items():
        print(
            f"{name:<38}"
            f"{path}"
        )

    final_pass = (
        validation["all_checks_passed"]
        and export_passed
    )

    print(
        "\n"
        + "=" * 96
    )

    print(
        "MONTE CARLO ANALYSIS STATUS: "
        + (
            "PASS"
            if final_pass
            else "FAIL"
        )
    )

    print(
        "=" * 96
    )


# ============================================================
# 11. COMPLETE RUNNER
# ============================================================


def run_monte_carlo_analysis() -> Result:
    """Run the complete 2026 and 2030 uncertainty package."""

    if RUNS < 1_000:
        raise ValueError(
            "At least 1,000 simulations are required."
        )

    print(
        "\nValidating the deterministic base case"
    )

    base_case = validate_base_case()

    dist_2026 = distributions_2026()
    dist_2030 = distributions_2030(
        dist_2026
    )

    inputs_2026 = sample_inputs(
        dist_2026,
        SEED,
    )

    samples_2026 = run_simulation(
        inputs_2026,
        "2026 base uncertainty case",
    )

    summary_2026 = build_summary(
        samples_2026
    )

    probabilities_2026 = probability_summary(
        samples_2026
    )

    thresholds = threshold_frame(
        samples_2026
    )

    input_stats = input_statistics_frame(
        samples_2026,
        dist_2026,
    )

    correlations = correlation_frame(
        samples_2026
    )

    convergence = convergence_frame(
        samples_2026
    )

    convergence_check = convergence_validation(
        convergence
    )

    conditional_frame, conditional = (
        conditional_statistics(
            samples_2026
        )
    )

    deterministic_break_even = (
        electricity_break_even()
    )

    cgh2_median = conditional[
        "cgh2_mathematically_cheaper"
    ]["input_medians"][
        "electricity_price_eur_per_kwh"
    ]

    break_even_comparison = {
        "interpretation": (
            "The deterministic value changes electricity "
            "price only; Monte Carlo varies all eight inputs "
            "simultaneously."
        ),
        "deterministic_electricity_break_even_eur_per_kwh": (
            deterministic_break_even
        ),
        "median_electricity_price_when_cgh2_mathematically_cheaper": (
            cgh2_median
        ),
        "median_electricity_price_when_cgh2_clearly_cheaper": (
            conditional[
                "cgh2_clearly_cheaper"
            ][
                "input_medians"
            ][
                "electricity_price_eur_per_kwh"
            ]
        ),
        "median_electricity_price_when_lh2_mathematically_cheaper": (
            conditional[
                "lh2_mathematically_cheaper"
            ][
                "input_medians"
            ][
                "electricity_price_eur_per_kwh"
            ]
        ),
        "difference_cgh2_median_minus_deterministic": (
            cgh2_median
            - deterministic_break_even
            if (
                cgh2_median is not None
                and deterministic_break_even
                is not None
            )
            else None
        ),
    }

    # I keep the same seed so the common 2026 and 2030 draws are paired.
    inputs_2030 = sample_inputs(
        dist_2030,
        SEED,
    )

    samples_2030 = run_simulation(
        inputs_2030,
        "2030 storage-learning uncertainty case",
    )

    summary_2030 = build_summary(
        samples_2030
    )

    probabilities_2030 = probability_summary(
        samples_2030
    )

    boundary, grid = decision_boundary()

    validation = validate_results(
        base_case,
        samples_2026,
        summary_2026,
        input_stats,
        convergence_check,
        samples_2030,
    )

    paths = export_all(
        samples_2026,
        summary_2026,
        probabilities_2026,
        thresholds,
        correlations,
        input_stats,
        convergence,
        boundary,
        grid,
        conditional_frame,
        conditional,
        samples_2030,
        summary_2030,
        probabilities_2030,
    )

    paths[
        "summary_json"
    ] = JSON_FILE

    export_passed = all(
        Path(path).exists()
        for path in paths.values()
        if path != JSON_FILE
    )

    full_summary: Result = {
        "simulation_settings": {
            "runs_per_scenario": RUNS,
            "random_seed": SEED,
            "sampling_method": "triangular",
            "practical_tie_tolerance_eur_per_kg": (
                TIE_TOLERANCE
            ),
            "throughput_physical_limit_kg_per_year": (
                THROUGHPUT_MAX
            ),
        },
        "input_distributions_2026": dist_2026,
        "input_distributions_2030": dist_2030,
        "lcoh_boundary": LCOH_BOUNDARY,
        "deterministic_base_case": base_case,
        "base_case_summary": summary_2026,
        "pathway_probabilities": probabilities_2026,
        "threshold_exceedance": thresholds.to_dict(
            orient="records"
        ),
        "input_sampling_statistics": input_stats.to_dict(
            orient="records"
        ),
        "rank_correlations": correlations.to_dict(
            orient="records"
        ),
        "convergence": {
            "validation": convergence_check,
            "final_values": convergence.iloc[
                -1
            ].to_dict(),
        },
        "conditional_statistics": conditional,
        "conditional_means_when_cgh2_wins": (
            conditional[
                "cgh2_mathematically_cheaper"
            ][
                "input_means"
            ]
        ),
        "conditional_means_when_lh2_wins": (
            conditional[
                "lh2_mathematically_cheaper"
            ][
                "input_means"
            ]
        ),
        "median_el_price_when_cgh2_wins": (
            cgh2_median
        ),
        "break_even_consistency": (
            break_even_comparison
        ),
        "decision_boundary": {
            "description": (
                "Other six uncertain inputs are held "
                "at deterministic base values."
            ),
            "rows": boundary.to_dict(
                orient="records"
            ),
        },
        "technology_2030_monte_carlo": {
            "scenario_description": (
                "Storage-cost learning only; the other "
                "six distributions remain unchanged."
            ),
            "summary": summary_2030,
            "pathway_probabilities": (
                probabilities_2030
            ),
        },
        "validation": validation,
        "output_paths": {
            name: str(path)
            for name, path in paths.items()
        },
    }

    save_json(full_summary)

    export_passed = all(
        Path(path).exists()
        for path in paths.values()
    )

    full_summary[
        "export_validation"
    ] = {
        "all_checks_passed": export_passed,
        "checks": {
            name: Path(path).exists()
            for name, path in paths.items()
        },
    }

    save_json(full_summary)

    print_report(
        summary_2026,
        probabilities_2026,
        thresholds,
        correlations,
        conditional,
        break_even_comparison,
        summary_2030,
        probabilities_2030,
        validation,
        export_passed,
        paths,
    )

    if not validation[
        "all_checks_passed"
    ]:
        raise RuntimeError(
            "Monte Carlo validation failed."
        )

    if not export_passed:
        raise RuntimeError(
            "One or more Monte Carlo output "
            "files were not created."
        )

    return full_summary


if __name__ == "__main__":
    run_monte_carlo_analysis()