"""
streamlit_app.py

Interactive calculator and dashboard for my master's thesis model.

The live calculator uses the six selected uncertain inputs. I keep the other
validated base-case costs fixed so the default slider values reproduce the
full deterministic LCOB results from the Python model.

Author: Chanuka Liyanage
"""

from __future__ import annotations

import math

import streamlit as st


st.set_page_config(
    page_title="Green H2 Bunkering Hub",
    page_icon="⚓",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ============================================================
# 1. VALIDATED MODEL CONSTANTS
# ============================================================


PROJECT_LIFETIME_YEARS = 20

ELECTROLYSER_POWER_KW = 100.0
ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG = 52.5
STACK_REPLACEMENT_EUR_PER_YEAR = 1_210.0

CGH2_STORAGE_CAPACITY_KG = 440.8
LH2_STORAGE_CAPACITY_KG = 500.0

CGH2_CONDITIONING_ENERGY_KWH_PER_KG = 3.30
LH2_PATHWAY_ENERGY_KWH_PER_KG = 11.30

# The prompt used 7,000 EUR, but the validated cost model uses
# an 80,000 EUR compressor package. I use the validated value here.
CGH2_COMPRESSOR_CAPEX_EUR = 80_000.0
LH2_PUMP_CAPEX_EUR = 80_000.0

VALIDATED_CGH2_ANNUAL_COST_EUR = 275_401.08
VALIDATED_LH2_ANNUAL_COST_EUR = 272_696.90

BASE_ELECTRICITY_PRICE = 0.15
BASE_ANNUAL_H2_KG = 10_950.0
BASE_DISCOUNT_RATE = 0.07
BASE_ELECTROLYSER_CAPEX_EUR_PER_KW = 2_200.0
BASE_CGH2_STORAGE_CAPEX_EUR_PER_KG = 1_000.0
BASE_LH2_TANK_CAPEX_EUR_PER_KG = 600.0

VALIDATED_CGH2_LCOB = 25.1508
VALIDATED_LH2_LCOB = 24.9038


# ============================================================
# 2. PAGE STYLE
# ============================================================


st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.4rem;
        padding-bottom: 3rem;
        max-width: 1450px;
    }

    [data-testid="stMetric"] {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 0.6rem;
        padding: 0.8rem;
    }

    div[data-testid="stSidebarContent"] {
        padding-top: 1rem;
    }

    .finding-box {
        border-left: 5px solid #2e86c1;
        background-color: rgba(46, 134, 193, 0.08);
        padding: 1rem 1.2rem;
        border-radius: 0.4rem;
        margin-top: 0.5rem;
        margin-bottom: 1rem;
    }

    .warning-box {
        border-left: 5px solid #d68910;
        background-color: rgba(214, 137, 16, 0.08);
        padding: 1rem 1.2rem;
        border-radius: 0.4rem;
        margin-top: 0.5rem;
        margin-bottom: 1rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# 3. CALCULATOR FUNCTIONS
# ============================================================


def calculate_crf(
    discount_rate: float,
    lifetime_years: int = PROJECT_LIFETIME_YEARS,
) -> float:
    """Calculate the capital recovery factor."""

    factor = (
        1.0
        + discount_rate
    ) ** lifetime_years

    return (
        discount_rate
        * factor
        / (
            factor
            - 1.0
        )
    )


def simplified_annual_costs(
    electricity_price: float,
    annual_h2_kg: float,
    discount_rate: float,
    electrolyser_capex_eur_per_kw: float,
    cgh2_storage_capex_eur_per_kg: float,
    lh2_tank_capex_eur_per_kg: float,
) -> tuple[float, float, float]:
    """Calculate the variable part of both pathway annual costs."""

    crf = calculate_crf(
        discount_rate
    )

    electrolyser_capex = (
        electrolyser_capex_eur_per_kw
        * ELECTROLYSER_POWER_KW
    )

    electrolyser_annual_cost = (
        electrolyser_capex
        * crf
        + annual_h2_kg
        * electricity_price
        * ELECTROLYSER_SPECIFIC_ENERGY_KWH_PER_KG
        + STACK_REPLACEMENT_EUR_PER_YEAR
    )

    cgh2_storage_capex = (
        cgh2_storage_capex_eur_per_kg
        * CGH2_STORAGE_CAPACITY_KG
    )

    cgh2_annual_cost = (
        electrolyser_annual_cost
        + cgh2_storage_capex
        * crf
        + CGH2_COMPRESSOR_CAPEX_EUR
        * crf
        + annual_h2_kg
        * electricity_price
        * CGH2_CONDITIONING_ENERGY_KWH_PER_KG
    )

    lh2_tank_capex = (
        lh2_tank_capex_eur_per_kg
        * LH2_STORAGE_CAPACITY_KG
    )

    boil_off_cost = (
        0.002
        * LH2_STORAGE_CAPACITY_KG
        * 365.0
        * electricity_price
        * 3.0
    )

    lh2_annual_cost = (
        electrolyser_annual_cost
        + lh2_tank_capex
        * crf
        + LH2_PUMP_CAPEX_EUR
        * crf
        + annual_h2_kg
        * electricity_price
        * LH2_PATHWAY_ENERGY_KWH_PER_KG
        + boil_off_cost
    )

    return (
        cgh2_annual_cost,
        lh2_annual_cost,
        crf,
    )


def calculate_fixed_residual_costs() -> tuple[float, float]:
    """
    Calculate the fixed costs omitted by the simplified slider equations.

    These residuals include items such as gas cleaning, transformer,
    dispenser, EPC, contingency and fixed maintenance costs.
    """

    (
        simplified_cgh2,
        simplified_lh2,
        _,
    ) = simplified_annual_costs(
        electricity_price=BASE_ELECTRICITY_PRICE,
        annual_h2_kg=BASE_ANNUAL_H2_KG,
        discount_rate=BASE_DISCOUNT_RATE,
        electrolyser_capex_eur_per_kw=(
            BASE_ELECTROLYSER_CAPEX_EUR_PER_KW
        ),
        cgh2_storage_capex_eur_per_kg=(
            BASE_CGH2_STORAGE_CAPEX_EUR_PER_KG
        ),
        lh2_tank_capex_eur_per_kg=(
            BASE_LH2_TANK_CAPEX_EUR_PER_KG
        ),
    )

    return (
        VALIDATED_CGH2_ANNUAL_COST_EUR
        - simplified_cgh2,
        VALIDATED_LH2_ANNUAL_COST_EUR
        - simplified_lh2,
    )


def calculate_live_lcob(
    electricity_price: float,
    annual_h2_kg: float,
    discount_rate: float,
    electrolyser_capex_eur_per_kw: float,
    cgh2_storage_capex_eur_per_kg: float,
    lh2_tank_capex_eur_per_kg: float,
) -> dict[str, float | str]:
    """Calculate calibrated live LCOB values."""

    (
        simplified_cgh2,
        simplified_lh2,
        crf,
    ) = simplified_annual_costs(
        electricity_price=electricity_price,
        annual_h2_kg=annual_h2_kg,
        discount_rate=discount_rate,
        electrolyser_capex_eur_per_kw=(
            electrolyser_capex_eur_per_kw
        ),
        cgh2_storage_capex_eur_per_kg=(
            cgh2_storage_capex_eur_per_kg
        ),
        lh2_tank_capex_eur_per_kg=(
            lh2_tank_capex_eur_per_kg
        ),
    )

    (
        cgh2_fixed_residual,
        lh2_fixed_residual,
    ) = calculate_fixed_residual_costs()

    cgh2_total_annual_cost = (
        simplified_cgh2
        + cgh2_fixed_residual
    )

    lh2_total_annual_cost = (
        simplified_lh2
        + lh2_fixed_residual
    )

    cgh2_lcob = (
        cgh2_total_annual_cost
        / annual_h2_kg
    )

    lh2_lcob = (
        lh2_total_annual_cost
        / annual_h2_kg
    )

    difference = (
        lh2_lcob
        - cgh2_lcob
    )

    if math.isclose(
        difference,
        0.0,
        abs_tol=0.005,
    ):
        winner = "Practical equality"
    elif difference < 0.0:
        winner = "LH2"
    else:
        winner = "CGH2"

    return {
        "cgh2_lcob": cgh2_lcob,
        "lh2_lcob": lh2_lcob,
        "difference": difference,
        "winner": winner,
        "crf": crf,
        "cgh2_total_annual_cost": (
            cgh2_total_annual_cost
        ),
        "lh2_total_annual_cost": (
            lh2_total_annual_cost
        ),
        "cgh2_fixed_residual": (
            cgh2_fixed_residual
        ),
        "lh2_fixed_residual": (
            lh2_fixed_residual
        ),
    }


# ============================================================
# 4. SESSION STATE
# ============================================================


DEFAULTS = {
    "electricity_price": BASE_ELECTRICITY_PRICE,
    "annual_h2_kg": int(BASE_ANNUAL_H2_KG),
    "discount_rate_pct": BASE_DISCOUNT_RATE * 100.0,
    "electrolyser_capex": int(
        BASE_ELECTROLYSER_CAPEX_EUR_PER_KW
    ),
    "cgh2_storage_capex": int(
        BASE_CGH2_STORAGE_CAPEX_EUR_PER_KG
    ),
    "lh2_tank_capex": int(
        BASE_LH2_TANK_CAPEX_EUR_PER_KG
    ),
}


for key, default_value in DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default_value


def reset_calculator() -> None:
    """Return all calculator inputs to the validated base case."""

    for key, default_value in DEFAULTS.items():
        st.session_state[key] = default_value


# ============================================================
# 5. SIDEBAR CALCULATOR
# ============================================================


st.sidebar.title(
    "Live LCOB Calculator"
)

st.sidebar.caption(
    "The calculator changes six important inputs. "
    "The Monte Carlo charts remain pre-computed."
)


electricity_price = st.sidebar.slider(
    "Electricity price (EUR/kWh)",
    min_value=0.05,
    max_value=0.25,
    step=0.005,
    key="electricity_price",
)


annual_h2_kg = st.sidebar.slider(
    "Annual H2 throughput (kg/year)",
    min_value=7_665,
    max_value=13_900,
    step=50,
    key="annual_h2_kg",
)


discount_rate_pct = st.sidebar.slider(
    "Discount rate (%)",
    min_value=4.0,
    max_value=10.0,
    step=0.25,
    key="discount_rate_pct",
)

discount_rate = (
    discount_rate_pct
    / 100.0
)


electrolyser_capex = st.sidebar.slider(
    "Electrolyser CAPEX (EUR/kW)",
    min_value=1_540,
    max_value=3_080,
    step=20,
    key="electrolyser_capex",
)


cgh2_storage_capex = st.sidebar.slider(
    "CGH2 storage CAPEX (EUR/kg capacity)",
    min_value=700,
    max_value=1_300,
    step=10,
    key="cgh2_storage_capex",
)


lh2_tank_capex = st.sidebar.slider(
    "LH2 tank CAPEX (EUR/kg usable capacity)",
    min_value=420,
    max_value=780,
    step=10,
    key="lh2_tank_capex",
)


live_results = calculate_live_lcob(
    electricity_price=float(
        electricity_price
    ),
    annual_h2_kg=float(
        annual_h2_kg
    ),
    discount_rate=float(
        discount_rate
    ),
    electrolyser_capex_eur_per_kw=float(
        electrolyser_capex
    ),
    cgh2_storage_capex_eur_per_kg=float(
        cgh2_storage_capex
    ),
    lh2_tank_capex_eur_per_kg=float(
        lh2_tank_capex
    ),
)


for result_key, result_value in live_results.items():
    st.session_state[
        f"live_{result_key}"
    ] = result_value


st.sidebar.divider()


st.sidebar.metric(
    "Live CGH2 LCOB",
    (
        f"€"
        f"{live_results['cgh2_lcob']:.2f}/kg"
    ),
)


st.sidebar.metric(
    "Live LH2 LCOB",
    (
        f"€"
        f"{live_results['lh2_lcob']:.2f}/kg"
    ),
)


winner = str(
    live_results[
        "winner"
    ]
)

difference = abs(
    float(
        live_results[
            "difference"
        ]
    )
)


if winner == "Practical equality":
    st.sidebar.info(
        "Both pathways have almost the same calculated cost."
    )
else:
    st.sidebar.success(
        f"{winner} is cheaper by "
        f"€{difference:.2f}/kg H2."
    )


st.sidebar.caption(
    f"Calculated CRF: "
    f"{live_results['crf']:.6f}"
)


st.sidebar.button(
    "Reset calculator",
    on_click=reset_calculator,
    use_container_width=True,
)


# ============================================================
# 6. PAGE NAVIGATION
# ============================================================


pages = [
    st.Page(
        "pages/1_Overview.py",
        title="Overview",
        icon="🏠",
    ),
    st.Page(
        "pages/2_Technical_Sizing.py",
        title="Technical Sizing",
        icon="⚙️",
    ),
    st.Page(
        "pages/3_Cost_Model.py",
        title="Cost Model",
        icon="💶",
    ),
    st.Page(
        "pages/4_Sensitivity.py",
        title="Sensitivity",
        icon="📊",
    ),
    st.Page(
        "pages/5_Monte_Carlo.py",
        title="Monte Carlo",
        icon="🎲",
    ),
    st.Page(
        "pages/6_Benchmarks.py",
        title="Benchmarks",
        icon="🚢",
    ),
]

navigation = st.navigation(
    pages,
    position="sidebar",
)

navigation.run()