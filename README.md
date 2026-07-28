# Green Hydrogen Bunkering Hub for Hamburg Ferries

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21645945.svg)](https://doi.org/10.5281/zenodo.21645945)

This repository contains the Python software developed for the master's thesis:

**Simulation-Based Techno-Economic Analysis of a Green Hydrogen Bunkering Hub for Short-Sea and Inland Ferries**

Technische Hochschule Rosenheim, July 2026.

## Study Scope

The model evaluates a green hydrogen bunkering hub for HADAG Line 62 in Hamburg. It compares:

- compressed gaseous hydrogen at 350 bar;
- liquid hydrogen at −253°C.

The model includes timetable-based hydrogen demand, PEM electrolyser sizing, storage sizing, pathway conditioning, CAPEX, OPEX, Levelised Cost of Bunkering, sensitivity analysis, Monte Carlo uncertainty analysis, optimisation and visualisation.

## Case Study

The principal case study is based on:

- location: Hamburg, Germany;
- ferry network: HADAG;
- route: Line 62, Landungsbrücken–Finkenwerder;
- reference vessel: FCS Alsterwasser;
- hydrogen pathways: CGH₂ and LH₂.

## Repository Structure

| File or folder | Purpose |
|---|---|
| `config.py` | Stores the central technical and economic parameters |
| `main.py` | Executes and validates the complete model |
| `modules/h2_demand.py` | Calculates timetable-based hydrogen demand |
| `modules/electrolyser.py` | Sizes the PEM electrolyser |
| `modules/storage.py` | Sizes CGH₂ and LH₂ storage |
| `modules/compressor.py` | Sizes the CGH₂ compressor |
| `modules/conditioning.py` | Calculates pathway-conditioning energy |
| `modules/cost_model.py` | Calculates CAPEX, OPEX and LCOB |
| `modules/sensitivity.py` | Performs deterministic sensitivity analysis |
| `modules/monte_carlo.py` | Performs Monte Carlo uncertainty analysis |
| `modules/optimization.py` | Performs optimisation calculations |
| `modules/visualization.py` | Produces figures and charts |
| `pages/` | Contains the Streamlit dashboard pages |
| `outputs/` | Contains generated model results and figures |
| `streamlit_app.py` | Starts the Streamlit application |
| `requirements.txt` | Lists the required Python packages |
| `CITATION.cff` | Provides structured software citation metadata |
| `LICENSE` | Contains the MIT License |

## Installation

Clone the repository:

```bash
git clone https://github.com/burg4987/h2-bunkering-thesis-code.git
cd h2-bunkering-thesis-code
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment in Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required packages:

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Running the Complete Model

Run the complete model from the repository root:

```bash
python main.py
```

The model calculates hydrogen demand, electrolyser capacity, storage requirements, conditioning energy, annual costs, Levelised Cost of Bunkering, sensitivity results and Monte Carlo results.

## Running the Dashboard Locally

Start the Streamlit dashboard:

```bash
streamlit run streamlit_app.py
```

The dashboard normally opens at:

```text
http://localhost:8501
```

Stop the dashboard by returning to the terminal and pressing:

```text
Ctrl + C
```

## Principal Base-Case Results

The principal base-case results are:

- peak hydrogen demand: 28.64 kg/day;
- design hydrogen demand: 30.00 kg/day;
- annual hydrogen throughput: 10,950 kg/year;
- PEM electrolyser rating: 100 kW;
- CGH₂ storage capacity: 440.8 kg;
- LH₂ usable storage capacity: 500 kg;
- CGH₂ LCOB: 25.15 EUR/kg;
- LH₂ LCOB: 24.90 EUR/kg;
- Monte Carlo sample size: 10,000.

## Existing Online Dashboard

The interactive Streamlit dashboard is available at:

https://h2-bunkering-hamburg.streamlit.app/

The online dashboard is deployed from a separate GitHub repository. This repository contains the archived scientific model accompanying the thesis.

## Reproducibility

The archived Zenodo release preserves Version 1.0.0 of the software used to generate the deterministic, sensitivity and Monte Carlo results reported in the thesis.

The source code, input data, configuration parameters and generated outputs required to reproduce the model results are included in this repository.

## Citation

Please cite Version 1.0.0 of this software using its Zenodo DOI:

https://doi.org/10.5281/zenodo.21645945

Citation metadata is also provided in the `CITATION.cff` file.

## Licence

This software is distributed under the MIT License. See the `LICENSE` file for the complete licence text.

## Author

Chanuka Najira Sanka Liyanarathne Batuwita Liyanage  
Technische Hochschule Rosenheim