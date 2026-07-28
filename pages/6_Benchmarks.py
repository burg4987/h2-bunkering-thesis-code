"""
Benchmark and scale-up page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st


ROOT = Path(
    __file__
).resolve().parents[1]

OUTPUT_DIR = (
    ROOT
    / "outputs"
)


def load_json(
    path: Path,
) -> dict[str, Any]:
    """Load a JSON file."""

    with path.open(
        mode="r",
        encoding="utf-8",
    ) as file:
        return json.load(
            file
        )


def get_high_throughput_result() -> tuple[
    float,
    float,
    float,
]:
    """Read the verified high-throughput sensitivity row."""

    path = (
        OUTPUT_DIR
        / "sensitivity_results.csv"
    )

    if not path.exists():
        return (
            14_235.0,
            21.28,
            21.48,
        )

    frame = pd.read_csv(
        path
    )

    row = frame[
        (
            frame[
                "parameter_key"
            ]
            == "annual_h2_throughput_kg"
        )
        & (
            frame[
                "scenario"
            ]
            == "high"
        )
    ].iloc[0]

    return (
        float(
            row[
                "parameter_value"
            ]
        ),
        float(
            row[
                "cgh2_lcob_eur_per_kg"
            ]
        ),
        float(
            row[
                "lh2_lcob_eur_per_kg"
            ]
        ),
    )


st.title(
    "Scale-Up and Real-World Validation"
)

st.write(
    "This page looks at how strongly the hub cost changes when annual "
    "hydrogen use increases. The model is expensive at the small Line 62 "
    "scale because the equipment is used for only about 11 tonnes per year."
)


(
    high_throughput,
    high_cgh2,
    high_lh2,
) = get_high_throughput_result()


benchmarks = pd.DataFrame(
    {
        "Scenario": [
            "Base case",
            "High sensitivity point",
            "MF Hydra-scale illustration",
        ],
        "Annual H2 throughput (kg/year)": [
            10_950.0,
            high_throughput,
            104_000.0,
        ],
        "CGH2 LCOB (EUR/kg)": [
            25.1508,
            high_cgh2,
            10.14,
        ],
        "LH2 LCOB (EUR/kg)": [
            24.9038,
            high_lh2,
            11.18,
        ],
        "Lower-cost pathway": [
            "LH2",
            "CGH2",
            "CGH2",
        ],
    }
)

st.dataframe(
    benchmarks,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Annual H2 throughput (kg/year)": (
            st.column_config.NumberColumn(
                format="%,.0f"
            )
        ),
        "CGH2 LCOB (EUR/kg)": (
            st.column_config.NumberColumn(
                format="€%.2f"
            )
        ),
        "LH2 LCOB (EUR/kg)": (
            st.column_config.NumberColumn(
                format="€%.2f"
            )
        ),
    },
)


chart_data = benchmarks.melt(
    id_vars=[
        "Scenario",
        "Annual H2 throughput (kg/year)",
    ],
    value_vars=[
        "CGH2 LCOB (EUR/kg)",
        "LH2 LCOB (EUR/kg)",
    ],
    var_name="Pathway",
    value_name="LCOB (EUR/kg H2)",
)

figure = px.line(
    chart_data,
    x="Annual H2 throughput (kg/year)",
    y="LCOB (EUR/kg H2)",
    color="Pathway",
    markers=True,
    log_x=True,
    title="Illustrative scale effect on LCOB",
    hover_name="Scenario",
)

st.plotly_chart(
    figure,
    use_container_width=True,
)


st.markdown(
    """
    <div class="warning-box">
    <strong>Important modelling note</strong><br>
    The 14,235 kg/year sensitivity point is above the 13,900 kg/year
    production ceiling used for the 100 kW Monte Carlo model. I keep it here
    because it is an existing sensitivity result, but it should be interpreted
    as a small scale-up that would need more production capacity or an
    additional hydrogen supply.
    </div>
    """,
    unsafe_allow_html=True,
)


st.subheader(
    "MF Hydra comparison"
)

hydra1, hydra2, hydra3 = st.columns(
    3
)

hydra1.metric(
    "Illustrative throughput",
    "104,000 kg/year",
)

hydra2.metric(
    "Modelled CGH₂ cost",
    "€10.14/kg",
)

hydra3.metric(
    "Modelled LH₂ cost",
    "€11.18/kg",
)

st.write(
    "At the illustrative MF Hydra scale, the modelled cost falls strongly "
    "because the fixed equipment is divided across much more hydrogen. This "
    "supports the main scale-economy conclusion of the thesis: a larger hub "
    "can use the same type of infrastructure much more efficiently."
)

st.warning(
    "The 104,000 kg/year demand and €13–14/kg delivered-cost benchmark were "
    "not produced by the current model outputs and were not verified in the "
    "final main.py run. Keep them labelled as an external illustrative "
    "benchmark until you attach a reliable source in the thesis."
)

st.info(
    "A direct comparison with MF Hydra also has limits because Hydra is a "
    "liquid-hydrogen hybrid ferry with a different vessel size, route, fuel "
    "system and public-support context."
)