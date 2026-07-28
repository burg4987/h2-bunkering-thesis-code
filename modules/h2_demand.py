"""
modules/h2_demand.py

Hydrogen-demand calculation for the Hamburg HADAG Line 62 case study.

The module reads the structured timetable file and calculates daily
hydrogen demand for each operating-day category.

The timetable contains two types of rows:

1. Scheduled rows
   These represent individual trips listed in the timetable.

2. Aggregate rows
   These represent the seasonal demand-oriented service block where
   individual departure times are not listed.

I keep all technical assumptions in config.py so that the demand model
does not contain duplicated input values.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math

import pandas as pd

import config


# ============================================================
# 1. RESULT CONTAINER
# ============================================================

@dataclass
class DailyDemandResult:
    """Hydrogen-demand result for one operating-day category."""

    day_type: str

    scheduled_trips: float
    aggregate_trips: float
    total_trips: float

    h2_per_trip_kg: float

    total_h2_kg: float
    total_h2_kwh_lhv: float


# ============================================================
# 2. INPUT VALIDATION
# ============================================================

def validate_positive(
    value: float,
    variable_name: str,
) -> None:
    """Check that a numerical input is greater than zero."""

    if value <= 0:
        raise ValueError(
            f"{variable_name} must be greater than zero."
        )


def validate_fraction(
    value: float,
    variable_name: str,
) -> None:
    """Check that a value is between zero and one."""

    if not 0.0 <= value <= 1.0:
        raise ValueError(
            f"{variable_name} must be between 0 and 1."
        )


# ============================================================
# 3. TIMETABLE LOADING
# ============================================================

def load_timetable(
    file_path: Path | str = config.TIMETABLE_FILE,
) -> pd.DataFrame:
    """
    Load and validate the timetable CSV file.

    The function checks the file location and confirms that all columns
    required by the demand model are available.
    """

    timetable_path = Path(file_path)

    if not timetable_path.exists():
        raise FileNotFoundError(
            f"Timetable file not found: {timetable_path}. "
            "Check that data/timetable.csv exists."
        )

    timetable = pd.read_csv(timetable_path)

    required_columns = {
        "trip_id",
        "day_type",
        "direction",
        "departure_time",
        "arrival_time",
        "duration_min",
        "row_type",
        "include_in_exact_trip_count",
        "aggregate_headway_min",
        "aggregate_utilisation_factor",
    }

    missing_columns = required_columns - set(timetable.columns)

    if missing_columns:
        raise ValueError(
            "The timetable file is missing required columns: "
            f"{sorted(missing_columns)}"
        )

    if timetable.empty:
        raise ValueError(
            "The timetable file does not contain any rows."
        )

    timetable = timetable.copy()

    timetable["day_type"] = (
        timetable["day_type"]
        .astype(str)
        .str.strip()
    )

    timetable["row_type"] = (
        timetable["row_type"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    timetable["include_in_exact_trip_count"] = (
        timetable["include_in_exact_trip_count"]
        .astype(str)
        .str.strip()
        .str.lower()
    )

    valid_row_types = {"scheduled", "aggregate"}

    invalid_row_types = set(
        timetable.loc[
            ~timetable["row_type"].isin(valid_row_types),
            "row_type",
        ].unique()
    )

    if invalid_row_types:
        raise ValueError(
            "The timetable contains unsupported row types: "
            f"{sorted(invalid_row_types)}"
        )

    return timetable


# ============================================================
# 4. SCHEDULED TRIP CALCULATION
# ============================================================

def calculate_scheduled_trips(
    timetable: pd.DataFrame,
    day_type: str,
) -> int:
    """
    Count exact scheduled one-way trips for one day type.

    A row is counted only when:

        row_type = scheduled
        include_in_exact_trip_count = yes
    """

    if not day_type.strip():
        raise ValueError(
            "day_type cannot be empty."
        )

    selected_rows = timetable[
        (timetable["day_type"] == day_type)
        & (timetable["row_type"] == "scheduled")
        & (
            timetable["include_in_exact_trip_count"]
            == "yes"
        )
    ]

    return int(len(selected_rows))


# ============================================================
# 5. AGGREGATE TRIP CALCULATION
# ============================================================

def calculate_aggregate_trips(
    timetable: pd.DataFrame,
    day_type: str,
) -> float:
    """
    Estimate trips from seasonal aggregate service rows.

    Formula:

        aggregate trips =
            service duration
            / headway
            x utilisation factor

    The utilisation factor is used because the timetable describes
    this service as demand-oriented rather than as a guaranteed list
    of individual departures.
    """

    if not day_type.strip():
        raise ValueError(
            "day_type cannot be empty."
        )

    aggregate_rows = timetable[
        (timetable["day_type"] == day_type)
        & (timetable["row_type"] == "aggregate")
    ].copy()

    if aggregate_rows.empty:
        return 0.0

    numeric_columns = [
        "duration_min",
        "aggregate_headway_min",
        "aggregate_utilisation_factor",
    ]

    for column in numeric_columns:
        aggregate_rows[column] = pd.to_numeric(
            aggregate_rows[column],
            errors="coerce",
        )

    if aggregate_rows[numeric_columns].isnull().any().any():
        raise ValueError(
            f"Aggregate rows for {day_type} contain missing "
            "or invalid numerical values."
        )

    if (aggregate_rows["duration_min"] <= 0).any():
        raise ValueError(
            f"Aggregate duration for {day_type} must be "
            "greater than zero."
        )

    if (
        aggregate_rows["aggregate_headway_min"] <= 0
    ).any():
        raise ValueError(
            f"Aggregate headway for {day_type} must be "
            "greater than zero."
        )

    invalid_utilisation = (
        (
            aggregate_rows[
                "aggregate_utilisation_factor"
            ] < 0
        )
        | (
            aggregate_rows[
                "aggregate_utilisation_factor"
            ] > 1
        )
    )

    if invalid_utilisation.any():
        raise ValueError(
            f"Aggregate utilisation factors for {day_type} "
            "must be between 0 and 1."
        )

    aggregate_rows["estimated_trips"] = (
        aggregate_rows["duration_min"]
        / aggregate_rows["aggregate_headway_min"]
        * aggregate_rows[
            "aggregate_utilisation_factor"
        ]
    )

    return float(
        aggregate_rows["estimated_trips"].sum()
    )


# ============================================================
# 6. HYDROGEN PER TRIP
# ============================================================

def calculate_h2_per_trip_kg(
    h2_intensity_kg_per_hour: float = (
        config.ALSTERWASSER_H2_INTENSITY_KG_PER_HOUR
    ),
    trip_duration_hours: float = (
        config.LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_HOURS
    ),
) -> float:
    """
    Calculate hydrogen consumption for one one-way trip.

    Formula:

        hydrogen per trip =
            benchmark hydrogen intensity
            x one-way trip duration

    The result is benchmark-derived. It is not a direct measurement
    from a hydrogen ferry operating on Line 62.
    """

    validate_positive(
        h2_intensity_kg_per_hour,
        "h2_intensity_kg_per_hour",
    )

    validate_positive(
        trip_duration_hours,
        "trip_duration_hours",
    )

    return (
        h2_intensity_kg_per_hour
        * trip_duration_hours
    )


# ============================================================
# 7. DAILY HYDROGEN DEMAND
# ============================================================

def calculate_daily_h2_demand(
    timetable: pd.DataFrame,
    day_type: str,
    include_aggregate: bool = True,
) -> DailyDemandResult:
    """
    Calculate daily hydrogen demand for one day type.

    Formula:

        total trips =
            scheduled trips + aggregate trips

        daily hydrogen demand =
            total trips x hydrogen per one-way trip
    """

    scheduled_trips = calculate_scheduled_trips(
        timetable=timetable,
        day_type=day_type,
    )

    if include_aggregate:
        aggregate_trips = calculate_aggregate_trips(
            timetable=timetable,
            day_type=day_type,
        )
    else:
        aggregate_trips = 0.0

    total_trips = (
        float(scheduled_trips)
        + float(aggregate_trips)
    )

    h2_per_trip_kg = calculate_h2_per_trip_kg()

    total_h2_kg = (
        total_trips
        * h2_per_trip_kg
    )

    total_h2_kwh_lhv = (
        total_h2_kg
        * config.H2_LHV_KWH_PER_KG
    )

    return DailyDemandResult(
        day_type=str(day_type),
        scheduled_trips=float(scheduled_trips),
        aggregate_trips=float(aggregate_trips),
        total_trips=float(total_trips),
        h2_per_trip_kg=float(h2_per_trip_kg),
        total_h2_kg=float(total_h2_kg),
        total_h2_kwh_lhv=float(
            total_h2_kwh_lhv
        ),
    )


# ============================================================
# 8. ALL DAILY DEMAND CASES
# ============================================================

def calculate_all_daily_demands(
    file_path: Path | str = config.TIMETABLE_FILE,
    include_aggregate: bool = True,
) -> dict[str, DailyDemandResult]:
    """Calculate demand for every day type in timetable.csv."""

    timetable = load_timetable(
        file_path=file_path
    )

    day_types = list(
        timetable["day_type"]
        .dropna()
        .unique()
    )

    preferred_order = [
        "Saturday",
        "Sunday",
        "Weekday",
    ]

    ordered_day_types = [
        day_type
        for day_type in preferred_order
        if day_type in day_types
    ]

    additional_day_types = sorted(
        day_type
        for day_type in day_types
        if day_type not in preferred_order
    )

    ordered_day_types.extend(
        additional_day_types
    )

    results: dict[str, DailyDemandResult] = {}

    for day_type in ordered_day_types:
        results[day_type] = calculate_daily_h2_demand(
            timetable=timetable,
            day_type=day_type,
            include_aggregate=include_aggregate,
        )

    if not results:
        raise ValueError(
            "No day types were found in timetable.csv."
        )

    return results


# ============================================================
# 9. PEAK DEMAND
# ============================================================

def get_peak_daily_demand(
    results: dict[str, DailyDemandResult],
) -> DailyDemandResult:
    """Return the day type with the highest hydrogen demand."""

    if not results:
        raise ValueError(
            "No demand results are available."
        )

    return max(
        results.values(),
        key=lambda result: result.total_h2_kg,
    )


# ============================================================
# 10. ENERGY CONVERSION
# ============================================================

def calculate_storage_energy_kwh(
    storage_h2_kg: float,
) -> float:
    """
    Convert hydrogen mass into lower-heating-value energy.

    I keep this helper for compatibility with earlier code, although
    the detailed storage calculations are now performed in storage.py.
    """

    validate_positive(
        storage_h2_kg,
        "storage_h2_kg",
    )

    return (
        storage_h2_kg
        * config.H2_LHV_KWH_PER_KG
    )


# ============================================================
# 11. DEMAND VALIDATION
# ============================================================

def validate_demand_results(
    results: dict[str, DailyDemandResult],
) -> dict[str, bool]:
    """
    Compare calculated daily demands with the values stored in config.py.

    The tolerance is set to 0.01 kg/day because the config values are
    rounded to two decimal places.
    """

    expected_values = {
        "Weekday": (
            config.DAILY_H2_DEMAND_WEEKDAY_KG
        ),
        "Saturday": (
            config.DAILY_H2_DEMAND_SATURDAY_SEASONAL_KG
        ),
        "Sunday": (
            config.DAILY_H2_DEMAND_SUNDAY_SEASONAL_KG
        ),
    }

    checks: dict[str, bool] = {}

    for day_type, expected_demand_kg in expected_values.items():
        if day_type not in results:
            checks[
                f"{day_type} result available"
            ] = False
            continue

        checks[
            f"{day_type} demand matches config"
        ] = math.isclose(
            results[day_type].total_h2_kg,
            expected_demand_kg,
            rel_tol=0.0,
            abs_tol=0.01,
        )

    peak_result = get_peak_daily_demand(results)

    checks["Peak demand matches config"] = math.isclose(
        peak_result.total_h2_kg,
        config.COMPUTED_PEAK_DAILY_H2_DEMAND_KG,
        rel_tol=0.0,
        abs_tol=0.01,
    )

    checks["Design demand covers peak"] = (
        config.DESIGN_DAILY_H2_DEMAND_KG
        >= peak_result.total_h2_kg
    )

    return checks


# ============================================================
# 12. PRINTING
# ============================================================

def print_demand_summary(
    results: dict[str, DailyDemandResult],
) -> None:
    """
    Print the timetable-based hydrogen-demand calculation.

    Storage sizing is no longer printed here because storage.py now
    handles the 7-day, 14-day and 21-day inventory scenarios.
    """

    print("\n============================================================")
    print("HYDROGEN DEMAND SUMMARY")
    print("============================================================")

    print(
        f"Case study route: "
        f"{config.CASE_STUDY_ROUTE}"
    )

    print(
        f"Benchmark vessel: "
        f"{config.BENCHMARK_VESSEL}"
    )

    print(
        f"H2 intensity: "
        f"{config.ALSTERWASSER_H2_INTENSITY_KG_PER_HOUR:.4f} "
        f"kg H2/h"
    )

    print(
        f"One-way trip duration: "
        f"{config.LINE62_TYPICAL_ONE_WAY_TRIP_DURATION_MIN:.1f} min"
    )

    print(
        f"H2 per one-way trip: "
        f"{calculate_h2_per_trip_kg():.4f} kg H2/trip"
    )

    print("\nDaily results:")

    for day_type, result in results.items():
        print(f"\n{day_type}")

        print(
            f"  Scheduled trips:       "
            f"{result.scheduled_trips:.0f}"
        )

        print(
            f"  Aggregate trips:       "
            f"{result.aggregate_trips:.2f}"
        )

        print(
            f"  Total trips:           "
            f"{result.total_trips:.2f}"
        )

        print(
            f"  Daily H2 demand:       "
            f"{result.total_h2_kg:.2f} kg H2/day"
        )

        print(
            f"  Daily H2 energy:       "
            f"{result.total_h2_kwh_lhv:.2f} "
            f"kWh LHV/day"
        )

    peak_result = get_peak_daily_demand(
        results=results
    )

    design_demand_energy_kwh = (
        calculate_storage_energy_kwh(
            storage_h2_kg=(
                config.DESIGN_DAILY_H2_DEMAND_KG
            )
        )
    )

    print("\nPeak demand day:")

    print(
        f"  Day type:              "
        f"{peak_result.day_type}"
    )

    print(
        f"  Peak H2 demand:        "
        f"{peak_result.total_h2_kg:.2f} kg H2/day"
    )

    print(
        f"  Config peak demand:    "
        f"{config.COMPUTED_PEAK_DAILY_H2_DEMAND_KG:.2f} "
        f"kg H2/day"
    )

    print("\nDesign demand:")

    print(
        f"  Rounded design demand: "
        f"{config.DESIGN_DAILY_H2_DEMAND_KG:.2f} "
        f"kg H2/day"
    )

    print(
        f"  Design H2 energy:      "
        f"{design_demand_energy_kwh:.2f} "
        f"kWh LHV/day"
    )

    print(
        f"  Design H2 energy:      "
        f"{design_demand_energy_kwh / 1000.0:.3f} "
        f"MWh LHV/day"
    )

    print("============================================================")


def print_demand_validation(
    results: dict[str, DailyDemandResult],
) -> bool:
    """Print the demand-module validation results."""

    checks = validate_demand_results(
        results=results
    )

    print("\nDEMAND MODULE VALIDATION")
    print("-" * 72)

    all_checks_passed = True

    for check_name, passed in checks.items():
        status = "PASS" if passed else "FAIL"

        print(
            f"{check_name:<48} {status}"
        )

        if not passed:
            all_checks_passed = False

    print("-" * 72)

    if all_checks_passed:
        print(
            "Demand module validation completed successfully."
        )
    else:
        print(
            "Demand module validation failed. "
            "Check timetable.csv, config.py and h2_demand.py."
        )

    return all_checks_passed


# ============================================================
# 13. MODULE TEST
# ============================================================

def run_demand_model(
) -> dict[str, DailyDemandResult]:
    """Run the demand calculation and validation."""

    results = calculate_all_daily_demands(
        file_path=config.TIMETABLE_FILE,
        include_aggregate=True,
    )

    print_demand_summary(
        results=results
    )

    validation_passed = print_demand_validation(
        results=results
    )

    if not validation_passed:
        raise RuntimeError(
            "Demand-module validation failed."
        )

    return results


if __name__ == "__main__":
    run_demand_model()