"""
Cost-model page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st


st.title(
    "Levelised Cost of Bunkering (LCOB)"
)

st.write(
    "LCOB is basically the cost per kilogram that covers the investment "
    "and annual operating costs of the whole pathway. The live values below "
    "change when I move the sliders in the sidebar."
)


c1, c2, c3 = st.columns(
    3
)

c1.metric(
    "Live CGH₂ LCOB",
    (
        f"€"
        f"{st.session_state['live_cgh2_lcob']:.2f}/kg"
    ),
)

c2.metric(
    "Live LH₂ LCOB",
    (
        f"€"
        f"{st.session_state['live_lh2_lcob']:.2f}/kg"
    ),
)

c3.metric(
    "Lower-cost pathway",
    str(
        st.session_state[
            "live_winner"
        ]
    ),
)


live_chart = pd.DataFrame(
    {
        "Pathway": [
            "CGH2",
            "LH2",
        ],
        "Live LCOB (EUR/kg H2)": [
            st.session_state[
                "live_cgh2_lcob"
            ],
            st.session_state[
                "live_lh2_lcob"
            ],
        ],
    }
)

live_figure = px.bar(
    live_chart,
    x="Pathway",
    y="Live LCOB (EUR/kg H2)",
    text_auto=".2f",
    title="Live pathway cost comparison",
)

st.plotly_chart(
    live_figure,
    use_container_width=True,
)


st.subheader(
    "Base-case CAPEX"
)

capex = pd.DataFrame(
    {
        "Component": [
            "Electrolyser",
            "Storage or tank",
            "Compressor or pump",
            "Dispenser",
            "Gas cleaning",
            "Transformer and grid",
            "EPC",
            "Contingency",
        ],
        "CGH2": [
            220_000,
            440_800,
            80_000,
            30_000,
            356_000,
            180_000,
            196_020,
            196_020,
        ],
        "LH2": [
            220_000,
            300_000,
            80_000,
            30_000,
            356_000,
            180_000,
            174_900,
            174_900,
        ],
    }
)

with st.expander(
    "View CAPEX table",
    expanded=True,
):
    st.dataframe(
        capex,
        use_container_width=True,
        hide_index=True,
        column_config={
            "CGH2": st.column_config.NumberColumn(
                format="€%,.0f"
            ),
            "LH2": st.column_config.NumberColumn(
                format="€%,.0f"
            ),
        },
    )

capex_long = capex.melt(
    id_vars="Component",
    var_name="Pathway",
    value_name="CAPEX (EUR)",
)

capex_figure = px.bar(
    capex_long,
    x="Component",
    y="CAPEX (EUR)",
    color="Pathway",
    barmode="group",
    title="Base-case CAPEX components",
)

capex_figure.update_xaxes(
    tickangle=-30
)

st.plotly_chart(
    capex_figure,
    use_container_width=True,
)


st.subheader(
    "Base-case annual OPEX"
)

opex = pd.DataFrame(
    {
        "Component": [
            "Electrolyser electricity",
            "Compression or pump electricity",
            "Liquefaction electricity",
            "Electrolyser O&M",
            "Storage or tank O&M",
            "Stack replacement",
            "Water",
            "Nitrogen",
            "Boil-off replacement",
            "Truck delivery",
        ],
        "CGH2": [
            86_231.25,
            5_420.25,
            0.00,
            3_960.00,
            15_624.00,
            1_210.00,
            197.10,
            2_400.00,
            0.00,
            0.00,
        ],
        "LH2": [
            86_231.25,
            492.75,
            18_067.50,
            3_960.00,
            11_400.00,
            1_210.00,
            197.10,
            2_400.00,
            182.50,
            5_475.00,
        ],
    }
)

with st.expander(
    "View OPEX table",
    expanded=True,
):
    st.dataframe(
        opex,
        use_container_width=True,
        hide_index=True,
        column_config={
            "CGH2": st.column_config.NumberColumn(
                format="€%,.2f"
            ),
            "LH2": st.column_config.NumberColumn(
                format="€%,.2f"
            ),
        },
    )

opex_long = opex.melt(
    id_vars="Component",
    var_name="Pathway",
    value_name="Annual OPEX (EUR/year)",
)

opex_figure = px.bar(
    opex_long,
    x="Component",
    y="Annual OPEX (EUR/year)",
    color="Pathway",
    barmode="group",
    title="Base-case operating-cost components",
)

opex_figure.update_xaxes(
    tickangle=-30
)

st.plotly_chart(
    opex_figure,
    use_container_width=True,
)


st.subheader(
    "Hydrogen-production cost"
)

lcoh = pd.DataFrame(
    {
        "Cost indicator": [
            "Simplified electrolyser-only benchmark",
            "Monte Carlo P50 production-boundary LCOH",
            "Monte Carlo P5",
            "Monte Carlo P95",
        ],
        "Value (EUR/kg H2)": [
            10.26,
            17.33,
            13.13,
            21.74,
        ],
        "Interpretation": [
            (
                "Separate simplified benchmark supplied "
                "for comparison"
            ),
            (
                "Includes the full production boundary "
                "used in the uncertainty model"
            ),
            "Lower 5th percentile",
            "Upper 95th percentile",
        ],
    }
)

st.dataframe(
    lcoh,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Value (EUR/kg H2)": (
            st.column_config.NumberColumn(
                format="€%.2f"
            )
        ),
    },
)

st.warning(
    "The €10.26/kg value and the €17.33/kg value use different cost "
    "boundaries. The Monte Carlo LCOH includes more production-side "
    "equipment and operating costs, so the two values should not be "
    "presented as directly equivalent."
)


with st.expander(
    "How the live calculator is calibrated"
):
    st.write(
        "The six sliders change the electricity price, throughput, discount "
        "rate, electrolyser CAPEX and both storage CAPEX values. Costs that "
        "are not controlled by a slider remain fixed at their validated base "
        "values. This lets the calculator reproduce €25.15/kg for CGH2 and "
        "€24.90/kg for LH2 when all sliders are at their defaults."
    )