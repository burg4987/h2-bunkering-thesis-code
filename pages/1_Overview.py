"""
Overview page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st


st.title(
    "Green H₂ Bunkering Hub — Hamburg Line 62"
)

st.write(
    "This dashboard presents the main results from my master's thesis "
    "model for a green hydrogen bunkering hub serving three ferries on "
    "HADAG Line 62. I compare compressed hydrogen at 350 bar with liquid "
    "hydrogen that is liquefied off-site and delivered to the bunkering hub."
)

st.write(
    "The values on this page come from the validated deterministic model, "
    "while the sidebar provides a quick way to test how the two pathway "
    "costs respond when the main assumptions change."
)


col1, col2, col3, col4 = st.columns(
    4
)

col1.metric(
    "Annual H₂ throughput",
    "10,950 kg/year",
)

col2.metric(
    "Electrolyser",
    "100 kW PEM",
)

col3.metric(
    "CGH₂ base LCOB",
    "€25.15/kg",
)

col4.metric(
    "LH₂ base LCOB",
    "€24.90/kg",
)


st.subheader(
    "Base-case comparison"
)

base_table = pd.DataFrame(
    {
        "Pathway": [
            "CGH2 — 350 bar",
            "LH2 — delivered liquid hydrogen",
        ],
        "Total CAPEX (EUR)": [
            1_698_840.00,
            1_515_800.00,
        ],
        "Annualised CAPEX (EUR/year)": [
            160_358.48,
            143_080.80,
        ],
        "Annual OPEX (EUR/year)": [
            115_042.60,
            129_616.10,
        ],
        "LCOB (EUR/kg H2)": [
            25.1508,
            24.9038,
        ],
    }
)

st.dataframe(
    base_table,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Total CAPEX (EUR)": st.column_config.NumberColumn(
            format="€%,.2f"
        ),
        "Annualised CAPEX (EUR/year)": (
            st.column_config.NumberColumn(
                format="€%,.2f"
            )
        ),
        "Annual OPEX (EUR/year)": (
            st.column_config.NumberColumn(
                format="€%,.2f"
            )
        ),
        "LCOB (EUR/kg H2)": (
            st.column_config.NumberColumn(
                format="€%.2f"
            )
        ),
    },
)


st.subheader(
    "Live calculator result"
)

live1, live2, live3 = st.columns(
    3
)

live1.metric(
    "Live CGH₂ LCOB",
    (
        f"€"
        f"{st.session_state['live_cgh2_lcob']:.2f}/kg"
    ),
)

live2.metric(
    "Live LH₂ LCOB",
    (
        f"€"
        f"{st.session_state['live_lh2_lcob']:.2f}/kg"
    ),
)

live3.metric(
    "Lower-cost pathway",
    str(
        st.session_state[
            "live_winner"
        ]
    ),
)


st.markdown(
    """
    <div class="finding-box">
    <strong>Key findings</strong>
    <ul>
        <li>The deterministic difference is small: LH₂ is only about
        €0.25/kg cheaper in the base case.</li>
        <li>The Monte Carlo distributions overlap strongly, so the preferred
        pathway depends on electricity price, utilisation and financing.</li>
        <li>Electricity price is the largest cost driver for both pathways.</li>
        <li>The storage-learning scenario makes CGH₂ the lower-cost option
        in almost all simulated 2030 cases.</li>
    </ul>
    </div>
    """,
    unsafe_allow_html=True,
)


with st.expander(
    "What LCOB means"
):
    st.write(
        "LCOB is the average cost per kilogram of hydrogen needed to "
        "recover the capital and operating costs of the bunkering pathway "
        "over the project life. In my model, CGH2 and LH2 are alternatives, "
        "so their costs are calculated separately and are never added together."
    )