"""
modules/storage.py

Storage sizing for the Hamburg hydrogen bunkering hub.

The module compares:

1. CGH2 storage at 350 bar
2. Delivered LH2 storage at the port

The current storage scenarios cover 7, 14 and 21 days of the
30 kg/day design hydrogen demand.

Author:
Chanuka Liyanage
"""

from __future__ import annotations

from dataclasses import dataclass
import math

import config


# ============================================================
# 1. RESULT CONTAINERS
# ============================================================

@dataclass
class CGH2StorageResult:
    """Calculated result for one CGH2 storage case."""

    required_h2_mass_kg: float
    usable_density_kg_per_m3: float

    required_internal_volume_m3: float

    module_internal_volume_m3: float
    module_usable_capacity_kg: float
    module_count: int

    installed_capacity_kg: float
    installed_internal_volume_m3: float
    unused_capacity_kg: float


@dataclass
class LH2StorageResult:
    """Calculated result for one delivered-LH2 storage case."""

    required_h2_mass_kg: float
    buffer_days: float

    lh2_density_kg_per_m3: float
    tank_usable_fill_fraction: float
    boil_off_rate_per_day: float

    theoretical_liquid_volume_m3: float

    initial_mass_with_boil_off_kg: float
    estimated_boil_off_loss_kg: float

    reference_tank_usable_capacity_kg: float
    reference_tank_internal_volume_m3: float
    tank_count: int

    installed_usable_capacity_kg: float
    installed_internal_volume_m3: float
    unused_capacity_kg: float


@dataclass
class StorageCaseResult:
    """Complete CGH2 and LH2 result for one storage scenario."""

    case_name: str
    description: str

    days_of_design_demand: float
    daily_h2_demand_kg: float

    calculated_storage_mass_kg: float
    design_storage_mass_kg: float

    storage_energy_kwh_lhv: float
    storage_energy_mwh_lhv: float

    cgh2: CGH2StorageResult
    lh2: LH2StorageResult


# ============================================================
# 2. GENERAL STORAGE FUNCTIONS
# ============================================================

def validate_positive(value: float, variable_name: str) -> None:
    """Check that a numerical input is greater than zero."""

    if value <= 0:
        raise ValueError(f"{variable_name} must be greater than zero.")


def calculate_storage_mass(
    daily_h2_demand_kg: float,
    buffer_days: float,
) -> float:
    """
    Calculate the hydrogen inventory required for a selected buffer.

    Formula:
        storage mass = daily hydrogen demand x buffer days
    """

    validate_positive(daily_h2_demand_kg, "daily_h2_demand_kg")
    validate_positive(buffer_days, "buffer_days")

    return daily_h2_demand_kg * buffer_days


def calculate_storage_energy_kwh(storage_mass_kg: float) -> float:
    """
    Convert stored hydrogen mass to lower-heating-value energy.

    Formula:
        storage energy = hydrogen mass x hydrogen LHV
    """

    validate_positive(storage_mass_kg, "storage_mass_kg")

    return storage_mass_kg * config.H2_LHV_KWH_PER_KG


# ============================================================
# 3. CGH2 STORAGE
# ============================================================

def calculate_cgh2_required_volume_m3(
    storage_mass_kg: float,
    usable_density_kg_per_m3: float = (
        config.CGH2_USABLE_DENSITY_KG_PER_M3
    ),
) -> float:
    """
    Calculate the required internal CGH2 storage volume.

    Formula:
        volume = hydrogen mass / usable hydrogen density
    """

    validate_positive(storage_mass_kg, "storage_mass_kg")
    validate_positive(
        usable_density_kg_per_m3,
        "usable_density_kg_per_m3",
    )

    return storage_mass_kg / usable_density_kg_per_m3


def calculate_cgh2_module_count(
    required_volume_m3: float,
    module_internal_volume_m3: float = (
        config.CGH2_MODULE_INTERNAL_VOLUME_M3
    ),
) -> int:
    """
    Calculate the number of equivalent CGH2 storage modules.

    I round the result upward because a partial module cannot be
    installed.
    """

    validate_positive(required_volume_m3, "required_volume_m3")
    validate_positive(
        module_internal_volume_m3,
        "module_internal_volume_m3",
    )

    return math.ceil(
        required_volume_m3 / module_internal_volume_m3
    )


def size_cgh2_storage(
    storage_mass_required_kg: float,
    usable_density_kg_per_m3: float = (
        config.CGH2_USABLE_DENSITY_KG_PER_M3
    ),
    module_internal_volume_m3: float = (
        config.CGH2_MODULE_INTERNAL_VOLUME_M3
    ),
) -> CGH2StorageResult:
    """
    Size CGH2 storage using equivalent 1 m3 modules.

    The result represents internal storage volume. It does not yet
    include the complete skid footprint, spacing or safety distances.
    """

    required_volume_m3 = calculate_cgh2_required_volume_m3(
        storage_mass_kg=storage_mass_required_kg,
        usable_density_kg_per_m3=usable_density_kg_per_m3,
    )

    module_count = calculate_cgh2_module_count(
        required_volume_m3=required_volume_m3,
        module_internal_volume_m3=module_internal_volume_m3,
    )

    module_usable_capacity_kg = (
        usable_density_kg_per_m3
        * module_internal_volume_m3
    )

    installed_capacity_kg = (
        module_count * module_usable_capacity_kg
    )

    installed_internal_volume_m3 = (
        module_count * module_internal_volume_m3
    )

    unused_capacity_kg = (
        installed_capacity_kg - storage_mass_required_kg
    )

    return CGH2StorageResult(
        required_h2_mass_kg=float(storage_mass_required_kg),
        usable_density_kg_per_m3=float(
            usable_density_kg_per_m3
        ),
        required_internal_volume_m3=float(
            required_volume_m3
        ),
        module_internal_volume_m3=float(
            module_internal_volume_m3
        ),
        module_usable_capacity_kg=float(
            module_usable_capacity_kg
        ),
        module_count=int(module_count),
        installed_capacity_kg=float(installed_capacity_kg),
        installed_internal_volume_m3=float(
            installed_internal_volume_m3
        ),
        unused_capacity_kg=float(unused_capacity_kg),
    )


# ============================================================
# 4. LH2 STORAGE
# ============================================================

def calculate_lh2_liquid_volume_m3(
    storage_mass_kg: float,
    lh2_density_kg_per_m3: float = (
        config.LH2_DENSITY_KG_PER_M3
    ),
) -> float:
    """
    Calculate the theoretical volume occupied by liquid hydrogen.

    Formula:
        liquid volume = hydrogen mass / LH2 density
    """

    validate_positive(storage_mass_kg, "storage_mass_kg")
    validate_positive(
        lh2_density_kg_per_m3,
        "lh2_density_kg_per_m3",
    )

    return storage_mass_kg / lh2_density_kg_per_m3


def calculate_lh2_initial_mass_with_boil_off(
    required_mass_kg: float,
    buffer_days: float,
    boil_off_rate_per_day: float = (
        config.LH2_BOIL_OFF_RATE_PER_DAY
    ),
) -> float:
    """
    Calculate the initial LH2 inventory needed to retain the required
    mass after the selected storage period.

    The boil-off calculation is included as a scenario estimate.
    It is not a measured loss value for the Hamburg case.
    """

    validate_positive(required_mass_kg, "required_mass_kg")
    validate_positive(buffer_days, "buffer_days")

    if not 0 <= boil_off_rate_per_day < 1:
        raise ValueError(
            "boil_off_rate_per_day must be between 0 and 1."
        )

    retained_fraction = (
        1.0 - boil_off_rate_per_day
    ) ** buffer_days

    return required_mass_kg / retained_fraction


def calculate_lh2_tank_count(
    initial_mass_required_kg: float,
    tank_usable_capacity_kg: float = (
        config.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
    ),
) -> int:
    """
    Calculate the number of delivered-LH2 storage tanks.

    Tank count is based on usable hydrogen capacity rather than only
    the geometric liquid volume.
    """

    validate_positive(
        initial_mass_required_kg,
        "initial_mass_required_kg",
    )
    validate_positive(
        tank_usable_capacity_kg,
        "tank_usable_capacity_kg",
    )

    return math.ceil(
        initial_mass_required_kg / tank_usable_capacity_kg
    )


def size_lh2_storage(
    storage_mass_required_kg: float,
    buffer_days: float,
    lh2_density_kg_per_m3: float = (
        config.LH2_DENSITY_KG_PER_M3
    ),
    tank_usable_fill_fraction: float = (
        config.LH2_TANK_USABLE_FILL_FRACTION
    ),
    boil_off_rate_per_day: float = (
        config.LH2_BOIL_OFF_RATE_PER_DAY
    ),
    reference_tank_usable_capacity_kg: float = (
        config.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG
    ),
    reference_tank_internal_volume_m3: float = (
        config.LH2_REFERENCE_TANK_INTERNAL_VOLUME_M3
    ),
) -> LH2StorageResult:
    """
    Size the port-side LH2 storage for the delivered-fuel scenario.

    Liquefaction takes place outside the system boundary. This function
    only sizes storage located at the bunkering hub.
    """

    validate_positive(
        storage_mass_required_kg,
        "storage_mass_required_kg",
    )
    validate_positive(buffer_days, "buffer_days")
    validate_positive(
        reference_tank_usable_capacity_kg,
        "reference_tank_usable_capacity_kg",
    )
    validate_positive(
        reference_tank_internal_volume_m3,
        "reference_tank_internal_volume_m3",
    )

    if not 0 < tank_usable_fill_fraction <= 1:
        raise ValueError(
            "tank_usable_fill_fraction must be greater than 0 "
            "and no greater than 1."
        )

    theoretical_liquid_volume_m3 = (
        calculate_lh2_liquid_volume_m3(
            storage_mass_kg=storage_mass_required_kg,
            lh2_density_kg_per_m3=lh2_density_kg_per_m3,
        )
    )

    initial_mass_with_boil_off_kg = (
        calculate_lh2_initial_mass_with_boil_off(
            required_mass_kg=storage_mass_required_kg,
            buffer_days=buffer_days,
            boil_off_rate_per_day=boil_off_rate_per_day,
        )
    )

    estimated_boil_off_loss_kg = (
        initial_mass_with_boil_off_kg
        - storage_mass_required_kg
    )

    tank_count = calculate_lh2_tank_count(
        initial_mass_required_kg=initial_mass_with_boil_off_kg,
        tank_usable_capacity_kg=(
            reference_tank_usable_capacity_kg
        ),
    )

    installed_usable_capacity_kg = (
        tank_count * reference_tank_usable_capacity_kg
    )

    installed_internal_volume_m3 = (
        tank_count * reference_tank_internal_volume_m3
    )

    unused_capacity_kg = (
        installed_usable_capacity_kg
        - initial_mass_with_boil_off_kg
    )

    return LH2StorageResult(
        required_h2_mass_kg=float(
            storage_mass_required_kg
        ),
        buffer_days=float(buffer_days),
        lh2_density_kg_per_m3=float(
            lh2_density_kg_per_m3
        ),
        tank_usable_fill_fraction=float(
            tank_usable_fill_fraction
        ),
        boil_off_rate_per_day=float(
            boil_off_rate_per_day
        ),
        theoretical_liquid_volume_m3=float(
            theoretical_liquid_volume_m3
        ),
        initial_mass_with_boil_off_kg=float(
            initial_mass_with_boil_off_kg
        ),
        estimated_boil_off_loss_kg=float(
            estimated_boil_off_loss_kg
        ),
        reference_tank_usable_capacity_kg=float(
            reference_tank_usable_capacity_kg
        ),
        reference_tank_internal_volume_m3=float(
            reference_tank_internal_volume_m3
        ),
        tank_count=int(tank_count),
        installed_usable_capacity_kg=float(
            installed_usable_capacity_kg
        ),
        installed_internal_volume_m3=float(
            installed_internal_volume_m3
        ),
        unused_capacity_kg=float(unused_capacity_kg),
    )


# ============================================================
# 5. COMPLETE STORAGE CASES
# ============================================================

def size_storage_case(
    case_name: str,
    case_data: dict,
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
) -> StorageCaseResult:
    """Calculate CGH2 and LH2 storage for one scenario."""

    description = str(case_data["description"])

    days_of_design_demand = float(
        case_data["days_of_design_demand"]
    )

    design_storage_mass_kg = float(
        case_data["design_storage_mass_kg"]
    )

    calculated_storage_mass_kg = calculate_storage_mass(
        daily_h2_demand_kg=daily_h2_demand_kg,
        buffer_days=days_of_design_demand,
    )

    # The configured design mass should agree with the direct calculation.
    if not math.isclose(
        calculated_storage_mass_kg,
        design_storage_mass_kg,
        rel_tol=0.0,
        abs_tol=1e-9,
    ):
        raise ValueError(
            f"{case_name}: configured storage mass "
            f"({design_storage_mass_kg:.2f} kg) does not match "
            f"the calculated value "
            f"({calculated_storage_mass_kg:.2f} kg)."
        )

    storage_energy_kwh_lhv = calculate_storage_energy_kwh(
        storage_mass_kg=design_storage_mass_kg
    )

    cgh2_result = size_cgh2_storage(
        storage_mass_required_kg=design_storage_mass_kg
    )

    lh2_result = size_lh2_storage(
        storage_mass_required_kg=design_storage_mass_kg,
        buffer_days=days_of_design_demand,
    )

    return StorageCaseResult(
        case_name=case_name,
        description=description,
        days_of_design_demand=days_of_design_demand,
        daily_h2_demand_kg=float(daily_h2_demand_kg),
        calculated_storage_mass_kg=float(
            calculated_storage_mass_kg
        ),
        design_storage_mass_kg=float(
            design_storage_mass_kg
        ),
        storage_energy_kwh_lhv=float(
            storage_energy_kwh_lhv
        ),
        storage_energy_mwh_lhv=float(
            storage_energy_kwh_lhv / 1000.0
        ),
        cgh2=cgh2_result,
        lh2=lh2_result,
    )


def size_all_storage_cases(
    daily_h2_demand_kg: float = (
        config.DESIGN_DAILY_H2_DEMAND_KG
    ),
) -> dict[str, StorageCaseResult]:
    """Calculate every storage case defined in config.py."""

    results: dict[str, StorageCaseResult] = {}

    for case_name, case_data in config.STORAGE_CASES.items():
        results[case_name] = size_storage_case(
            case_name=case_name,
            case_data=case_data,
            daily_h2_demand_kg=daily_h2_demand_kg,
        )

    return results


# ============================================================
# 6. PRINTING
# ============================================================

def print_storage_summary(
    results: dict[str, StorageCaseResult],
) -> None:
    """Print the detailed storage-sizing results."""

    print("\n============================================================")
    print("UPDATED HYDROGEN STORAGE SIZING")
    print("CGH2 vs delivered LH2")
    print("============================================================")

    print(
        f"Design daily H2 demand:      "
        f"{config.DESIGN_DAILY_H2_DEMAND_KG:.2f} kg/day"
    )
    print(
        f"H2 lower heating value:      "
        f"{config.H2_LHV_KWH_PER_KG:.2f} kWh/kg"
    )

    print("\nCGH2 storage basis")
    print("------------------------------------------------------------")
    print(
        f"Storage pressure:            "
        f"{config.CGH2_STORAGE_PRESSURE_BAR:.0f} bar"
    )
    print(
        f"Usable H2 density:           "
        f"{config.CGH2_USABLE_DENSITY_KG_PER_M3:.2f} kg/m3"
    )
    print(
        f"Equivalent module volume:    "
        f"{config.CGH2_MODULE_INTERNAL_VOLUME_M3:.2f} m3"
    )
    print(
        f"Usable capacity per module:  "
        f"{config.CGH2_MODULE_USABLE_CAPACITY_KG:.2f} kg"
    )

    print("\nLH2 storage basis")
    print("------------------------------------------------------------")
    print(
        f"Supply mode:                 "
        f"{config.LH2_SUPPLY_MODE}"
    )
    print(
        f"LH2 density:                 "
        f"{config.LH2_DENSITY_KG_PER_M3:.2f} kg/m3"
    )
    print(
        f"Storage temperature:         "
        f"{config.LH2_STORAGE_TEMPERATURE_C:.0f} deg C"
    )
    print(
        f"Reference usable capacity:   "
        f"{config.LH2_REFERENCE_TANK_USABLE_CAPACITY_KG:.0f} kg"
    )
    print(
        f"Reference internal volume:   "
        f"{config.LH2_REFERENCE_TANK_INTERNAL_VOLUME_M3:.2f} m3"
    )
    print(
        f"Stationary boil-off rate:    "
        f"{config.LH2_BOIL_OFF_RATE_PER_DAY * 100:.2f} %/day"
    )

    for result in results.values():
        print("\n------------------------------------------------------------")
        print(f"Case:                        {result.case_name}")
        print(f"Description:                 {result.description}")
        print(
            f"Buffer duration:             "
            f"{result.days_of_design_demand:.0f} days"
        )
        print(
            f"Calculated storage mass:     "
            f"{result.calculated_storage_mass_kg:.2f} kg"
        )
        print(
            f"Design storage mass:         "
            f"{result.design_storage_mass_kg:.2f} kg"
        )
        print(
            f"Stored energy:               "
            f"{result.storage_energy_mwh_lhv:.2f} MWh LHV"
        )

        print("\nCGH2 result")
        print(
            f"  Required internal volume:  "
            f"{result.cgh2.required_internal_volume_m3:.2f} m3"
        )
        print(
            f"  Module count:              "
            f"{result.cgh2.module_count}"
        )
        print(
            f"  Installed capacity:        "
            f"{result.cgh2.installed_capacity_kg:.2f} kg"
        )
        print(
            f"  Installed volume:          "
            f"{result.cgh2.installed_internal_volume_m3:.2f} m3"
        )
        print(
            f"  Unused capacity:           "
            f"{result.cgh2.unused_capacity_kg:.2f} kg"
        )

        print("\nDelivered LH2 result")
        print(
            f"  Theoretical liquid volume: "
            f"{result.lh2.theoretical_liquid_volume_m3:.2f} m3"
        )
        print(
            f"  Initial mass incl. loss:   "
            f"{result.lh2.initial_mass_with_boil_off_kg:.2f} kg"
        )
        print(
            f"  Estimated boil-off loss:   "
            f"{result.lh2.estimated_boil_off_loss_kg:.2f} kg"
        )
        print(
            f"  Tank count:                "
            f"{result.lh2.tank_count}"
        )
        print(
            f"  Installed usable capacity: "
            f"{result.lh2.installed_usable_capacity_kg:.2f} kg"
        )
        print(
            f"  Installed internal volume: "
            f"{result.lh2.installed_internal_volume_m3:.2f} m3"
        )
        print(
            f"  Unused capacity:           "
            f"{result.lh2.unused_capacity_kg:.2f} kg"
        )

    print("============================================================")


def print_storage_comparison_table(
    results: dict[str, StorageCaseResult],
) -> None:
    """Print a compact comparison of the storage scenarios."""

    print("\nSTORAGE COMPARISON TABLE")
    print("-" * 105)

    print(
        f"{'Case':<10}"
        f"{'Days':>8}"
        f"{'Design kg':>12}"
        f"{'CGH2 req. m3':>15}"
        f"{'CGH2 modules':>15}"
        f"{'CGH2 inst. kg':>15}"
        f"{'LH2 tanks':>12}"
        f"{'LH2 inst. kg':>15}"
    )

    print("-" * 105)

    for result in results.values():
        print(
            f"{result.case_name:<10}"
            f"{result.days_of_design_demand:>8.0f}"
            f"{result.design_storage_mass_kg:>12.1f}"
            f"{result.cgh2.required_internal_volume_m3:>15.2f}"
            f"{result.cgh2.module_count:>15}"
            f"{result.cgh2.installed_capacity_kg:>15.1f}"
            f"{result.lh2.tank_count:>12}"
            f"{result.lh2.installed_usable_capacity_kg:>15.1f}"
        )

    print("-" * 105)


# ============================================================
# 7. VALIDATION
# ============================================================

def print_storage_validation(
    results: dict[str, StorageCaseResult],
) -> None:
    """Compare the calculated outputs with config.py expectations."""

    print("\nSTORAGE VALIDATION CHECK")
    print("-" * 70)

    all_checks_passed = True

    for case_name, result in results.items():
        expected_cgh2 = config.EXPECTED_CGH2_STORAGE[case_name]
        expected_lh2 = config.EXPECTED_LH2_STORAGE[case_name]

        checks = {
            "Design storage mass": math.isclose(
                result.design_storage_mass_kg,
                expected_cgh2["required_mass_kg"],
                abs_tol=1e-9,
            ),
            "CGH2 required volume": math.isclose(
                result.cgh2.required_internal_volume_m3,
                expected_cgh2["required_volume_m3"],
                abs_tol=1e-9,
            ),
            "CGH2 module count": (
                result.cgh2.module_count
                == expected_cgh2["module_count"]
            ),
            "CGH2 installed capacity": math.isclose(
                result.cgh2.installed_capacity_kg,
                expected_cgh2["installed_capacity_kg"],
                abs_tol=1e-9,
            ),
            "LH2 theoretical volume": math.isclose(
                result.lh2.theoretical_liquid_volume_m3,
                expected_lh2["theoretical_liquid_volume_m3"],
                abs_tol=1e-9,
            ),
            "LH2 tank count": (
                result.lh2.tank_count
                == expected_lh2["tank_count"]
            ),
            "LH2 installed capacity": math.isclose(
                result.lh2.installed_usable_capacity_kg,
                expected_lh2["installed_capacity_kg"],
                abs_tol=1e-9,
            ),
        }

        print(f"\n{case_name}")

        for check_name, passed in checks.items():
            status = "PASS" if passed else "FAIL"
            print(f"  {check_name:<36} {status}")

            if not passed:
                all_checks_passed = False

    print("-" * 70)

    if all_checks_passed:
        print("Storage validation completed successfully.")
    else:
        print("Storage validation failed. Check config.py and storage.py.")


# ============================================================
# 8. MODULE TEST
# ============================================================

def run_storage_model() -> dict[str, StorageCaseResult]:
    """Run the storage model and print all checks."""

    results = size_all_storage_cases()

    print_storage_summary(results)
    print_storage_comparison_table(results)
    print_storage_validation(results)

    return results


if __name__ == "__main__":
    run_storage_model()