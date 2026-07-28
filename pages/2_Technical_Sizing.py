"""
Technical-sizing page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st


st.title(
    "Technical System Design"
)

st.write(
    "This page summarises the fixed technical design that I used in the "
    "economic model. The design demand is rounded to 30 kg per day so the "
    "hub has a small margin above the calculated Saturday peak."
)


with st.expander(
    "Hydrogen demand",
    expanded=True,
):
    demand = pd.DataFrame(
        {
            "Parameter": [
                "Peak daily demand",
                "Peak day",
                "Design daily demand",
                "Annual design throughput",
                "Daily energy at design demand",
            ],
            "Value": [
                "28.64 kg H2/day",
                "Saturday",
                "30.00 kg H2/day",
                "10,950 kg H2/year",
                "999 kWh LHV/day",
            ],
        }
    )

    st.dataframe(
        demand,
        use_container_width=True,
        hide_index=True,
    )


with st.expander(
    "PEM electrolyser",
    expanded=True,
):
    electrolyser = pd.DataFrame(
        {
            "Parameter": [
                "Rated power",
                "Base calculated power",
                "Power including design margin",
                "Operating hours",
                "Specific electricity consumption",
                "Annual electrolysis electricity",
            ],
            "Value": [
                "100 kW",
                "78.75 kW",
                "94.50 kW",
                "20 h/day",
                "52.5 kWh/kg H2",
                "574,875 kWh/year",
            ],
        }
    )

    st.dataframe(
        electrolyser,
        use_container_width=True,
        hide_index=True,
    )


left, right = st.columns(
    2
)

with left:
    with st.expander(
        "CGH₂ storage",
        expanded=True,
    ):
        cgh2 = pd.DataFrame(
            {
                "Parameter": [
                    "Storage pressure",
                    "Module count",
                    "Usable capacity per module",
                    "Installed capacity",
                    "Installed internal volume",
                    "Base buffer duration",
                ],
                "Value": [
                    "350 bar",
                    "19",
                    "23.2 kg",
                    "440.8 kg",
                    "19.0 m³",
                    "14 days",
                ],
            }
        )

        st.dataframe(
            cgh2,
            use_container_width=True,
            hide_index=True,
        )

with right:
    with st.expander(
        "LH₂ storage",
        expanded=True,
    ):
        lh2 = pd.DataFrame(
            {
                "Parameter": [
                    "Storage temperature",
                    "Tank count",
                    "Usable capacity",
                    "Internal volume",
                    "Stationary boil-off rate",
                    "Supply arrangement",
                ],
                "Value": [
                    "−253°C",
                    "1",
                    "500 kg",
                    "7.85 m³",
                    "0.2%/day",
                    "Off-site liquefaction and delivery",
                ],
            }
        )

        st.dataframe(
            lh2,
            use_container_width=True,
            hide_index=True,
        )


with st.expander(
    "Compressor and conditioning",
    expanded=True,
):
    conditioning = pd.DataFrame(
        {
            "Component": [
                "CGH2 compression",
                "CGH2 pre-cooling",
                "CGH2 total conditioning",
                "LH2 liquefaction",
                "LH2 pump and transfer",
                "LH2 full pathway conditioning",
            ],
            "Energy (kWh/kg H2)": [
                3.00,
                0.30,
                3.30,
                11.00,
                0.30,
                11.30,
            ],
        }
    )

    st.dataframe(
        conditioning,
        use_container_width=True,
        hide_index=True,
    )

    st.write(
        "The selected compressor is rated at 7 kW. It compresses hydrogen "
        "from 30 bar to 350 bar and uses 3.0 kWh per kilogram in the base case."
    )


energy_chart_data = pd.DataFrame(
    {
        "Pathway": [
            "CGH2",
            "LH2",
        ],
        "Conditioning energy (kWh/kg H2)": [
            3.30,
            11.30,
        ],
    }
)

energy_figure = px.bar(
    energy_chart_data,
    x="Pathway",
    y="Conditioning energy (kWh/kg H2)",
    text_auto=".2f",
    title="Conditioning energy comparison",
)

energy_figure.update_layout(
    yaxis_title="kWh per kg H2",
    xaxis_title=None,
)

st.plotly_chart(
    energy_figure,
    use_container_width=True,
)

st.info(
    "LH2 has the higher pathway energy because hydrogen must be cooled to "
    "cryogenic temperature. CGH2 avoids liquefaction, but it needs pressure "
    "storage with a larger physical volume."
)