"""
Sensitivity-analysis page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from PIL import Image
import streamlit as st


ROOT = Path(
    __file__
).resolve().parents[1]

FIGURE_DIR = (
    ROOT
    / "outputs"
    / "figures"
)


def show_figure(
    filename: str,
    explanation: str,
) -> None:
    """Load and display one pre-computed figure."""

    path = (
        FIGURE_DIR
        / filename
    )

    if path.exists():
        image = Image.open(
            path
        )

        st.image(
            image,
            use_container_width=True,
        )

        st.write(
            explanation
        )
    else:
        st.error(
            f"Missing figure: {path}"
        )


st.title(
    "Sensitivity Analysis"
)

st.write(
    "I changed one input at a time while keeping the other assumptions at "
    "their base values. This shows which assumptions have the strongest "
    "effect on LCOB and which ones can reverse the preferred pathway."
)


top_drivers = pd.DataFrame(
    {
        "Rank": [
            1,
            2,
            3,
        ],
        "Parameter": [
            "Electricity price",
            "Annual H2 throughput",
            "Discount rate",
        ],
        "Effect on LCOB": [
            "Higher price increases both pathways",
            "Higher throughput reduces both pathways",
            "Higher rate increases annualised CAPEX",
        ],
    }
)

st.dataframe(
    top_drivers,
    use_container_width=True,
    hide_index=True,
)


with st.expander(
    "CGH₂ tornado chart",
    expanded=True,
):
    show_figure(
        "cgh2_sensitivity_tornado.png",
        (
            "Electricity price and annual throughput create the widest "
            "CGH2 cost ranges. Throughput moves in the opposite direction "
            "because the fixed investment is spread over more hydrogen."
        ),
    )


with st.expander(
    "LH₂ tornado chart",
    expanded=True,
):
    show_figure(
        "lh2_sensitivity_tornado.png",
        (
            "Electricity price has an even stronger effect on LH2 because "
            "liquefaction adds a large electricity requirement. Throughput "
            "and the discount rate are again the next most important inputs."
        ),
    )


with st.expander(
    "Sensitivity-span comparison",
    expanded=True,
):
    show_figure(
        "sensitivity_span_comparison.png",
        (
            "This chart puts both pathways on the same scale. It makes it "
            "easy to see which inputs affect both pathways and which inputs "
            "are specific to only one storage option."
        ),
    )


with st.expander(
    "Pathway-switching map",
    expanded=True,
):
    show_figure(
        "pathway_switching_map.png",
        (
            "Seven of the eight tested parameters can change the lower-cost "
            "pathway within their tested range. This is why the small base-case "
            "LH2 advantage should not be treated as a fixed conclusion."
        ),
    )


with st.expander(
    "2030 deterministic storage scenarios",
    expanded=True,
):
    show_figure(
        "technology_scenarios_2030.png",
        (
            "The deterministic 2030 scenarios apply lower storage-cost "
            "assumptions. When the future CGH2 and LH2 storage assumptions "
            "are applied together, CGH2 becomes the lower-cost pathway."
        ),
    )


st.info(
    "The electricity-price break-even is approximately €0.18087/kWh. "
    "The annual-throughput break-even is approximately 12,541 kg/year "
    "when the other inputs remain at their base values."
)