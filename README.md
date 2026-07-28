# Green Hydrogen Bunkering Hub for Hamburg Ferries

This repository contains the Python software developed for the master's thesis:

**Simulation-Based Techno-Economic Analysis of a Green Hydrogen Bunkering Hub for Short-Sea and Inland Ferries**

Technische Hochschule Rosenheim, July 2026.

## Study scope

The model evaluates a green hydrogen bunkering hub for HADAG Line 62 in Hamburg. It compares:

- compressed gaseous hydrogen at 350 bar;
- liquid hydrogen at −253°C.

The model includes timetable-based hydrogen demand, PEM electrolyser sizing, storage sizing, pathway conditioning, CAPEX, OPEX, Levelised Cost of Bunkering, sensitivity analysis and Monte Carlo uncertainty analysis.

## Repository structure

| File or folder | Purpose |
|---|---|
| `config.py` | Central technical and economic parameters |
| `main.py` | Executes and validates the complete model |
| `modules/h2_demand.py` | Calculates timetable-based hydrogen demand |
| `modules/electrolyser.py` | Sizes the PEM electrolyser |
| `modules/storage.py` | Sizes CGH₂ and LH₂ storage |
| `modules/compressor.py` | Sizes the CGH₂ compressor |
| `modules/conditioning.py` | Calculates pathway conditioning energy |
| `modules/cost_model.py` | Calculates CAPEX, OPEX and LCOB |
| `modules/sensitivity.py` | Performs deterministic sensitivity analysis |
| `modules/monte_carlo.py` | Performs Monte Carlo uncertainty analysis |
| `modules/optimization.py` | Performs optimisation calculations |
| `modules/visualization.py` | Produces figures and charts |
| `pages/` | Streamlit dashboard pages |
| `outputs/` | Generated model results and figures |
| `streamlit_app.py` | Streamlit application entry point |

## Installation

Create a Python environment and install the dependencies:

```bash
python -m venv .venv
pip install -r requirements.txt