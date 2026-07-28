"""
Monte Carlo page for the hydrogen bunkering dashboard.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from PIL import Image
import streamlit as st


ROOT = Path(
    __file__
).resolve().parents[1]

OUTPUT_DIR = (
    ROOT
    / "outputs"
)

FIGURE_DIR = (
    OUTPUT_DIR
    / "figures"
)

SUMMARY_FILE = (
    OUTPUT_DIR
    / "monte_carlo_summary.json"
)


def load_json(
    path: Path,
) -> dict[str, Any]:
    """Load one JSON result file."""

    with path.open(
        mode="r",
        encoding="utf-8",
    ) as file:
        return json.load(
            file
        )


def show_figure(
    filename: str,
    explanation: str,
) -> None:
    """Display one pre-computed Monte Carlo figure."""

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
    "Monte Carlo Risk Analysis "
    "(N = 10,000 Simulations)"
)

st.write(
    "I ran 10,000 random simulations to see how much the cost results could "
    "change if the main input assumptions turn out differently. Each run "
    "samples electricity price, throughput, financing and the other uncertain "
    "inputs, and then calculates the pathway costs."
)


if not SUMMARY_FILE.exists():
    st.error(
        "The Monte Carlo summary JSON could not be found. "
        "Run main.py before opening this page."
    )

    st.stop()


summary_data = load_json(
    SUMMARY_FILE
)

summary = summary_data[
    "base_case_summary"
]

probabilities = summary_data[
    "pathway_probabilities"
]

future = summary_data[
    "technology_2030_monte_carlo"
]


st.subheader(
    "Main probability result"
)

p1, p2, p3 = st.columns(
    3
)

p1.metric(
    "LH₂ clearly cheaper",
    (
        f"{probabilities['practical']['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    ),
)

p2.metric(
    "CGH₂ clearly cheaper",
    (
        f"{probabilities['practical']['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    ),
)

p3.metric(
    "Practical tie",
    (
        f"{probabilities['practical']['practical_tie']['probability_pct']:.2f}%"
    ),
)


summary_table = pd.DataFrame(
    {
        "Metric": [
            "Mean",
            "P5",
            "P50",
            "P95",
            "Standard deviation",
            "CV (%)",
        ],
        "CGH2": [
            summary["cgh2"]["mean"],
            summary["cgh2"]["p05"],
            summary["cgh2"]["p50"],
            summary["cgh2"]["p95"],
            summary["cgh2"]["standard_deviation"],
            summary["cgh2"][
                "coefficient_of_variation_pct"
            ],
        ],
        "LH2": [
            summary["lh2"]["mean"],
            summary["lh2"]["p05"],
            summary["lh2"]["p50"],
            summary["lh2"]["p95"],
            summary["lh2"]["standard_deviation"],
            summary["lh2"][
                "coefficient_of_variation_pct"
            ],
        ],
        "LCOH": [
            summary["lcoh"]["mean"],
            summary["lcoh"]["p05"],
            summary["lcoh"]["p50"],
            summary["lcoh"]["p95"],
            summary["lcoh"]["standard_deviation"],
            summary["lcoh"][
                "coefficient_of_variation_pct"
            ],
        ],
    }
)

st.dataframe(
    summary_table,
    use_container_width=True,
    hide_index=True,
)


sections = {
    "1. Distribution overview": [
        (
            "monte_carlo_lcob_distributions.png",
            (
                "The two distributions overlap strongly. LH2 has a slightly "
                "lower centre, but the spread is much larger than the small "
                "difference between the deterministic base values."
            ),
        ),
        (
            "monte_carlo_lcob_ecdf.png",
            (
                "The ECDF shows the probability that LCOB will be below any "
                "selected value. The curves stay close together across most "
                "of the cost range."
            ),
        ),
        (
            "monte_carlo_lcob_boxplot.png",
            (
                "The box plot gives a compact view of the medians and central "
                "ranges. Both pathways show a similar amount of uncertainty."
            ),
        ),
    ],
    "2. Pathway comparison": [
        (
            "monte_carlo_pathway_difference.png",
            (
                "Values below zero mean LH2 is cheaper, while values above "
                "zero mean CGH2 is cheaper. The large amount of probability "
                "near zero explains why practical ties are common."
            ),
        ),
        (
            "monte_carlo_pathway_probability.png",
            (
                "LH2 is clearly cheaper in 49.19% of runs and CGH2 in 32.06%. "
                "The remaining 18.75% fall within the ±€0.25/kg tie band."
            ),
        ),
        (
            "monte_carlo_threshold_exceedance.png",
            (
                "This chart shows the risk of LCOB exceeding selected cost "
                "limits. The probability of exceeding €30/kg is about 11% "
                "for CGH2 and 10% for LH2."
            ),
        ),
    ],
    "3. Sensitivity and uncertainty drivers": [
        (
            "monte_carlo_cgh2_rank_correlation.png",
            (
                "Electricity price has the strongest positive relationship "
                "with CGH2 LCOB. Throughput has a strong negative relationship "
                "because higher utilisation spreads fixed costs."
            ),
        ),
        (
            "monte_carlo_lh2_rank_correlation.png",
            (
                "LH2 is even more sensitive to electricity price because "
                "liquefaction adds extra electricity consumption. Throughput "
                "and discount rate are the next strongest drivers."
            ),
        ),
        (
            "monte_carlo_correlation_heatmap.png",
            (
                "The heatmap combines the correlations for both pathways and "
                "the cost difference. It helps show which variables affect "
                "overall cost and which variables shift pathway preference."
            ),
        ),
        (
            "monte_carlo_convergence.png",
            (
                "The running averages and winner probability become stable "
                "before the simulation reaches 10,000 runs. This supports the "
                "chosen sample size."
            ),
        ),
    ],
    "4. Scatter plots": [
        (
            "mc_electricity_price_vs_lcob.png",
            (
                "Both pathways become more expensive as electricity price "
                "increases. The LH2 points rise more strongly because of the "
                "liquefaction-energy requirement."
            ),
        ),
        (
            "mc_throughput_vs_lcob.png",
            (
                "LCOB falls as annual throughput increases. This is the scale "
                "effect in the model: the same fixed equipment is used to "
                "deliver more kilograms of hydrogen."
            ),
        ),
        (
            "mc_discount_rate_vs_lcob.png",
            (
                "Higher discount rates increase annualised capital cost. "
                "The effect is important because both pathways are "
                "capital-intensive at this small hub scale."
            ),
        ),
    ],
    "5. Decision analysis": [
        (
            "monte_carlo_2d_decision_map.png",
            (
                "This map combines electricity price and annual throughput. "
                "The boundary shows the combinations where both pathways have "
                "the same cost while the other inputs stay at their base values."
            ),
        ),
        (
            "monte_carlo_conditional_inputs.png",
            (
                "The conditional chart compares the typical input conditions "
                "when each pathway wins. CGH2-winning cases generally have "
                "conditions that make liquefaction or LH2 storage less attractive."
            ),
        ),
    ],
    "6. LCOH analysis": [
        (
            "monte_carlo_lcoh_distribution.png",
            (
                "This is the uncertainty distribution for hydrogen production "
                "before pathway-specific storage and bunkering costs are added. "
                "Its P50 is approximately €17.33/kg."
            ),
        ),
        (
            "monte_carlo_lcoh_vs_lcob.png",
            (
                "The comparison separates production cost from the complete "
                "bunkering cost. The difference represents storage, conditioning, "
                "transport and dispensing infrastructure."
            ),
        ),
    ],
    "7. Storage-learning scenario for 2030": [
        (
            "monte_carlo_2030_scenario.png",
            (
                "The 2030 case changes the storage-cost distributions only. "
                "Under those assumptions, the CGH2 distribution moves below "
                "the LH2 distribution."
            ),
        ),
        (
            "monte_carlo_base_vs_2030_probability.png",
            (
                "The winner probability changes strongly between the current "
                "case and the storage-learning case. CGH2 is clearly cheaper in "
                "99.89% of the future simulations."
            ),
        ),
    ],
}


for section_title, figures in sections.items():
    with st.expander(
        section_title,
        expanded=(
            section_title
            == "1. Distribution overview"
        ),
    ):
        for filename, explanation in figures:
            show_figure(
                filename,
                explanation,
            )

            st.divider()


st.subheader(
    "2030 probability"
)

future_probability = future[
    "pathway_probabilities"
][
    "practical"
]

f1, f2, f3 = st.columns(
    3
)

f1.metric(
    "2030 CGH₂ clearly cheaper",
    (
        f"{future_probability['cgh2_clearly_cheaper']['probability_pct']:.2f}%"
    ),
)

f2.metric(
    "2030 practical tie",
    (
        f"{future_probability['practical_tie']['probability_pct']:.2f}%"
    ),
)

f3.metric(
    "2030 LH₂ clearly cheaper",
    (
        f"{future_probability['lh2_clearly_cheaper']['probability_pct']:.2f}%"
    ),
)